# El asistente de la tienda · Documentación del proyecto

**Máster AI Engineer — Proyecto final.** Chatbot web que atiende a los clientes de una tienda
online ficticia: consulta el estado de pedidos, convierte precios a otras divisas, responde con
los documentos internos de la tienda y recuerda cada conversación.

Este documento explica **qué es el proyecto, cómo está construido y cómo levantarlo en local**
paso a paso. Para el despliegue en Azure y la CI/CD, ver el [README raíz](../README.md).

---

## 1. Qué hace

| Pregunta del cliente | Ruta | De dónde sale la respuesta |
|---|---|---|
| «¿Cuándo llega mi pedido 1234?» | `pedido` | Tool MCP `consultar_pedido` |
| «¿Y eso en dólares?» | `precio` | Tool MCP `convertir_precio` (tipos del BCE) |
| «¿Cuánto cuesta el envío a Canarias?» | `rag` | Búsqueda vectorial sobre los documentos de la tienda |
| «Hola, me llamo Ana» | `charla` | El LLM responde directamente |

Dos propiedades que atraviesan todo el sistema:

- **Memoria persistente.** Cada conversación es un *hilo* (`thread_id`). El estado se guarda en
  Postgres después de cada nodo, así que «¿y eso en dólares?» sabe de qué importe habla aunque
  llegue en otra petición HTTP o incluso en otro proceso.
- **Observabilidad.** Cada mensaje genera una traza en LangFuse con el detalle de cada nodo, la
  recuperación vectorial, las llamadas a herramientas y la invocación al LLM.

---

### 1.1 Contexto: cuentas y créditos disponibles

El proyecto se desarrolla con estos recursos, que condicionan las decisiones de despliegue:

| Recurso | Crédito | Caducidad |
|---|---|---|
| **Azure** | 200 € | **Solo 30 días** |
| **AWS** | 180 € | — |
| **Gemini API** | Free tier | — |

**Azure es el destino del despliegue** y los 200 € cubren de sobra lo que consume el proyecto
(ver la tabla de costes del [README raíz](../README.md)), pero la ventana de **30 días** es la
restricción real: marca la fecha límite de la demo. El único coste fijo es el registro de
imágenes (ACR Basic, unos pocos euros al mes), así que conviene ejecutar
[`azure/apagar.sh`](../azure/apagar.sh) en cuanto la evaluación termine.

Los créditos de **AWS** no los usa la arquitectura actual: no hay ningún componente desplegado
allí. Quedan como alternativa si hiciera falta un plan B tras la caducidad de Azure.

La clave de **Gemini** (free tier) da acceso a *gemini embeddings 1* y *gemini 3.5 flash lite*.
Es la opción de **coste cero** para sobrevivir al vencimiento de los créditos de Azure, pero
**hoy el código no la soporta**: [`config.crear_llm()`](../agente/config.py) solo distingue entre
Azure OpenAI y Ollama, y [`rag.py`](../agente/rag.py) calcula los *embeddings* en local con
`sentence-transformers`. Integrarla supondría dos cambios acotados:

1. Una rama nueva en `crear_llm()` que devuelva el cliente de Gemini.
2. Sustituir la función `embedding()` de `rag.py` y **reindexar**, porque cambia la
   dimensión del vector (la tabla está creada como `vector(384)`).

---

## 2. Arquitectura

![Arquitectura en local](arquitectura-local.png)

### 2.1 Los componentes

| Componente | Código | Proceso | Puerto |
|---|---|---|---|
| **Web + agente** | [`agente/web.py`](../agente/web.py), [`agente/agente.py`](../agente/agente.py) | `uvicorn web:app` | 8080 (local) / 8000 (contenedor) |
| **Servidor MCP** | [`mcp/server.py`](../mcp/server.py) | `python server.py` | 8000 |
| **LLM** | [`agente/config.py`](../agente/config.py) | Ollama local, o Azure OpenAI | 11434 / HTTPS |
| **Indexador RAG** | [`agente/rag.py`](../agente/rag.py) | script puntual | — |
| **Base de datos** | Neon (Postgres gestionado) | externo | — |
| **Trazas** | LangFuse Cloud | externo | — |

Los tres primeros corren en tu máquina; los tres últimos son servicios externos (Ollama es local,
pero es un proceso aparte que no gestiona este repo).

