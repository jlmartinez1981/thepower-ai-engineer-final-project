"""Genera el diagrama de despliegue en Azure del asistente de gastos."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BG, PANEL = "#0f1729", "#16223f"
AZUL, VERDE, CIAN, MORADO, NARANJA, GRIS = "#3b82f6", "#10b981", "#22d3ee", "#a855f7", "#f59e0b", "#7c8ba5"
TXT, TXT2 = "#e8eef9", "#9fb3d1"

fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_position([0, 0, 1, 1])
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis("off")


def caja(x, y, w, h, titulo, subs=(), color=AZUL, fill=PANEL, ts=13, ss=9.3, lht=0.32, lhs=0.26, sesion=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.14",
                                facecolor=fill, edgecolor=color, linewidth=1.9, zorder=2))
    if sesion:
        ax.text(x + w - 0.22, y + h - 0.28, sesion, color=color, fontsize=8.6,
                fontweight="bold", va="center", ha="right", zorder=3)
    total = lht + len(subs) * lhs
    top = y + h / 2 + total / 2
    ax.text(x + 0.22, top - lht / 2, titulo, color=TXT, fontsize=ts, fontweight="bold",
            va="center", ha="left", zorder=3)
    for i, s in enumerate(subs):
        ax.text(x + 0.22, top - lht - lhs / 2 - i * lhs, s, color=TXT2, fontsize=ss,
                va="center", ha="left", zorder=3)


def flecha(p1, p2, color=AZUL, lw=1.8, doble=False, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<->" if doble else "-|>", mutation_scale=14,
                                 color=color, linewidth=lw, zorder=4,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


def etiq(x, y, t, c, fs=8.6):
    ax.text(x, y, t, color=c, fontsize=fs, ha="center", va="center", zorder=5)


ax.text(0.35, 8.58, "El asistente de gastos en Azure · cada caja es una sesión del máster",
        color=TXT, fontsize=23, fontweight="bold", va="center")
ax.text(0.35, 8.12, "Azure ejecuta (chatbot, herramientas, modelo). Neon guarda (memoria y RAG). LangFuse observa. "
                    "GitHub despliega.", color=TXT2, fontsize=12, va="center")

caja(0.35, 5.50, 2.30, 1.10, "Navegador", ["cualquier empleado"], color=GRIS, ts=13.5)

ax.add_patch(FancyBboxPatch((3.00, 2.30), 8.10, 5.50, boxstyle="round,pad=0,rounding_size=0.16",
                            facecolor="#111c33", edgecolor=AZUL, linewidth=1.6,
                            linestyle=(0, (6, 4)), zorder=1))
ax.text(3.24, 7.60, "AZURE · grupo rg-tienda-final", color=AZUL, fontsize=11.5, fontweight="bold", va="center")

ax.add_patch(FancyBboxPatch((3.25, 4.35), 7.60, 2.90, boxstyle="round,pad=0,rounding_size=0.14",
                            facecolor="#131f3a", edgecolor="#2f4573", linewidth=1.5, zorder=1))
ax.text(3.47, 7.02, "chatbot-tienda · Container App PÚBLICA (HTTPS)", color=TXT2,
        fontsize=10.5, fontweight="bold", va="center")

caja(3.48, 5.70, 2.30, 1.00, "Web", ["FastAPI + chat"], color=AZUL, ts=13, sesion="S20")
caja(6.02, 5.70, 2.30, 1.00, "Grafo", ["LangGraph"], color=AZUL, ts=13, sesion="S5")
caja(8.56, 5.70, 2.05, 1.00, "Router", ["reglas en código"], color=AZUL, ts=13, ss=8.8, sesion="S14")
caja(3.48, 4.55, 3.35, 1.00, "RAG + embeddings", ["MiniLM dentro de la imagen"], color=CIAN, ts=12.5, ss=8.9, sesion="S10")
caja(7.07, 4.55, 3.54, 1.00, "Nodos gasto · precio", ["cliente MCP por HTTP"], color=VERDE, ts=12.5, ss=8.9, sesion="S15")

caja(3.25, 2.60, 3.55, 1.35, "El LLM", ["gpt-4.1-mini (Azure OpenAI)", "o gemini-3.5-flash-lite"],
     color=MORADO, ts=13.5, ss=8.8, sesion="S20")
caja(7.07, 2.60, 3.78, 1.35, "mcp-tienda", ["Container App INTERNA", "consultar_gasto · convertir_precio"],
     color=VERDE, ts=13.5, ss=8.8, sesion="S15")

caja(11.60, 6.30, 4.05, 1.20, "Neon · PGVector", ["gastos_fragmentos", "23 reglas · vector(384)"],
     color=CIAN, ts=13.2, sesion="S9-S10")
caja(11.60, 4.90, 4.05, 1.20, "Neon · memoria", ["checkpoints por hilo", "(thread_id)"],
     color=CIAN, ts=13.2, sesion="S9")
caja(11.60, 3.50, 4.05, 1.20, "LangFuse Cloud", ["una traza por mensaje", "con todos sus pasos"],
     color=NARANJA, ts=13.2, sesion="S6")

flecha((2.68, 6.05), (3.44, 6.20), color=GRIS, doble=True)
flecha((5.80, 6.20), (5.98, 6.20), color=AZUL)
flecha((8.34, 6.20), (8.52, 6.20), color=AZUL)
flecha((5.15, 4.53), (5.15, 3.99), color=MORADO)
etiq(4.42, 4.26, "redacta", MORADO)
flecha((8.85, 4.53), (8.85, 3.99), color=VERDE)
flecha((10.87, 6.95), (11.57, 6.95), color=CIAN)
etiq(11.33, 7.14, "SQL", CIAN, fs=8.2)
flecha((10.87, 5.60), (11.57, 5.55), color=CIAN)
etiq(11.33, 5.78, "SQL", CIAN, fs=8.2)
flecha((10.87, 4.55), (11.57, 4.15), color=NARANJA)
etiq(11.33, 4.58, "trazas", NARANJA, fs=8.2)
etiq(9.62, 4.26, "http://mcp-tienda", VERDE)

ax.plot([0.35, 15.65], [2.05, 2.05], color="#24324f", linewidth=1.2, zorder=0)

caja(0.35, 0.42, 3.50, 1.30, "GitHub · CI", ["ruff + pytest (48)", "+ smoke de secretos"],
     color=NARANJA, ts=13.2, sesion="S18")
caja(4.20, 0.42, 3.50, 1.30, "GitHub · CD", ["si la CI sale verde,", "construye y despliega"],
     color=NARANJA, ts=13.2, sesion="S20")
caja(8.05, 0.42, 3.50, 1.30, "Registro de imágenes", ["una imagen por commit", "(etiqueta = SHA corto)"],
     color=NARANJA, ts=13.2, ss=8.9, sesion="S16")
flecha((3.88, 1.07), (4.16, 1.07), color=NARANJA)
flecha((7.73, 1.07), (8.01, 1.07), color=NARANJA)
flecha((11.58, 1.07), (12.30, 1.07), color=NARANJA)
flecha((12.30, 1.07), (12.30, 2.28), color=NARANJA)
etiq(13.45, 1.07, "nueva revisión de las dos apps", NARANJA)

fig.savefig("arquitectura-azure.png", facecolor=BG)
print("PNG generado")
