"""El historial de la web, probado sin BD y sin red.

Lo que de verdad se puede romper aqui no son los endpoints (son tres lineas de SQL y una llamada
a get_state), sino la TRADUCCION de los mensajes guardados a lo que pinta el navegador: quien dijo
que, y como se saca el texto cuando el modelo contesto con una lista de bloques en vez de una
cadena. Eso son funciones puras, y se prueban como tales.
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

import web


def test_quien_dijo_cada_cosa():
    turnos = web.conversacion([HumanMessage("Hola, soy Ana"), AIMessage("Hola Ana")])
    assert turnos == [
        {"quien": "yo", "texto": "Hola, soy Ana"},
        {"quien": "bot", "texto": "Hola Ana"},
    ]


def test_gemini_guarda_una_lista_de_bloques_y_se_lee_igual():
    # Gemini 3.x no devuelve una cadena: devuelve bloques. Si esto se rompiera, el historial
    # ensenaria JSON en crudo en la burbuja, que es justo el fallo que se corrigio en agente.py.
    mensaje = AIMessage(content=[{"type": "text", "text": "Son 342,50 €"}])
    assert web.conversacion([mensaje]) == [{"quien": "bot", "texto": "Son 342,50 €"}]


def test_los_mensajes_vacios_no_llegan_al_navegador():
    assert web.conversacion([AIMessage(""), HumanMessage("algo")]) == [{"quien": "yo", "texto": "algo"}]


def test_el_estado_sin_mensajes_no_revienta():
    assert web.conversacion(None) == []
    assert web.titulo_de([]) == "(conversacion vacia)"


def test_el_titulo_es_lo_primero_que_escribio_la_persona():
    # El system prompt no se guarda en el estado, pero si algun dia se guardara no debe
    # convertirse en el titulo de la conversacion.
    mensajes = [SystemMessage("eres un asistente"), AIMessage("¡Hola!"), HumanMessage("¿Mi gasto 1234?")]
    assert web.titulo_de(mensajes) == "¿Mi gasto 1234?"


def test_el_titulo_se_recorta_para_que_quepa_en_el_panel():
    assert len(web.titulo_de([HumanMessage("x" * 200)])) == 70
