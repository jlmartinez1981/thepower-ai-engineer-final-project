"""El agente de la mesa de gastos: el proyecto final del master. Cada pieza es una sesion del curso.

    router (reglas, S14) -> gasto | precio   (tools MCP en Azure, S15)
                        -> rag              (PGVector en Neon, S9-S10)
                        -> charla
                        -> responder        (el modelo lo elige el usuario: ver config.modelos())
    memoria: checkpointer de LangGraph en Postgres (Neon, S9) · trazas: LangFuse (S6, S18)

Uso:
    python agente.py --hilo ana "Hola, soy Ana"      un mensaje (cada ejecucion es un proceso nuevo)
    python agente.py --hilo ana                       modo chat por consola
    python agente.py --hilo ana --historial           ver lo que el agente recuerda de ese hilo
    python agente.py --hilo ana --modelo gemini-3.5-flash-lite "Hola"   elegir el LLM (como el desplegable de la web)
"""

import argparse
import json
import time
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

import config
import router

SYSTEM = (
    "Eres el asistente de la mesa de gastos de una empresa. Atiendes a empleados que consultan sus notas de "
    "gasto y la politica de gastos y viajes. Responde en espanol, en 1-3 frases, con tono cercano pero claro.\n"
    "Si hay DATOS, usa SOLO esos datos (no inventes importes, limites ni plazos) y termina citando la fuente "
    "entre corchetes, por ejemplo [dietas.txt] o [tool consultar_gasto]. Si no hay datos y te preguntan algo "
    "de la politica, di que no lo sabes y ofrece escalar a Administracion.\n"
    "Lo que el empleado te ha contado en esta conversacion (su nombre, su nota de gasto) SI lo sabes: usalo."
)
UMBRAL = 0.72  # distancia coseno maxima. Con 23 fragmentos tan homogeneos casi nada lo supera: quien
# filtra de verdad lo ajeno al dominio es el router, y lo irrelevante, el "usa SOLO esos datos" del SYSTEM.
VENTANA = 8  # mensajes del historial que ve el LLM: la memoria guarda todo, el prompt solo lo reciente


ULTIMA_TRAZA: dict[str, str] = {}  # hilo -> URL de su ultima traza en LangFuse (la usa la web)


class Estado(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]  # historial (el reducer add_messages ANADE, S5)
    ruta: str
    datos: str  # contexto para el LLM: fragmentos del RAG o resultado de una tool
    ultimo_gasto: dict  # sobrevive entre turnos gracias al checkpointer: "¿y eso en dolares?"
    modelo: str  # el LLM elegido en la web; sin reducer, gana el ultimo que se mande (S5)


def _ultimo(estado: Estado) -> str:
    return estado["messages"][-1].content


def _observar(nombre: str, tipo: str, entrada, funcion):
    """Envuelve un paso en una observacion de LangFuse (si hay claves); si no, lo ejecuta sin mas."""
    if not config.langfuse_activo():
        return funcion()
    from langfuse import get_client

    with get_client().start_as_current_observation(as_type=tipo, name=nombre, input=entrada) as obs:
        salida = funcion()
        obs.update(output=salida)
        return salida


# ---------------- nodos ----------------
def nodo_router(estado: Estado) -> dict:
    ruta = router.decidir(_ultimo(estado))
    print(f"  [router] -> {ruta}")
    return {"ruta": ruta, "datos": ""}


def nodo_rag(estado: Estado) -> dict:
    import rag

    frags = _observar("pgvector", "retriever", _ultimo(estado), lambda: rag.recuperar(_ultimo(estado)))
    buenos = [f for f in frags if f["distancia"] <= UMBRAL]
    for f in frags:
        print(f"  [rag] {f['distancia']:.3f} {'OK ' if f in buenos else 'no '}[{f['documento']}] {f['texto'][:70]}")
    return {"datos": "\n".join(f"[{f['documento']}] {f['texto']}" for f in buenos)}


def _tool(nombre: str, args: dict) -> str:
    import herramientas

    texto, ms = _observar(nombre, "tool", args, lambda: herramientas.llamar_tool(nombre, args))
    print(f"  [mcp] {nombre}({json.dumps(args, ensure_ascii=False)}) -> {texto}  [{ms} ms, {config.MCP_URL}]")
    return texto


def nodo_gasto(estado: Estado) -> dict:
    numero = router.numero_gasto(_ultimo(estado))  # el numero lo saca una regex, no el LLM
    texto = _tool("consultar_gasto", {"numero": numero})
    try:
        gasto = {"numero": numero, **json.loads(texto)}
    except json.JSONDecodeError:
        gasto = {"numero": numero, "error": texto}
    return {"datos": f"[tool consultar_gasto] {texto}", "ultimo_gasto": gasto}


def nodo_precio(estado: Estado) -> dict:
    texto = _ultimo(estado)
    euros = router.importe(texto) or (estado.get("ultimo_gasto") or {}).get("importe_eur")  # <- memoria
    if not euros:
        return {"datos": "Falta el importe en euros: pidele al empleado la cantidad o el numero de nota."}
    resultado = _tool("convertir_precio", {"importe_eur": float(euros), "moneda": router.moneda(texto)})
    return {"datos": f"[tool convertir_precio] {resultado}"}


