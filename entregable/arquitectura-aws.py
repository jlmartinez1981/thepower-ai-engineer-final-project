"""Genera el diagrama de despliegue en AWS del asistente de gastos."""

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


ax.text(0.35, 8.58, "El asistente de gastos en AWS · los dos contenedores viajan en UNA sola tarea",
        color=TXT, fontsize=22, fontweight="bold", va="center")
ax.text(0.35, 8.12, "Fargate ejecuta. Gemini redacta. Neon guarda (memoria y RAG). LangFuse observa. "
                    "GitHub despliega. No hay balanceador: la IP es de la tarea.",
        color=TXT2, fontsize=11.5, va="center")

caja(0.35, 5.95, 2.55, 1.10, "Navegador", ["cualquier empleado"], color=GRIS, ts=13.5)
caja(0.35, 3.70, 2.35, 1.30, "El LLM", ["gemini-3.5-flash-lite", "CLOUD=aws: el unico"],
     color=MORADO, ts=13.5, ss=8.8, sesion="S20")

# --- la nube: un recuadro discontinuo, como en el diagrama de Azure ---
ax.add_patch(FancyBboxPatch((3.05, 2.40), 8.05, 5.40, boxstyle="round,pad=0,rounding_size=0.16",
                            facecolor="#111c33", edgecolor=AZUL, linewidth=1.6,
                            linestyle=(0, (6, 4)), zorder=1))
ax.text(3.29, 7.62, "AWS · cluster ECS gastos-jlmartinez (eu-north-1)", color=AZUL,
        fontsize=11.5, fontweight="bold", va="center")

# --- la tarea: la diferencia de fondo con Azure ---
ax.add_patch(FancyBboxPatch((3.28, 3.40), 7.58, 4.10, boxstyle="round,pad=0,rounding_size=0.14",
                            facecolor="#131f3a", edgecolor="#2f4573", linewidth=1.5, zorder=1))
ax.text(3.50, 7.31, "UNA tarea de Fargate · 1 vCPU · 2 GB · IP publica propia", color=TXT2,
        fontsize=10.5, fontweight="bold", va="center")

ax.add_patch(FancyBboxPatch((3.42, 4.85), 7.30, 2.25, boxstyle="round,pad=0,rounding_size=0.12",
                            facecolor="#15233f", edgecolor="#3c5585", linewidth=1.2, zorder=1))
ax.text(3.62, 6.94, "contenedor chatbot · puerto 8000, el unico abierto a internet", color=TXT2,
        fontsize=9.6, fontweight="bold", va="center")

caja(3.58, 5.95, 2.20, 0.90, "Web", ["FastAPI + chat"], color=AZUL, ts=12.5, ss=8.8, sesion="S20")
caja(6.00, 5.95, 2.20, 0.90, "Grafo", ["LangGraph"], color=AZUL, ts=12.5, ss=8.8, sesion="S5")
caja(8.42, 5.95, 2.10, 0.90, "Router", ["reglas en codigo"], color=AZUL, ts=12.5, ss=8.4, sesion="S14")
caja(3.58, 4.95, 3.35, 0.90, "RAG + embeddings", ["MiniLM dentro de la imagen"], color=CIAN, ts=12, ss=8.6, sesion="S10")
caja(7.15, 4.95, 3.37, 0.90, "Nodos gasto · precio", ["cliente MCP por HTTP"], color=VERDE, ts=12, ss=8.6, sesion="S15")

caja(3.42, 3.55, 7.30, 1.00, "contenedor mcp · escucha en 8001, sin puerto publicado",
     ["consultar_gasto · convertir_precio · nadie lo alcanza desde internet"],
     color=VERDE, ts=11.5, ss=8.8, sesion="S15")

caja(3.28, 2.58, 7.58, 0.70,
     "Secrets Manager · un secreto con 4 claves   ·   CloudWatch Logs · retencion de 7 dias",
     color=GRIS, ts=10.2)

caja(11.60, 6.30, 4.05, 1.20, "Neon · PGVector", ["gastos_fragmentos", "23 reglas · vector(384)"],
     color=CIAN, ts=13.2, sesion="S9-S10")
caja(11.60, 4.90, 4.05, 1.20, "Neon · memoria", ["checkpoints por hilo", "(thread_id)"],
     color=CIAN, ts=13.2, sesion="S9")
caja(11.60, 3.50, 4.05, 1.20, "LangFuse Cloud", ["una traza por mensaje", "con todos sus pasos"],
     color=NARANJA, ts=13.2, sesion="S6")

flecha((2.93, 6.45), (3.52, 6.42), color=GRIS, doble=True)
etiq(1.62, 5.70, "HTTP, sin certificado: la IP cambia", GRIS, fs=8.2)
flecha((5.80, 6.40), (5.98, 6.40), color=AZUL)
flecha((8.22, 6.40), (8.40, 6.40), color=AZUL)
flecha((2.73, 4.70), (3.56, 5.28), color=MORADO, doble=True)
etiq(1.52, 5.26, "HTTPS a Google AI", MORADO, fs=8.2)
flecha((8.85, 4.93), (8.85, 4.58), color=VERDE)
etiq(10.05, 4.76, "http://localhost:8001", VERDE)
flecha((10.80, 6.90), (11.57, 6.95), color=CIAN)
etiq(11.22, 7.14, "SQL", CIAN, fs=8.2)
flecha((10.80, 5.50), (11.57, 5.55), color=CIAN)
etiq(11.22, 5.76, "SQL", CIAN, fs=8.2)
flecha((10.90, 4.95), (11.57, 4.20), color=NARANJA)
etiq(11.42, 4.78, "trazas", NARANJA, fs=8.2)

ax.plot([0.35, 15.65], [2.10, 2.10], color="#24324f", linewidth=1.2, zorder=0)

caja(0.35, 0.45, 3.50, 1.25, "GitHub · CI", ["ruff + pytest (48)", "+ smoke de secretos"],
     color=NARANJA, ts=13.2, sesion="S18")
caja(4.20, 0.45, 3.50, 1.25, "GitHub · CD AWS", ["docker build en el runner,", "no en la nube"],
     color=NARANJA, ts=13.2, ss=8.9, sesion="S20")
caja(8.05, 0.45, 3.50, 1.25, "ECR", ["dos imagenes por commit", "(etiqueta = SHA corto)"],
     color=NARANJA, ts=13.2, ss=8.9, sesion="S16")
flecha((3.88, 1.07), (4.16, 1.07), color=NARANJA)
flecha((7.73, 1.07), (8.01, 1.07), color=NARANJA)
flecha((11.58, 1.07), (12.15, 1.07), color=NARANJA)
flecha((12.15, 1.07), (12.15, 2.33), color=NARANJA)
etiq(13.95, 1.30, "la definicion de tarea es inmutable:", NARANJA)
etiq(13.95, 1.00, "cada despliegue registra una REVISION nueva", NARANJA)

fig.savefig("arquitectura-aws.png", facecolor=BG)
print("PNG generado")
