"""El interruptor del LLM: Azure OpenAI solo con endpoint Y clave; en cualquier otro caso, Ollama.

Pedir las dos variables permite dejar las lineas de Azure puestas en el .env -vacias, con espacios
o con el placeholder de .env.example- sin tener que comentarlas para trabajar en local.

La segunda tanda comprueba la lista que llena el desplegable de la web: el entorno pone el modelo
de casa y Gemini se SUMA si hay clave, nunca sustituye. Aqui no se instancia ningun cliente (la CI
no tiene langchain-openai ni langchain-google-genai): solo se mira la configuracion.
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
    monkeypatch.delenv("CLOUD", raising=False)  # este test mira solo el interruptor de Azure
    recargado = importlib.reload(config)
    assert recargado.AZURE_OPENAI is usa_azure
    assert recargado.MODELO == ("gpt-4.1-mini" if usa_azure else "llama3.1")


def recargar(monkeypatch, *, azure: bool, gemini: bool, cloud: str = ""):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", REAL if azure else "")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "clave-secreta" if azure else "")
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-google" if gemini else "")
    monkeypatch.setenv("CLOUD", cloud)
    monkeypatch.delenv("MODELO", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    return importlib.reload(config)


OLLAMA, AOAI, GEM = "llama3.1", "gpt-4.1-mini", "gemini-3.5-flash-lite"


@pytest.mark.parametrize(
    ("cloud", "azure", "gemini", "esperados"),
    [
        # Sin CLOUD: el comportamiento de siempre, lo deciden las claves
        ("", False, False, [OLLAMA]),  # local sin clave de Google: un solo modelo
        ("", False, True, [OLLAMA, GEM]),  # local, lo que ve el portatil
        ("", True, False, [AOAI]),  # Azure sin Gemini
        ("", True, True, [AOAI, GEM]),  # Azure, lo que ve la web desplegada
        # CLOUD declarado: local y azure no cambian nada respecto a lo de arriba
        ("local", False, True, [OLLAMA, GEM]),
        ("azure", True, True, [AOAI, GEM]),
        # CLOUD=aws QUITA: ni Ollama (no esta en la imagen) ni Azure OpenAI (no hay recurso),
        # aunque el .env reutilizado siga trayendo las claves de Azure
        ("aws", True, True, [GEM]),
        ("aws", False, True, [GEM]),
        ("aws", True, False, []),  # mal configurado: lo denuncia faltan(), ver mas abajo
        # Un valor que no existe no abre ninguna puerta: se trata como local
        ("Oracle", False, True, [OLLAMA, GEM]),
    ],
)
def test_lista_de_modelos_de_la_web(monkeypatch, cloud, azure, gemini, esperados):
    recargado = recargar(monkeypatch, azure=azure, gemini=gemini, cloud=cloud)
    assert [m["id"] for m in recargado.modelos()] == esperados
    # El primero de la lista es SIEMPRE el de por defecto: el que la web marca al abrirse.
    if esperados:
        assert recargado.modelos()[0]["id"] == recargado.MODELO


def test_gemini_no_sustituye_al_modelo_del_entorno(monkeypatch):
    """Tener GEMINI_API_KEY no cambia el modelo por defecto: solo anade una opcion al desplegable."""
    assert recargar(monkeypatch, azure=False, gemini=True).MODELO == OLLAMA
    assert recargar(monkeypatch, azure=True, gemini=True).MODELO == AOAI
    # salvo en AWS, donde Gemini es el unico que queda
    assert recargar(monkeypatch, azure=True, gemini=True, cloud="aws").MODELO == GEM


def test_en_aws_la_clave_de_gemini_es_obligatoria(monkeypatch):
    """Sin ella no hay ningun modelo: mejor que lo diga faltan() y no un 500 en la primera pregunta."""
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    for n in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST"):
        monkeypatch.setenv(n, "x")
    assert recargar(monkeypatch, azure=True, gemini=False, cloud="aws").faltan() == ["GEMINI_API_KEY"]
    assert recargar(monkeypatch, azure=True, gemini=False, cloud="azure").faltan() == []


def test_crear_llm_sin_argumento_usa_el_del_entorno(monkeypatch):
    """Sin modelo explicito cae en Ollama, que es el unico cliente que la CI tiene instalado."""
    recargado = recargar(monkeypatch, azure=False, gemini=False)
    assert recargado.crear_llm().model == OLLAMA
    assert recargado.crear_llm(OLLAMA).model == OLLAMA


def test_crear_llm_rechaza_un_modelo_que_este_sitio_no_ofrece(monkeypatch):
    """La misma lista que valida /api/chat protege tambien a quien llame a crear_llm() a pelo."""
    recargado = recargar(monkeypatch, azure=True, gemini=True, cloud="aws")
    with pytest.raises(ValueError, match="CLOUD=aws"):
        recargado.crear_llm(AOAI)  # en AWS no hay recurso de Azure al que llamar
    with pytest.raises(ValueError, match="CLOUD=aws"):
        recargado.crear_llm(OLLAMA)  # ni Ollama dentro del contenedor


def test_var_limpia_espacios(monkeypatch):
    monkeypatch.setenv("UNA_VARIABLE", "  con espacios  ")
    assert config.var("UNA_VARIABLE") == "con espacios"
    monkeypatch.setenv("UNA_VARIABLE", "   ")
    assert config.var("UNA_VARIABLE") == ""
    monkeypatch.delenv("UNA_VARIABLE")
    assert config.var("UNA_VARIABLE") == ""