### 2.2 El grafo

El corazón del proyecto es un grafo de **LangGraph** definido en
[`agente.py:118-135`](../agente/agente.py#L118-L135):

![El grafo del agente: nodos, decisiones y origen de los datos](grafo-agente.png)

Los números de las flechas se corresponden con las reglas del router: cada camino se toma porque
una regla concreta encajó, y las reglas se evalúan **en orden**.

El estado compartido entre nodos es un `TypedDict` con cuatro campos:

```python
class Estado(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]  # historial (el reducer AÑADE)
    ruta: str          # qué decidió el router
    datos: str         # contexto para el LLM: fragmentos del RAG o resultado de una tool
    ultimo_pedido: dict  # sobrevive entre turnos: permite "¿y eso en dólares?"
```

**`router`** — [`router.py`](../agente/router.py). Decide con expresiones regulares, **sin gastar
una llamada al LLM**. El orden de las reglas importa:

1. ¿Hay una moneda en el texto? → `precio`
2. ¿Hay un número de 4 cifras *y* una palabra como «pedido», «llega» o «estado»? → `pedido`
3. ¿Hay alguna palabra de los temas de los documentos (envío, talla, devolución, garantía…)? → `rag`
4. En otro caso → `charla`

**`rag`** — recupera los 4 fragmentos más cercanos por distancia coseno y **descarta los que
superan 0.72**. Ese umbral se midió con preguntas reales: lo ajeno a la tienda queda por encima
de 0.75. Sin filtro, el LLM recibiría contexto irrelevante y se lo inventaría.

**`pedido`** y **`precio`** — actúan como **cliente MCP por HTTP**
([`herramientas.py`](../agente/herramientas.py)). El número de pedido y el importe los extrae una
regex, no el LLM. `precio` recurre a `ultimo_pedido` del estado si el mensaje no trae importe.

**`responder`** — único nodo que invoca al LLM. Recibe un *system prompt* con los `datos`
recuperados y solo los **8 últimos mensajes** del historial (la memoria guarda todo; el prompt
solo ve lo reciente). Se le obliga a citar la fuente entre corchetes: `[envios.txt]`,
`[tool consultar_pedido]`.

### 2.3 Decisión de diseño: el LLM propone, el código dispone

Durante el máster se comprobó que un modelo de 8B no encadena herramientas de forma fiable
(llamaba a dos a la vez, rellenaba `importe_eur="importe en euros"`). La respuesta de este
proyecto es **sacar las decisiones del LLM**: el router elige el camino con reglas, las regex
extraen los parámetros, y el LLM se limita a redactar la respuesta final con los datos que ya le
llegan resueltos. El resultado es determinista, testeable sin red y mucho más barato.

### 2.4 El servidor MCP

[`mcp/server.py`](../mcp/server.py) expone dos *tools* y un *resource*:

- `consultar_pedido(numero)` — valida que sean 4 cifras y busca en una base de datos de juguete
  (pedidos `1234` y `5678`).
- `convertir_precio(importe_eur, moneda)` — llama a `api.frankfurter.dev` (tipos oficiales del
  BCE, sin clave). Acepta USD, GBP, JPY, CHF, MXN y BRL.
- `tienda://politica-devoluciones` — recurso de solo lectura.

Habla **dos transportes**: `stdio` por defecto (para Claude Code y los tests) y **HTTP
streamable** cuando `MCP_TRANSPORT=http`. El agente siempre usa HTTP, así que en local hay que
arrancarlo con esa variable.

El logging es estructurado: una línea JSON por evento, siempre a **stderr**, porque en stdio
stdout pertenece al protocolo JSON-RPC ([`logs.py`](../mcp/logs.py)).

### 2.5 El mismo grafo en Azure

![Arquitectura en Azure](arquitectura-azure.png)

En producción cambian las cajas, no el código: `AZURE_OPENAI_ENDPOINT` hace que
`config.crear_llm()` devuelva `AzureChatOpenAI` en lugar de `ChatOllama`, y `MCP_URL` pasa a
`http://mcp-tienda` (ingress interno: el servidor MCP no es accesible desde internet). Neon y
LangFuse son los mismos en local y en la nube.

---

### 2.6 Persistencia en Neon · qué tablas se crean

Toda la persistencia vive en una sola base de datos de **Neon** (Postgres gestionado), en el
esquema `public` (el código no cualifica esquemas ni toca `search_path`). Son **cinco tablas**,
creadas por dos mecanismos distintos:

| Tabla | Quién la crea | Para qué |
|---|---|---|
| `tienda_fragmentos` | [`rag.py:67`](../agente/rag.py#L67) | El RAG: una fila por regla, con su `vector(384)` |
| `checkpoints` | `PostgresSaver.setup()` | El estado de cada hilo |
| `checkpoint_blobs` | `PostgresSaver.setup()` | Los valores grandes del estado |
| `checkpoint_writes` | `PostgresSaver.setup()` | Escrituras pendientes |
| `checkpoint_migrations` | `PostgresSaver.setup()` | Versión del esquema del checkpointer |

Más la extensión `vector`, que crea [`rag.py:32`](../agente/rag.py#L32), y tres índices por
`thread_id` sobre las tablas de checkpoint.

**No hay que crear nada a mano.** Las de checkpoint las crea `memoria.setup()` al arrancar
([`web.py:40`](../agente/web.py#L40), [`agente.py:169`](../agente/agente.py#L169)); la del RAG se
crea al indexar. Todo el DDL es idempotente.

Si prefieres preparar o revisar el esquema sin pasar por Python, está
[`agente/scripts/bbdd/neon_esquema.sql`](../agente/scripts/bbdd/neon_esquema.sql):

```bash
psql "$DATABASE_URL" -f agente/scripts/bbdd/neon_esquema.sql
```

También se puede pegar en el SQL Editor de la consola de Neon. Reproduce el DDL real de
`langgraph-checkpoint-postgres` 3.2.1 y está verificado contra un Postgres con pgvector: crea las
5 tablas, se puede reejecutar, y un `setup()` posterior lo reconoce sin duplicar migraciones.

> **El `TRUNCATE` de `rag.py` no se ejecuta al arrancar la aplicación.** Está dentro de
> `indexar()`, y a `indexar()` solo se llega por `python rag.py --indexar`. La web y el agente
> solo llaman a `rag.recuperar()`, que únicamente lee. Eso sí: cada reindexado **vacía y
> reescribe** la tabla entera, así que es una recarga completa y no se debe guardar nada propio
> en `tienda_fragmentos`.

---

## 3. Instalación del entorno local, paso a paso

### 3.0 Requisitos previos

| Requisito | Por qué | Comprobar |
|---|---|---|
| **Python 3.12** | Lo fijan los dos Dockerfiles y la CI | `python3.12 --version` |
| **Ollama** con `llama3.1` | El LLM local | `ollama list` |
| Cuenta de **Neon** | Memoria + RAG (obligatorio) | — |
| Cuenta de **LangFuse Cloud** | Trazas (obligatorio) | — |

> **Ojo con la versión de Python.** En Ubuntu 22.04 el `python3` por defecto es 3.10. Usa siempre
> `python3.12` explícitamente al crear los entornos virtuales.

Si no tienes el modelo descargado:

```bash
ollama pull llama3.1
```

### 3.1 Credenciales

Desde la raíz del repositorio:

```bash
cp .env.example .env
```

Edita `.env` y rellena, como mínimo, estas cuatro variables (son las que
[`config.py`](../agente/config.py) declara como obligatorias):

```ini
DATABASE_URL=postgresql://usuario:clave@ep-xxxx.neon.tech/neondb_final_project?sslmode=require
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

**No hace falta tocar las líneas de Azure.** El agente usa Azure OpenAI solo si
`AZURE_OPENAI_ENDPOINT` **y** `AZURE_OPENAI_API_KEY` tienen valor; si falta cualquiera de los dos
—vacío, solo espacios, o el placeholder de la plantilla, que viene sin clave— cae en Ollama. Puedes
dejarlas tal cual vienen.

> **Usa una base de datos propia.** En la consola de Neon crea una (por ejemplo
> `neondb_final_project`) en lugar de la `neondb` por defecto, y apunta ahí la `DATABASE_URL`.
> El proyecto crea sus tablas en `public`, así que una base limpia evita mezclarlas con las de
> otros ejercicios y hace demostrable el antes y el después (ver [§4.1](#41-estado-inicial-antes-de-arrancar)).

El `.env` está en `.gitignore` y nunca se sube. Comprueba que las claves de LangFuse son válidas:

```bash
python3.12 agente/scripts/check_langfuse.py
```

### 3.2 Componente 1 · Servidor MCP

**Instalar las dependencias** (una sola vez):

```bash
cd mcp
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

![Instalación de las dependencias del servidor MCP](capturas/instalacion-mcp.png)

**Arrancar el servidor.** Terminal 1: el proceso se queda ocupado.

```bash
cd mcp
MCP_TRANSPORT=http .venv/bin/python server.py
```

> **Invoca el intérprete del entorno por su ruta** (`.venv/bin/python`) en lugar de activar y
> llamar a `python` a secas. El proyecto tiene dos entornos hermanos y encadenar activaciones es
> la causa más habitual del error `ModuleNotFoundError: No module named 'httpx'`. Si prefieres
> activar, comprueba antes con `python -c "import sys; print(sys.executable)"` que la ruta
> apunta a `mcp/.venv`.

Dos señales confirman que arrancó bien: la línea JSON con `"transporte": "http"` y el aviso de
uvicorn escuchando en el puerto 8000.

![Arranque del servidor MCP](capturas/mcp-arranque.png)

Sin `MCP_TRANSPORT=http` arrancaría en modo **stdio**: no abriría ningún puerto y se quedaría
esperando JSON-RPC por la entrada estándar, en apariencia colgado.

**Verificar.** Lo más rápido, el health check en el navegador: `http://localhost:8000/salud`

![Health check del servidor MCP en el navegador](capturas/mcp-salud-navegador.png)

Lo mismo desde otra terminal:

```bash
curl http://localhost:8000/salud
# {"estado":"ok","servidor":"mi-servidor","tools":["convertir_precio","consultar_pedido"]}
```

Y la prueba completa del protocolo, que hace `initialize → tools/list → tools/call →
resources/read`:

```bash
cd mcp
.venv/bin/python cliente_http.py http://localhost:8000
```

```
conectado a http://localhost:8000/mcp en NN ms
tools/list      -> ['convertir_precio', 'consultar_pedido']
tools/call      -> consultar_pedido({'numero': '1234'}) = {'estado': 'enviado', 'transportista': 'SEUR', ...}
tools/call      -> convertir_precio({'importe_eur': 49.9, 'moneda': 'USD'}) = 49.90 EUR = XX.XX USD (tipo ..., BCE ...)
resources/read  -> - Tienes 30 dias naturales desde la entrega para devolver un producto.
```

En la terminal del servidor aparece una línea JSON `tool_ok` por cada llamada, con su latencia.
`convertir_precio` sale a internet contra `api.frankfurter.dev`: sin red, esa llamada falla y las
demás no.

Para los casos límite (pedido inexistente, formato inválido, moneda no soportada, importe
negativo) lo cómodo son los 8 tests unitarios, que no necesitan el servidor levantado:
`.venv/bin/python -m pytest -v`.

### 3.3 Componente 2 · El agente y su web

**Terminal 2.**

```bash
cd agente
python3.12 -m venv .venv
source .venv/bin/activate
```

Instala **primero torch en su versión solo-CPU**, igual que hace el
[Dockerfile](../agente/Dockerfile#L8):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

> Este orden no es opcional en la práctica: `requirements.txt` arrastra `sentence-transformers`,
> y sin la línea anterior pip descarga el torch con CUDA (~2,5 GB en vez de ~200 MB).

### 3.4 Componente 3 · Indexar el RAG

Una sola vez, y cada vez que cambies los ficheros de `agente/docs/`:

```bash
.venv/bin/python rag.py --indexar
# Indexados 23 fragmentos en la tabla tienda_fragmentos (Neon)
```

![Indexado de los documentos en Neon](capturas/rag-indexado.png)

Crea la extensión `vector` y la tabla `tienda_fragmentos`, **la vacía con un `TRUNCATE`** y
vuelve a insertar los fragmentos con su *embedding*
(`paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensiones). La primera ejecución descarga el
modelo de embeddings (~450 MB). Es una recarga completa, no incremental, y solo ocurre cuando
lanzas este comando: ver [§2.6](#26-persistencia-en-neon--qué-tablas-se-crean).

Cada fragmento es **una regla de la tienda** (cada línea que empieza por `- `), con el título del
documento delante. Trocear por línea en vez de por tamaño fue una decisión medida: con
`chunk_size=300` se juntaban 2-3 reglas por trozo y algunas quedaban enterradas fuera del top 3.

Prueba la recuperación sin arrancar nada más:

```bash
python rag.py "cuanto cuesta el envio a canarias"
```

### 3.5 Arrancar la web

Con el servidor MCP ya corriendo en la terminal 1:

```bash
cd agente
.venv/bin/python -m uvicorn web:app --port 8080
```

Al arrancar, `web.py` crea un *pool* de conexiones a Neon y ejecuta `memoria.setup()`, que crea
las tablas `checkpoints*` la primera vez.

![Arranque de la web con uvicorn](capturas/web-arranque.png)

Abre **http://localhost:8080**. La cabecera indica con qué modelo está hablando: aquí
`llama3.1`, es decir Ollama en local, porque el `.env` no tiene clave de Azure.

![La web del asistente, ejecutándose en local contra llama3.1](capturas/web-chat-llama31.png)

Endpoints:

| Ruta | Qué hace |
|---|---|
| `GET /` | La página del chat |
| `POST /api/chat` | `{"hilo": "...", "mensaje": "..."}` → respuesta + ruta + datos + URL de la traza |
| `GET /salud` | Health check (es lo que mira Azure) |

### 3.6 El agente por terminal

Misma lógica, misma memoria, sin navegador:

```bash
cd agente && source .venv/bin/activate

python agente.py --hilo ana "Hola, soy Ana"      # un mensaje suelto
python agente.py --hilo ana                      # chat interactivo (escribe "salir")
python agente.py --hilo ana --historial          # qué recuerda ese hilo
```

### 3.7 Prueba de extremo a extremo

Con los dos servicios arriba, en http://localhost:8080 y usando el mismo hilo:

1. **«¿Cómo va mi pedido 1234?»** → ruta `pedido`, responde vía MCP con estado, transportista y día.
2. **«¿Y eso en dólares?»** → ruta `precio`. Es la prueba clave: el importe no está en el mensaje,
   sale de `ultimo_pedido` recuperado de Neon.
3. **«¿Cuánto cuesta el envío a Canarias?»** → ruta `rag`, cita `[envios.txt]`.
4. **«¿Quién ganó el mundial de 2010?»** → ruta `charla`; debe decir que no lo sabe.

Cada respuesta incluye el enlace a su traza en LangFuse.

### 3.8 Tests y linting

No necesitan red, ni LLM, ni base de datos: usan un LLM falso, memoria en RAM y *monkeypatch*
sobre las llamadas HTTP. Son los mismos que ejecuta la CI.

```bash
# 18 tests del agente
cd agente && source .venv/bin/activate
pip install -r requirements-ci.txt
ruff check . && ruff format --check . && pytest -v

# 8 tests del servidor MCP
cd ../mcp && source .venv/bin/activate
ruff check . && ruff format --check . && pytest -v
```

---

## 4. Batería de comprobaciones · evidencias para la memoria

Cada comprobación produce una evidencia concreta (una captura, una salida de consola o una
consulta SQL) y respalda una decisión de diseño. Conviene capturar el **estado inicial de Neon
antes de arrancar nada**: así se documenta el antes y el después.

| # | Evidencia | Qué demuestra | Sesión |
|---|---|---|---|
| 1 | Las 5 tablas aparecen en Neon donde no había ninguna | El esquema lo crea el código, no un script manual | S9 |
| 2 | `tienda_fragmentos` con 23 filas repartidas por documento | La ingesta y el troceado por regla | S9-S10 |
| 3 | Las 4 rutas del router con sus citas de fuente | El enrutado por reglas, sin gastar LLM | S14 |
| 4 | «¿Y eso en dólares?» responde con el importe correcto | **La memoria persistente entre turnos** | S9 |
| 5 | Dos hilos no comparten información | El aislamiento por `thread_id` | S9 |
| 6 | Líneas `tool_ok` en JSON en la consola del MCP | Herramientas en un proceso aparte, con logging estructurado | S15 |
| 7 | El árbol de la traza en LangFuse | Observabilidad de cada nodo, con tiempos | S6 |
| 8 | Ante algo ajeno a la tienda, dice que no lo sabe | El diseño anti-alucinación del *system prompt* | S14 |
| 9 | 26 tests y `ruff` en verde | Calidad automatizada sin LLM, sin BD y sin red | S18 |
| 10 | `/salud` de las dos piezas | Health checks listos para la nube | S16 |

### 4.1 Estado inicial (antes de arrancar)

El proyecto usa una base de datos **propia y recién creada**, `neondb_final_project`, en lugar de
la `neondb` por defecto. Así el antes y el después son inequívocos: nada de lo que aparezca luego
puede venir de otro ejercicio.

```sql
SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY 1;
```

Devuelve **cero filas**. La misma consulta desde el SQL Editor de Neon y desde DBeaver:

![Estado inicial de la base de datos en el SQL Editor de Neon](capturas/neon-paso0-sqleditor.png)

![Estado inicial de la base de datos en DBeaver](capturas/neon-paso0-dbeaver.png)

El único contenido es la extensión `plpgsql`, que trae Postgres de serie. `pgvector` **todavía no
está instalada**: la crea `rag.py` en el primer indexado, lo cual es en sí mismo una evidencia de
que el esquema lo levanta el código.

### 4.2 Persistencia y esquema · evidencia 1

Tras arrancar la web:

```sql
SELECT tablename FROM pg_tables
WHERE schemaname = 'public' AND (tablename LIKE 'checkpoint%' OR tablename = 'tienda_fragmentos')
ORDER BY 1;
```

Las cinco tablas del proyecto, donde en el paso 0 no había ninguna. Las cuatro `checkpoint*` las
ha creado `PostgresSaver.setup()` al levantar `web.py`; `tienda_fragmentos` ya estaba del
indexado:

![Las cinco tablas del proyecto, vistas desde DBeaver](capturas/tablas-dbeaver.png)

![Las cinco tablas del proyecto, en el SQL Editor de Neon](capturas/tablas-neon.png)

Recién arrancada la web, y antes de enviar ningún mensaje, el recuento es este:

| Tabla | Filas |
|---|---|
| `tienda_fragmentos` | 23 |
| `checkpoint_migrations` | 10 |
| `checkpoints` | **0** |
| `checkpoint_blobs` | **0** |
| `checkpoint_writes` | **0** |

Las tablas existen pero **la memoria está vacía**: no se llena hasta el primer mensaje. Es el
matiz más fácil de malinterpretar, así que conviene capturarlo antes de empezar a conversar. Ver
[§2.6](#26-persistencia-en-neon--qué-tablas-se-crean).

Se crean además los tres índices por `thread_id`:

```sql
SELECT indexname FROM pg_indexes
WHERE schemaname = 'public' AND indexname LIKE '%thread_id%' ORDER BY 1;
```

### 4.3 Ingesta del RAG · evidencia 2

```sql
SELECT documento, count(*) FROM tienda_fragmentos GROUP BY 1 ORDER BY 1;
-- envios.txt 7 · garantia.txt 6 · politica_devoluciones.txt 5 · tallas.txt 5  = 23
```

Justifica el troceado por regla en lugar de por tamaño fijo: 23 fragmentos atómicos, uno por
norma de la tienda.

Dos comprobaciones que refuerzan la evidencia:

```sql
-- La extensión la ha creado el código, no la consola de Neon
SELECT extname FROM pg_extension ORDER BY 1;          -- plpgsql, vector

-- La dimensión del vector se corresponde con el modelo de embeddings elegido
SELECT vector_dims(embedding) FROM tienda_fragmentos LIMIT 1;   -- 384
```

![La extensión vector, creada por rag.py](capturas/extension-vector.png)

En este punto `tienda_fragmentos` es la **única** tabla del esquema: las de checkpoint no
aparecen hasta que arranca la web. Es una buena captura intermedia, porque demuestra que las dos
mitades de la persistencia (RAG y memoria) se crean por caminos independientes.

![La única tabla del esquema tras indexar, vista desde DBeaver](capturas/rag-tabla-dbeaver.png)

Comparada con la captura del paso 0, que no devolvía ninguna fila, la diferencia es la evidencia:
esa tabla la ha creado `rag.py`.

El contenido, en la consola de Neon: una fila por regla, con su documento de origen y el vector
de 384 dimensiones en la columna `embedding`.

![Contenido de tienda_fragmentos en la consola de Neon](capturas/rag-tabla-neon.png)

### 4.4 Las cuatro rutas · evidencia 3

| Pregunta | Ruta | Qué se ve |
|---|---|---|
| «¿Cuánto cuesta el envío a Canarias?» | `rag` | Cita `[envios.txt]`; en consola, las distancias y el filtro 0.72 |
| «¿Cómo va mi pedido 1234?» | `pedido` | Cita `[tool consultar_pedido]` |
| «Convierte 20 euros a libras» | `precio` | Tipo de cambio del BCE |
| «Hola, me llamo Ana» | `charla` | Sin datos externos |

### 4.5 Memoria entre turnos · evidencia 4

La prueba central del proyecto. En el **mismo hilo** y en este orden:

1. «¿Cómo va mi pedido 1234?»
2. «¿Y eso en dólares?»

El segundo mensaje no contiene el importe: sale de `ultimo_pedido`, recuperado de Neon.

```sql
SELECT DISTINCT channel FROM checkpoint_blobs ORDER BY 1;      -- aparece ultimo_pedido
SELECT thread_id, count(*) AS checkpoints FROM checkpoints GROUP BY 1;
```

```bash
.venv/bin/python agente.py --hilo ana --historial
```

> El contenido de los mensajes no se puede leer en SQL: va serializado en `BYTEA`. Para leerlo,
> usa `--historial`.

### 4.6 Aislamiento entre conversaciones · evidencia 5

```bash
.venv/bin/python agente.py --hilo ana  "Hola, soy Ana"
.venv/bin/python agente.py --hilo luis "¿Cómo me llamo?"
```

Luis no debe saber nada de Ana. En SQL aparecen dos `thread_id` distintos.

### 4.7 Herramientas por MCP · evidencia 6

En la consola del servidor MCP, una línea JSON por llamada:

```json
{"ts":"...","nivel":"INFO","servicio":"mi-servidor","evento":"tool_ok","tool":"consultar_pedido","numero":"1234"}
```

El protocolo completo, con tiempos: `.venv/bin/python cliente_http.py http://localhost:8000`

### 4.8 Trazas · evidencia 7

Cada respuesta devuelve la URL de su traza. En LangFuse se ve el árbol completo: router,
recuperación en PGVector, llamada a la tool e invocación del LLM, con la latencia de cada paso.

### 4.9 Calidad y CI · evidencia 9

```bash
cd agente && .venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/python -m pytest -v
cd ../mcp  && .venv/bin/ruff check . && .venv/bin/python -m pytest -v
```

**18 + 8 = 26 tests** en verde sin LLM, sin base de datos y sin red.

### 4.10 Health checks · evidencia 10

```bash
curl http://localhost:8000/salud    # MCP
curl http://localhost:8080/salud    # chatbot: confirma modelo y MCP_URL en uso
```

El segundo devuelve `{"estado":"ok","modelo":"llama3.1","mcp":"http://localhost:8000"}`: la misma
imagen cambia de cerebro solo con el entorno.

### 4.11 Atajo: evidencia en crudo

Para pegar una salida al documento en vez de una captura:

```bash
curl -s -X POST http://localhost:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"hilo":"memoria","mensaje":"¿Cómo va mi pedido 1234?"}' | python3 -m json.tool
```

Devuelve en un solo JSON la `respuesta`, la `ruta` elegida, los `datos` usados como fuente, los
`segundos`, el `modelo` y el enlace a la `traza`.

---

## 5. Variables de entorno

| Variable | Obligatoria | Para qué |
|---|---|---|
| `DATABASE_URL` | **Sí** | Neon: memoria del checkpointer y tabla del RAG |
| `LANGFUSE_PUBLIC_KEY` | **Sí** | Trazas |
| `LANGFUSE_SECRET_KEY` | **Sí** | Trazas |
| `LANGFUSE_HOST` | **Sí** | `https://cloud.langfuse.com` |
| `MCP_URL` | No | Por defecto `http://localhost:8000`; en Azure `http://mcp-tienda` |
| `MODELO` | No | Modelo de Ollama; por defecto `llama3.1` |
| `AZURE_OPENAI_ENDPOINT` | No | Junto con la clave, **activa Azure OpenAI**; si falta uno de los dos, Ollama |
| `AZURE_OPENAI_API_KEY` | Si hay endpoint | Clave del recurso. **Sin ella no se usa Azure**, aunque haya endpoint |
| `AZURE_OPENAI_DEPLOYMENT` | No | Por defecto `gpt-4.1-mini` |
| `OPENAI_API_VERSION` | Si hay endpoint | `2024-10-21` |
| `MCP_TRANSPORT` | Solo en el MCP | `http` para que el agente pueda hablarle |

Ninguna clave está escrita en el código: todo sale del entorno (`.env` en local, GitHub Secrets en
la CI, secretos de la Container App en Azure). `ruff` lo vigila con las reglas `S` (bandit).

---

## 6. Estructura del repositorio

```
proyecto-final/
├── agente/                   el chatbot
│   ├── agente.py             el grafo: estado, nodos, memoria, trazas
│   ├── router.py             las reglas de enrutado (regex, sin LLM)
│   ├── rag.py                indexar y recuperar en PGVector
│   ├── herramientas.py       cliente MCP por HTTP
│   ├── config.py             todo el entorno en un sitio; elige el LLM
│   ├── web.py                FastAPI: /, /api/chat, /salud
│   ├── static/index.html     la interfaz del chat
│   ├── docs/                 4 ficheros = 23 reglas de la tienda
│   ├── scripts/              smoke test de los secretos
│   │   └── bbdd/             neon_esquema.sql: el DDL completo, sin pasar por Python
│   ├── tests/                18 tests sin LLM, sin BD y sin red
│   └── Dockerfile
├── mcp/                      el servidor de herramientas
│   ├── server.py             2 tools + 1 resource + /salud
│   ├── logs.py               logging JSON a stderr
│   ├── cliente_http.py       cliente de prueba
│   ├── tests/                8 tests
│   └── Dockerfile
├── azure/                    desplegar.sh · conectar_github.sh · apagar.sh
├── .github/workflows/        ci.yml (ruff + pytest + secretos) · cd.yml (build + deploy)
└── entregable/               este documento, sus diagramas y las capturas
```

---

## 7. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `KeyError` o error de conexión al arrancar `web.py` | Falta `DATABASE_URL` | Revisa el `.env` en la **raíz** del repo |
| Intenta usar Azure OpenAI aunque quieras Ollama | Hay endpoint **y** clave con valor | Vacía una de las dos; ya no hace falta comentar líneas |
| El agente responde pero `consultar_pedido` falla | El servidor MCP no está en HTTP | Arráncalo con `MCP_TRANSPORT=http` |
| `ModuleNotFoundError: No module named 'httpx'` al arrancar `server.py` | El entorno virtual no está activo: `python` resuelve al del sistema | `source .venv/bin/activate`, o invoca directamente `.venv/bin/python server.py` |
| La instalación de `agente/` descarga gigabytes | torch con CUDA | Instala antes `torch` desde el índice `/whl/cpu` |
| `rag.py` no encuentra nada o todo supera el umbral | Falta indexar | `python rag.py --indexar` |
| Respuestas muy lentas la primera vez | Ollama carga el modelo en memoria | Normal: la segunda es mucho más rápida |
| Error de conexión intermitente contra Neon | Neon duerme las conexiones inactivas | Ya está contemplado: `rag.py` reconecta y el pool valida con `check_connection` |
| `ruff format --check` falla en la CI | Formato | `ruff format .` y vuelve a commitear |

---

## 8. Sobre los diagramas

- `arquitectura-local.png` — generado por código con
  [`arquitectura-local.py`](arquitectura-local.py). Para regenerarlo tras un cambio en la
  arquitectura: `python3 arquitectura-local.py` (requiere `matplotlib`).
- `grafo-agente.png` — generado por código con [`grafo-agente.py`](grafo-agente.py):
  `python3 grafo-agente.py`.
- `arquitectura-azure.png` — copia del diagrama de despliegue del repositorio raíz.
