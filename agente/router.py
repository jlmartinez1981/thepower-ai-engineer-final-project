"""El ROUTER: decide el camino de cada mensaje con reglas en codigo, sin gastar una llamada al LLM.

Por que no dejamos que llama3.1 elija las tools: en la S15 vimos que un modelo de 8B no encadena
herramientas (llamo a dos a la vez y relleno importe_eur="importe en euros"). Asi que aplicamos la
leccion de la S14: el LLM propone, el codigo dispone. Aqui el codigo decide y el LLM solo redacta.
Con importes y limites de gasto esto no es solo fiabilidad: una cifra inventada seria un error real.
"""

import re
from typing import Literal

Ruta = Literal["gasto", "precio", "rag", "charla"]

MONEDAS = {
    "dolar": "USD", "dolares": "USD", "usd": "USD", "libra": "GBP", "libras": "GBP", "gbp": "GBP",
    "yen": "JPY", "yenes": "JPY", "franco": "CHF", "francos": "CHF", "peso": "MXN", "pesos": "MXN",
    "real": "BRL", "reales": "BRL",
}  # fmt: skip
TEMAS_DOCS = ("dieta", "comida", "cena", "desayuno", "hotel", "aloja", "pernoct", "kilometr", "taxi", "tren",
              "avion", "vuelo", "factura", "justificante", "ticket", "plazo", "limite", "reembols", "nomina",
              "anticipo", "viaje", "representacion", "iva", "adelanto")  # fmt: skip


def normalizar(texto: str) -> str:
    """minusculas y sin tildes: 'Envío' y 'envio' tienen que ser la misma palabra para las reglas."""
    return texto.lower().translate(str.maketrans("áéíóúü", "aeiouu"))


def numero_gasto(texto: str) -> str | None:
    m = re.search(r"\b(\d{4})\b", texto)
    return m.group(1) if m else None


def moneda(texto: str) -> str | None:
    for palabra in re.findall(r"[a-z]+", normalizar(texto)):
        if palabra in MONEDAS:
            return MONEDAS[palabra]
    return None


def importe(texto: str) -> float | None:
    m = re.search(r"(\d+(?:[.,]\d{1,2})?)\s*(?:€|eur|euros)", normalizar(texto))
    return float(m.group(1).replace(",", ".")) if m else None


def decidir(texto: str) -> Ruta:
    """Orden de las reglas: moneda > numero de nota de gasto > tema de los documentos > charla."""
    t = normalizar(texto)
    if moneda(t):
        return "precio"
    if numero_gasto(t) and ("gasto" in t or "nota" in t or "estado" in t or "aprob" in t or "#" in t):
        return "gasto"
    if any(p in t for p in TEMAS_DOCS):
        return "rag"
    return "charla"
