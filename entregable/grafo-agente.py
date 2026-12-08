"""Genera el diagrama detallado del grafo del agente: nodos, decisiones y origen de los datos."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BG, PANEL = "#0f1729", "#16223f"
AZUL, VERDE, CIAN, MORADO, NARANJA, GRIS = "#3b82f6", "#10b981", "#22d3ee", "#a855f7", "#f59e0b", "#7c8ba5"
TXT, TXT2 = "#e8eef9", "#9fb3d1"

fig, ax = plt.subplots(figsize=(16, 10), dpi=100)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_position([0, 0, 1, 1])
ax.set_xlim(0, 16)
ax.set_ylim(0, 10)
ax.axis("off")


def caja(x, y, w, h, titulo, subs=(), color=AZUL, fill=PANEL, ts=14, ss=9.5, lht=0.32, lhs=0.26):
    ax.add_patch(
        FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.14",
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


def flecha(p1, p2, color=AZUL, lw=1.8, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, color=color,
                                 linewidth=lw, zorder=4, connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


def num(x, y, n, color):
    ax.add_patch(plt.Circle((x, y), 0.145, facecolor=BG, edgecolor=color, linewidth=1.5, zorder=5))
    ax.text(x, y, n, color=color, fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=6)


# ----------------------------------------------------------------- titulo
ax.text(0.35, 9.48, "El grafo del agente · nodos, decisiones y de dónde salen los datos",
        color=TXT, fontsize=24, fontweight="bold", va="center")
ax.text(0.35, 9.02, "Un mensaje = una invocación del grafo = una traza. El router elige el camino con reglas; "
                    "el LLM solo interviene al final, en «responder».",
        color=TXT2, fontsize=12.2, va="center")

# ----------------------------------------------------------------- flujo
caja(0.35, 5.07, 1.05, 0.55, "START", color=GRIS, ts=10)

caja(1.75, 2.95, 4.15, 4.80, "router", [
    "decidir(texto) · router.py",
    "Reglas en código, SIN llamar al LLM.",
    "Se evalúan en orden y gana la primera",
    "que encaja:",
    "",
    "1 · ¿hay una moneda?   →  precio",
    "2 · ¿nº de 4 cifras + «pedido»,",
    "      «llega» o «estado»?   →  pedido",
    "3 · ¿palabra de los documentos?",
    "      envío, talla, devolución…  →  rag",
    "4 · en cualquier otro caso  →  charla",
    "",
    "Antes, normalizar() pasa el texto a",
    "minúsculas y le quita las tildes.",
], color=AZUL, ts=15, ss=9.8)

# (y, nombre, nº de la regla del router que lleva aqui, color, detalle)
nodos = [
    (7.13, "pedido", 2, VERDE, ["MCP · tool consultar_pedido",
                             "El nº lo saca una regex, no el LLM",
                             "Guarda ultimo_pedido en el estado"]),
    (5.47, "precio", 1, VERDE, ["MCP · tool convertir_precio",
                             "Importe del mensaje o, si no viene,",
                             "el de ultimo_pedido (memoria)"]),
    (3.81, "rag", 3, CIAN, ["Neon · PGVector, top-4 por coseno",
                         "Descarta todo lo que pase de 0.72",
                         "tabla tienda_fragmentos (23 reglas)"]),
    (2.15, "charla", 4, GRIS, ["No toca ningún dato externo",
                            "datos = \"\" y pasa directo",
                            "Saludos, nombres, charla general"]),
]
for y, nombre, regla, col, subs in nodos:
    caja(6.35, y, 4.55, 1.42, nombre, subs, color=col, ts=14, ss=9.3)
    cy = y + 0.71
    anclaje = min(max(cy, 3.25), 7.45)
    flecha((5.92, anclaje), (6.32, cy), color=col)
    num(6.13, (anclaje + cy) / 2 + (0.30 if cy > 5.35 else -0.30), str(regla), col)
    flecha((10.92, cy), (11.32, 5.35), color=col, rad=-0.10 if cy > 5.35 else 0.10)

caja(11.35, 4.40, 3.15, 1.90, "responder", [
    "La ÚNICA llamada al LLM",
    "system + DATOS + los 8 últimos",
    "mensajes del historial",
    "Obliga a citar la fuente: [envios.txt]",
    "llama3.1 local · gpt-4.1-mini en Azure",
], color=MORADO, ts=15, ss=9.0)

caja(14.85, 5.07, 0.80, 0.55, "END", color=GRIS, ts=10)
flecha((1.42, 5.35), (1.72, 5.35), color=GRIS)
flecha((14.52, 5.35), (14.82, 5.35), color=MORADO)

ax.plot([0.35, 15.65], [2.00, 2.00], color="#24324f", linewidth=1.2, zorder=0)

# ----------------------------------------------------------------- pie
caja(0.35, 0.33, 7.40, 1.55, "El estado que viaja por el grafo  ·  Estado(TypedDict)", [
    "messages        el historial · el reducer add_messages AÑADE, no reemplaza",
    "ruta            lo que decidió el router en este turno",
    "datos           el contexto para el LLM: fragmentos del RAG o salida de una tool",
    "ultimo_pedido   sobrevive entre turnos en Neon → hace posible «¿y eso en dólares?»",
], color="#2b3b5c", fill="#131e36", ts=13, ss=9.2)

caja(8.25, 0.33, 7.40, 1.55, "Código de color  ·  quién aporta los datos", [
    "verde    herramienta del servidor MCP · otro proceso, en el puerto 8000",
    "cian     Neon · PGVector, búsqueda vectorial sobre tienda_fragmentos",
    "morado   llamada al LLM · la única de todo el grafo",
    "gris     sin datos externos: el mensaje pasa tal cual",
], color="#2b3b5c", fill="#131e36", ts=13, ss=9.2)

fig.savefig("grafo-agente.png", facecolor=BG)
print("PNG generado")
