"""La tool consultar_gasto: datos correctos, validacion de la entrada y errores utiles."""

import server


def test_gasto_existente_devuelve_su_estado():
    r = server.consultar_gasto("1234")
    assert r["estado"] == "aprobado"
    assert r["aprobador"] == "Marta Ruiz"
    assert r["importe_eur"] == 342.50


def test_limpia_la_almohadilla_y_los_espacios():
    assert server.consultar_gasto("  #1234 ") == server.consultar_gasto("1234")


def test_formato_invalido_devuelve_error_util():
    r = server.consultar_gasto("12")
    assert "error" in r
    assert "4 cifras" in r["error"]


def test_gasto_inexistente():
    r = server.consultar_gasto("9999")
    assert "error" in r
    assert "9999" in r["error"]
