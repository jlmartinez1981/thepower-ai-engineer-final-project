"""El interruptor del LLM: Azure OpenAI solo con endpoint Y clave; en cualquier otro caso, Ollama.

Pedir las dos variables permite dejar las lineas de Azure puestas en el .env -vacias, con espacios
o con el placeholder de .env.example- sin tener que comentarlas para trabajar en local.
"""

import importlib

import pytest

import config

PLACEHOLDER = "https://TU-RECURSO.openai.azure.com/"  # el valor que trae .env.example
REAL = "https://mi-recurso.openai.azure.com/"


def teardown_module():
    """Deja config como estaba: los otros tests importan agente, que lo usa."""
    importlib.reload(config)


@pytest.mark.parametrize(
    ("endpoint", "clave", "usa_azure"),
    [
        ("", "", False),  # lo normal en local
        ("   ", "   ", False),  # solo espacios
        (PLACEHOLDER, "", False),  # .env recien copiado de la plantilla
        (REAL, "", False),  # endpoint sin clave: no se puede llamar a Azure
        ("", "clave-secreta", False),  # clave sin endpoint
        (REAL, "clave-secreta", True),  # la version en la nube
        (f"  {REAL}  ", "  clave-secreta  ", True),  # espacios alrededor
    ],
)
def test_azure_solo_con_endpoint_y_clave(monkeypatch, endpoint, clave, usa_azure):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", endpoint)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", clave)
    monkeypatch.delenv("MODELO", raising=False)
    recargado = importlib.reload(config)
    assert recargado.AZURE_OPENAI is usa_azure
    assert recargado.MODELO == ("gpt-4.1-mini" if usa_azure else "llama3.1")


def test_var_limpia_espacios(monkeypatch):
    monkeypatch.setenv("UNA_VARIABLE", "  con espacios  ")
    assert config.var("UNA_VARIABLE") == "con espacios"
    monkeypatch.setenv("UNA_VARIABLE", "   ")
    assert config.var("UNA_VARIABLE") == ""
    monkeypatch.delenv("UNA_VARIABLE")
    assert config.var("UNA_VARIABLE") == ""