_LLMS: dict = {}  # un cliente por modelo, creado la primera vez que alguien lo elige y reutilizado despues


def llm_de(modelo: str):
    """El cliente del modelo pedido. Se cachea: crear uno en cada turno abriria una sesion HTTP nueva."""
    if modelo not in _LLMS:
        _LLMS[modelo] = config.crear_llm(modelo)
    return _LLMS[modelo]


def nodo_responder(estado: Estado, llm=None) -> dict:
    """Responde con el modelo que trae el estado. En los tests se inyecta un LLM falso y manda ese."""
    modelo = estado.get("modelo") or config.MODELO
    datos = estado.get("datos") or "(sin datos)"
    mensajes = [SystemMessage(f"{SYSTEM}\n\nDATOS:\n{datos}"), *estado["messages"][-VENTANA:]]
    t0 = time.time()
    respuesta = (llm or llm_de(modelo)).invoke(mensajes)
    print(f"  [llm] {modelo} {time.time() - t0:.0f} s")
    # .text y no .content: Gemini 3.x devuelve una LISTA de bloques, no una cadena, y en la burbuja
    # de la web se veria el JSON crudo. .text concatena solo el texto en los tres modelos.
    return {"messages": [AIMessage(respuesta.text)]}


# ---------------- grafo ----------------
def construir(llm=None, checkpointer=None):
    """El grafo completo. En los tests se le pasa un LLM falso y memoria en RAM.

    Sin llm el grafo NO fija un modelo al compilarse: lo resuelve en cada turno a partir del estado,
    que es lo que permite cambiarlo desde el desplegable de la web sin reconstruir nada.
    """
    g = StateGraph(Estado)
    g.add_node("router", nodo_router)
    g.add_node("rag", nodo_rag)
    g.add_node("gasto", nodo_gasto)
    g.add_node("precio", nodo_precio)
    g.add_node("responder", lambda e: nodo_responder(e, llm))
    g.add_edge(START, "router")
    g.add_conditional_edges(
        "router", lambda e: e["ruta"], {"rag": "rag", "gasto": "gasto", "precio": "precio", "charla": "responder"}
    )
    for n in ("rag", "gasto", "precio"):
        g.add_edge(n, "responder")
    g.add_edge("responder", END)
    return g.compile(checkpointer=checkpointer)


def turno(grafo, hilo: str, mensaje: str, modelo: str = "") -> str:
    """Un mensaje del empleado = una invocacion del grafo = una traza en LangFuse."""
    cfg = {"configurable": {"thread_id": hilo}}  # el hilo es la "conversacion" que guarda el checkpointer
    entrada = {"messages": [HumanMessage(mensaje)]}
    if modelo:
        entrada["modelo"] = modelo  # solo si se pide: sin reducer, mandarlo vacio borraria el del hilo
    if not config.langfuse_activo():
        return grafo.invoke(entrada, cfg)["messages"][-1].content
    from langfuse import get_client, propagate_attributes
    from langfuse.langchain import CallbackHandler

    lf = get_client()
    with lf.start_as_current_observation(as_type="span", name="agente-gastos", input=mensaje) as traza:
        with propagate_attributes(session_id=hilo, user_id=hilo, tags=["s20", modelo or config.MODELO]):
            cfg["callbacks"] = [CallbackHandler()]  # cada nodo del grafo y la llamada al LLM, dentro de la traza
            salida = grafo.invoke(entrada, cfg)["messages"][-1].content
        traza.update(output=salida)
        lf.set_current_trace_as_public()  # demo de clase: la traza se ve sin login
        ULTIMA_TRAZA[hilo] = lf.get_trace_url()
        print(f"  [langfuse] {ULTIMA_TRAZA[hilo]}")
    lf.flush()
    return salida


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--hilo", default="demo")
    p.add_argument("--historial", action="store_true")
    p.add_argument("--modelo", default="", help="por defecto, el del entorno (ver config.modelos())")
    p.add_argument("mensaje", nargs="*")
    a = p.parse_args()
    from langgraph.checkpoint.postgres import PostgresSaver

    # Memoria persistente: el estado de cada hilo se guarda en Postgres (Neon) despues de cada nodo
    with PostgresSaver.from_conn_string(config.DATABASE_URL) as memoria:
        memoria.setup()  # crea las tablas checkpoints* la primera vez (idempotente)
        grafo = construir(checkpointer=memoria)
        if a.historial:
            estado = grafo.get_state({"configurable": {"thread_id": a.hilo}}).values
            for m in estado.get("messages", []):
                print(f"{'Empleado' if m.type == 'human' else 'Agente  '}: {m.content}")
            print(f"ultimo_gasto: {estado.get('ultimo_gasto')}  ·  modelo: {estado.get('modelo') or config.MODELO}")
            return
        mensajes = [" ".join(a.mensaje)] if a.mensaje else iter(lambda: input("Tu: "), "salir")
        for m in mensajes:
            print(f"Empleado [{a.hilo}]: {m}")
            print(f"Agente: {turno(grafo, a.hilo, m, a.modelo)}")


if __name__ == "__main__":
    main()
