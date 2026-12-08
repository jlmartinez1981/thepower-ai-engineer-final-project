"""Configuracion: TODO sale del entorno (.env en local, Secrets en GitHub). Ninguna clave en el codigo (S18)."""

import os

from dotenv import load_dotenv

load_dotenv()  # si no hay .env (por ejemplo en la CI) no pasa nada: se usan las variables ya definidas


def var(nombre: str) -> str:
    """El valor de una variable de entorno sin espacios sobrantes. Devuelve "" si no esta o esta vacia."""
    return os.environ.get(nombre, "").strip()


# El LLM: el ENTORNO decide cual es el modelo "de casa". Azure OpenAI solo si trae endpoint Y clave;
# si falta cualquiera de los dos, llama3.1 con Ollama (local). Pedir las dos cosas permite dejar las
# lineas de Azure en el .env sin comentarlas: vacias, con espacios o con el placeholder de
# .env.example (que viene sin clave) se trabaja en local.
AZURE_OPENAI = bool(var("AZURE_OPENAI_ENDPOINT") and var("AZURE_OPENAI_API_KEY"))
GEMINI = bool(var("GEMINI_API_KEY"))  # Gemini es nube en los tres entornos: se SUMA, no sustituye

# Donde se esta ejecutando esto: local | azure | aws. Lo pone quien despliega (azure/desplegar.sh
# lo fija a "azure"); si no esta, es local. Hace falta porque el .env es el MISMO en los tres
# sitios: sin esta variable, un despliegue en AWS que reutilice el .env seguiria ofreciendo
# gpt-4.1-mini en el desplegable, y ahi no hay ningun recurso de Azure al que llamar.
CLOUD = (os.environ.get("CLOUD", "") or "local").strip().lower()
if CLOUD not in ("local", "azure", "aws"):
    CLOUD = "local"

MODELO_AZURE = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini")
MODELO_OLLAMA = os.environ.get("MODELO", "llama3.1")  # el mismo LLM local de todo el master
MODELO_GEMINI = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")  # el escalon mas barato de Google

if CLOUD == "aws":
    MODELO = MODELO_GEMINI  # en AWS no hay Ollama (no esta en la imagen) ni Azure OpenAI
elif AZURE_OPENAI:
    MODELO = MODELO_AZURE
else:
    MODELO = MODELO_OLLAMA
MCP_URL = os.environ.get(
    "MCP_URL", "http://localhost:8000"
)  # el servidor MCP de la S15 (carpeta mcp/): local o en Azure
DATABASE_URL = os.environ.get("DATABASE_URL", "")  # Neon (S9): memoria del agente + PGVector
TABLA_RAG = "gastos_fragmentos"  # tabla propia, para no pisar la de la S10 (fragmentos)

NECESARIAS = ("DATABASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST")
if CLOUD == "aws":
    NECESARIAS += ("GEMINI_API_KEY",)  # alli es el UNICO modelo: sin clave el agente no responde


def faltan() -> list[str]:
    """Nombres de las variables que faltan (nunca sus valores)."""
    return [n for n in NECESARIAS if not var(n)]


def langfuse_activo() -> bool:
    return bool(var("LANGFUSE_PUBLIC_KEY") and var("LANGFUSE_SECRET_KEY"))


def modelos() -> list[dict]:
    """Los modelos entre los que puede elegir el usuario en la web. El primero es el de por defecto.

    El sitio pone el "cerebro de casa" y Gemini se anade siempre que haya clave:

        local  ->  llama3.1 (Ollama)   + Gemini
        azure  ->  gpt-4.1-mini        + Gemini
        aws    ->                        Gemini   (ni Ollama ni Azure OpenAI)

    CLOUD=aws es la unica que QUITA: apaga gpt-4.1-mini aunque el .env traiga las claves de Azure,
    que es justo lo que pasa al reutilizar el mismo .env para desplegar en otro sitio. "local" y
    "azure" no fuerzan nada: lo que enciende Azure OpenAI siguen siendo sus dos variables.
    """
    if CLOUD == "aws":
        lista = []
    elif AZURE_OPENAI:
        lista = [{"id": MODELO_AZURE, "proveedor": "Azure OpenAI", "donde": "nube"}]
    else:
        lista = [{"id": MODELO_OLLAMA, "proveedor": "Ollama", "donde": "local"}]
    if GEMINI:
        lista.append({"id": MODELO_GEMINI, "proveedor": "Google AI", "donde": "nube"})
    return lista


def crear_llm(modelo: str = ""):
    """El LLM del nodo responder. Mismo grafo, tres cerebros: solo cambia el modelo que se le pide.

    Sin argumento devuelve el del entorno (MODELO). La web pasa el que el usuario eligio en el
    desplegable; agente.llm_de() cachea un cliente por modelo para no recrearlo en cada turno.
    """
    modelo = modelo or MODELO
    if modelo not in [m["id"] for m in modelos()]:
        # Ni aqui ni en /api/chat se instancia un modelo que este sitio no ofrece: en AWS eso
        # significaria llamar a un recurso de Azure que no existe, o bajarse un modelo de Ollama.
        raise ValueError(f"El modelo pedido no esta disponible con CLOUD={CLOUD}")
    if GEMINI and modelo == MODELO_GEMINI:
        from langchain_google_genai import ChatGoogleGenerativeAI

        # Sin temperature: los modelos 3.x usan un muestreo fijo y avisan de que lo ignoran. El
        # "pensamiento" se cobra como salida, asi que se pide el minimo (reasoning_effort="minimal").
        return ChatGoogleGenerativeAI(
            model=modelo,
            google_api_key=var("GEMINI_API_KEY"),
            max_output_tokens=800,
            reasoning_effort="minimal",
            timeout=30,
        )
    if AZURE_OPENAI and modelo == MODELO_AZURE:
        from langchain_openai import AzureChatOpenAI  # lee AZURE_OPENAI_ENDPOINT, _API_KEY y OPENAI_API_VERSION

        return AzureChatOpenAI(azure_deployment=modelo, temperature=0, max_tokens=300)
    from langchain_ollama import ChatOllama

    return ChatOllama(model=modelo, temperature=0, num_predict=200)
