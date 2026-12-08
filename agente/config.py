"""Configuracion: TODO sale del entorno (.env en local, Secrets en GitHub). Ninguna clave en el codigo (S18)."""

import os

from dotenv import load_dotenv

load_dotenv()  # si no hay .env (por ejemplo en la CI) no pasa nada: se usan las variables ya definidas


def var(nombre: str) -> str:
    """El valor de una variable de entorno sin espacios sobrantes. Devuelve "" si no esta o esta vacia."""
    return os.environ.get(nombre, "").strip()


# El LLM: Azure OpenAI solo si el entorno trae endpoint Y clave; si falta cualquiera de los dos, llama3.1
# con Ollama (local). Pedir las dos cosas permite dejar las lineas de Azure en el .env sin comentarlas:
# vacias, con espacios o con el placeholder de .env.example (que viene sin clave) se trabaja en local.
AZURE_OPENAI = bool(var("AZURE_OPENAI_ENDPOINT") and var("AZURE_OPENAI_API_KEY"))
if AZURE_OPENAI:
    MODELO = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini")
else:
    MODELO = os.environ.get("MODELO", "llama3.1")  # el mismo LLM local de todo el master (Ollama)
MCP_URL = os.environ.get(
    "MCP_URL", "http://localhost:8000"
)  # el servidor MCP de la S15 (carpeta mcp/): local o en Azure
DATABASE_URL = os.environ.get("DATABASE_URL", "")  # Neon (S9): memoria del agente + PGVector
TABLA_RAG = "gastos_fragmentos"  # tabla propia, para no pisar la de la S10 (fragmentos)

NECESARIAS = ("DATABASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST")


def faltan() -> list[str]:
    """Nombres de las variables que faltan (nunca sus valores)."""
    return [n for n in NECESARIAS if not var(n)]


def langfuse_activo() -> bool:
    return bool(var("LANGFUSE_PUBLIC_KEY") and var("LANGFUSE_SECRET_KEY"))


def crear_llm():
    """El LLM del nodo responder. Mismo grafo, dos cerebros: solo cambia el entorno."""
    if AZURE_OPENAI:
        from langchain_openai import AzureChatOpenAI  # lee AZURE_OPENAI_ENDPOINT, _API_KEY y OPENAI_API_VERSION

        return AzureChatOpenAI(azure_deployment=MODELO, temperature=0, max_tokens=300)
    from langchain_ollama import ChatOllama

    return ChatOllama(model=MODELO, temperature=0, num_predict=200)
