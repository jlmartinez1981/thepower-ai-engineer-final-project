"""Genera el diagrama de la memoria por hilo: el checkpointer de LangGraph sobre Neon."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BG, PANEL = "#0f1729", "#16223f"
AZUL, VERDE, CIAN, MORADO, NARANJA, GRIS = "#3b82f6", "#10b981", "#22d3ee", "#a855f7", "#f59e0b", "#7c8ba5"
TXT, TXT2 = "#e8eef9", "#9fb3d1"

fig, ax = plt.subplots(figsize=(16, 10.5), dpi=100)
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_position([0, 0, 1, 1])
ax.set_xlim(0, 16)
ax.set_ylim(0, 10.5)
ax.axis("off")


def caja(x, y, w, h, titulo, subs=(), color=AZUL, fill=PANEL, ts=14, ss=9.5, lht=0.32, lhs=0.26, mono=False):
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
        ax.text(x + 0.22, top - lht - lhs / 2 - i * lhs, s, color=TXT2, fontsize=ss,
                va="center", ha="left", zorder=3,
                family="DejaVu Sans Mono" if mono else None)


def flecha(p1, p2, color=AZUL, lw=1.8, rad=0.0, estilo="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=estilo, mutation_scale=15, color=color,
                                 linewidth=lw, zorder=4, connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


def etiq(x, y, t, color=TXT2, fs=9, ha="center", bold=False):
    ax.text(x, y, t, color=color, fontsize=fs, ha=ha, va="center", zorder=5,
            fontweight="bold" if bold else "normal")


# ----------------------------------------------------------------- titulo
ax.text(0.35, 9.98, "Cómo recuerda el agente cada conversación · el checkpointer sobre Neon",
        color=TXT, fontsize=23.5, fontweight="bold", va="center")
ax.text(0.35, 9.54, "Todo gira alrededor de una sola clave: el thread_id. El agente no guarda «la conversación»: "
                    "guarda una foto del estado después de cada paso del grafo.",
        color=TXT2, fontsize=12.0, va="center")

# ----------------------------------------------------------------- banda A · el ciclo de un turno
caja(0.35, 7.80, 3.60, 1.30, "① Llega el mensaje", [
    "hilo = \"web-a1b2c3d4\"",
    "«¿Y eso en dólares?»",
], color=GRIS, ts=13.5, ss=9.4)

caja(4.25, 7.80, 3.60, 1.30, "② Cargar el estado", [
    "El último checkpoint de ESE",
    "thread_id. Sin él, el grafo",
    "arrancaría con el estado vacío.",
], color=AZUL, ts=13.5, ss=9.4)

caja(8.15, 7.80, 3.60, 1.30, "③ Ejecutar el grafo", [
    "router → precio → responder",
    "El importe sale de ultimo_gasto,",
    "no del mensaje.",
], color=MORADO, ts=13.5, ss=9.4)

caja(12.05, 7.80, 3.60, 1.30, "④ Guardar y responder", [
    "Una foto nueva por cada paso.",
    "El turno siguiente partirá",
    "de la última.",
], color=VERDE, ts=13.5, ss=9.4)

for x in (3.97, 7.87, 11.77):
    flecha((x, 8.45), (x + 0.26, 8.45), color=GRIS)

# ----------------------------------------------------------------- banda B · los pasos de un turno
etiq(0.35, 7.22, "Dentro del paso ③ · un turno deja UNA FILA POR PASO en la tabla checkpoints",
     TXT, 13, ha="left", bold=True)

pasos = [
    ("__input__", "step −1", "entra el mensaje", GRIS),
    ("__start__", "step 0", "se abre el turno", GRIS),
    ("router", "step 1", "ruta = precio", AZUL),
    ("precio", "step 2", "datos = tool MCP", VERDE),
    ("responder", "step 3", "messages += 1", MORADO),
]
x0, wp, gap = 1.35, 2.52, 0.40
for i, (nombre, step, det, col) in enumerate(pasos):
    x = x0 + i * (wp + gap)
    caja(x, 5.72, wp, 1.12, nombre, [step, det], color=col, ts=12.5, ss=9.0, lht=0.30, lhs=0.25)
    if i:
        flecha((x - gap + 0.04, 6.28), (x - 0.04, 6.28), color=GRIS, lw=1.5)
    ax.plot([x + wp / 2, x + wp / 2], [5.70, 5.30], color="#2b3b5c", linewidth=1.2,
            linestyle=(0, (3, 3)), zorder=1)
    ax.add_patch(plt.Circle((x + wp / 2, 5.22), 0.11, facecolor=CIAN, edgecolor=CIAN, zorder=5))

etiq(8.0, 4.98, "5 filas para este turno  ·  la regla es 2 + un paso por cada nodo que se ejecuta  "
                "(«charla» solo pasa por router y responder: 4 filas)", NARANJA, 10.2)

# ----------------------------------------------------------------- banda C · las tablas
etiq(0.35, 4.58, "Dónde acaba cada cosa  ·  las cuatro tablas que crea PostgresSaver.setup()",
     TXT, 13, ha="left", bold=True)

caja(0.35, 1.72, 3.60, 2.62, "checkpoints", [
    "LA COLUMNA VERTEBRAL",
    "",
    "thread_id          el hilo",
    "checkpoint_id      la foto",
    "parent_checkpoint  la anterior",
    "checkpoint  jsonb",
    "metadata    jsonb",
    "",
    "Encadenadas por parent:",
    "una lista enlazada por hilo.",
    "Nada se borra ni se pisa.",
], color=CIAN, ts=13.5, ss=8.6, lht=0.30, lhs=0.19)

caja(4.25, 1.72, 3.60, 2.62, "checkpoint_blobs", [
    "LOS VALORES GRANDES",
    "",
    "thread_id · channel · version",
    "blob  (bytes, msgpack)",
    "",
    "Canales reales del proyecto:",
    "  messages      el historial",
    "  ultimo_gasto  la nota",
    "  __start__     la entrada",
    "Un canal que no cambia no",
    "genera blob nuevo: en la",
    "prueba, 25 fotos → 18 blobs.",
], color=CIAN, ts=13.5, ss=8.6, lht=0.30, lhs=0.19)

caja(8.15, 1.72, 3.60, 2.62, "checkpoint_writes", [
    "EL BORRADOR DE CADA NODO",
    "",
    "thread_id · checkpoint_id",
    "task_id · idx · channel · blob",
    "",
    "Lo que un nodo escribió antes",
    "de consolidarse en una foto.",
    "Si el proceso se cae a mitad",
    "de un turno, es lo que permite",
    "reanudarlo sin repetir el",
    "trabajo ya hecho.",
], color=CIAN, ts=13.5, ss=8.6, lht=0.30, lhs=0.19)

caja(12.05, 1.72, 3.60, 2.62, "checkpoint_migrations", [
    "LA VERSIÓN DEL ESQUEMA",
    "",
    "v  integer  (0 … 9)",
    "",
    "setup() mira hasta dónde ha",
    "migrado y aplica solo lo que",
    "falta. Por eso llamarlo en",
    "cada arranque es inofensivo.",
    "Es también lo que replica a",
    "mano el fichero",
    "scripts/bbdd/neon_esquema.sql.",
], color=GRIS, ts=13.5, ss=8.6, lht=0.30, lhs=0.19)

# ----------------------------------------------------------------- pie
caja(0.35, 0.33, 7.45, 1.16, "Lo pequeño ni siquiera sale de checkpoints", [
    "channel_values del jsonb:  \"ruta\": \"precio\",  \"datos\": \"[tool convertir_precio] 342.50 EUR = 372.13 USD\"",
    "channel_versions:  un número de versión por canal → el puntero que dice qué blob toca leer.",
], color="#2b3b5c", fill="#131e36", ts=12.5, ss=8.8)

caja(8.20, 0.33, 7.45, 1.16, "Dos hilos nunca se mezclan", [
    "Toda lectura y toda escritura llevan WHERE thread_id = …, con un índice por thread_id en las tres tablas.",
    "Cambiar de conversación en la web = generar otro thread_id: la memoria del anterior sigue intacta en Neon.",
], color="#2b3b5c", fill="#131e36", ts=12.5, ss=8.8)

fig.savefig("memoria-hilos.png", facecolor=BG)
print("PNG generado")
