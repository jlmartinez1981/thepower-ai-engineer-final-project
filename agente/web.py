"""El chatbot de la mesa de gastos en una pagina web: el mismo grafo de agente.py, servido con FastAPI.

En local:   uvicorn web:app --port 8080        y abre http://localhost:8080
En la nube: el mismo Dockerfile arranca esto en Azure Container Apps (azure/desplegar.sh) y en
            ECS/Fargate (aws/desplegar.sh). No cambia una linea: cambian las variables de entorno.

    GET  /                    la pagina del chat (static/index.html)
    GET  /logo-thepower.png   el logo de la escuela que lleva la cabecera
    POST /api/chat            {"hilo", "mensaje", "modelo"} -> respuesta + como la ha resuelto
    GET  /api/hilos           las conversaciones guardadas, de la mas reciente a la mas antigua
    GET  /api/hilos/{hilo}    los mensajes de una conversacion, para volver a abrirla
    GET  /salud               health check (lo que miran Azure y el healthCheck de ECS) + la lista
                              de modelos que llena el desplegable

El historial no guarda nada nuevo: ya estaba todo en el checkpointer de Neon desde la sesion 9.
Lo unico que faltaba era una forma de leerlo desde el navegador.
"""

import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import agente
import config

ESTATICOS = Path(__file__).parent / "static"
HILOS_MAX = 12  # cada hilo cuesta una consulta de estado (~0,2 s contra Neon): 12 abre rapido
app_estado: dict = {}


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Al arrancar: un pool de conexiones a Neon para la memoria y el grafo compilado, una sola vez."""
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(
        config.DATABASE_URL,
        max_size=4,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        check=ConnectionPool.check_connection,  # Neon cierra conexiones inactivas: se comprueban antes de usarlas
    )
    memoria = PostgresSaver(pool)
    memoria.setup()
    app_estado["grafo"] = agente.construir(checkpointer=memoria)
    app_estado["pool"] = pool  # el historial consulta la tabla checkpoints directamente
    yield
    pool.close()


app = FastAPI(title="Agente de gastos", lifespan=ciclo_de_vida)


class Mensaje(BaseModel):
    hilo: str = Field(min_length=1, max_length=64)
    mensaje: str = Field(min_length=1, max_length=500)
    modelo: str = Field(default="", max_length=64)  # vacio = el del entorno (config.MODELO)


def texto_de(mensaje) -> str:
    """El texto de un mensaje guardado. Gemini 3.x deja una LISTA de bloques, no una cadena."""
    contenido = getattr(mensaje, "content", "")
    if isinstance(contenido, list):
        return "".join(b.get("text", "") for b in contenido if isinstance(b, dict))
    return contenido or ""


def conversacion(mensajes) -> list[dict]:
    """Los mensajes del estado -> lo que pinta el navegador. Sin tocar la BD: funcion pura."""
    salida = []
    for m in mensajes or []:
        quien = "yo" if getattr(m, "type", "") == "human" else "bot"
        cuerpo = texto_de(m)
        if cuerpo:
            salida.append({"quien": quien, "texto": cuerpo})
    return salida


def titulo_de(mensajes) -> str:
    """El titulo de una conversacion es lo primero que escribio la persona."""
    for m in conversacion(mensajes):
        if m["quien"] == "yo":
            return m["texto"][:70]
    return "(conversacion vacia)"


@app.get("/")
def pagina() -> FileResponse:
    return FileResponse(ESTATICOS / "index.html")


@app.get("/logo-thepower.png", include_in_schema=False)
def logo() -> FileResponse:
    # Un unico estatico mas: no compensa montar StaticFiles para un fichero
    return FileResponse(ESTATICOS / "logo-thepower.png", media_type="image/png")


@app.get("/salud")
def salud() -> dict:
    return {
        "estado": "ok",
        "cloud": config.CLOUD,  # local | azure | aws: donde cree el contenedor que se esta ejecutando
        "modelo": config.MODELO,
        "mcp": config.MCP_URL,
        "modelos": config.modelos(),
    }


@app.get("/api/hilos")
def hilos() -> dict:
    """Las conversaciones guardadas. El 'ts' sale del propio checkpoint, sin descifrar los blobs."""
    grafo = app_estado["grafo"]
    with app_estado["pool"].connection() as con:
        filas = con.execute(
            """
            SELECT thread_id, MAX(checkpoint->>'ts') AS ts
            FROM checkpoints
            WHERE checkpoint_ns = ''
            GROUP BY thread_id
            ORDER BY ts DESC
            LIMIT %s
            """,
            (HILOS_MAX,),
        ).fetchall()

    # Una consulta de estado por hilo para sacar el titulo. Son como mucho HILOS_MAX, y es la via
    # publica de LangGraph: leer los blobs a mano seria mas rapido y se romperia en cada version.
    salida = []
    for f in filas:
        estado = grafo.get_state({"configurable": {"thread_id": f["thread_id"]}}).values
        mensajes = estado.get("messages") or []
        salida.append(
            {
                "hilo": f["thread_id"],
                "titulo": titulo_de(mensajes),
                "mensajes": len(conversacion(mensajes)),
                "ts": f["ts"],
            }
        )
    return {"hilos": salida}


@app.get("/api/hilos/{hilo}")
def hilo(hilo: str) -> dict:
    """Los mensajes de una conversacion, para volver a abrirla donde se dejo."""
    if len(hilo) > 64:
        raise HTTPException(400, "Identificador de conversacion demasiado largo")
    estado = app_estado["grafo"].get_state({"configurable": {"thread_id": hilo}}).values
    return {
        "hilo": hilo,
        "mensajes": conversacion(estado.get("messages")),
        "ruta": estado.get("ruta"),
        "modelo": estado.get("modelo") or "",
    }


@app.post("/api/chat")
def chat(m: Mensaje) -> dict:
    """Un turno del agente. Es sincrono a proposito: FastAPI lo ejecuta en un hilo aparte."""
    # El modelo llega del navegador: se comprueba contra la lista del servidor ANTES de usarlo.
    # Sin esta linea, cualquiera podria mandar un nombre arbitrario y hacer que Ollama se lo descargue.
    if m.modelo and m.modelo not in [x["id"] for x in config.modelos()]:
        raise HTTPException(400, "Ese modelo no esta disponible en este entorno")
    grafo = app_estado["grafo"]
    t0 = time.perf_counter()
    respuesta = agente.turno(grafo, m.hilo, m.mensaje, m.modelo)
    valores = grafo.get_state({"configurable": {"thread_id": m.hilo}}).values
    return {
        "respuesta": respuesta,
        "ruta": valores.get("ruta"),
        "datos": valores.get("datos") or "",
        "segundos": round(time.perf_counter() - t0, 1),
        "modelo": valores.get("modelo") or config.MODELO,  # el que de verdad respondio, no el del entorno
        "traza": agente.ULTIMA_TRAZA.get(m.hilo),
    }
