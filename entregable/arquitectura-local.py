"""Genera el diagrama de arquitectura local del proyecto final."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BG, PANEL = "#0f1729", "#16223f"
AZUL, VERDE, CIAN, MORADO, NARANJA, GRIS = "#3b82f6", "#10b981", "#22d3ee", "#a855f7", "#f59e0b", "#7c8ba5"
TXT, TXT2 = "#e8eef9", "#9fb3d1"

fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.set_position([0, 0, 1, 1])
ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.axis("off")


def caja(x, y, w, h, titulo, subs=(), color=AZUL, fill=PANEL, ts=13, ss=9.6, lht=0.34, lhs=0.27):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.14",
                                facecolor=fill, edgecolor=color, linewidth=1.9, zorder=2))
    if not subs:
        ax.text(x + w / 2, y + h / 2, titulo, color=TXT, fontsize=ts,
                fontweight="bold", va="center", ha="center", zorder=3)
        return
    total = lht + len(subs) * lhs
    top = y + h / 2 + total / 2
    ax.text(x + 0.22, top - lht / 2, titulo, color=TXT, fontsize=ts,
            fontweight="bold", va="center", ha="left", zorder=3)
    for i, s in enumerate(subs):
        ax.text(x + 0.22, top - lht - lhs / 2 - i * lhs, s, color=TXT2,
                fontsize=ss, va="center", ha="left", zorder=3)


def flecha(p1, p2, color=AZUL, lw=1.9, doble=False, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<->" if doble else "-|>", mutation_scale=15,
                                 color=color, linewidth=lw, zorder=4,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


def etiq(x, y, texto, color, fs=8.6, ha="center"):
    ax.text(x, y, texto, color=color, fontsize=fs, ha=ha, va="center", zorder=5)


# -------------------------------------------------------------- titulo
ax.text(0.4, 8.62, "Arquitectura en local · el asistente de la tienda",
        color=TXT, fontsize=25, fontweight="bold", va="center")
ax.text(0.4, 8.14, "Tres procesos en tu portátil (recuadro azul) y tres servicios externos (derecha). "
                   "En Azure cambian las cajas, no el grafo.",
        color=TXT2, fontsize=12.3, va="center")

# -------------------------------------------------------------- despliegue
caja(0.40, 6.45, 2.55, 1.05, "Navegador", ["http://localhost:8080"], color=GRIS, ts=14)

ax.add_patch(FancyBboxPatch((3.35, 4.50), 7.50, 3.42, boxstyle="round,pad=0,rounding_size=0.16",
                            facecolor="#111c33", edgecolor=AZUL, linewidth=1.6,
                            linestyle=(0, (6, 4)), zorder=1))
ax.text(3.60, 7.71, "TU PORTÁTIL", color=AZUL, fontsize=11.5, fontweight="bold", va="center")

caja(3.62, 6.40, 6.96, 1.18, "chatbot · uvicorn web:app --port 8080",
     ["FastAPI (web.py) + static/index.html",
      "el grafo de agente.py: router → nodos → responder"], color=AZUL, ts=13.2)
caja(3.62, 4.78, 3.33, 1.25, "Ollama · :11434",
     ["llama3.1 redacta la respuesta", "(o Azure OpenAI si hay endpoint)"], color=MORADO, ts=13, ss=9.3)
caja(7.25, 4.78, 3.33, 1.25, "servidor MCP · :8000",
     ["MCP_TRANSPORT=http python server.py",
      "consultar_pedido · convertir_precio"], color=VERDE, ts=13, ss=9.3)

caja(11.35, 6.52, 4.25, 1.30, "Neon · Postgres + PGVector",
     ["memoria: checkpoints · checkpoint_blobs ·",
      "checkpoint_writes · checkpoint_migrations",
      "RAG: tienda_fragmentos · vector(384)"], color=CIAN, ts=12.6, ss=8.7, lht=0.32, lhs=0.25)
caja(11.35, 5.35, 4.25, 1.00, "LangFuse Cloud", ["una traza por mensaje"], color=NARANJA, ts=13.2)
caja(11.35, 4.30, 4.25, 0.85, "api.frankfurter.dev", ["tipos de cambio del BCE"], color=NARANJA, ts=12.5, ss=9.3)

flecha((2.97, 6.98), (3.59, 7.00), color=GRIS, doble=True)
flecha((5.30, 6.38), (5.30, 6.06), color=MORADO); etiq(4.70, 6.21, "LLM", MORADO)
flecha((8.90, 6.38), (8.90, 6.06), color=VERDE);  etiq(9.72, 6.21, "MCP por HTTP", VERDE)
flecha((10.60, 7.25), (11.32, 7.25), color=CIAN); etiq(11.09, 7.42, "SQL", CIAN)
flecha((10.60, 6.60), (11.32, 6.08), color=NARANJA); etiq(11.16, 6.46, "trazas", NARANJA)
flecha((10.60, 5.22), (11.32, 4.85), color=NARANJA); etiq(11.13, 5.18, "HTTPS", NARANJA)

ax.plot([0.4, 15.6], [4.08, 4.08], color="#24324f", linewidth=1.2, zorder=0)

# -------------------------------------------------------------- el grafo
ax.text(0.4, 3.86, "Un mensaje por dentro · el grafo de LangGraph (agente/agente.py)",
        color=TXT, fontsize=14.5, fontweight="bold", va="center")

caja(0.40, 1.76, 0.80, 0.56, "START", color=GRIS, ts=9.5)
caja(1.48, 1.51, 2.00, 1.05, "router", ["reglas regex, sin LLM"], color=AZUL, ts=13.5, ss=9.3)

ramas = [(2.93, "pedido", "tool MCP consultar_pedido", VERDE),
         (2.09, "precio", "tool MCP convertir_precio", VERDE),
         (1.25, "rag",    "tienda_fragmentos · 0.72",  CIAN),
         (0.41, "charla", "sin datos: va directo",     GRIS)]
for y, nombre, sub, col in ramas:
    caja(4.20, y, 2.95, 0.72, nombre, [sub], color=col, ts=11.8, ss=8.6, lht=0.30, lhs=0.24)
    flecha((3.48, 2.04), (4.17, y + 0.36), color=col, lw=1.5, rad=0.12 if y > 2.04 else -0.12)
    flecha((7.15, y + 0.36), (7.67, 2.04), color=col, lw=1.5, rad=-0.12 if y > 2.04 else 0.12)

caja(7.70, 1.51, 2.55, 1.05, "responder", ["el LLM redacta", "y cita la fuente"],
     color=MORADO, ts=13.5, ss=9.3)
caja(10.45, 1.76, 0.72, 0.56, "END", color=GRIS, ts=9.5)
flecha((10.25, 2.04), (10.42, 2.04), color=MORADO, lw=1.5)

caja(11.35, 0.58, 4.25, 2.90, "Cómo decide el router", [
    "1.  moneda en el texto          → precio",
    "2.  nº de 4 cifras + «pedido»   → pedido",
    "3.  palabra de los docs         → rag",
    "4.  si no                       → charla",
    "",
    "El LLM propone, el código dispone: las",
    "reglas evitan que un modelo de 8B encadene",
    "mal las tools. El estado (ultimo_pedido)",
    "sobrevive entre turnos en Neon.",
], color="#2b3b5c", fill="#131e36", ts=12.5, ss=9.3, lhs=0.26)

fig.savefig("arquitectura-local.png",
            facecolor=BG)
print("PNG generado")
