"""El router es codigo puro: se prueba sin LLM, sin base de datos y sin red (milisegundos)."""

import pytest

import router


@pytest.mark.parametrize(
    ("mensaje", "ruta"),
    [
        ("¿Cómo va mi nota de gastos 1234?", "gasto"),
        ("¿Está aprobada la 5678?", "gasto"),
        ("¿Cuánto es eso en dólares?", "precio"),
        ("Convierte 20 euros a libras", "precio"),
        ("¿Cuánto puedo gastar en una cena?", "rag"),
        ("¿Necesito factura para un taxi?", "rag"),
        ("¿Cuánto se paga por kilómetro?", "rag"),
        ("Hola, me llamo Ana", "charla"),
    ],
)
def test_decidir(mensaje, ruta):
    assert router.decidir(mensaje) == ruta


def test_extraer_datos():
    assert router.numero_gasto("la nota #5678 sigue pendiente") == "5678"
    assert router.moneda("¿y en Yenes?") == "JPY"
    assert router.importe("son 342,50 € al final") == 342.50
    assert router.importe("sin importe") is None
