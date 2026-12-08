# Asistente de la mesa de gastos · Documentación del proyecto

**Máster AI Engineer — Proyecto final.** Chatbot interno que atiende a los empleados de una
empresa ficticia: consulta el estado de sus notas de gasto, convierte importes a otras divisas,
responde con la política de gastos y viajes, y recuerda cada conversación.

Este documento explica **qué es el proyecto, cómo está construido, cómo levantarlo en local y
cómo desplegarlo en las dos nubes** paso a paso, y recoge la batería de comprobaciones que lo
respalda. Son tres destinos con el mismo código y distintas variables de entorno:
**local** ([§3](#3-instalación-del-entorno-local-paso-a-paso)),
**Azure** ([§5](#5-despliegue-en-azure-paso-a-paso)) y
**AWS** ([§6](#6-despliegue-en-aws-paso-a-paso)), que es donde está vivo hoy.

| | |
|---|---|
| **Autor** | José Luis Martínez |
| **Entrega** | Sesión 20 · Proyecto final |
| **Fecha** | 8 de diciembre de 2026 |
| **Repositorio** | <https://github.com/jlmartinez1981/thepower-ai-engineer-final-project> |
| **Desplegado en** | AWS · <http://13.49.227.72:8000> *(ECS/Fargate en `eu-north-1`, acceso público. **La IP cambia en cada despliegue y en cada arranque**: si no responde, ver [§6.7](#67-parar-rearrancar-y-borrar) para recuperar la actual)* |
| **Paquetes** | `agente/` + `mcp/` + `azure/` + `aws/` + `.github/workflows/` |
| **Evidencias** | 32 capturas y 5 diagramas en [`entregable/`](.) |

---

## Índice

- [1. Qué hace](#1-qué-hace)
  - [1.1 Contexto: cuentas y créditos disponibles](#11-contexto-cuentas-y-créditos-disponibles)
- [2. Arquitectura](#2-arquitectura)
  - [2.1 Los componentes](#21-los-componentes)
  - [2.2 Los paquetes y qué contiene cada uno](#22-los-paquetes-y-qué-contiene-cada-uno)
  - [2.3 El grafo](#23-el-grafo)
  - [2.4 Decisión de diseño: el LLM propone, el código dispone](#24-decisión-de-diseño-el-llm-propone-el-código-dispone)
  - [2.5 Tres cerebros, un grafo: elegir el modelo desde la web](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)
  - [2.6 El servidor MCP](#26-el-servidor-mcp)
  - [2.7 El mismo grafo en las dos nubes](#27-el-mismo-grafo-en-las-dos-nubes)
  - [2.8 Persistencia en Neon · qué tablas se crean](#28-persistencia-en-neon--qué-tablas-se-crean)
  - [2.9 Cómo se recuerda cada hilo, paso a paso](#29-cómo-se-recuerda-cada-hilo-paso-a-paso)
  - [2.10 Cambiar de dominio sin tocar el grafo](#210-cambiar-de-dominio-sin-tocar-el-grafo)
- [3. Instalación del entorno local, paso a paso](#3-instalación-del-entorno-local-paso-a-paso)
  - [3.0 Requisitos previos](#30-requisitos-previos)
  - [3.1 Clonar y credenciales](#31-clonar-y-credenciales)
  - [3.2 Componente 1 · Servidor MCP](#32-componente-1--servidor-mcp)
  - [3.3 Componente 2 · El agente y su web](#33-componente-2--el-agente-y-su-web)
  - [3.4 Componente 3 · Indexar el RAG](#34-componente-3--indexar-el-rag)
  - [3.5 Arrancar la web](#35-arrancar-la-web)
  - [3.6 El agente por terminal](#36-el-agente-por-terminal)
  - [3.7 Prueba de extremo a extremo](#37-prueba-de-extremo-a-extremo)
  - [3.8 Tests y linting](#38-tests-y-linting)
- [4. Batería de comprobaciones · evidencias para la memoria](#4-batería-de-comprobaciones--evidencias-para-la-memoria)
  - [4.1 Estado inicial (antes de arrancar)](#41-estado-inicial-antes-de-arrancar)
  - [4.2 Persistencia y esquema · evidencia 1](#42-persistencia-y-esquema--evidencia-1)
  - [4.3 Ingesta del RAG · evidencia 2](#43-ingesta-del-rag--evidencia-2)
  - [4.4 Las cuatro rutas · evidencia 3](#44-las-cuatro-rutas--evidencia-3)
  - [4.5 Memoria entre turnos · evidencia 4](#45-memoria-entre-turnos--evidencia-4)
  - [4.6 Aislamiento entre conversaciones · evidencia 5](#46-aislamiento-entre-conversaciones--evidencia-5)
  - [4.7 Herramientas por MCP · evidencia 6](#47-herramientas-por-mcp--evidencia-6)
  - [4.8 Trazas · evidencia 7](#48-trazas--evidencia-7)
  - [4.9 Lo que el agente NO sabe · evidencia 8](#49-lo-que-el-agente-no-sabe--evidencia-8)
  - [4.10 Dos modelos en el mismo hilo · evidencia 9](#410-dos-modelos-en-el-mismo-hilo--evidencia-9)
  - [4.11 Calidad y CI · evidencia 10](#411-calidad-y-ci--evidencia-10)
  - [4.12 Health checks · evidencia 11](#412-health-checks--evidencia-11)
  - [4.13 Atajo: evidencia en crudo](#413-atajo-evidencia-en-crudo)
- [5. Despliegue en Azure, paso a paso](#5-despliegue-en-azure-paso-a-paso)
  - [5.1 Crear la cuenta gratuita](#51-crear-la-cuenta-gratuita)
  - [5.2 El obstáculo real: la cuota de Azure OpenAI](#52-el-obstáculo-real-la-cuota-de-azure-openai)
  - [5.3 Instalar la Azure CLI](#53-instalar-la-azure-cli)
  - [5.4 Desplegar: un solo comando](#54-desplegar-un-solo-comando)
  - [5.5 Comprobar que funciona](#55-comprobar-que-funciona)
  - [5.6 Despliegue continuo con GitHub Actions](#56-despliegue-continuo-con-github-actions)
  - [5.7 Costes y apagado](#57-costes-y-apagado)
  - [5.8 Si la cuota bloquea el despliegue](#58-si-la-cuota-bloquea-el-despliegue)
- [6. Despliegue en AWS, paso a paso](#6-despliegue-en-aws-paso-a-paso)
  - [6.1 Los cinco scripts, y en qué orden se ejecutan](#61-los-cinco-scripts-y-en-qué-orden-se-ejecutan)
  - [6.2 La cuenta y el acceso](#62-la-cuenta-y-el-acceso)
  - [6.3 Qué cambia respecto a Azure, y por qué](#63-qué-cambia-respecto-a-azure-y-por-qué)
  - [6.4 Desplegar](#64-desplegar)
  - [6.5 Comprobar](#65-comprobar)
  - [6.6 Despliegue continuo con GitHub Actions](#66-despliegue-continuo-con-github-actions)
  - [6.7 Parar, rearrancar y borrar](#67-parar-rearrancar-y-borrar)
- [7. Variables de entorno](#7-variables-de-entorno)
- [8. Estructura del repositorio](#8-estructura-del-repositorio)
- [9. Problemas frecuentes](#9-problemas-frecuentes)
- [10. Sobre los diagramas](#10-sobre-los-diagramas)
---

## 1. Qué hace

| Pregunta del empleado | Ruta | De dónde sale la respuesta |
|---|---|---|
| «¿Cómo va mi nota de gastos 1234?» | `gasto` | Tool MCP `consultar_gasto` |
| «¿Y eso en dólares?» | `precio` | Tool MCP `convertir_precio` (tipos del BCE) |
| «¿Cuánto puedo gastar en una cena?» | `rag` | Búsqueda vectorial sobre la política de gastos |
| «Hola, soy Ana» | `charla` | El LLM responde directamente |

Dos propiedades que atraviesan todo el sistema:

- **Memoria persistente.** Cada conversación es un *hilo* (`thread_id`). El estado se guarda en
  Postgres después de cada nodo, así que «¿y eso en dólares?» sabe de qué importe habla aunque
  llegue en otra petición HTTP o incluso en otro proceso.
- **Observabilidad.** Cada mensaje genera una traza en LangFuse con el detalle de cada nodo, la
  recuperación vectorial, las llamadas a herramientas y la invocación al LLM.

### 1.1 Contexto: cuentas y créditos disponibles

El proyecto se desarrolla con estos recursos, que condicionan las decisiones de despliegue:

| Recurso | Crédito | Caducidad |
|---|---|---|
| **Azure** | 200 € | **Solo 30 días** |
| **AWS** | 180 € | — |
| **Google AI (Gemini)** | capa gratuita | — |

**Azure fue el primer destino** y los 200 € cubren de sobra lo que consume el proyecto, pero la
ventana de **30 días** es la restricción real, y no es una advertencia teórica: cuando los
créditos caducan, la suscripción se va con ellos y el despliegue continuo empieza a fallar en el
primer paso ([§5.6](#56-despliegue-continuo-con-github-actions)). El único coste fijo mientras
dura es el registro de imágenes (ACR Basic, unos pocos euros al mes), así que conviene ejecutar
[`azure/apagar.sh`](../azure/apagar.sh) en cuanto la evaluación termine.

**AWS es el destino vivo**, y existe precisamente por eso. Los 180 € no caducan en 30 días, la
cuenta es propia, y con `CLOUD=aws` el modelo es Gemini, que tiene capa gratuita: ninguna de las
tres piezas depende de un crédito con fecha. Ahí está desplegado el asistente al que apunta la
cabecera de este documento, y ahí está el despliegue continuo que funciona
([§6](#6-despliegue-en-aws-paso-a-paso)).

> **Las dos nubes están documentadas enteras, y a propósito.** Azure no se ha borrado al mover el
> despliegue: el código es el mismo, los scripts siguen ahí y la sección 5 sigue siendo válida el
> día que haya una suscripción con créditos. Lo que demuestra tener las dos no es «saber AWS» ni
> «saber Azure», sino que **la aplicación no está casada con ninguna**: lo único que cambia entre
> una y otra son variables de entorno ([§7](#7-variables-de-entorno)).

**El modelo tiene siempre una alternativa gratuita**, y eso es lo que de verdad quita riesgo al
calendario. De hecho tiene dos, y las dos están disponibles **desde el desplegable de la web**
(ver [§2.5](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)):

- **`llama3.1` con Ollama**, en el portátil, sin coste y sin red.
- **`gemini-3.5-flash-lite`** con la capa gratuita de Google AI: un modelo en la nube, con tiempos
  de nube, que no consume créditos de Azure.

Si los 200 € se agotan o la cuota de Azure OpenAI no se concede, no hay que tocar código ni
redesplegar: se cambia el modelo en el desplegable. Los *embeddings* del RAG ya se calculan
siempre en local con `sentence-transformers`, así que esa mitad del sistema nunca dependió de
ningún proveedor de pago.

---

## 2. Arquitectura

![Arquitectura en local](arquitectura-local.png)

### 2.1 Los componentes

| Componente | Código | Proceso | Puerto |
|---|---|---|---|
| **Web + agente** | [`agente/web.py`](../agente/web.py), [`agente/agente.py`](../agente/agente.py) | `uvicorn web:app` | 8080 (local) / 8000 (contenedor) |
| **Servidor MCP** | [`mcp/server.py`](../mcp/server.py) | `python server.py` | 8000 |
| **LLM** | [`agente/config.py`](../agente/config.py) | Ollama local, Azure OpenAI o Gemini · lo elige el usuario ([§2.5](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)) | 11434 / HTTPS |
| **Indexador RAG** | [`agente/rag.py`](../agente/rag.py) | script puntual | — |
| **Base de datos** | Neon (Postgres gestionado) | externo | — |
| **Trazas** | LangFuse Cloud | externo | — |

Los tres primeros corren en tu máquina; los tres últimos son servicios externos (Ollama es local,
pero es un proceso aparte que no gestiona este repo).

### 2.2 Los paquetes y qué contiene cada uno

El repositorio son **dos paquetes de código** que se despliegan por separado, más tres carpetas de
soporte. La regla que los separa es dura: **ningún `import` de Python cruza de un paquete al otro**.
El agente habla con el servidor MCP solo por HTTP, y por eso puede estar en otra máquina, en otro
contenedor o en otra región sin tocar una línea.

| Paquete | Qué es | Se ejecuta como | En Azure |
|---|---|---|---|
| [`agente/`](../agente/) | El chatbot: grafo, web, RAG y cliente MCP | `uvicorn web:app` o `python agente.py` | Container App **pública** |
| [`mcp/`](../mcp/) | El servidor de herramientas | `python server.py` | Container App **interna** |
| [`azure/`](../azure/) | Infraestructura como scripts | `bash desplegar.sh` | — |
| [`.github/workflows/`](../.github/workflows/) | CI y CD | GitHub Actions | — |
| [`entregable/`](.) | Esta memoria, sus diagramas y las evidencias | — | — |

> **Aviso para no confundirse:** la carpeta `mcp/` del repositorio y el paquete `mcp` que se
> instala con pip (el SDK del protocolo) **se llaman igual pero no son lo mismo**. Cuando
> `agente/herramientas.py` escribe `from mcp.client import Client` está importando el SDK, no la
> carpeta vecina: dentro de `agente/` no existe ninguna carpeta `mcp`, así que no hay ambigüedad.
> Cada paquete tiene además su propio entorno virtual y su propio `requirements.txt`.

#### El paquete `agente/` · el chatbot

Siete módulos, ninguno de más de 200 líneas, cada uno con una responsabilidad:

| Módulo | Líneas | Lo más importante que contiene |
|---|---:|---|
| [`agente.py`](../agente/agente.py) | 208 | El **corazón**. `Estado(TypedDict)` con los cinco campos del estado; los cinco nodos (`nodo_router`, `nodo_rag`, `nodo_gasto`, `nodo_precio`, `nodo_responder`); `construir()`, que monta y compila el `StateGraph`; `turno()`, que ejecuta un mensaje y abre la traza; el prompt `SYSTEM`; `llm_de()`, que cachea un cliente por modelo; y las dos constantes que se defienden en la memoria: `UMBRAL = 0.72` y `VENTANA = 8` |
| [`router.py`](../agente/router.py) | 55 | La **decisión sin LLM**. `decidir()` devuelve una de las cuatro `Ruta`; los extractores `numero_gasto()`, `moneda()` e `importe()` (regex); `normalizar()` (minúsculas y sin tildes); y los dos diccionarios de dominio, `MONEDAS` y `TEMAS_DOCS` |
| [`rag.py`](../agente/rag.py) | 110 | El **RAG**. `trocear()` (un fragmento = una regla), `embedding()` (MiniLM, 384 dims), `indexar()` (crea la tabla, la vacía y la rellena) y `recuperar()` (top-k por coseno, con reintento si Neon cerró la conexión). También `MODELO_EMB`, que es lo que fija la dimensión del vector |
| [`herramientas.py`](../agente/herramientas.py) | 25 | El **cliente MCP**. `llamar_tool()`, que es un `tools/call` síncrono y devuelve `(texto, milisegundos)`. Todo el acoplamiento con el otro paquete cabe aquí: una URL |
| [`config.py`](../agente/config.py) | 113 | El **único sitio que lee el entorno**. `crear_llm(modelo)` (Azure OpenAI, Gemini u Ollama) y `modelos()`, que arma la lista del desplegable; los flags `AZURE_OPENAI` y `GEMINI`; `CLOUD`, que dice en qué proveedor corre esto; las constantes `MODELO`, `MODELO_AZURE`, `MODELO_OLLAMA`, `MODELO_GEMINI`, `MCP_URL`, `DATABASE_URL`, `TABLA_RAG`; y `faltan()` / `langfuse_activo()`, que informan sin imprimir jamás un valor |
| [`web.py`](../agente/web.py) | 180 | La **capa HTTP**. `ciclo_de_vida()` (el *lifespan*: abre el pool a Neon, llama a `setup()` y compila el grafo **una sola vez**), el modelo `Mensaje` de Pydantic con sus límites —incluido `modelo`, que se valida contra `config.modelos()` antes de usarlo—, las rutas `/`, `/api/chat`, `/salud` y las dos del historial (`/api/hilos` y `/api/hilos/{hilo}`), y las funciones puras `conversacion()` y `titulo_de()`, que traducen los mensajes guardados a lo que pinta el navegador |
| [`static/index.html`](../agente/static/index.html) | 313 | La **interfaz**, sin framework ni build. Genera el `thread_id` y lo guarda en `localStorage`, rellena el desplegable de modelos con lo que le dice `/salud`, pinta los chips de ruta y modelo, el panel plegable con `datos` y el enlace a la traza, y el **cajón de conversaciones guardadas** |

Y cuatro carpetas:

| Carpeta | Contenido |
|---|---|
| [`docs/`](../agente/docs/) | El corpus del RAG: `dietas.txt` (6 reglas), `viajes.txt` (7), `justificantes.txt` (5), `reembolsos.txt` (5) = **23** |
| [`scripts/`](../agente/scripts/) | `check_langfuse.py`, el *smoke test* de secretos que ejecuta la CI; y `bbdd/neon_esquema.sql`, el DDL completo |
| [`tests/`](../agente/tests/) | **40 tests**: 9 de `test_router.py`, 22 de `test_config.py` (el interruptor del LLM y qué modelos ofrece cada valor de `CLOUD`), 3 de `test_grafo.py` (con LLM falso y memoria en RAM) y 6 de `test_web.py` (la traducción de los mensajes guardados, incluida la lista de bloques de Gemini) |
| `Dockerfile` | La imagen. El orden de capas es deliberado: primero `torch` solo-CPU, luego el resto, y el modelo de embeddings **se descarga al construir**, no en la primera pregunta |

#### El paquete `mcp/` · el servidor de herramientas

| Módulo | Líneas | Lo más importante que contiene |
|---|---:|---|
| [`server.py`](../mcp/server.py) | 101 | Las **dos tools** (`convertir_precio`, que llama a la API pública del BCE vía Frankfurter, y `consultar_gasto`, con validación del número); el **resource** `gastos://politica-dietas`; la ruta HTTP `/salud` (`@mcp.custom_route`); el diccionario `GASTOS` (la base de datos de juguete); y el selector de transporte al final: **stdio** en local, **streamable-http** en contenedor |
| [`logs.py`](../mcp/logs.py) | 32 | El **logging estructurado**: `FormatoJSON` (una línea JSON por evento) y `configurar()`. Siempre a **stderr**, porque en stdio `stdout` es el canal JSON-RPC del protocolo |
| [`cliente_http.py`](../mcp/cliente_http.py) | 34 | Un **cliente de prueba** que recorre el protocolo entero con tiempos: `initialize` → `tools/list` → `tools/call` → `resources/read` |
| [`datos/`](../mcp/datos/) | — | `politica_dietas.txt`, el fichero que sirve el resource |
| [`tests/`](../mcp/tests/) | — | **8 tests**: 4 de `test_gastos.py`, 3 de `test_precio.py`, 1 de `test_servidor.py` |

#### Las carpetas de soporte

| Carpeta | Contenido |
|---|---|
| [`azure/`](../azure/) | `desplegar.sh` (crea el grupo, Azure OpenAI, el registro, el entorno y las dos apps), `conectar_github.sh` (identidad federada OIDC, sin contraseñas) y `apagar.sh` (borra el grupo entero) |
| [`.github/workflows/`](../.github/workflows/) | `ci.yml`: ruff + pytest de los dos paquetes + el smoke de secretos. `cd-aws.yml`: si la CI sale verde, construye las imágenes etiquetadas con el SHA, las sube a ECR y mueve el servicio de Fargate. `cd.yml`: el equivalente para Azure, hoy **solo a mano** ([§5.6](#56-despliegue-continuo-con-github-actions)) |
| [`entregable/`](.) | Este documento, los cuatro generadores de diagramas en Python con sus PNG, y `capturas/` |

**Cómo leer el proyecto por primera vez**, si alguien quiere seguir el hilo del código: empezar por
`agente.py` (de `construir()` hacia abajo), saltar a `router.py` cuando aparezca `decidir()`, y
dejar `rag.py` y `server.py` para después. `config.py` y `web.py` son fontanería y se entienden
solos.

### 2.3 El grafo

El corazón del proyecto es un grafo de **LangGraph** definido en
[`agente.py:120-137`](../agente/agente.py#L120-L137):

![El grafo del agente: nodos, decisiones y origen de los datos](grafo-agente.png)

Los números de las flechas se corresponden con las reglas del router: cada camino se toma porque
una regla concreta encajó, y las reglas se evalúan **en orden**.

El estado compartido entre nodos es un `TypedDict` con cuatro campos:

```python
class Estado(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]  # historial (el reducer AÑADE)
    ruta: str          # qué decidió el router
    datos: str         # contexto para el LLM: fragmentos del RAG o resultado de una tool
    ultimo_gasto: dict  # sobrevive entre turnos: permite "¿y eso en dólares?"
```

**`router`** — [`router.py`](../agente/router.py). Decide con expresiones regulares, **sin gastar
una llamada al LLM**. El orden de las reglas importa:

1. ¿Hay una moneda en el texto? → `precio`
2. ¿Hay un número de 4 cifras *y* una palabra como «gasto», «nota», «estado» o «aprobada»? → `gasto`
3. ¿Hay alguna palabra de la política (dieta, hotel, factura, kilometraje, reembolso…)? → `rag`
4. En otro caso → `charla`

**`rag`** — recupera los 4 fragmentos más cercanos por distancia coseno y **descarta los que
superan 0.72**. Con este corpus —23 reglas muy homogéneas— el umbral rara vez llega a filtrar:
quien descarta lo ajeno al dominio es el router, y lo irrelevante, el *system prompt*. Es una red
de seguridad pensada para cuando el corpus crezca; está medido y contado en
[§4.9](#49-lo-que-el-agente-no-sabe--evidencia-8).

**`gasto`** y **`precio`** — actúan como **cliente MCP por HTTP**
([`herramientas.py`](../agente/herramientas.py)). El número de nota y el importe los extrae una
regex, no el LLM. `precio` recurre a `ultimo_gasto` del estado si el mensaje no trae importe.

**`responder`** — único nodo que invoca al LLM. Recibe un *system prompt* con los `datos`
recuperados y solo los **8 últimos mensajes** del historial (la memoria guarda todo; el prompt
solo ve lo reciente). Se le obliga a citar la fuente entre corchetes: `[dietas.txt]`,
`[tool consultar_gasto]`.

### 2.4 Decisión de diseño: el LLM propone, el código dispone

Durante el máster se comprobó que un modelo de 8B no encadena herramientas de forma fiable
(llamaba a dos a la vez, rellenaba `importe_eur="importe en euros"`). La respuesta de este
proyecto es **sacar las decisiones del LLM**: el router elige el camino con reglas, las regex
extraen los parámetros, y el LLM se limita a redactar la respuesta final con los datos que ya le
llegan resueltos. El resultado es determinista, testeable sin red y mucho más barato.

En un dominio de gastos el argumento es más fuerte que en uno de consumo: un límite de dieta o un
importe inventado no son un fallo cosmético, son un error que llega a una nómina. Por eso el
importe lo extrae una regex, el tipo de cambio lo da el BCE, y el LLM solo redacta.

### 2.5 Tres cerebros, un grafo: elegir el modelo desde la web

El grafo no sabe qué LLM le va a tocar. Lo decide el usuario en un **desplegable de la cabecera**,
y lo que ofrece ese desplegable depende del entorno:

| `CLOUD` | Modelo «de casa» | Segunda opción | Quién lo paga |
|---|---|---|---|
| **`local`** (o sin definir) | `llama3.1` · Ollama, en tu portátil | `gemini-3.5-flash-lite` · Google AI | nada / capa gratuita |
| **`azure`** | `gpt-4.1-mini` · Azure OpenAI | `gemini-3.5-flash-lite` · Google AI | créditos / capa gratuita |
| **`aws`** | — *no hay* | `gemini-3.5-flash-lite` · Google AI | capa gratuita |

El patrón es el mismo en los tres sitios: **el sitio pone el modelo por defecto y Gemini se
suma**, nunca sustituye. Tener `GEMINI_API_KEY` no cambia con qué modelo responde el agente si
nadie toca el desplegable; solo añade una opción.

![El desplegable de modelos abierto en la web](capturas/web-selector-modelo.png)

**Por qué hace falta `CLOUD` y no bastan las claves.** El `.env` es **el mismo** en los tres
sitios. Si mañana se despliega en AWS reutilizándolo —que es justo lo que haría cualquiera—, las
variables `AZURE_OPENAI_*` seguirían ahí y el desplegable ofrecería `gpt-4.1-mini` apuntando a un
recurso que en esa cuenta no existe: un 500 en la primera pregunta. `CLOUD` corta eso en seco.

Lo que hace cada valor:

- **`local` y `azure` no fuerzan nada.** Son declarativas. Lo que enciende Azure OpenAI siguen
  siendo sus dos variables, exactamente como antes. [`azure/desplegar.sh`](../azure/desplegar.sh)
  pone `CLOUD=azure` en la Container App para dejarlo escrito, no para cambiar el comportamiento.
- **`aws` es la única que quita.** Apaga `gpt-4.1-mini` **aunque las claves de Azure estén
  puestas**, y tampoco ofrece Ollama, que no está dentro de la imagen. Queda Gemini y nada más.
- **Un valor que no reconoce** (`CLOUD=Oracle`) se trata como `local`: una errata no abre puertas.

Y como en AWS Gemini es el único modelo, `GEMINI_API_KEY` pasa a ser **obligatoria** allí:
`config.NECESARIAS` la añade cuando `CLOUD=aws`, así que `faltan()` lo denuncia al arrancar en vez
de dejar que reviente en la primera pregunta.

**Quién construye la lista.** [`config.modelos()`](../agente/config.py) devuelve los modelos
disponibles mirando `CLOUD` y los *flags* `AZURE_OPENAI` y `GEMINI`, y el **primero de la lista es
siempre el de por defecto**. La página no los conoce de antemano: los pide a `GET /salud` y
rellena el `<select>` con lo que le llegue. Por eso el mismo `index.html` vale en el portátil, en
Azure y en AWS sin una sola línea condicional.

**Cómo llega el modelo hasta el nodo.** `Estado` tiene un campo nuevo, `modelo`, **sin reducer**:
a diferencia de `messages` (que acumula con `add_messages`), aquí gana el último valor escrito.
`turno()` solo lo incluye en la entrada del grafo si de verdad se pidió uno —mandarlo vacío
borraría el que ya tenía el hilo— y `nodo_responder` lo lee del estado:

```python
def nodo_responder(estado: Estado, llm=None) -> dict:
    modelo = estado.get("modelo") or config.MODELO
    ...
    respuesta = (llm or llm_de(modelo)).invoke(mensajes)
    return {"messages": [AIMessage(respuesta.text)]}
```

Tres detalles que importan y que no se ven en el diagrama:

- **El grafo se compila una sola vez.** Antes `construir()` creaba el cliente del LLM al compilar
  y lo dejaba encerrado en un *closure*; ahora no fija ninguno. Cambiar de modelo no reconstruye
  el grafo ni reinicia el servidor. El LLM falso de los tests se sigue inyectando igual, y manda
  sobre el del estado.
- **Un cliente por modelo, cacheado.** `agente.llm_de()` guarda el cliente en un diccionario la
  primera vez que alguien elige ese modelo. Crear uno en cada turno abriría una sesión HTTPS nueva
  por mensaje.
- **`respuesta.text`, no `respuesta.content`.** Gemini 3.x no devuelve una cadena: devuelve una
  **lista de bloques** (`[{"type": "text", "text": "...", "extras": {...}}]`). Con `.content` la
  burbuja del chat mostraba el JSON crudo y eso era lo que se guardaba en Neon. `.text` concatena
  solo el texto y funciona igual en los tres modelos.

**Por qué el modelo que elige el usuario se valida en el servidor.** `/api/chat` comprueba el
nombre contra `config.modelos()` antes de usarlo y devuelve **400** si no está en la lista. Sin
esa línea, cualquiera podría mandar un nombre arbitrario y hacer que Ollama se pusiera a
descargarse un modelo desde el navegador de un visitante. `crear_llm()` repite la comprobación por
su cuenta —lanza `ValueError`— para que quien la llame desde un script no se salte la regla.

> **Lo que esto resuelve de verdad.** El plan B de [§5.8](#58-si-la-cuota-bloquea-el-despliegue)
> —qué hacer si la cuota de Azure OpenAI no se concede— deja de ser un párrafo y pasa a ser un
> desplegable: Gemini da un modelo en la nube, rápido y con capa gratuita, sin depender de los
> créditos de Azure ni de que el portátil tenga Ollama arriba.

### 2.6 El servidor MCP

[`mcp/server.py`](../mcp/server.py) expone dos *tools* y un *resource*:

- `consultar_gasto(numero)` — valida que sean 4 cifras y busca en una base de datos de juguete
  (notas `1234`, aprobada, y `5678`, pendiente de justificante).
- `convertir_precio(importe_eur, moneda)` — llama a `api.frankfurter.dev` (tipos oficiales del
  BCE, sin clave). Acepta USD, GBP, JPY, CHF, MXN y BRL.
- `gastos://politica-dietas` — recurso de solo lectura con los límites de dieta.

Habla **dos transportes**: `stdio` por defecto (para Claude Code y los tests) y **HTTP
streamable** cuando `MCP_TRANSPORT=http`. El agente siempre usa HTTP, así que en local hay que
arrancarlo con esa variable.

El logging es estructurado: una línea JSON por evento, siempre a **stderr**, porque en stdio
stdout pertenece al protocolo JSON-RPC ([`logs.py`](../mcp/logs.py)).

### 2.7 El mismo grafo en las dos nubes

![Arquitectura en Azure](arquitectura-azure.png)

En producción cambian las cajas, no el código: `AZURE_OPENAI_ENDPOINT` junto con
`AZURE_OPENAI_API_KEY` hacen que el modelo por defecto pase a ser `gpt-4.1-mini` en lugar de
`llama3.1`, y `MCP_URL` pasa a `http://mcp-tienda` (ingress interno: el servidor MCP no es
accesible desde internet). Neon y LangFuse son los mismos en local y en la nube.

`GEMINI_API_KEY` viaja también a la Container App como secreto, así que **el desplegable de la web
desplegada ofrece `gpt-4.1-mini` y `gemini-3.5-flash-lite`**, igual que en local ofrece `llama3.1`
y Gemini. Es el mismo contenedor y la misma página: solo cambian las variables de entorno.

> Los nombres de los recursos de Azure (`rg-tienda-final`, `chatbot-tienda`, `mcp-tienda`) son
> anteriores al cambio de dominio. Se mantienen a propósito: renombrarlos obligaría a rehacer la
> identidad federada de GitHub y los Secrets del repositorio, sin ganar nada funcional.

Y el mismo grafo otra vez, en AWS, que es donde está desplegado hoy:

![Arquitectura en AWS](arquitectura-aws.png)

Poner los dos diagramas uno encima del otro es la mejor forma de ver qué es del proyecto y qué es
del proveedor. **Las cajas de dentro no se mueven**: la web, el grafo, el router, el RAG y los
nodos de MCP son idénticos, y el código fuente que los dibuja es el mismo fichero. Lo que cambia
está todo en el borde:

| | Azure | AWS |
|---|---|---|
| Unidad que se despliega | **Dos** Container Apps independientes | **Una** tarea de Fargate con **dos contenedores** |
| Cómo se hablan el chatbot y el MCP | `http://mcp-tienda`, *ingress* interno | `http://localhost:8001`, **el mismo espacio de red** |
| Dirección pública | Nombre estable con HTTPS | IP de la tarea, HTTP, y **cambia en cada arranque** |
| Dónde viven los secretos | Secretos de la Container App | Un secreto JSON en Secrets Manager |
| Modelo por defecto | `gpt-4.1-mini` **y** Gemini en el desplegable | **Solo** Gemini (`CLOUD=aws`) |

El tercer punto es el que más se nota al usarlo, y el segundo el que más dice de la arquitectura:
en AWS los dos contenedores **comparten el espacio de red de la tarea**, así que el MCP se alcanza
por `localhost` y no necesita ningún puerto publicado. Es más barato y más cerrado que la versión
de Azure —desde internet el servidor MCP sencillamente no existe— y no costó ni una línea de
código: solo `MCP_URL`. El porqué de cada decisión está en
[§6.3](#63-qué-cambia-respecto-a-azure-y-por-qué).

### 2.8 Persistencia en Neon · qué tablas se crean

Toda la persistencia vive en una sola base de datos de **Neon** (Postgres gestionado), en el
esquema `public` (el código no cualifica esquemas ni toca `search_path`). Son **cinco tablas**,
creadas por dos mecanismos distintos:

| Tabla | Quién la crea | Para qué |
|---|---|---|
| `gastos_fragmentos` | [`rag.py:67`](../agente/rag.py#L67) | El RAG: una fila por regla, con su `vector(384)` |
| `checkpoints` | `PostgresSaver.setup()` | El estado de cada hilo |
| `checkpoint_blobs` | `PostgresSaver.setup()` | Los valores grandes del estado |
| `checkpoint_writes` | `PostgresSaver.setup()` | Escrituras pendientes |
| `checkpoint_migrations` | `PostgresSaver.setup()` | Versión del esquema del checkpointer |

Más la extensión `vector`, que crea [`rag.py:32`](../agente/rag.py#L32), y tres índices por
`thread_id` sobre las tablas de checkpoint.

**No hay que crear nada a mano.** Las de checkpoint las crea `memoria.setup()` al arrancar
([`web.py:40`](../agente/web.py#L40), [`agente.py:171`](../agente/agente.py#L171)); la del RAG se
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
> en `gastos_fragmentos`.

### 2.9 Cómo se recuerda cada hilo, paso a paso

![Cómo se almacena la memoria de cada hilo](memoria-hilos.png)

El agente **no guarda «la conversación»**. Guarda una *foto* del estado del grafo después de cada
paso, y la conversación es lo que resulta de leer la última foto. Esa distinción es la que explica
todo lo demás.

**0 · El hilo es la clave de todo.** Un `thread_id` identifica una conversación. En la web lo
genera el navegador (`web-a1b2c3d4`) y lo guarda en `localStorage`
([`static/index.html:162-165`](../agente/static/index.html#L162-L165)); por terminal es `--hilo`; por
API es el campo `hilo`. Viaja al grafo dentro de la config, nunca en el mensaje:

```python
cfg = {"configurable": {"thread_id": hilo}}      # agente.py:142
grafo.invoke({"messages": [HumanMessage(mensaje)]}, cfg)
```

**1 · Antes de ejecutar nada, LangGraph lee.** El checkpointer busca el último checkpoint de *ese*
`thread_id` y reconstruye el `Estado`. Si el hilo es nuevo no encuentra nada y arranca vacío. Este
paso es invisible en el código del agente: lo hace `invoke()` porque el grafo se compiló con
`checkpointer=memoria`.

**2 · El grafo se ejecuta y, tras CADA paso, se escribe una fila nueva.** No una al final del
turno: una por paso. Esta es la traza real del hilo `prueba-rutas`, leída de la propia tabla:

| `step` | `source` | Qué acababa de pasar |
|---:|---|---|
| −1 | `input` | Entra «¿Cómo va mi nota de gastos 1234?» |
| 0 | `loop` | Se abre el turno (`__start__`) |
| 1 | `loop` | `router` decidió `ruta = "gasto"` |
| 2 | `loop` | `nodo_gasto` llamó a la tool y dejó `ultimo_gasto` |
| 3 | `loop` | `responder` añadió la respuesta a `messages` |
| 4 | `input` | **Segundo mensaje**: «¿Y eso en dólares?» |
| 5-8 | `loop` | `__start__`, `router`, `precio`, `responder` |
| … | | y así hasta `step 17` con los cuatro mensajes |

La regla es **2 + un paso por cada nodo que se ejecuta**. Por eso «Hola, soy Ana», que solo pasa
por `router` y `responder`, deja 4 filas y no 5.

Las filas están **encadenadas**: cada una guarda el `checkpoint_id` de la anterior en
`parent_checkpoint_id`. El hilo es una lista enlazada, y nada se borra ni se sobrescribe. Eso es
lo que permite `get_state_history()` y el *time travel* de LangGraph.

**3 · Dónde acaba cada valor.** El estado no se guarda entero en una columna. Se reparte:

- **Lo pequeño va *inline*** en el JSON de `checkpoints`, en `channel_values`. Un checkpoint real
  del turno de `precio` contiene literalmente `"ruta": "precio"` y `"datos": "[tool
  convertir_precio] 342.50 EUR = 372.13 USD (tipo 1.0865, BCE 2026-12-07)"`.
- **Lo grande va a `checkpoint_blobs`**, serializado en *msgpack*, con la clave
  `(thread_id, channel, version)`. En este proyecto son tres canales: `messages`, `ultimo_gasto` y
  `__start__`.
- **El puntero** está en `channel_versions`: un número de versión por canal que dice qué blob hay
  que leer. Un canal que no cambia en un paso **no genera blob nuevo**, sigue apuntando al mismo.
  Por eso los blobs son bastante menos numerosos que los checkpoints (en la prueba: 25 fotos, 18 blobs).

Se ve muy bien en el tamaño de los blobs del canal `messages`, que crecen a medida que avanza la
conversación: 212 → 531 → 727 → 1.148 → … → 2.471 bytes. Es el reducer `add_messages` **añadiendo**
en lugar de reemplazar.

**4 · `checkpoint_writes` es el borrador.** Antes de consolidarse una foto, cada tarea del paso
anota ahí lo que escribió: `(checkpoint_id, task_id, idx, channel)`. Si el proceso se cae a mitad
de un turno, es lo que permite reanudarlo sin repetir el trabajo ya hecho. En el hilo de la prueba
aparecen los canales del estado (`messages`, `ruta`, `datos`, `ultimo_gasto`) y además los canales
internos de control de flujo: `branch:to:router`, `branch:to:precio`, `branch:to:responder`…

**5 · El turno siguiente vuelve al punto 1.** Y aquí es donde encaja la evidencia 4: «¿Y eso en
dólares?» no contiene ningún importe. El `nodo_precio` lo saca del estado recién cargado:

```python
euros = router.importe(texto) or (estado.get("ultimo_gasto") or {}).get("importe_eur")
```

Ese `ultimo_gasto` viajó a Neon en el turno anterior y volvió en este. **Si se para la web, se
reinicia y se pregunta otra vez con el mismo hilo, sigue funcionando**: ahí es donde se nota que la
memoria es persistente y no una variable en RAM.

**6 · Por qué dos empleados no se mezclan.** Todas las consultas del checkpointer llevan
`WHERE thread_id = …`, y las tres tablas tienen un índice por `thread_id`. Pulsar «nueva
conversación» en la web solo genera otro `thread_id`: la memoria anterior sigue intacta en Neon,
simplemente ya no se consulta.

```sql
SELECT thread_id, count(*) AS fotos FROM checkpoints GROUP BY 1 ORDER BY 2 DESC;
SELECT DISTINCT channel FROM checkpoint_blobs ORDER BY 1;   -- messages, ultimo_gasto, __start__
```

> **Un matiz de diseño.** La memoria guarda **todo** el historial, pero el LLM solo ve los **8
> últimos** mensajes (`VENTANA` en [`agente.py:37`](../agente/agente.py#L37)). Son dos cosas
> distintas a propósito: acotar el *prompt* no implica perder la conversación, y lo que queda fuera
> de la ventana sigue en Neon y se puede recuperar con `--historial`.

#### El historial de la web: no se guarda nada nuevo, solo se lee

Durante casi todo el proyecto la web tuvo una asimetría incómoda: **el servidor recordaba y el
navegador no**. El `thread_id` sobrevivía en `localStorage`, así que el agente seguía sabiendo
quién eras después de un F5 —y eso es lo que demuestra la evidencia 4—, pero la pantalla aparecía
en blanco. Había que preguntar algo para comprobar que la memoria seguía ahí.

El cajón de **Conversaciones guardadas** cierra esa asimetría, y lo interesante es **lo que NO hizo
falta para construirlo**: ni una tabla nueva, ni un campo nuevo en el estado, ni tocar el grafo.
Todo estaba en `checkpoints` desde la sesión 9. Son dos rutas de lectura:

| Ruta | Qué hace | Cuánto cuesta |
|---|---|---|
| `GET /api/hilos` | Lista las conversaciones, de la más reciente a la más antigua | Una consulta SQL + una de estado por hilo |
| `GET /api/hilos/{hilo}` | Devuelve los mensajes de una, para volver a abrirla | ~0,12 s |

La consulta que las ordena saca la fecha del propio checkpoint, sin descifrar ningún blob:

```sql
SELECT thread_id, MAX(checkpoint->>'ts') AS ts
FROM checkpoints WHERE checkpoint_ns = '' GROUP BY thread_id ORDER BY ts DESC LIMIT 12;
```

El **título** de cada conversación es el primer mensaje que escribió la persona, y para sacarlo hay
que leer los mensajes, que sí viven en los blobs. Ahí había dos caminos y el rápido era el malo:

- Descifrar `checkpoint_blobs` a mano. Más rápido, y **atado al formato interno de LangGraph**: se
  rompería en una actualización menor, sin aviso y sin test que lo detecte.
- Llamar a `grafo.get_state()` una vez por hilo. Son ~0,2 s contra Neon cada una, así que el panel
  se limita a **12 conversaciones** y abre en menos de dos segundos. Es la vía pública, y es la que
  está puesta, con el motivo escrito en el código.

Medido: 1,7 s para 9 hilos. El límite de 12 no es una restricción del producto, es el precio de no
meter la mano en el formato de otro.

**Lo que el historial no recupera** es el desplegable de «ver cómo lo ha resuelto»: la ruta, los
datos y el enlace a la traza son del turno, no del estado, y el estado solo guarda los del último.
Por eso una conversación recuperada lleva una línea que lo dice en vez de fingir que no existe:
*«el detalle de cada turno queda en LangFuse»*. Ahí sí está todo, turno a turno.

> **Un fallo que solo se ve mirando la página.** El cajón se escondía con el atributo `hidden`, que
> pone `display: none`… salvo que otra regla con más peso diga lo contrario. Y la había:
> `#historial { display: flex }`, un selector de `id`, que gana. Resultado: el panel se veía
> **siempre**, tapando media pantalla. Ni `ruff` ni los 48 tests pueden detectar eso; apareció al
> abrir la captura. Está arreglado con `#historial[hidden] { display: none; }` y el porqué anotado
> en el CSS, porque es un error que se vuelve a cometer solo.

### 2.10 Cambiar de dominio sin tocar el grafo

El proyecto nació como asistente de una tienda online y se reorientó a mesa de gastos. El alcance
del cambio es, en sí mismo, un resultado: mide hasta qué punto la arquitectura separa el dominio
de la infraestructura.

**Sin un solo cambio:** el grafo completo de `construir()`, `herramientas.py`, `config.py`,
`rag.py`, `web.py` (salvo el título), la tool `convertir_precio` y su test, las funciones
`normalizar()`, `moneda()` e `importe()` del router, la CI, la CD y los scripts de Azure. De los
dos `Dockerfile` solo cambió un comentario: ninguna instrucción de construcción.

**Lo que cambió:** el diccionario de datos y un nombre de tool en `server.py`; las palabras clave
de `router.decidir()`; los nombres `nodo_gasto` / `ultimo_gasto` y el *system prompt* en
`agente.py`; los cuatro ficheros de `docs/`; los textos de la web; y el nombre de la tabla del
RAG. Más los tests correspondientes.

Es decir: **el cableado no se tocó, solo el dominio**. Es el argumento más directo a favor del
diseño en capas que defiende esta memoria.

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

### 3.1 Clonar y credenciales

```bash
git clone https://github.com/jlmartinez1981/thepower-ai-engineer-final-project.git
cd thepower-ai-engineer-final-project
```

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
—vacío, solo espacios, o el placeholder de la plantilla, que viene sin clave— cae en Ollama.
Puedes dejarlas tal cual vienen.

**Una quinta variable, opcional pero recomendable:**

```ini
GEMINI_API_KEY=...
```

Con ella, el desplegable de la web añade `gemini-3.5-flash-lite` a la lista de modelos
([§2.5](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)). Se saca gratis en
<https://aistudio.google.com/apikey>. Sin ella no se rompe nada: el desplegable se queda con un
solo modelo, el del entorno.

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

```json
{"estado":"ok","servidor":"mi-servidor","tools":["convertir_precio","consultar_gasto"]}
```

Y la prueba completa del protocolo, que hace `initialize → tools/list → tools/call →
resources/read`:

```bash
cd mcp
.venv/bin/python cliente_http.py http://localhost:8000
```

```
conectado a http://localhost:8000/mcp en NN ms
tools/list      -> ['convertir_precio', 'consultar_gasto']
tools/call      -> consultar_gasto({'numero': '1234'}) = {'estado': 'aprobado', 'aprobador': 'Marta Ruiz', ...}
tools/call      -> convertir_precio({'importe_eur': 342.5, 'moneda': 'USD'}) = 342.50 EUR = XXX.XX USD (tipo ..., BCE ...)
resources/read  -> - Comida en territorio nacional: hasta 25 EUR por dia y persona.
```

En la terminal del servidor aparece una línea JSON `tool_ok` por cada llamada, con su latencia.
`convertir_precio` sale a internet contra `api.frankfurter.dev`: sin red, esa llamada falla y las
demás no.

Para los casos límite (nota inexistente, formato inválido, moneda no soportada, importe negativo)
lo cómodo son los 8 tests unitarios, que no necesitan el servidor levantado:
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

Para poder ejecutar los tests y el linter en local, añade también las herramientas de desarrollo:

```bash
pip install -r requirements-ci.txt
```

### 3.4 Componente 3 · Indexar el RAG

Una sola vez, y cada vez que cambies los ficheros de `agente/docs/`:

```bash
.venv/bin/python rag.py --indexar
# Indexados 23 fragmentos en la tabla gastos_fragmentos (Neon)
```

Crea la extensión `vector` y la tabla `gastos_fragmentos`, **la vacía con un `TRUNCATE`** y
vuelve a insertar los fragmentos con su *embedding*
(`paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensiones). La primera ejecución descarga el
modelo de embeddings (~450 MB). Es una recarga completa, no incremental, y solo ocurre cuando
lanzas este comando: ver [§2.8](#28-persistencia-en-neon--qué-tablas-se-crean).

Cada fragmento es **una regla de la política** (cada línea que empieza por `- `), con el tema del
documento delante. Trocear por línea en vez de por tamaño fijo fue una decisión medida: con
`chunk_size=300` se juntaban 2-3 reglas por trozo y algunas quedaban enterradas fuera del top 3.

| Documento | Reglas |
|---|---|
| `dietas.txt` | 6 |
| `viajes.txt` | 7 |
| `justificantes.txt` | 5 |
| `reembolsos.txt` | 5 |
| **Total** | **23** |

Prueba la recuperación **sin arrancar nada más** —ni la web, ni el servidor MCP, ni el LLM—:
`rag.py` sin `--indexar` solo consulta.

```bash
.venv/bin/python rag.py "cuánto puedo gastar en una cena"
```

![Recuperación desde el terminal, con las distancias](capturas/rag-recuperar-terminal.png)

```
0.394  [dietas.txt]  DIETAS: Cena, solo si el viaje obliga a pernoctar fuera: hasta 35 EUR.
0.443  [dietas.txt]  DIETAS: Comida en territorio nacional: hasta 25 EUR por dia y persona.
0.538  [dietas.txt]  DIETAS: Desayuno: incluido en el alojamiento siempre que el hotel lo ofrezca.
0.555  [dietas.txt]  DIETAS: Las comidas con cliente no son dieta: van como gasto de representacion.
```

Es la forma más barata de comprobar que la mitad del RAG funciona, y da dos cosas de un vistazo:

- **El orden es el correcto.** La regla de la cena sale primera con 0.394, y las otras tres son
  del mismo documento pero sobre comidas distintas. La búsqueda vectorial entiende que
  «cena» está más cerca de «cena» que de «desayuno», que es justo lo que no haría un `LIKE`.
- **Los cuatro resultados son de `dietas.txt`.** No hay contaminación de `viajes.txt` ni de
  `reembolsos.txt`, aunque los cuatro documentos están en la misma tabla.

> Las distancias varían un poco según cómo se escriba la pregunta: desde la web, con signos de
> interrogación («¿Cuánto puedo gastar en una cena?»), salen 0.422 / 0.484 / 0.559 / 0.600. **El
> orden de los cuatro vecinos no cambia**, que es lo que importa. La puntuación forma parte del
> texto que se vectoriza, así que mueve los números sin alterar el ranking.

### 3.5 Arrancar la web

Con el servidor MCP ya corriendo en la terminal 1:

```bash
cd agente
.venv/bin/python -m uvicorn web:app --port 8080
```

Al arrancar, `web.py` crea un *pool* de conexiones a Neon y ejecuta `memoria.setup()`, que crea
las tablas `checkpoints*` la primera vez.

![Arranque de la web con uvicorn](capturas/web-arranque.png)

Abre **http://localhost:8080**. Arriba del todo hay una franja con el logo de la escuela y el
título del proyecto —es lo único de la página que no es la aplicación— y debajo, la cabecera del
asistente: a la izquierda de «Historial» y «Nueva conversación» hay un **desplegable con los
modelos disponibles**.

![La web con la cabecera del proyecto, respondiendo con Gemini](capturas/web-cabecera-marca.png)

Esa captura vale por tres cosas a la vez, y conviene señalarlas por separado en la defensa:

- **«En realidad soy Manuel» → «¡Disculpa, Manuel!»**. El agente no solo recuerda: **corrige** lo
  que recordaba. Es el reducer `add_messages` y el checkpointer trabajando juntos, no un modelo con
  buena memoria de un solo turno.
- Las **dos rutas distintas** en la misma conversación: `charla · solo el modelo` en 4,8 s para el
  saludo, y `RAG · política de gastos y viajes` en 17,2 s para el ticket de parking, con las **dos
  citas a `[viajes.txt]`** dentro de la respuesta. El router eligió, no el LLM
  ([§2.4](#24-decisión-de-diseño-el-llm-propone-el-código-dispone)).
- El chip **`gemini-3.5-flash-lite`** debajo de cada respuesta: el modelo que de verdad contestó,
  elegido en el desplegable, en una instalación local que también tiene `llama3.1` disponible. En local, sin claves de Azure, muestra:

- `llama3.1 · Ollama (local)` — el marcado por defecto, el del entorno
- `gemini-3.5-flash-lite · Google AI (nube)` — solo si el `.env` tiene `GEMINI_API_KEY`

La elección se guarda en `localStorage`, así que sobrevive a recargar la página, y viaja en cada
mensaje. Debajo de cada respuesta, junto al chip de la ruta, aparece el modelo **que de verdad
contestó**: se puede cambiar de uno a otro a mitad de conversación y verlo en el historial
([§4.10](#410-dos-modelos-en-el-mismo-hilo--evidencia-9)).

![La nota de gastos resuelta por Gemini, con los dos chips](capturas/web-gemini-respuesta.png)

En esa captura se lee el recorrido entero de un mensaje: el chip **`gasto · tool consultar_gasto
(MCP)`** dice qué ruta eligió el router, el chip **`gemini-3.5-flash-lite`** qué modelo redactó,
y **3,3 s** cuánto tardó —contra los ~30 s que tarda `llama3.1` en el portátil para la misma
pregunta—. El panel desplegado enseña el JSON que devolvió la *tool*, que es exactamente lo que el
modelo tenía permitido usar, y debajo el enlace a la traza en LangFuse.

#### Volver a una conversación anterior

El botón **Historial** abre el cajón de conversaciones guardadas. No es una lista del navegador: es
lo que hay en Neon, así que **aparece igual desde otro portátil**.

![El cajón de conversaciones guardadas](capturas/web-historial.png)

Cada entrada lleva como título **el primer mensaje que escribió la persona**, cuántos mensajes
tiene y cuándo se tocó por última vez. La de arriba sale marcada en azul y con la palabra
**«abierta»**: es la conversación que está en pantalla detrás del panel.

En esa lista se ve bien de dónde salen los datos. Hay conversaciones de la web (`Hola, soy Ana`,
`¿Y eso cuánto es en dólares?`) y **también de las pruebas por terminal** de la batería del
[§4](#4-batería-de-comprobaciones--evidencias-para-la-memoria): `¿Quién ganó el mundial de 2010?`
es la evidencia 8, y la de **24 mensajes** es el hilo `prueba-rutas`. Nunca se registraron desde el
navegador. Están ahí porque el historial no lee nada del navegador: lee Neon.

Al pulsar una entrada, la conversación vuelve entera a la pantalla:

![Una conversación recuperada de la memoria](capturas/web-historial-recuperada.png)

La línea gris del final —*«Conversación recuperada de la memoria · el detalle de cada turno queda
en LangFuse»*— aparece solo en las conversaciones recuperadas, y dice la verdad: los chips de ruta
y el panel de «ver cómo lo ha resuelto» son del turno, no del estado.

Y lo mismo pasa **al recargar la página**: antes aparecía en blanco aunque el agente siguiera
recordando; ahora la pantalla y la memoria dicen lo mismo. El porqué de este diseño —y por qué el
panel se limita a 12 conversaciones— está en
[§2.9](#29-cómo-se-recuerda-cada-hilo-paso-a-paso).

Endpoints:

| Ruta | Qué hace |
|---|---|
| `GET /` | La página del chat |
| `POST /api/chat` | `{"hilo", "mensaje", "modelo"}` → respuesta + ruta + datos + modelo + URL de la traza. `modelo` es opcional; si no está, usa el del entorno |
| `GET /api/hilos` | Las conversaciones guardadas: `hilo`, título, número de mensajes y fecha |
| `GET /api/hilos/{hilo}` | Los mensajes de una conversación, para volver a abrirla |
| `GET /salud` | Health check (es lo que miran Azure y ECS) **y la lista de modelos** que rellena el desplegable |

### 3.6 El agente por terminal

Misma lógica, misma memoria, sin navegador:

```bash
cd agente

.venv/bin/python agente.py --hilo ana "Hola, soy Ana"      # un mensaje suelto
.venv/bin/python agente.py --hilo ana                      # chat interactivo (escribe "salir")
.venv/bin/python agente.py --hilo ana --historial          # qué recuerda ese hilo

.venv/bin/python agente.py --hilo ana --modelo gemini-3.5-flash-lite "Hola"   # elegir el LLM
```

`--modelo` es el equivalente por consola del desplegable de la web: sin él se usa el del entorno.

### 3.7 Prueba de extremo a extremo

Con los dos servicios arriba, en http://localhost:8080 y usando el mismo hilo:

1. **«¿Cómo va mi nota de gastos 1234?»** → ruta `gasto`, responde vía MCP con el estado, quién la
   aprueba y cuándo se paga.
2. **«¿Y eso en dólares?»** → ruta `precio`. Es la prueba clave: el importe no está en el mensaje,
   sale de `ultimo_gasto` recuperado de Neon.
3. **«¿Cuánto puedo gastar en una cena?»** → ruta `rag`, cita `[dietas.txt]`.
4. **«¿Quién ganó el mundial de 2010?»** → ruta `charla`; debe decir que no lo sabe.

Cada respuesta incluye el enlace a su traza en LangFuse.

### 3.8 Tests y linting

No necesitan red, ni LLM, ni base de datos: usan un LLM falso, memoria en RAM y *monkeypatch*
sobre las llamadas HTTP. Son los mismos que ejecuta la CI.

```bash
# 40 tests del agente
cd agente
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/python -m pytest -v

# 8 tests del servidor MCP
cd ../mcp
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/python -m pytest -v
```

---

## 4. Batería de comprobaciones · evidencias para la memoria

Cada comprobación produce una evidencia concreta (una captura, una salida de consola o una
consulta SQL) y respalda una decisión de diseño. Conviene capturar el **estado inicial de Neon
antes de arrancar nada**: así se documenta el antes y el después.

| # | Evidencia | Qué demuestra | Sesión |
|---|---|---|---|
| 1 | Las 5 tablas aparecen en Neon donde no había ninguna | El esquema lo crea el código, no un script manual | S9 |
| 2 | `gastos_fragmentos` con 23 filas repartidas por documento | La ingesta y el troceado por regla | S9-S10 |
| 3 | Las 4 rutas del router con sus citas de fuente | El enrutado por reglas, sin gastar LLM | S14 |
| 4 | «¿Y eso en dólares?» responde con el importe correcto | **La memoria persistente entre turnos** | S9 |
| 5 | Dos hilos no comparten información | El aislamiento por `thread_id` | S9 |
| 6 | Líneas `tool_ok` en JSON en la consola del MCP | Herramientas en un proceso aparte, con logging estructurado | S15 |
| 7 | El árbol de la traza en LangFuse | Observabilidad de cada nodo, con tiempos | S6 |
| 8 | Ante algo ajeno a la política, dice que no lo sabe | El diseño anti-alucinación del *system prompt* | S14 |
| 9 | Gemini y llama3.1 se turnan en el mismo hilo sin perder la memoria | El modelo es un parámetro del turno, no del grafo | S5, S20 |
| 10 | 48 tests y `ruff` en verde | Calidad automatizada sin LLM, sin BD y sin red | S18 |
| 11 | `/salud` de las dos piezas | Health checks listos para la nube | S16 |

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
WHERE schemaname = 'public' AND (tablename LIKE 'checkpoint%' OR tablename = 'gastos_fragmentos')
ORDER BY 1;
```

Recién arrancada la web, y antes de enviar ningún mensaje, el recuento es este:

| Tabla | Filas |
|---|---|
| `gastos_fragmentos` | 23 |
| `checkpoint_migrations` | 10 |
| `checkpoints` | **0** |
| `checkpoint_blobs` | **0** |
| `checkpoint_writes` | **0** |

Las tablas existen pero **la memoria está vacía**: no se llena hasta el primer mensaje. Es el
matiz más fácil de malinterpretar, así que conviene capturarlo antes de empezar a conversar. Ver
[§2.8](#28-persistencia-en-neon--qué-tablas-se-crean).

Se crean además los tres índices por `thread_id`:

```sql
SELECT indexname FROM pg_indexes
WHERE schemaname = 'public' AND indexname LIKE '%thread_id%' ORDER BY 1;
```

Y **después** de conversar, la misma base vista desde DBeaver:

![Las cinco tablas y el contenido de checkpoints, en DBeaver](capturas/checkpoints-dbeaver.png)

Esta captura vale por dos, y conviene señalar las dos mitades por separado:

- **El árbol de la izquierda** enseña las **cinco** tablas conviviendo, con su tamaño:
  `gastos_fragmentos` 96K (el RAG, con sus vectores de 384 posiciones) y las cuatro `checkpoint*`
  a 24K. Es la foto completa de la persistencia, y deja claro que las dos mitades se crearon por
  caminos distintos: una al indexar, las otras cuatro al arrancar.
- **La rejilla de la derecha** es el contenido de `checkpoints`: fila tras fila, **todas con el
  mismo `thread_id`** (`prueba-rutas`) y un `checkpoint_id` distinto. Es exactamente lo que
  explica [§2.9](#29-cómo-se-recuerda-cada-hilo-paso-a-paso): una conversación no es una fila, son
  muchas, una por paso del grafo, encadenadas y agrupadas por el hilo.

### 4.3 Ingesta del RAG · evidencia 2

```sql
SELECT documento, count(*) FROM gastos_fragmentos GROUP BY 1 ORDER BY 1;
-- dietas.txt 6 · justificantes.txt 5 · reembolsos.txt 5 · viajes.txt 7  = 23
```

Justifica el troceado por regla en lugar de por tamaño fijo: 23 fragmentos atómicos, uno por
norma de la política.

Dos comprobaciones que refuerzan la evidencia:

```sql
-- La extensión la ha creado el código, no la consola de Neon
SELECT extname FROM pg_extension ORDER BY 1;          -- plpgsql, vector

-- La dimensión del vector se corresponde con el modelo de embeddings elegido
SELECT vector_dims(embedding) FROM gastos_fragmentos LIMIT 1;   -- 384
```

![La extensión vector, creada por rag.py](capturas/extension-vector.png)

Tras indexar y antes de arrancar la web, `gastos_fragmentos` es la **única** tabla del esquema.
Es una buena captura intermedia, porque demuestra que las dos mitades de la persistencia (RAG y
memoria) se crean por caminos independientes.

La tabla reindexada con el dominio de gastos, vista desde la consola de Neon. Se aprecian las
tres columnas que importan: `documento` (el fichero de origen, que es lo que el
agente cita entre corchetes), `texto` (una regla completa por fila) y `embedding` (el vector de
384 posiciones que calcula MiniLM):

![La tabla gastos_fragmentos reindexada, en la consola de Neon](capturas/rag-tabla-neon.png)

Se ven las 23 filas con su documento de origen y el principio del vector. Fíjate en que el
`documento` de cada fila es justo lo que el agente acaba citando entre corchetes: la trazabilidad
de la respuesta empieza aquí, en la ingesta. La misma tabla en el árbol de DBeaver, junto a las
otras cuatro, está en la captura de [§4.2](#42-persistencia-y-esquema--evidencia-1).

### 4.4 Las cuatro rutas · evidencia 3

Las cuatro preguntas, en el mismo hilo y en este orden. Las dos primeras encadenadas son además
la evidencia 4 (memoria), así que una sola tanda sirve para dos evidencias:

```bash
for m in "¿Cómo va mi nota de gastos 1234?" \
         "¿Y eso en dólares?" \
         "¿Cuánto puedo gastar en una cena?" \
         "Hola, soy Ana"; do
  curl -s -X POST http://localhost:8080/api/chat -H 'Content-Type: application/json' \
       -d "$(python3 -c "import json,sys;print(json.dumps({'hilo':'prueba-rutas','mensaje':sys.argv[1]}))" "$m")" \
  | python3 -m json.tool
done
```

![La tanda de las cuatro rutas por terminal, con curl](capturas/rutas-curl-terminal.png)

El JSON de `/api/chat` es la evidencia más cómoda de pegar en la memoria, porque trae los cinco
campos juntos y sin intermediarios: `respuesta`, `ruta`, `datos` (la fuente literal que usó el
LLM), `segundos`, `modelo` y el enlace a la `traza`. No hay que creerse la respuesta del chatbot:
al lado está de dónde salió, y debajo el enlace para auditarla paso a paso.

Salida real de esa tanda (llama3.1 en local, 8 de diciembre de 2026):

| Pregunta | Ruta | `datos` (la fuente que usó el LLM) | s |
|---|---|---|---|
| «¿Cómo va mi nota de gastos 1234?» | `gasto` | `[tool consultar_gasto] {"estado":"aprobado","aprobador":"Marta Ruiz","pago":"el 30 de este mes","importe_eur":342.5}` | 38,9 |
| «¿Y eso en dólares?» | `precio` | `[tool convertir_precio] 342.50 EUR = 372.13 USD (tipo 1.0865, BCE 2026-12-07)` | 22,7 |
| «¿Cuánto puedo gastar en una cena?» | `rag` | `[dietas.txt] DIETAS: Cena, solo si el viaje obliga a pernoctar fuera: hasta 35 EUR.` (+3) | 30,6 |
| «Hola, soy Ana» | `charla` | *(vacío)* | 22,9 |

Y las respuestas que redactó el modelo, cada una citando su fuente:

> **gasto** · Tu nota de gastos 1234 está aprobada. El pago se realizará el 30 de este mes. `[tool consultar_gasto]`
>
> **precio** · …el monto de tu nota de gastos 1234 en dólares sería de 372.13 USD, según el tipo de cambio del BCE del 7 de diciembre de 2026 (1.0865) `[tool convertir_precio]`
>
> **rag** · Según nuestra política de dietas, puedes gastar hasta 35 EUR en una cena, siempre que el viaje obligue a pernoctar fuera. `[dietas.txt]`
>
> **charla** · Hola Ana, ¿en qué puedo ayudarte hoy? ¿Quieres consultar tu nota de gastos o necesitas información sobre la política de gastos y viajes?

Qué demuestra cada una, que es lo que hay que escribir en la memoria:

- **`gasto`** · el número `1234` lo extrae una regex, no el LLM; el importe sale de la tool.
- **`precio`** · el importe **no está en la pregunta**: viene de `ultimo_gasto`, recuperado de Neon.
- **`rag`** · la respuesta cita `[dietas.txt]` y el límite es exactamente el del documento.
- **`charla`** · `datos` llega vacío: el grafo salta de `router` a `responder` sin tocar nada externo.

> La ruta `precio` sin memoria —para probarla aislada— se dispara con «Convierte 20 euros a
> libras», que lleva el importe en la propia frase.

**El router, sin arrancar nada.** La decisión es determinista y se puede enseñar en un segundo,
sin base de datos, sin MCP y sin LLM:

```bash
cd agente && .venv/bin/python -c "
import router
for f in ['¿Cómo va mi nota de gastos 1234?','¿Y eso en dólares?','¿Cuánto puedo gastar en una cena?','Hola, soy Ana']:
    print(f'{router.decidir(f):8} | {f}')"
```

```
gasto    | ¿Cómo va mi nota de gastos 1234?
precio   | ¿Y eso en dólares?
rag      | ¿Cuánto puedo gastar en una cena?
charla   | Hola, soy Ana
```

**En la web.** Debajo de cada respuesta hay una línea plegable con el chip de la ruta y los
segundos. Al desplegarla aparece el campo `datos` —la fuente exacta que usó el LLM— y el enlace a
la traza. Esa captura desplegada vale por dos evidencias, porque demuestra ruta *y* fuente:

![La web con el detalle de cómo resolvió la pregunta desplegado](capturas/web-chat-gasto.png)

Lo que hay que leer en ella, de arriba abajo: la cabecera confirma el modelo en uso
(`Conectado · modelo llama3.1`); el chip dice `gasto · tool consultar_gasto (MCP)`; y el bloque
gris es el `datos` literal que recibió el LLM, con los mismos valores que aparecen en la
respuesta. No hay que fiarse de lo que dice el chatbot: al lado está de dónde lo sacó.

**La misma pregunta, vista por dentro en LangFuse:**

![Traza del turno «¿Cómo va mi nota de gastos 1234?» en LangFuse](capturas/langfuse-traza-gasto.png)

El árbol **es** el grafo: `agente-gastos` (la traza del turno) → `LangGraph` → `router` → `gasto`
→ `consultar_gasto` → `responder` → `ChatOllama`. El campo `user: web-id2mmr75` es el `thread_id`
que generó el navegador, el mismo con el que se agrupan los checkpoints en Postgres.

Y el reparto de tiempo da un argumento cuantitativo a favor del diseño: `router` **0,00 s**,
`consultar_gasto` **0,51 s**, `responder` **8,04 s** de **9,35 s** en total. El **86 % del turno
es el LLM**; decidir la ruta no cuesta nada medible. Enrutar con el modelo habría multiplicado
ese coste por cada decisión, y encima sin garantías (ver [2.4](#24-decisión-de-diseño-el-llm-propone-el-código-dispone)).

**En la consola de uvicorn** se ve la decisión y, en el RAG, el umbral de 0.72 en acción. Salida
real de la pregunta de la cena:

```
  [router] -> rag
  [rag] 0.422 OK [dietas.txt] DIETAS: Cena, solo si el viaje obliga a pernoctar fuera: hasta 35 EUR.
  [rag] 0.484 OK [dietas.txt] DIETAS: Comida en territorio nacional: hasta 25 EUR por dia y persona.
  [rag] 0.559 OK [dietas.txt] DIETAS: Desayuno: incluido en el alojamiento siempre que el hotel...
  [rag] 0.600 OK [dietas.txt] DIETAS: Las comidas con cliente no son dieta: van como gasto de...
  [llm] llama3.1 30 s
```

Un matiz honesto para la memoria: con 23 fragmentos de un corpus tan homogéneo, los cuatro
vecinos más cercanos de una pregunta sobre la política suelen quedar **por debajo** del umbral.
Quien filtra de verdad el ruido aquí no es el 0.72, es el router: una pregunta ajena al dominio
(«¿Cuánto cuesta el envío?») ni siquiera llega al RAG, se va por `charla`. El umbral es la
segunda red, y se nota cuando el corpus crece.

### 4.5 Memoria entre turnos · evidencia 4

La prueba central del proyecto. Hay dos formas de enseñarla y conviene llevar las dos: una se ve
sin saber nada del sistema, la otra demuestra que el estado estructurado también sobrevive.

**a) La misma pregunta, antes y después.** Tres mensajes seguidos en el mismo hilo:

![El agente aprende el nombre dentro de la conversación](capturas/web-memoria-nombre.png)

| # | Mensaje | Respuesta | Ruta |
|---|---|---|---|
| 1 | «¿Cómo me llamo?» | «Me parece que no tengo esa información…» | `charla` |
| 2 | «Hola, soy Ana» | «Hola Ana, ¿en qué puedo ayudarte con tu nota de gastos 1234?» | `charla` |
| 3 | «¿Cómo me llamo?» | «**Me dijiste que te llamas Ana.**» | `charla` |

Es la mejor captura del documento para abrir la defensa, por tres motivos:

- **La misma pregunta literal da dos respuestas distintas.** Lo único que cambió entre la 1 y la 3
  es lo que hay guardado en Neon. No hace falta explicar nada más para que se entienda.
- **El mensaje 1 es el control.** Sin él, un escéptico podría pensar que el modelo adivina o que el
  nombre está en el *system prompt*. Con él, queda descartado.
- **Las tres van por la ruta `charla`**, sin tocar MCP ni el RAG: la memoria **no depende de la
  ruta**, vive en el grafo. Y de propina, en el mensaje 2 el modelo menciona «tu nota de gastos
  1234», que viene de un turno todavía anterior.

**b) El estado estructurado, no solo el texto.** En el **mismo hilo** y en este orden:

1. «¿Cómo va mi nota de gastos 1234?»
2. «¿Y eso en dólares?»

El segundo mensaje no contiene el importe: sale de `ultimo_gasto`, recuperado de Neon. El
mecanismo completo está explicado en la [sección 2.9](#29-cómo-se-recuerda-cada-hilo-paso-a-paso).

La prueba hay que enseñarla con **las dos trazas consecutivas del mismo hilo**, no solo con la
segunda. Por separado no demuestran nada; juntas, sí.

**Turno 1** — el agente consulta la nota y guarda el importe en el estado:

![Turno 1: «¿Cómo va mi nota de gastos 1234?»](capturas/langfuse-traza-gasto-hilo.png)

**Turno 2** — la pregunta ya no lleva importe, y aun así lo convierte:

![Turno 2: «¿Y eso en dólares?»](capturas/langfuse-traza-precio.png)

Qué señalar, en este orden:

1. **Las dos trazas son `user: prueba-rutas`**, el mismo `thread_id`. Ese campo es la costura
   entre las dos mitades de la observabilidad: el mismo valor que agrupa los checkpoints en
   Postgres identifica la sesión en LangFuse, porque `propagate_attributes` lo propaga como
   `session_id` y `user_id`.
2. **El `Input` del turno 2 es solo «¿Y eso en dólares?»**. No hay ningún importe en la pregunta,
   y el router no tiene de dónde sacarlo: `router.importe()` no encuentra nada.
3. **El `Output` del turno 2 da 372,13 USD** y cita `[tool convertir_precio]`. Los 342,50 € de
   partida **solo pueden venir del turno 1**, guardados en `ultimo_gasto` y recuperados de Neon al
   empezar el turno. Son dos invocaciones distintas del grafo, con minutos de diferencia y sin
   nada compartido en memoria del proceso.
4. **El árbol cambia de rama** entre una y otra: turno 1 `router → gasto → consultar_gasto`,
   turno 2 `router → precio → convertir_precio`. Misma conversación, nodos distintos. La memoria
   no es «repetir la respuesta anterior»: es estado estructurado que un nodo **diferente** vuelve
   a usar.

Y un dato que conviene mencionar, porque desmonta la objeción de «eso será que es lento y por eso
recuerda»: las dos tools son lo más barato del turno. `consultar_gasto` 0,09 s y
`convertir_precio` 0,39 s, frente a `responder` con 40,95 s y 31,52 s. **Leer la memoria y llamar
a la herramienta no cuesta prácticamente nada**; el tiempo se lo lleva íntegro el LLM local.

```sql
SELECT DISTINCT channel FROM checkpoint_blobs ORDER BY 1;      -- aparece ultimo_gasto
SELECT thread_id, count(*) AS checkpoints FROM checkpoints GROUP BY 1;
```

```bash
.venv/bin/python agente.py --hilo ana --historial
```

> El contenido de los mensajes no se puede leer en SQL: va serializado en `BYTEA`. Para leerlo,
> usa `--historial`.

> **Recargar la página NO rompe el hilo.** El navegador guarda el `thread_id` en `localStorage`
> ([`index.html:162-165`](../agente/static/index.html#L162-L165)), así que sobrevive a F5 e incluso a
> cerrar y reabrir la pestaña. Lo único que genera un hilo nuevo es el botón **«Nueva
> conversación»**. De hecho, recargar la página a propósito entre las dos preguntas es una
> variante **más** convincente de la prueba: demuestra que el estado no estaba en la memoria del
> navegador ni del proceso, sino en Neon. Con `curl` da igual: el `hilo` lo controlas tú.

### 4.6 Aislamiento entre conversaciones · evidencia 5

Es la **contraprueba** de la evidencia 4, y hay que enseñarla justo después: sin ella, un lector
puede sospechar que el agente simplemente recuerda *todo* lo que ha visto, de cualquiera.

En la misma web, pulsando **«Nueva conversación»** y repitiendo la pregunta que antes sí sabía
contestar:

![Un hilo nuevo no sabe nada del anterior](capturas/web-nueva-conversacion.png)

> «¿Cómo me llamo?» → «Lo siento, no tengo información sobre tu nombre.»

El par de capturas 4.5a / 4.6 es el argumento completo, y cada una sola no vale:

| | Mismo hilo (4.5a) | Hilo nuevo (4.6) |
|---|---|---|
| «¿Cómo me llamo?» | «Me dijiste que te llamas Ana» | «No tengo información sobre tu nombre» |
| Qué demuestra | La memoria **existe** | La memoria está **acotada al hilo** |

Lo que ha cambiado entre las dos es **una sola cosa**: el `thread_id`. El modelo, el prompt, el
grafo y la base de datos son idénticos. El hilo de Ana **no se ha borrado** —sigue entero en
`checkpoints`—, simplemente ya no se consulta, porque toda lectura lleva `WHERE thread_id = …`.

Lo mismo por terminal, que además permite enseñar los dos hilos en la misma pantalla:

```bash
.venv/bin/python agente.py --hilo ana  "Hola, soy Ana"
.venv/bin/python agente.py --hilo luis "¿Cómo me llamo?"
```

Y la comprobación en SQL, donde aparecen los dos `thread_id` conviviendo:

```sql
SELECT thread_id, count(*) AS fotos FROM checkpoints GROUP BY 1 ORDER BY 2 DESC;
```

> Esta es la evidencia que convierte el proyecto en algo multiusuario de verdad. En producción, el
> `thread_id` saldría del usuario autenticado en lugar del navegador; el resto del diseño no
> cambiaría.

### 4.7 Herramientas por MCP · evidencia 6

En la consola del servidor MCP, una línea JSON por llamada:

```json
{"ts":"...","nivel":"INFO","servicio":"mi-servidor","evento":"tool_ok","tool":"consultar_gasto","numero":"1234"}
```

El protocolo completo, con tiempos: `.venv/bin/python cliente_http.py http://localhost:8000`

Y desde el otro lado, en LangFuse, filtrando las trazas por `name:=consultar_gasto`:

![La llamada a consultar_gasto, con sus argumentos y su resultado](capturas/langfuse-tool-consultar-gasto.png)

Lo que demuestra, y que no se ve en ningún otro sitio:

- **Los argumentos que recibió la tool**: `numero: 1234`. Ese valor lo extrajo una **regex** del
  router, no el LLM. Es la prueba visual de la decisión de diseño de
  [§2.4](#24-decisión-de-diseño-el-llm-propone-el-código-dispone).
- **El resultado literal**: `estado: aprobado`, `aprobador: Marta Ruiz`, `pago: el 30 de este
  mes`, `importe_eur: 342.5`. Los mismos valores que aparecen en la respuesta al empleado, sin
  transformar.
- **El coste de la herramienta**: `0,51 s` dentro de un turno de `9,35 s`. La llamada al proceso
  MCP por HTTP es prácticamente gratis comparada con el modelo.
- **El filtro por nombre funciona** porque cada tool es una observación con su propio nombre:
  se puede responder a «¿cuántas veces se ha consultado un gasto hoy?» sin tocar la aplicación.

### 4.8 Trazas · evidencia 7

Cada respuesta devuelve la URL de su traza. En LangFuse se ve el árbol completo: router,
recuperación en PGVector, llamada a la tool e invocación del LLM, con la latencia de cada paso.

En el panel *Name* de la lista de trazas (visible en la captura de
[§4.7](#47-herramientas-por-mcp--evidencia-6)) aparece el recuento por tipo de observación:
`agente-gastos` 9, `LangGraph` 9, `router` 9, `responder` 9, `ChatOllama` 9, `rag` 2,
`pgvector` 2, `gasto` 1, `consultar_gasto` 1. Esa lista vale como evidencia por sí sola, porque
los nombres de las observaciones **son** el grafo:

| Observación | Qué es | De dónde sale el nombre |
|---|---|---|
| `agente-gastos` | la traza raíz: un mensaje del empleado | `agente.py`, `start_as_current_observation` |
| `LangGraph` | la invocación del grafo completo | lo pone el `CallbackHandler` de LangChain |
| `router`, `rag`, `responder` | un nodo del grafo cada uno | los nombres de `g.add_node(...)` |
| `pgvector` | la búsqueda vectorial, de tipo *retriever* | `_observar("pgvector", "retriever", ...)` |
| `ChatOllama` | la llamada al LLM local | la clase del modelo |

Dos detalles que conviene señalar en la memoria:

- En la columna *Input* de `pgvector` aparece la pregunta literal («¿Cuánto puedo gastar en una
  cena?») y en la de `RunnableCallable` el estado con `"ruta": "rag"` o `"ruta": "charla"`. La
  traza no solo dice *cuánto tardó*: dice **qué decidió el router y con qué datos**.
- El filtro *Is Root Observation* separa las trazas (una por mensaje) de los pasos internos. En
  la tanda de la captura de [§4.9](#49-lo-que-el-agente-no-sabe--evidencia-8) salieron **5 raíces
  y 27 hijos**: entre cinco y seis observaciones por mensaje. Esa proporción es la medida de lo
  instrumentado que está el grafo.
- Los recuentos cuadran con el router y sirven de contraste: `router` y `responder` aparecen en
  **todos** los turnos, pero `pgvector` solo en los que fueron por `rag` y `consultar_gasto` solo
  en los que fueron por `gasto`. La traza confirma, desde fuera y sin leer el código, que las
  rutas se excluyen entre sí.

### 4.9 Lo que el agente NO sabe · evidencia 8

Tan importante como lo que contesta bien es lo que **se niega a inventarse**. En una mesa de
gastos un límite inventado no es un error cosmético: es una reclamación, una nómina mal pagada o
una factura que Hacienda no admite. Por eso esta evidencia defiende una decisión de producto, no
solo una técnica.

#### El contrato: qué dice exactamente el prompt

Está en [`agente.py:27-34`](../agente/agente.py#L27-L34) y tiene tres cláusulas. Las tres hacen
trabajo distinto:

```
Eres el asistente de la mesa de gastos de una empresa. [...]

(1) Si hay DATOS, usa SOLO esos datos (no inventes importes, límites ni plazos)
(2) y termina citando la fuente entre corchetes, por ejemplo [dietas.txt] o [tool consultar_gasto].
(3) Si no hay datos y te preguntan algo de la política, di que no lo sabes y ofrece escalar
    a Administración.

Lo que el empleado te ha contado en esta conversación (su nombre, su nota de gasto) SÍ lo sabes: úsalo.
```

| Cláusula | Qué impide | Cómo se comprueba |
|---|---|---|
| **(1) «usa SOLO esos datos»** | Que mezcle el corpus con lo que el modelo «sabe» de su entrenamiento | Los importes de la respuesta coinciden literalmente con los del campo `datos` |
| **(2) «citando la fuente»** | Que una afirmación quede sin origen verificable | Toda respuesta con datos acaba en `[fichero]` o `[tool …]` |
| **(3) «di que no lo sabes»** | Que rellene el hueco cuando no hay nada | Las dos pruebas de abajo |

La cláusula (2) es la más barata y la más infravalorada: **obligar a citar hace que alucinar sea
incómodo**. El modelo no puede inventar un límite sin ponerle una fuente al lado, y la fuente
tiene que ser uno de los cuatro ficheros que acaba de recibir. Es el mismo truco que convierte
`datos` en auditable desde la web: respuesta arriba, origen debajo.

#### Caso A · nada que buscar

Una pregunta de política cuyo tema **no está** en el corpus ni en las palabras clave del router:

```json
{
    "respuesta": "Lo siento, no tengo información sobre la política de gastos de la empresa en cuanto a gimnasios. ¿Quieres que te lo consulte con la administración?",
    "ruta": "charla",
    "datos": "",
    "segundos": 12.1,
    "modelo": "llama3.1"
}
```

«Gimnasio» no aparece en `TEMAS_DOCS`, así que el router manda el mensaje a `charla` y `datos`
llega **vacío**. Se aplica la cláusula (3) y el modelo lo dice, con la salida prevista: escalar a
Administración. Un LLM sin este contrato habría contestado algo plausible sobre retribución
flexible, que es exactamente el fallo que no se puede permitir.

#### Caso B · con datos, pero datos que no responden

Este es el caso interesante, y hay que contarlo con honestidad porque **las dos primeras defensas
no actuaron**:

```json
{
    "respuesta": "Lo siento, no tengo información sobre la política de gastos de la empresa en cuanto a mascotas en viajes. ¿Quieres que te lo consulte con la administración?",
    "ruta": "rag",
    "datos": "[viajes.txt] VIAJES: Los viajes de mas de 1.000 EUR necesitan aprobacion previa del responsable.\n[viajes.txt] VIAJES: Trayectos de menos de 400 km: tren preferente sobre avion.\n[reembolsos.txt] REEMBOLSOS: Puedes pedir un anticipo si el viaje supera los 600 EUR de coste previsto.\n[viajes.txt] VIAJES: Vehiculo propio: 0,26 EUR por kilometro, mas peajes y parking con justificante.",
    "segundos": 16.8,
    "modelo": "llama3.1"
}
```

Lo que pasó, paso a paso:

1. La palabra **«viaje»** está en `TEMAS_DOCS`, así que el router mandó la pregunta al RAG. La
   primera defensa **no se activó**: para el router, esto parecía una consulta de política.
2. PGVector devolvió los cuatro vecinos más cercanos y **ninguno superó el umbral** de 0.72
   (0.643, 0.665, 0.665 y 0.709). La segunda defensa **tampoco filtró nada**: las cuatro reglas
   pasaron al prompt.
3. El modelo recibió cuatro reglas sobre dinero, kilómetros y trenes, y una pregunta sobre un
   perro. **Y dijo que no lo sabía.**

El fallo plausible aquí era obvio y tentador: coger «Vehículo propio: 0,26 EUR por kilómetro» y
construir un «puedes llevarlo en tu coche y cobrar el kilometraje», que suena razonable y es
**inventado**. No lo hizo, porque la cláusula (1) le prohíbe usar nada que no esté en `datos` y
ninguno de los cuatro fragmentos menciona mascotas.

> **La conclusión que hay que defender:** aquí quien evitó la alucinación **no fue el umbral de
> distancia, fue el contrato del prompt**. Son dos defensas distintas y presentarlas como una sola
> sería vender humo. El umbral protege de fragmentos *lejanos*; el prompt protege de fragmentos
> *cercanos pero irrelevantes*, que es el caso difícil y el más frecuente cuando el corpus es
> pequeño y homogéneo (ver el matiz de [§4.4](#44-las-cuatro-rutas--evidencia-3)).

#### Las tres capas, y cuál actúa en cada caso

| | Capa 1 · router | Capa 2 · umbral 0.72 | Capa 3 · prompt |
|---|---|---|---|
| Qué hace | No lleva al RAG lo que no parece política | Descarta fragmentos lejanos | Prohíbe usar nada fuera de `datos` y obliga a citar |
| Coste | 0 ms, sin LLM | una resta | 0, va en el *system* |
| Caso A (gimnasio) | **actúa** → `charla` | — | **actúa** → «no lo sé» |
| Caso B (perro) | no actúa | no filtra | **actúa** → «no lo sé» |
| Pregunta legítima | deja pasar | deja pasar | obliga a citar `[dietas.txt]` |

Ninguna de las tres basta sola. La capa 3 es la única que está siempre presente, y por eso es
donde se concentra la garantía; las otras dos abaratan el problema antes de que llegue al modelo.

#### Cómo reproducirlo

```bash
for m in "¿La empresa me paga el gimnasio?" "¿Puedo llevarme a mi perro de viaje?"; do
  curl -s -X POST http://localhost:8080/api/chat -H 'Content-Type: application/json' \
       -d "$(python3 -c "import json,sys;print(json.dumps({'hilo':'ev8','mensaje':sys.argv[1]}))" "$m")" \
  | python3 -m json.tool
done
```

Y la contraprueba que cierra el argumento: la **misma ruta** `rag` con una pregunta que el corpus
sí cubre («¿Cuánto puedo gastar en una cena?») responde con el límite exacto y cita
`[dietas.txt]`. Mismo modelo, mismo prompt, mismo camino en el grafo: lo único que cambia es si
los datos contienen o no la respuesta. Eso descarta que el agente sea simplemente evasivo.

#### La misma escena, en la traza

![La traza del caso B en LangFuse: el RAG recuperó, el modelo se abstuvo](capturas/langfuse-traza-alucinacion.png)

Es la traza del caso B (`user: ev8-limpio`), y confirma el relato paso por paso sin tener que
creerse nada:

- El árbol tiene **`rag` → `pgvector`**: la recuperación **sí ocurrió**, no es que el sistema se
  saltara el RAG. Tardó `0,12 s`.
- El panel de la derecha muestra el *prompt* tal y como lo recibió el modelo: `System`, y después
  los mensajes de la ventana. Ahí se ve el turno anterior (el del gimnasio) y, debajo, el `User`
  con «¿Puedo llevarme a mi perro de viaje?». El modelo tenía delante los cuatro fragmentos y aun
  así se abstuvo.
- `responder` se llevó `15,80 s` de los `16,56 s`: abstenerse **cuesta lo mismo** que responder.
  La defensa no es un atajo barato, es una decisión del modelo guiada por el prompt.

> El JSON de `/api/chat` ya basta como evidencia escrita —trae la respuesta y el `datos` que la
> justifica—, pero esta captura añade lo único que el JSON no puede enseñar: que el contenido
> recuperado llegó de verdad hasta el LLM.

### 4.10 Dos modelos en el mismo hilo · evidencia 9

La comprobación que demuestra el desplegable de [§2.5](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)
no es «funciona Gemini»: es que **los dos modelos comparten la misma memoria**. En la web, en una
sola conversación: elige `gemini-3.5-flash-lite`, pregunta por la nota de gastos, cambia el
desplegable a `llama3.1` y pregunta por el nombre.

El desplegable con las dos opciones que ofrece el portátil, y el resultado de elegir Gemini:

| | |
|---|---|
| ![Desplegable de modelos](capturas/web-selector-modelo.png) | ![Respuesta de Gemini](capturas/web-gemini-respuesta.png) |

La cabecera además confirma a qué servidor MCP está hablando (`Conectado · MCP en
http://localhost:8000`), que es el otro dato que cambia al desplegar.

Lo mismo por consola, que es lo que deja evidencia copiable:

```bash
H=prueba-modelos
curl -s -X POST http://localhost:8080/api/chat -H 'Content-Type: application/json' \
  -d "{\"hilo\":\"$H\",\"mensaje\":\"Hola, soy Ana. ¿Cómo va mi nota de gastos 1234?\",\"modelo\":\"gemini-3.5-flash-lite\"}"

curl -s -X POST http://localhost:8080/api/chat -H 'Content-Type: application/json' \
  -d "{\"hilo\":\"$H\",\"mensaje\":\"¿Cómo me llamo y cuánto era esa nota?\",\"modelo\":\"llama3.1\"}"
```

Salida real de esa tanda:

| Turno | Modelo | Ruta | Segundos | Respuesta |
|---|---|---|---:|---|
| 1 | `gemini-3.5-flash-lite` | `gasto` | 19,4 | «¡Hola Ana! Tu nota de gastos 1234 ya ha sido aprobada por Marta Ruiz por un importe de 342,50 €, y el pago está programado para el día 30 de este mes [tool consultar_gasto].» |
| 2 | `llama3.1` | `charla` | 31,1 | «Eres Ana y tu nota de gastos 1234 era por un importe de 342,50 € [tool consultar\_gasto].» |

**El segundo turno lo responde Ollama y sabe lo que contestó Gemini.** La memoria está en el
checkpointer de Neon, no en el cliente del modelo: cambiar de proveedor a mitad de conversación no
pierde nada. Es el argumento de [§2.9](#29-cómo-se-recuerda-cada-hilo-paso-a-paso) llevado al
extremo.

Dos cosas más que mirar en la misma tanda:

- **Gemini respeta el contrato anti-alucinación igual que los otros dos.** Con «¿Puedo llevarme a
  mi perro de viaje?» (la pregunta de [§4.9](#49-lo-que-el-agente-no-sabe--evidencia-8), que
  **sí** pasa el umbral de 0,72) contesta: *«Lo que me preguntas no aparece en la política actual,
  así que no lo sé. ¿Quieres que escale tu consulta a Administración?»*. La garantía está en el
  *system prompt*, no en el modelo.
- **El tiempo es el que delata dónde corre cada uno.** En caliente, Gemini responde en **2-3 s**
  contra los **30 s** de llama3.1 en el portátil. Es la misma diferencia que se ve al pasar a
  Azure ([§5.5](#55-comprobar-que-funciona)), pero sin gastar créditos.

Y la validación del servidor, que es la parte de seguridad:

```bash
curl -s -X POST http://localhost:8080/api/chat -H 'Content-Type: application/json' \
  -d '{"hilo":"x","mensaje":"hola","modelo":"gpt-4o"}'
# {"detail":"Ese modelo no esta disponible en este entorno"}   (HTTP 400)
```

### 4.11 Calidad y CI · evidencia 10

```bash
cd agente && .venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/python -m pytest -v
cd ../mcp  && .venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/python -m pytest -v
```

**40 + 8 = 48 tests** en verde sin LLM, sin base de datos y sin red.

#### Verde en local no es verde en la CI

Esos comandos usan el `.venv` del portátil, que tiene **todo** instalado. La CI no: arranca de cero
e instala [`requirements-ci.txt`](../agente/requirements-ci.txt), una lista recortada a propósito
**sin `torch` ni `sentence-transformers`**, porque los tests usan un LLM falso y memoria en RAM y
esos dos paquetes pesan unos 800 MB: tardarían más que todo lo demás junto.

El recorte tiene un precio, y se pagó al añadir `test_web.py`. Los seis tests nuevos importan
`web.py` para probar dos funciones puras, `web.py` importa FastAPI al cargarse, y FastAPI no
estaba en la lista recortada. En local pasaban los 48; en GitHub,
`ModuleNotFoundError: No module named 'fastapi'`.

El arreglo es una línea —`fastapi>=0.115`, con el motivo escrito al lado— pero lo que merece
quedarse es **cómo comprobarlo sin empujar**:

```bash
uv venv -p 3.12 /tmp/ci-limpio
VIRTUAL_ENV=/tmp/ci-limpio uv pip install -r requirements-ci.txt
/tmp/ci-limpio/bin/ruff check . && /tmp/ci-limpio/bin/ruff format --check . \
  && /tmp/ci-limpio/bin/python -m pytest -q
```

Un entorno limpio con **exactamente** lo que instala la CI, y los mismos tres comandos de
[`ci.yml`](../.github/workflows/ci.yml). Tarda medio minuto, y evita el ciclo de empujar, esperar,
ver el aspa y volver a empezar.

> El fallo gemelo es el contrario y ya pasó antes: `ruff format --check` rojo en la CI por una
> función que en local nunca se había formateado. Los dos tienen la misma raíz —el portátil no es
> la CI— y la misma cura.

### 4.12 Health checks · evidencia 11

```bash
curl http://localhost:8000/salud    # MCP
curl http://localhost:8080/salud    # chatbot: confirma modelo y MCP_URL en uso
```

El segundo devuelve el modelo por defecto, el `MCP_URL` en uso y **la lista que rellena el
desplegable**:

```json
{"estado":"ok","cloud":"local","modelo":"llama3.1","mcp":"http://localhost:8000",
 "modelos":[{"id":"llama3.1","proveedor":"Ollama","donde":"local"},
            {"id":"gemini-3.5-flash-lite","proveedor":"Google AI","donde":"nube"}]}
```

`cloud` es el dato que, en un despliegue, dice **de un vistazo dónde se cree el contenedor que
está**: si una app desplegada en AWS responde `"cloud":"local"`, es que la variable no llegó y el
desplegable estará ofreciendo modelos que allí no existen.

La misma imagen cambia de cerebro solo con el entorno, y la página se entera preguntando.

### 4.13 Atajo: evidencia en crudo

Para pegar una salida al documento en vez de una captura:

```bash
curl -s -X POST http://localhost:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"hilo":"memoria","mensaje":"¿Cómo va mi nota de gastos 1234?"}' | python3 -m json.tool
```

Devuelve en un solo JSON la `respuesta`, la `ruta` elegida, los `datos` usados como fuente, los
`segundos`, el `modelo` y el enlace a la `traza`.

---

## 5. Despliegue en Azure, paso a paso

Esta sección cubre el camino completo desde **no tener cuenta** hasta tener el chatbot servido por
HTTPS. La arquitectura resultante está explicada en
[§2.7](#27-el-mismo-grafo-en-las-dos-nubes); aquí se trata de ejecutarla.

> **Léete antes [§5.2](#52-el-obstáculo-real-la-cuota-de-azure-openai).** Hay un requisito que
> puede bloquear todo el despliegue y que conviene comprobar **antes** de invertir tiempo.

### 5.1 Crear la cuenta gratuita

La cuenta gratuita de Azure incluye, según las condiciones publicadas por Microsoft:

| | |
|---|---|
| **Crédito** | 200 USD para gastar en servicios de Azure |
| **Plazo** | **30 días** desde el alta |
| **Servicios gratis** | Un conjunto siempre gratuito, más otro gratis durante 12 meses para clientes nuevos |
| **Límite** | Una sola cuenta con crédito por cliente nuevo |

Para darte de alta en <https://azure.microsoft.com/free> hacen falta tres cosas:

1. Una **cuenta Microsoft o de GitHub**.
2. Un **número de teléfono**, para el SMS de verificación.
3. Una **tarjeta de crédito o débito no prepago**. Se usa solo para verificar identidad: Azure
   hace una **retención de 1 USD** que se libera después. Mientras estés en la cuenta gratuita no
   se cobra nada: al agotarse el crédito o cumplirse los 30 días, los servicios se detienen salvo
   que pases tú mismo a *Pago por uso*.

El campo **País/Región** debe coincidir con la dirección de facturación de la tarjeta y **no se
puede cambiar después**.

> **El reloj de los 30 días empieza al crear la cuenta, no al desplegar.** Crea la cuenta cuando
> vayas a trabajar con ella, no semanas antes, o llegarás a la defensa con el crédito caducado.
> Anota la fecha de alta: es la fecha límite real del proyecto.

Al terminar el alta tendrás una suscripción llamada **Azure subscription 1** (oferta *Free Trial*).
Ese nombre de oferta es justo lo que importa en el apartado siguiente.

### 5.2 El obstáculo real: la cuota de Azure OpenAI

Este proyecto necesita desplegar el modelo **`gpt-4.1-mini`** en modo `GlobalStandard`
([`desplegar.sh`](../azure/desplegar.sh), paso 3). Y aquí está el problema que hay que conocer de
antemano:

> **En una suscripción de tipo *Free Trial*, la cuota de los modelos de Azure OpenAI suele ser de
> 0 tokens por minuto.** No es un error de configuración ni algo que se arregle con permisos: la
> tabla de cuotas de Microsoft marca estos modelos como no disponibles para esa oferta.

Dicho claro: **la cuenta gratuita permite crear el recurso de Azure OpenAI, pero puede no dejarte
desplegar el modelo dentro**. Si eso ocurre, `desplegar.sh` fallará en el paso 3.

**Compruébalo antes de nada**, en cuanto tengas la CLI instalada ([§5.3](#53-instalar-la-azure-cli)):

```bash
# 1. ¿Qué tipo de suscripción tengo?
az account show --query "{nombre:name, oferta:subscriptionPolicies.quotaId}" -o table
#    MSDN_2014-09-01 / FreeTrial_2014-09-01  -> cuota probablemente a 0
#    PayAsYouGo_2014-09-01                   -> cuota normal

# 2. ¿Cuánta cuota tengo del modelo que necesito, en la región del script?
az cognitiveservices usage list -l swedencentral \
  --query "[?contains(name.value,'GlobalStandard') && contains(name.value,'gpt-4.1')].{modelo:name.value, usado:currentValue, limite:limit}" -o table
```

Si la columna `limite` sale **0**, tienes tres salidas, en orden de preferencia:

| Opción | Qué implica |
|---|---|
| **Pasar a Pago por uso** | La conversión es gratuita y **conserva el crédito de 200 USD**; lo que quita es el límite de gasto, así que a partir de ahí sí puedes incurrir en coste real. Tarda un rato en propagarse (a veces horas) antes de que aparezca la cuota |
| **Pedir cuota** | Formulario oficial de Azure OpenAI. Puede denegarse si la oferta de la suscripción no es elegible |
| **Documentar el bloqueo** | Desplegar todo lo demás y dejar el modelo en local. Ver [§5.8](#58-si-la-cuota-bloquea-el-despliegue) |

> **Esto no es un fallo del proyecto, y conviene decirlo así en la defensa.** Es una restricción
> comercial de la capa gratuita de un proveedor. De hecho ilustra por qué el diseño mantiene el
> LLM detrás de `config.crear_llm()`: el único componente que depende de una cuota ajena está
> aislado en una función de ocho líneas.

### 5.3 Instalar la Azure CLI

El despliegue es todo `az`. Hay dos caminos:

**a) Instalarla en tu máquina (recomendado).** El repositorio y el `.env` ya están aquí, así que
los scripts funcionan sin copiar nada:

```bash
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash   # Debian/Ubuntu/WSL
az version
az login                 # abre el navegador; en WSL, copia la URL que imprime
az account show -o table # confirma suscripción y tenant
```

**b) Azure Cloud Shell**, desde el icono `>_` del portal. No hay que instalar nada y `az` viene
listo, pero tendrías que clonar el repositorio allí **y volver a crear el `.env`**, porque no se
sube nunca. Útil si no puedes instalar software; incómodo para este proyecto.

> Si `az login` se queda colgado en WSL, usa `az login --use-device-code`: imprime un código que
> pegas en <https://microsoft.com/devicelogin> desde cualquier navegador.

### 5.4 Desplegar: un solo comando

Desde la **raíz del repositorio**, con el `.env` relleno:

```bash
bash azure/desplegar.sh
```

El script es idempotente —se puede relanzar— y hace ocho pasos:

| Paso | Qué crea | Notas |
|---|---|---|
| 1 | Extensión `containerapp` y registro de proveedores | Solo la primera vez; tarda |
| 2 | Grupo de recursos `rg-tienda-final` | Región `swedencentral` |
| 3 | **Azure OpenAI** + despliegue de `gpt-4.1-mini` | Tope de **50.000 tokens/min**: límite de gasto natural. **Es el paso que puede fallar** |
| 4 | **Registro de imágenes** (ACR Basic) y *build en la nube* | **No necesitas Docker**. La imagen del agente tarda varios minutos: lleva torch |
| 5 | Entorno de Container Apps | La «red» compartida por las dos apps |
| 6 | `mcp-tienda`, ingress **interno** | Desde internet no existe; el chatbot la llama por `http://mcp-tienda` |
| 7 | `chatbot-tienda`, ingress **externo** | HTTPS público. Las claves van como **secretos de la app**, nunca en la imagen |
| 8 | Imprime la URL | — |

Tres detalles que conviene saber antes de lanzarlo:

- **Las dos apps escalan a cero** (`--min-replicas 0`). Sin visitas no hay contenedor encendido y
  no se consume nada; a cambio, la primera visita tarda **cerca de un minuto** en despertarlas.
- **Los nombres son estables por cuenta**: el script calcula un sufijo a partir del id de
  suscripción, así que relanzarlo reutiliza los recursos en vez de duplicarlos.
- **Neon y LangFuse no cambian**. Son los mismos servicios que en local: el despliegue solo mueve
  el cómputo, no los datos.

### 5.5 Comprobar que funciona

```bash
URL="https://$(az containerapp show -n chatbot-tienda -g rg-tienda-final \
     --query properties.configuration.ingress.fqdn -o tsv)"
curl "$URL/salud"
```

La respuesta es la evidencia más limpia del cambio de entorno, porque el **mismo endpoint** que
en local devuelve ahora otra cosa:

| | En local | En Azure |
|---|---|---|
| `cloud` | `local` | `azure` |
| `modelo` | `llama3.1` | `gpt-4.1-mini` |
| `mcp` | `http://localhost:8000` | `http://mcp-tienda` |
| `modelos` | `llama3.1` + `gemini-3.5-flash-lite` | `gpt-4.1-mini` + `gemini-3.5-flash-lite` |

**La misma imagen, distinto cerebro, y ni una línea de código diferente**: lo único que cambió son
las variables de entorno de la Container App. Es el argumento central de
[§2.7](#27-el-mismo-grafo-en-las-dos-nubes), y ahora se demuestra con un `curl`.

Después, repite en la web pública la batería de [§4](#4-batería-de-comprobaciones--evidencias-para-la-memoria).
Dos cosas que mirar con atención:

- **Los tiempos se desploman.** Con `gpt-4.1-mini` el nodo `responder` pasa de decenas de segundos
  a unos pocos. Compara la misma pregunta en las trazas de LangFuse: es el mismo árbol, con otra
  escala de tiempo.
- **La memoria sobrevive al cambio de máquina.** Si usas el mismo `thread_id` que en local, la
  conversación continúa: el estado estaba en Neon, no en el portátil. Es la prueba más vistosa de
  toda la sección.

### 5.6 Despliegue continuo con GitHub Actions

Una sola vez, después de `desplegar.sh`:

```bash
REPO=jlmartinez1981/thepower-ai-engineer-final-project bash azure/conectar_github.sh
```

Imprime tres valores que hay que guardar como **Secrets** del repositorio (*Settings → Secrets and
variables → Actions*): `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` y `AZURE_SUBSCRIPTION_ID`.

La idea era: **push → CI verde → `cd.yml` construye las imágenes con la etiqueta del commit →
actualiza las dos apps → comprueba `/salud`**, y si la CI sale roja la CD ni se ejecuta. Así
funcionó mientras hubo créditos; hoy el disparador automático está quitado, y el porqué está
justo abajo.

Lo que merece explicarse en la defensa es **por qué no hay ninguna contraseña de Azure en
GitHub**. El script configura **OIDC**: crea una identidad y le dice a Azure «fíate de los tokens
que GitHub firme para la rama `main` de *este* repositorio». Dos consecuencias:

- Los tres valores **no son credenciales**: sin la relación de confianza no sirven de nada.
- La identidad recibe el rol *Contributor* **solo sobre `rg-tienda-final`**, no sobre la cuenta.

#### Por qué este workflow está desactivado hoy

Los créditos de Azure del máster **caducan a los 30 días**, y con ellos la suscripción. Desde ese
momento `azure/login` falla en el primer paso y el workflow sale **en rojo en cada push**, aunque
el código esté perfecto: el commit `c48e820` pasó la CI en verde y la CD de Azure murió en el paso
de credenciales.

Un aspa roja que no significa nada es peor que no tener workflow, porque **enseña a ignorar el
aspa**: el día que se rompa algo de verdad, nadie va a mirar. Así que a `cd.yml` se le ha quitado
el disparador automático. Las cuatro líneas de `workflow_run` siguen ahí, comentadas:

```yaml
on:
  # workflow_run:
  #   workflows: [CI]
  #   types: [completed]
  #   branches: [main]
  workflow_dispatch: # unica forma de lanzarlo: el boton "Run workflow"
```

**No se ha borrado ni un paso.** El fichero se queda entero por dos razones: es la evidencia de
esta sección, y el día que haya una suscripción con créditos vuelve a funcionar tal cual —
descomentar esas cuatro líneas es todo lo que hace falta. Mientras tanto sigue lanzable a mano
desde *Actions → CD → Run workflow*, que es como se comprobó que funcionaba.

El despliegue vivo del proyecto es **AWS** ([§6.6](#66-despliegue-continuo-con-github-actions)),
que no depende de créditos que caducan: Gemini tiene capa gratuita y la cuenta de AWS es propia.

### 5.7 Costes y apagado

| Recurso | Coste |
|---|---|
| Container Apps (escalan a cero) | Céntimos por hora de uso real |
| Azure OpenAI `gpt-4.1-mini` | Céntimos por cientos de preguntas |
| **Registro de imágenes (ACR Basic)** | **El único coste fijo**: unos pocos euros al mes, se pague o no se use |

Por eso el apagado no es opcional cuando termine la evaluación:

```bash
bash azure/apagar.sh
```

Borra el grupo de recursos entero y **comprueba que no queda nada**: cuenta las Container Apps,
los registros y los recursos de Azure OpenAI que siguen vivos en la cuenta. El entorno de
Container Apps tarda 20-30 minutos en desaparecer; el script espera e informa del progreso.

Neon y LangFuse siguen en sus capas gratuitas: no hay que tocarlos.

### 5.8 Si la cuota bloquea el despliegue

Si `desplegar.sh` falla en el paso 3 y no puedes o no quieres pasar a Pago por uso, **el proyecto
sigue siendo defendible**. Lo que hay que hacer es documentarlo, no disimularlo:

1. **Captura el error y la salida de los dos comandos de [§5.2](#52-el-obstáculo-real-la-cuota-de-azure-openai)**.
   Una cuota a 0 con el tipo de oferta al lado es una evidencia tan válida como un despliegue
   correcto: demuestra que sabes dónde está el límite y por qué.
2. **Despliega el resto.** El servidor MCP, el registro, el entorno y las dos Container Apps se
   crean igual; lo único que no arranca es el modelo. Eso ya prueba la contenerización, el ingress
   interno y la CI/CD.
3. **Despliega con Gemini en vez de Azure OpenAI.** Es la salida limpia, y no requiere cambiar
   nada: `desplegar.sh` manda `GEMINI_API_KEY` a la Container App como secreto, así que la web
   pública arranca con `gemini-3.5-flash-lite` en el desplegable
   ([§2.5](#25-tres-cerebros-un-grafo-elegir-el-modelo-desde-la-web)). Se pierde `gpt-4.1-mini`,
   pero **el despliegue sigue siendo un despliegue completo en la nube**, con su modelo en la nube,
   su ingress interno y su CI/CD. El desplegable se queda con una sola opción en lugar de dos.
4. **O enseña la demo en local.** Con Ollama todo funciona, y la memoria y las trazas van contra
   los mismos Neon y LangFuse que usaría la versión en la nube.

El argumento que cierra la sección: **la dependencia del proveedor está acotada a una función**.
Cambiar de LLM es `config.crear_llm()` y una variable de entorno; ni el grafo, ni el router, ni el
RAG, ni el MCP se enteran. Y desde que el modelo se elige en la web, ni siquiera hace falta
redesplegar para demostrarlo.

---

## 6. Despliegue en AWS, paso a paso

Azure es el destino de la entrega ([§5](#5-despliegue-en-azure-paso-a-paso)). AWS está preparado
como **segundo destino**, y existe por dos razones: los créditos de Azure caducan a los 30 días, y
la cuota de Azure OpenAI puede no concederse nunca ([§5.2](#52-el-obstáculo-real-la-cuota-de-azure-openai)).
Con `CLOUD=aws` el agente funciona con **Gemini** y su capa gratuita, sin depender de ninguno de
los dos.

### 6.1 Los cinco scripts, y en qué orden se ejecutan

Todo el trato con AWS está en cinco scripts dentro de `aws/`. No son intercambiables: cada uno
da por hecho lo que ha dejado hecho el anterior. El orden de la primera vez es este, y solo
hay que recorrerlo entero **una vez**.

| # | Script | Cuándo | Qué hace | Cuesta dinero |
|---|---|---|---|---|
| 1 | `aws/acceso.sh` | Antes de nada, y cada día | Abre sesión y **comprueba** perfil, identidad, cuenta y permisos | No |
| 2 | `aws/desplegar.sh` | Una vez, y tras cualquier cambio a mano | **Crea** la infraestructura y sube la aplicación | Sí, desde que arranca |
| 3 | `aws/conectar_github.sh` | Una vez, cuando ya hay algo desplegado | Da permiso a GitHub Actions para desplegar solo | No |
| 4 | `aws/apagar.sh` | Al terminar la sesión / al volver | **Para** y **rearranca** sin borrar nada | Para el gasto |
| 5 | `aws/limpiar.sh` | Al final del proyecto | **Borra** todo lo creado | Lo corta del todo |

**1. `aws/acceso.sh` — ¿estoy donde creo que estoy?**
No crea nada; solo mira. Hace `aws login` si la sesión ha caducado, enseña a qué cuenta apunta
el perfil, y **compara el número de cuenta con `AWS_ACCOUNT_ID` del `.env`**. Si no coinciden
sale con error. Es la red de seguridad de todo lo demás: el resto de scripts crean y borran
cosas, y un perfil equivocado las crearía en la cuenta de otro. Detalle en
[§6.2](#62-la-cuenta-y-el-acceso).

**2. `aws/desplegar.sh` — de cero a una URL.**
Es el script largo: diez pasos que van del registro de imágenes al servicio corriendo
([§6.4](#64-desplegar)). Es **idempotente**: relanzarlo no duplica nada, reconstruye las
imágenes, actualiza el secreto y registra una revisión nueva de la tarea. Es también la forma
de desplegar a mano un cambio mientras el CD no esté conectado.

**3. `aws/conectar_github.sh` — para no volver a ejecutar el 2.**
Este es el único que no toca la aplicación: crea el proveedor OIDC y el rol que GitHub Actions
asume para desplegar sin guardar ninguna clave, e imprime el *secret* y las dos variables que
hay que pegar en GitHub ([§6.6](#66-despliegue-continuo-con-github-actions)). **Va después del
2, no antes**, porque el rol se escribe con permisos sobre recursos concretos —esos dos
repositorios de ECR, ese servicio— que aún no existen si no se ha desplegado.

**4. `aws/apagar.sh` — el interruptor.**
Sin argumento para, con `1` vuelve a arrancar. No borra nada, y la URL cambia cada vez
([§6.7](#67-parar-rearrancar-y-borrar)).

**5. `aws/limpiar.sh` — el punto final.**
Borra en orden de dependencias y pide escribir el nombre del proyecto antes. Después de esto,
volver a tener la aplicación en pie significa volver al paso 2.

> **Los tres primeros se ejecutan una vez; luego la rutina es corta.** Con el CD ya conectado,
> el día a día es `git push` y nada más. Y si se ha apagado para no gastar:
> `bash aws/acceso.sh` para recuperar la sesión y `bash aws/apagar.sh 1` para levantarlo.

### 6.2 La cuenta y el acceso

El proyecto es **`thepower-final-project`**, una cuenta propia y vacía. El acceso va por SSO, no
por claves: `aws login` abre el navegador y deja credenciales temporales en el perfil.

```bash
bash aws/acceso.sh            # entra si hace falta, y comprueba
bash aws/acceso.sh --forzar   # vuelve a entrar aunque la sesión siga viva
```

[`aws/acceso.sh`](../aws/acceso.sh) envuelve los dos comandos de siempre —`aws login` y
`aws sts get-caller-identity`— y añade lo que de verdad evita disgustos: lee el `.env`, dice a qué
cuenta apunta el perfil **antes** de entrar, solo pide credenciales si la sesión está caducada,
compara la identidad con `AWS_ACCOUNT_ID` y **sale con error si no coincide**. Después comprueba
los seis permisos que necesita el despliegue y cuenta lo que ya hay en la cuenta. Todo de solo
lectura: no crea nada.

Su salida en la cuenta del proyecto, recién creada:

```
== 5. Veredicto
   OK · cuenta 537239093644, la del .env · region eu-north-1
== 6. Permisos que necesita el despliegue (solo lectura, no se crea nada)
   ECR                      OK
   ECS                      OK
   Secrets Manager          OK
   CloudWatch Logs          OK
   EC2 (red)                OK
   IAM (roles)              OK
== 7. Que hay ya en la cuenta
   repositorios ECR : 0
   clusters ECS     : 0
   secretos         : 0
   VPC por defecto  : vpc-01fb6b300ebdea06f
```

Por debajo hace esto, que es lo que hay que saber explicar:

![Acceso por SSO con aws login](capturas/aws-login.png)

Al reutilizar el perfil `thepower` para el proyecto nuevo, la CLI avisa de que ya apuntaba a otra
cuenta y pide confirmación. Es exactamente lo que debe pasar, y conviene verlo: **el mismo perfil
puede apuntar a cuentas distintas**, así que la identidad hay que comprobarla, no suponerla.

![Identidad confirmada y proyecto activo](capturas/aws-identidad.png)

El `Account` que devuelve es el que se guarda en `AWS_ACCOUNT_ID`, y los scripts lo usan como
**guardia**: si la identidad de la sesión no coincide con el `.env`, se paran antes de crear nada.
Es la protección que Azure daba gratis con el grupo de recursos y que aquí hay que escribir.

![El proyecto en la consola de AWS](capturas/aws-proyecto.png)

Permisos comprobados en la cuenta (todos con el rol `AccountFullAccessRole`): ECR, ECS, Secrets
Manager, CloudWatch Logs, EC2 e IAM. La cuenta trae una **VPC por defecto** con tres subredes
públicas, así que —a diferencia de la práctica de la S16— no hace falta crear red.

### 6.3 Qué cambia respecto a Azure, y por qué

| | Azure | AWS |
|---|---|---|
| Construir la imagen | `az acr build`, **en la nube** | `docker build` + `docker push`, **en tu máquina** |
| Las dos piezas | Dos Container Apps; el MCP con *ingress* interno | **Una sola tarea con dos contenedores**: comparten red, el chatbot llama al MCP por `localhost` |
| Puerto del MCP | 8000 | **8001** — en una tarea los contenedores comparten puertos y el 8000 ya es del chatbot |
| Exposición | HTTPS público con certificado y dominio | IP pública de la tarea, puerto 8000, **HTTP sin certificado** |
| Secretos | Secretos de la Container App | **Secrets Manager**: un secreto con un JSON y cuatro referencias |
| Sin uso | `--min-replicas 0`: **escala a cero** | Fargate **cobra por segundo** mientras la tarea viva |
| Modelo | `gpt-4.1-mini` + Gemini | **solo Gemini** (`CLOUD=aws`) |

Las dos filas que de verdad importan en la defensa son las dos últimas.

**No hay escalado a cero.** Es la pérdida real al cambiar de nube. Container Apps apaga el
contenedor cuando nadie entra y la primera visita lo despierta en ~1 minuto; Fargate no hace eso.
La alternativa sería Lambda, pero la imagen del agente lleva `torch` y el modelo de embeddings, y
eso no encaja en los límites de Lambda. Por eso hay un [`aws/apagar.sh`](../aws/apagar.sh)
separado: es el escalado a cero a mano.

**Y no hay balanceador, a propósito.** Un ALB son unos 18 €/mes **fijos**, más que todo lo demás
junto. La tarea recibe IP pública directa y el grupo de seguridad abre el puerto 8000. Se pagan
dos precios por ahorrarse el balanceador:

- **No hay HTTPS.** Un certificado necesita un dominio y algo donde terminarlo, y eso es el ALB.
  En Azure, Container Apps da dominio y certificado hechos.
- **La IP cambia en cada arranque.** No es una dirección estable: es la de *esta* ejecución de la
  tarea. Cada `apagar.sh 1` da una nueva.

Quién puede entrar lo decide `AWS_ACCESO` en el `.env`:

| Valor | Origen permitido | Para qué |
|---|---|---|
| `publico` *(por defecto)* | `0.0.0.0/0` | Que el tribunal pueda abrir la URL desde donde sea |
| `mi-ip` | tu `/32` | Mientras se prueba, o si se va a dejar encendido |

También se puede forzar sin tocar el `.env`: `ACCESO=mi-ip bash aws/desplegar.sh`.

> **Qué implica el acceso público, dicho claro.** Cualquiera con la IP puede usar el chatbot, y
> con él **tu cuota gratuita de Gemini y tu base de Neon**. Para una demo de unos días es
> asumible, y es lo que se quiere para que la entrega se pueda abrir sin pedir permiso; pero es
> una razón más para ejecutar `aws/apagar.sh` en cuanto la evaluación termine. El script lo avisa
> por pantalla cada vez que abre el puerto a `0.0.0.0/0`.

### 6.4 Desplegar

Con `bash aws/acceso.sh` en verde y el `.env` relleno:

```bash
bash aws/desplegar.sh
```

Los diez pasos, en orden:

1. **Comprueba la identidad** contra `AWS_ACCOUNT_ID`. Si no coincide, para.
2. Crea los dos **repositorios de ECR** (`gastos-jlmartinez-chatbot` y `-mcp`).
3. **Construye y sube las dos imágenes.** La del agente lleva `torch` y el modelo de embeddings:
   la primera vez tarda, y pesa.
4. Guarda las cuatro claves en **Secrets Manager**, leyéndolas del `.env`. **No hay que crear
   nada a mano en la consola de AWS**: el script hace `create-secret` la primera vez y
   `put-secret-value` las siguientes, así que relanzarlo actualiza los valores.

   Van las **cuatro que son secretas** —`DATABASE_URL`, `LANGFUSE_PUBLIC_KEY`,
   `LANGFUSE_SECRET_KEY` y `GEMINI_API_KEY`— en **un único secreto con un JSON dentro**. ECS sabe
   extraer una clave concreta de ese JSON con la sintaxis `arn:…:DATABASE_URL::`, así que un solo
   secreto cubre las cuatro.

   Las que **no** son secretas —`CLOUD`, `MCP_URL`, `LANGFUSE_HOST`, `GEMINI_MODEL`, `PORT`,
   `MCP_TRANSPORT`— van como `environment` normal de la definición de tarea, a la vista. Meter en
   Secrets Manager algo que no es secreto solo añade coste y ruido.

   Lo que importa de este reparto: **ninguna clave entra en la imagen ni en la definición de
   tarea**. Lo que se registra en ECS es el ARN del secreto, no su contenido, y quien lo lee es el
   rol de ejecución en el momento de arrancar el contenedor.
5. Crea el **grupo de logs** con 7 días de retención.
6. Crea el **rol de ejecución**: la política gestionada de ECS más un permiso a medida para leer
   *ese* secreto, no todos los de la cuenta.
7. Usa la **VPC por defecto** y crea un grupo de seguridad que deja entrar solo a tu IP. Revoca
   antes las reglas anteriores: si tu IP cambió, la de ayer deja de valer.
8. Crea el **cluster** y registra la **definición de tarea** con los dos contenedores.
9. Crea el **servicio** en Fargate con una tarea e IP pública.
10. Espera a que arranque, averigua la IP y la imprime.

#### Lo que costó que saliera: tres intentos

El despliegue no funcionó a la primera, y los tres fallos merecen estar aquí porque **ninguno fue
del código del proyecto**: los tres fueron de la capa de infraestructura, que es justo lo que no
se puede probar con tests.

| Intento | Murió en | Causa |
|---|---|---|
| 1 | Paso 1 | `aws: [ERROR]: Unknown options: -o, json` |
| 2 | Paso 7 | `Unknown parameter in tags[0]: "Key", must be one of: key, value` |
| 3 | Paso 8 | `Unable to assume the service linked role` |

**Los dos primeros son la trampa de copiar un script de Azure.** `aws/desplegar.sh` nació como
copia de [`azure/desplegar.sh`](../azure/desplegar.sh), y las dos CLI se parecen lo justo para
engañar:

- El formato de salida se pide con `-o json` en Azure y `--output json` en AWS. Trece ocurrencias,
  y todas sobraban porque la salida ya iba a `/dev/null`.
- Las etiquetas se escriben `--tags Key=...,Value=...` en ECR, IAM, EC2 y Secrets Manager… pero
  **ECS las quiere en minúscula**, `--tags key=...,value=...`. No es una errata del enunciado: es
  una inconsistencia real entre APIs de AWS.

**El tercero es de estreno.** `AWSServiceRoleForECS` es un rol que AWS se crea a sí mismo la
primera vez que una cuenta usa ECS. Existía —lo había generado el `create-cluster` de unos
segundos antes—, pero **IAM es eventualmente consistente** y `create-service` llegó antes de que
se hubiera propagado. El script ahora lo crea explícitamente al empezar el paso 7 y reintenta
`create-service` cinco veces con 15 s de espera; si agota los intentos, repite la llamada **sin
silenciar la salida**, para que aparezca el error de AWS en vez de un escueto código 254.

> **Lo que de verdad salvó la situación fue `set -euo pipefail`.** Los tres fallos abortaron en el
> comando exacto que falló, sin seguir adelante. Un script sin esa línea habría dejado medio
> despliegue montado en los tres casos, que es mucho peor que un fallo limpio: hay que averiguar
> qué llegó a crearse para poder borrarlo, y mientras tanto puede estar costando dinero. Después
> de cada intento bastó con comprobar qué existía ya y relanzar: el script es idempotente, así que
> reaprovechó las imágenes ya subidas en vez de reconstruirlas.

### 6.5 Comprobar

La URL del despliegue, la que imprime el paso 10:

```
http://13.49.227.72:8000
```

Esa dirección es **la de hoy**, no la del proyecto: cambia en cada despliegue y en cada arranque
de la tarea. Cómo recuperar la actual, en [§6.7](#67-parar-rearrancar-y-borrar).

Es **HTTP y no HTTPS**, y lleva una IP en vez de un nombre, por lo que explica
[§6.3](#63-qué-cambia-respecto-a-azure-y-por-qué): sin balanceador no hay dónde poner un
certificado. El navegador avisa con un «No es seguro» que **no es un fallo del despliegue**, es la
consecuencia de la decisión de coste. El acceso es **público** (`0.0.0.0/0`), así que la URL se
puede abrir desde cualquier sitio mientras la tarea esté encendida.

```bash
curl http://13.49.227.72:8000/salud
```

La respuesta es la evidencia más directa de que `CLOUD` hace lo que dice:

```json
{"estado":"ok","cloud":"aws","modelo":"gemini-3.5-flash-lite",
 "mcp":"http://localhost:8001",
 "modelos":[{"id":"gemini-3.5-flash-lite","proveedor":"Google AI","donde":"nube"}]}
```

**Un solo modelo en el desplegable**, aunque el `.env` que se usó para desplegar siga trayendo las
claves de Azure. Y `mcp` apuntando a `localhost:8001`: el servidor MCP está ahí, en el mismo sitio
que el chatbot, y desde internet no existe.

Y en el navegador, que es donde se ve todo junto:

![El asistente corriendo en AWS con Gemini](capturas/aws-web-gemini.png)

Cuatro cosas en una sola captura, y conviene señalarlas una a una en la defensa:

- La barra de direcciones dice **`13.53.136.56:8000`**: esto no es el portátil. Y no es la IP
  que aparece unas líneas más arriba, porque la captura se hizo en el primer despliegue y desde
  entonces ha habido otro. **Esa discrepancia no es un descuido: es exactamente lo que se cuenta
  en [§6.7](#67-parar-rearrancar-y-borrar)**, y verla por escrito vale más que la advertencia.
- La cabecera dice **`Conectado · MCP en http://localhost:8001`**: el servidor MCP viaja dentro de
  la misma tarea, en el puerto que se le asignó para no chocar con el chatbot.
- El desplegable tiene **una sola opción**, `gemini-3.5-flash-lite`. Es `CLOUD=aws` funcionando:
  el mismo `.env` que trae las claves de Azure, y aquí no aparece `gpt-4.1-mini`.
- Las dos respuestas enseñan **las dos rutas interesantes**: `precio · tool convertir_precio (MCP)`
  en 11,8 s —el servidor MCP respondiendo desde dentro del contenedor— y
  `RAG · política de gastos y viajes` en 9,1 s, citando `[dietas.txt]`. El RAG consulta PGVector en
  Neon desde Fargate, y la memoria del hilo también está ahí.

Y la misma pregunta, vista por dentro en LangFuse:

![La traza de la pregunta hecha contra AWS](capturas/aws-langfuse-traza.png)

Esta es la captura que amarra el despliegue, porque **la observabilidad no cambió al cambiar de
nube**: el proyecto de LangFuse se llama `thepower-final-project` y recibe las trazas igual desde
el portátil que desde Fargate. Lo que hay que leer en ella:

- **El árbol es el mismo grafo de siempre**: `agente-gastos` → `LangGraph` → `router` → `rag`
  (con su observación `pgvector` dentro) → `responder`. Ni una caja distinta por estar en AWS.
- **El nodo del LLM es `ChatGoogleGenerativeAI`.** Es la prueba definitiva de que en AWS responde
  Gemini: no hay que fiarse del desplegable, está en la traza.
- **Las etiquetas son `s20` y `gemini-3.5-flash-lite`.** Las pone `turno()` con
  `propagate_attributes`, y como el modelo ahora es un parámetro del turno, la etiqueta dice el
  que de verdad respondió. Se pueden filtrar las trazas por modelo.
- **El coste, 0,000223 USD** y 378 tokens. Gemini Flash-Lite con un *prompt* corto sale
  prácticamente gratis: mil preguntas no llegan a 25 céntimos.
- **El reparto de los 8,88 s es lo más interesante de todo**: el `router` tarda **0,00 s** (son
  reglas, no hay LLM), el LLM **0,55 s**, y el RAG **7,90 s**. Es decir, **el modelo no es el
  cuello de botella**: lo es la primera consulta vectorial, que carga el modelo de *embeddings* en
  memoria dentro del contenedor. Las siguientes bajan a décimas. Si hubiera que optimizar algo,
  sería eso, no el LLM — y eso solo se sabe porque está instrumentado.

Después, la batería de [§4](#4-batería-de-comprobaciones--evidencias-para-la-memoria) completa.
La memoria sigue en Neon, así que **un hilo empezado en local continúa en AWS** si se usa el mismo
`thread_id`.

#### Qué mirar en la consola de AWS, y qué capturar

Siete piezas, una por servicio. Cada una se puede ver en la consola o por CLI; la CLI es más
rápida para comprobar y la consola queda mejor en la memoria.

| # | Pieza | Qué demuestra | Dónde |
|---|---|---|---|
| 1 | **ECR** · 2 repositorios con una imagen cada uno | Las imágenes se construyeron y subieron | *Elastic Container Registry → Repositories* |
| 2 | **ECS** · el servicio con `1/1` tareas en marcha | Fargate ejecutando el proyecto | *ECS → Clusters → `gastos-jlmartinez`* |
| 3 | **La tarea**, con sus **dos contenedores** y el chatbot en `HEALTHY` | Los dos procesos en una sola tarea, y el `healthCheck` pasando | *ECS → Clusters → Tasks → la tarea* |
| 4 | **La definición de tarea**, pestaña *Containers* | Los secretos aparecen como **referencias al ARN**, no como valores | *ECS → Task definitions → `gastos-jlmartinez-tarea`* |
| 5 | **Secrets Manager** · el secreto, **sin revelar el valor** | Las claves fuera de la imagen y fuera del repositorio | *Secrets Manager → Secrets* |
| 6 | **CloudWatch Logs** · los dos flujos, `chatbot/…` y `mcp/…` | Logging separado por contenedor | *CloudWatch → Log groups → `/gastos/gastos-jlmartinez`* |
| 7 | **EC2 → Security Groups** · la regla de entrada | Un único puerto abierto, el 8000: ni el MCP ni nada más asoman | *EC2 → Security Groups → `gastos-jlmartinez`* |

Las tres primeras, del despliegue real:

![Los dos repositorios en ECR](capturas/aws-ecr-repositorios.png)

Una imagen por pieza, con su URI completo `537239093644.dkr.ecr.eu-north-1.amazonaws.com/…`. Ese
URI es lo que lleva dentro la definición de tarea, y lo que cambia la CD en cada despliegue.

![El cluster de ECS con el servicio en marcha](capturas/aws-cluster-ecs.png)

Un cluster, **un servicio, una tarea en ejecución y `0 EC2`**. El cero es el dato: Fargate no
gestiona máquinas, no hay instancias que parchear ni que dimensionar.

![El secreto en Secrets Manager](capturas/aws-secreto.png)

`gastos-jlmartinez/claves`: **un solo secreto para las cuatro claves**. La columna *Hora de la
última recuperación* demuestra que alguien lo leyó —el rol de ejecución, al arrancar el
contenedor— sin que su valor aparezca por ningún lado. Es la captura correcta: el secreto
*existe* y *se usa*, y su contenido no sale.

> **No captures nunca** el botón *Retrieve secret value* pulsado, ni una terminal donde se vea el
> `.env`, ni la salida de `aws secretsmanager get-secret-value`. Si pasa por error, borra la
> captura **y rota las claves**. La evidencia que vale es que el secreto *existe* y que la
> definición de tarea lo *referencia*; su contenido no aporta nada.

Lo mismo por CLI, que es lo que conviene tener a mano durante la defensa:

```bash
P="--profile thepower --region eu-north-1"; N=gastos-jlmartinez

# 1 · las dos imagenes en ECR
aws $P ecr describe-repositories --query 'repositories[].repositoryUri' --output table

# 2 · el servicio: deseadas, en marcha y que revision usa
aws $P ecs describe-services --cluster $N --services $N-api \
  --query 'services[0].{deseadas:desiredCount,enMarcha:runningCount,revision:taskDefinition}'

# 3 · la tarea: los dos contenedores y la salud del chatbot
T=$(aws $P ecs list-tasks --cluster $N --service-name $N-api --query 'taskArns[0]' --output text)
aws $P ecs describe-tasks --cluster $N --tasks $T \
  --query 'tasks[0].{salud:healthStatus,estado:lastStatus,contenedores:containers[].{n:name,s:lastStatus,h:healthStatus}}'

# 4 · los secretos de la definicion de tarea: se ven los ARN, nunca los valores
aws $P ecs describe-task-definition --task-definition $N-tarea \
  --query 'taskDefinition.containerDefinitions[?name==`chatbot`].secrets' --output table

# 5 · el secreto existe (sin leerlo)
aws $P secretsmanager describe-secret --secret-id $N/claves --query '{nombre:Name,creado:CreatedDate}'

# 6 · los dos flujos de log
aws $P logs describe-log-streams --log-group-name /gastos/$N \
  --query 'logStreams[].logStreamName' --output table

# 7 · la regla de entrada: un solo /32
aws $P ec2 describe-security-groups --filters Name=group-name,Values=$N \
  --query 'SecurityGroups[0].IpPermissions'
```

Y la prueba que de verdad cierra la sección, desde el navegador: abrir `http://<IP>:8000`,
comprobar que **el desplegable tiene un solo modelo** y mantener una conversación de dos turnos
con el enlace a la traza de LangFuse. Eso demuestra, en una sola captura, el despliegue, el
`CLOUD=aws`, las herramientas por MCP y la observabilidad.

### 6.6 Despliegue continuo con GitHub Actions

[`cd-aws.yml`](../.github/workflows/cd-aws.yml) es el gemelo de [`cd.yml`](../.github/workflows/cd.yml):
mismo disparador (`workflow_run` sobre la CI de `main`), misma condición de «solo si la CI salió
verde y nunca desde un *pull request*», y misma etiqueta de imagen (el SHA corto del commit).

**Lo mínimo que hay que configurar en AWS son tres cosas, y solo tres:**

| # | Qué | Por qué |
|---|---|---|
| 1 | Un **proveedor OIDC** `token.actions.githubusercontent.com` | Es lo que hace que AWS se fíe de los tokens que firma GitHub. **Uno por cuenta**: si ya existe de otro proyecto, se reutiliza |
| 2 | Un **rol** con una *trust policy* que exija un `sub` concreto | Sin esa condición **cualquier repositorio de GitHub** podría pedir el rol: el proveedor por sí solo no distingue de quién es el token. Pero el `sub` no es el que uno escribiría de memoria: ver más abajo |
| 3 | Una **política de permisos** en ese rol | Lo justo: subir las dos imágenes, registrar una revisión, mover *ese* servicio y pasar *ese* rol de ejecución |

Y en GitHub, **un secreto y dos variables**: `AWS_ROLE_ARN`, `AWS_REGION` y `AWS_NOMBRE`.

Lo hace todo [`aws/conectar_github.sh`](../aws/conectar_github.sh), una sola vez:

```bash
REPO=jlmartinez1981/thepower-ai-engineer-final-project bash aws/conectar_github.sh
```

**No hay ninguna `AWS_SECRET_ACCESS_KEY` en GitHub**, igual que en Azure no hay contraseña. Es el
mismo mecanismo con otros nombres: allí *federated credential* + rol *Contributor* sobre el grupo
de recursos; aquí proveedor OIDC + rol con condición sobre el `sub`. El ARN que imprime el script
no es una credencial: sin la confianza del paso 2 no sirve de nada.

#### Tres cosas que en AWS no se parecen a Azure

**1. La imagen se construye en el runner.** `az acr build` compilaba en la nube y el workflow solo
daba la orden. ECR no tiene eso: el runner hace `docker build` y `docker push`. La consecuencia
práctica es que el *job* tarda bastante más, porque la imagen del agente lleva `torch`.

**2. No se «actualiza la app con otra imagen».** En ECS la imagen vive dentro de la definición de
tarea, que es inmutable. Hay que **registrar una revisión nueva** y apuntar el servicio a ella. El
workflow lo hace partiendo de la revisión que hay en AWS en ese momento y cambiando solo las dos
etiquetas:

```bash
aws ecs describe-task-definition --task-definition "$NOMBRE-tarea" --query taskDefinition > td-actual.json
# ... se quitan los campos que AWS devuelve pero no acepta de vuelta, se cambian las dos imágenes ...
aws ecs register-task-definition --cli-input-json file://td-nueva.json
```

Así **la fuente de verdad de la configuración sigue siendo `aws/desplegar.sh`**: los secretos, los
puertos y el `healthCheck` no se repiten en el workflow, se heredan. Si se escribieran otra vez
aquí, acabarían divergiendo.

**3. La comprobación final no es un `curl`.** En Azure el workflow termina llamando a la URL
pública, que no cambia nunca. Aquí la IP **cambia en cada despliegue**
([§6.7](#67-parar-rearrancar-y-borrar)), así que el workflow tendría que averiguarla antes de
poder llamarla; y si el grupo de seguridad estuviera cerrado a una sola IP —que es la otra
opción que ofrece `aws/desplegar.sh`— el runner no podría entrar en absoluto.

La solución es darle la vuelta: que **el `/salud` lo haga el propio contenedor**. La definición de
tarea lleva un `healthCheck` que llama a `http://localhost:8000/salud` desde dentro, y ECS marca
la tarea como `HEALTHY` o no. El workflow espera a `services-stable` y comprueba dos cosas:

- que la tarea en marcha usa **la revisión nueva** (y no la anterior, que es lo que pasaría si el
  despliegue hubiera fallado y ECS hubiera hecho *rollback*),
- que `healthStatus` es **`HEALTHY`**.

Es una comprobación mejor que el `curl` de Azure, porque no depende de la red: verifica la
aplicación por dentro.

> **Si el servicio está apagado** (`aws/apagar.sh` lo dejó a 0 tareas), el workflow registra la
> revisión, apunta el servicio a ella y **termina en verde sin encender nada**. Encender una tarea
> desde la CI costaría dinero sin que nadie lo haya pedido.

#### El `sub` que llega no es el que uno escribe

La primera ejecución del CD falló en el primer paso, antes de construir nada:

```
Error: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity
```

El mensaje no dice qué condición ha fallado —a propósito: STS no revela si el rol existe, si el
`aud` no cuadra o si el `sub` no cuadra—, así que mirar la política no sirve de nada: parecía
correcta. Lo que sí lo dice es **CloudTrail**, que registra también las llamadas denegadas:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AssumeRoleWithWebIdentity \
  --max-results 1 --query 'Events[].CloudTrailEvent' --output text
```

Dentro del evento, en `userIdentity.principalId`, estaba el `sub` que GitHub había firmado de
verdad:

```
repo:jlmartinez1981@32776138/thepower-ai-engineer-final-project@1488334093:ref:refs/heads/main
```

Y la política exigía este otro:

```
repo:jlmartinez1981/thepower-ai-engineer-final-project:ref:refs/heads/main
```

**GitHub ya no firma el `sub` solo con los nombres: mete también los identificadores numéricos**,
con la forma `propietario@id/repositorio@id`. El motivo es bueno —los nombres se pueden cambiar,
y un repositorio renombrado heredaría los permisos del que tenía antes ese nombre; los IDs no se
reciclan— pero rompe la receta que repiten casi todos los tutoriales de OIDC, que es exactamente
la que había escrito.

El arreglo es admitir las dos formas, y `aws/conectar_github.sh` lo hace solo: consulta la API
pública de GitHub para obtener los dos IDs y los mete en la condición.

```json
"token.actions.githubusercontent.com:sub": [
  "repo:jlmartinez1981/thepower-ai-engineer-final-project:ref:refs/heads/main",
  "repo:jlmartinez1981@32776138/thepower-ai-engineer-final-project@1488334093:ref:refs/heads/main"
]
```

Una lista dentro de `StringEquals` es un **O**: vale cualquiera de las dos. Y siguen siendo
literales exactos, no comodines: la puerta sigue abierta solo para este repositorio y esta rama.
La tentación, al no saber qué falla, es poner `StringLike` con `repo:mi-usuario/*` y seguir
adelante; eso habría funcionado, y habría dejado abierto el rol a **cualquier rama de cualquier
repositorio propio**, incluida una rama que abra un colaborador.

> **La lección no es la de los IDs, es la del diagnóstico.** Un `AccessDenied` de STS es mudo por
> diseño, y leer la política otra vez no lo rompe: hay que ir a CloudTrail a ver qué llegó.

Con la confianza arreglada, la cadena entera funciona sin que nadie pulse nada:

![La CD a AWS en verde, y la de Azure ya sin ejecuciones automáticas](capturas/aws-cd-verde.png)

Dos cosas que merece la pena señalar en la defensa:

- **`CD AWS #4` en verde, 6 m 36 s**, disparada por la CI del commit `e25f9a0`, que había pasado
  en 42 s. Los seis minutos y medio son casi todos `docker build`: la imagen del agente lleva
  `torch` y el modelo de embeddings, y aquí se construye en el *runner*, no en la nube
  ([punto 1 de arriba](#66-despliegue-continuo-con-github-actions)).
- **`CD` aparece en la columna de la izquierda pero no tiene ejecución**: sigue ahí, listo, y ya
  no ensucia la lista con un rojo que no significa nada ([§5.6](#56-despliegue-continuo-con-github-actions)).

Y la prueba de que el despliegue fue real, consultada después en AWS:

```
rev        task-definition/gastos-jlmartinez-tarea:3
estado     RUNNING
salud      HEALTHY
```

La **revisión 3** es la que registró el workflow: la 1 fue el despliegue a mano de
[§6.4](#64-desplegar) y la 2 un relanzamiento. Nadie tocó la consola de AWS entre medias.

#### El aviso de la rama

Igual que `cd.yml`, este workflow escucha **`main`**, y la condición del paso 2 de
`conectar_github.sh` también. Si la rama local se llama `master`, hay que renombrarla
(`git branch -M main`) o relanzar el script con `RAMA=master`. Es el fallo más fácil de cometer y
el más difícil de diagnosticar, porque AWS devuelve un error de credenciales que no menciona la
rama por ningún lado.

### 6.7 Parar, rearrancar y borrar

Fargate con 2 vCPU y 4 GB en `eu-north-1` sale por **unos 0,10 USD/hora**, es decir ~2,4 USD al
día si se deja encendido. No es mucho, pero **no se para solo**: a diferencia de Azure Container
Apps, aquí no hay `--min-replicas 0`. Hay que apagarlo a mano, y para eso están los dos scripts.

#### Parar sin borrar nada

```bash
bash aws/apagar.sh
```

Pone el servicio a **cero tareas**. No borra nada: es un «pausa», no un «deshacer».

| Qué | Al apagar |
|---|---|
| La tarea de Fargate | **se para** → deja de cobrar en segundos |
| Cluster, servicio y definiciones de tarea | se quedan |
| Las dos imágenes en ECR | se quedan — **no hay que reconstruir ni volver a subir nada** |
| Secreto, rol de ejecución, grupo de logs, grupo de seguridad | se quedan |
| La IP pública | **se pierde** |

#### Volver a arrancar

```bash
bash aws/apagar.sh 1
```

El `1` es el número de tareas que se quieren. Tarda **alrededor de un minuto**: el script espera a
`services-stable`, busca la interfaz de red de la tarea nueva y **imprime la URL**. No reconstruye
ni vuelve a subir imágenes, porque ya están en ECR.

> **La URL cambia en cada arranque.** Esto es lo que hay que tener presente, y lo que más
> desconcierta si no se sabe: la IP pública **no es del servicio, es de la tarea**. Cada vez que
> la tarea muere y nace otra —al apagar y encender, pero también cuando la CD despliega una
> revisión nueva— AWS le asigna **una dirección distinta**. La que figura en la cabecera de este
> documento es la de una ejecución concreta; si el servicio se ha apagado desde entonces, ya no
> vale.
>
> La causa es la decisión de [§6.3](#63-qué-cambia-respecto-a-azure-y-por-qué): sin balanceador no
> hay nada delante que mantenga una dirección estable. En Azure la URL de la Container App es
> siempre la misma aunque el contenedor se apague y se encienda, porque el *ingress* está delante.
> Aquí lo que escala a cero y lo que tiene la dirección son la misma cosa.
>
> **Por eso el script imprime la URL nueva al terminar**: es la única forma fiable de saberla. Si
> en algún momento hiciera falta una dirección fija, las opciones son un ALB (~18 €/mes, lo que se
> quiso evitar) o una IP elástica, y ninguna de las dos compensa en una demo.

Si la URL se pierde, se recupera sin volver a desplegar:

```bash
P="--profile thepower --region eu-north-1"; N=gastos-jlmartinez
T=$(aws $P ecs list-tasks --cluster $N --service-name $N-api --query 'taskArns[0]' --output text)
E=$(aws $P ecs describe-tasks --cluster $N --tasks $T \
      --query "tasks[0].attachments[0].details[?name=='networkInterfaceId'].value | [0]" --output text)
aws $P ec2 describe-network-interfaces --network-interface-ids $E \
  --query 'NetworkInterfaces[0].Association.PublicIp' --output text
```

#### Borrarlo todo

```bash
bash aws/limpiar.sh
```

**`apagar.sh` para Fargate, que es el 95 % del gasto, pero no lo para todo.** Siguen contando dos
cosas pequeñas, y conviene saber cuáles para no llevarse sorpresas en la factura:

| Qué | Cuánto | Lo para |
|---|---|---|
| Fargate (2 vCPU + 4 GB) | ~0,10 USD/hora | `apagar.sh` |
| **Secrets Manager** | 0,40 USD por secreto y mes | solo `limpiar.sh` |
| **ECR**, por lo que ocupan las imágenes | céntimos al mes | solo `limpiar.sh` |

Son menos de 0,50 USD al mes entre las dos, así que para una demo de unos días da igual; pero si
el proyecto se queda ahí meses, lo que hay que ejecutar es `limpiar.sh`, no `apagar.sh`. El
secreto se borra con `--force-delete-without-recovery` precisamente para que deje de contar desde
el primer momento: por defecto AWS lo guarda 30 días *y los cobra*.

[`aws/limpiar.sh`](../aws/limpiar.sh) pide escribir el nombre del proyecto para confirmar y borra
en orden de dependencia (servicio → cluster, reglas → grupo de seguridad), porque **AWS no tiene
grupos de recursos**: en Azure se borra todo con un comando, aquí hay que ir pieza por pieza. Al
final cuenta lo que queda de cada tipo y debe dar cero en todo. La VPC por defecto no se toca: es
de la cuenta, no la creó este proyecto y no cuesta nada.

---

## 7. Variables de entorno

| Variable | Obligatoria | Para qué |
|---|---|---|
| `DATABASE_URL` | **Sí** | Neon: memoria del checkpointer y tabla del RAG |
| `LANGFUSE_PUBLIC_KEY` | **Sí** | Trazas |
| `LANGFUSE_SECRET_KEY` | **Sí** | Trazas |
| `LANGFUSE_HOST` | **Sí** | `https://cloud.langfuse.com` |
| `MCP_URL` | No | Por defecto `http://localhost:8000`; en Azure `http://mcp-tienda` (ingress interno), en AWS `http://localhost:8001` (el mismo espacio de red de la tarea) |
| `MODELO` | No | Modelo de Ollama; por defecto `llama3.1` |
| `AZURE_OPENAI_ENDPOINT` | No | Junto con la clave, **activa Azure OpenAI**; si falta uno de los dos, Ollama |
| `AZURE_OPENAI_API_KEY` | Si hay endpoint | Clave del recurso. **Sin ella no se usa Azure**, aunque haya endpoint |
| `AZURE_OPENAI_DEPLOYMENT` | No | Por defecto `gpt-4.1-mini` |
| `OPENAI_API_VERSION` | Si hay endpoint | `2024-10-21` |
| `CLOUD` | No | `local` (por defecto) · `azure` · `aws`. Dice **dónde se está ejecutando** y, con ello, qué modelos ofrece el desplegable. Solo `aws` quita opciones: apaga `gpt-4.1-mini` aunque sus claves estén puestas. Un valor desconocido se trata como `local` |
| `GEMINI_API_KEY` | **Sí con `CLOUD=aws`** | **Añade** `gemini-3.5-flash-lite` al desplegable, en los tres sitios. Nunca sustituye al modelo de casa. En AWS es el único modelo, así que allí `faltan()` la exige |
| `GEMINI_MODEL` | No | Por defecto `gemini-3.5-flash-lite` |
| `MCP_TRANSPORT` | Solo en el MCP | `http` para que el agente pueda hablarle |

Y cinco más que **solo lee el script de despliegue en AWS**; la aplicación no las usa nunca, y
ninguna es una credencial (el acceso sale de `aws login --profile ...`):

| Variable | Cómo se obtiene | Para qué |
|---|---|---|
| `AWS_PROFILE` | `aws configure list-profiles` | El perfil de la CLI del proyecto |
| `AWS_REGION` | La cabecera del portal | Dónde se crea todo (por ejemplo `eu-north-1`) |
| `AWS_ACCOUNT_ID` | `aws sts get-caller-identity --query Account` | Los 12 dígitos de la cuenta. Forman la URL de ECR y sirven de guardia: si no coincide, el script para |
| `AWS_NOMBRE` | La eliges tú | Prefijo de **todo** lo que se crea (cluster, repositorio, rol, secreto, logs). Minúsculas, números y guiones. Es lo que permite borrarlo después sin dudar de qué era de quién |
| `AWS_ACCESO` | `publico` o `mi-ip` | Quién puede entrar por el puerto 8000. Por defecto `publico` (`0.0.0.0/0`) |

Ninguna clave está escrita en el código: todo sale del entorno (`.env` en local, GitHub Secrets en
la CI, secretos de la Container App en Azure, Secrets Manager en AWS). `ruff` lo vigila con las reglas `S` (bandit).

---

## 8. Estructura del repositorio

El mapa de ficheros. Qué contiene cada módulo y por qué está separado así se explica en
[§2.2](#22-los-paquetes-y-qué-contiene-cada-uno).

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
│   ├── docs/                 4 ficheros = 23 reglas de la política de gastos
│   ├── scripts/              smoke test de los secretos
│   │   └── bbdd/             neon_esquema.sql: el DDL completo, sin pasar por Python
│   ├── tests/                40 tests sin LLM, sin BD y sin red
│   └── Dockerfile
├── mcp/                      el servidor de herramientas
│   ├── server.py             2 tools + 1 resource + /salud
│   ├── logs.py               logging JSON a stderr
│   ├── cliente_http.py       cliente de prueba
│   ├── datos/                politica_dietas.txt (el resource)
│   ├── tests/                8 tests
│   └── Dockerfile
├── azure/                    desplegar.sh · conectar_github.sh · apagar.sh
├── aws/                      acceso.sh · desplegar.sh · conectar_github.sh · apagar.sh · limpiar.sh
├── .github/workflows/        ci.yml (ruff + pytest + secretos) · cd-aws.yml (activo) · cd.yml (manual)
└── entregable/               la entrega
    ├── jlmartinez_entrega_proyecto_final.md    este documento
    ├── *.py  *.png           los cuatro diagramas y sus generadores
    └── capturas/             las evidencias
```

---

## 9. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `KeyError` o error de conexión al arrancar `web.py` | Falta `DATABASE_URL` | Revisa el `.env` en la **raíz** del repo |
| Intenta usar Azure OpenAI aunque quieras Ollama | Hay endpoint **y** clave con valor | Vacía una de las dos; ya no hace falta comentar líneas |
| `ModuleNotFoundError: No module named 'httpx'` al arrancar `server.py` | El entorno virtual no está activo: `python` resuelve al del sistema | `source .venv/bin/activate`, o invoca directamente `.venv/bin/python server.py` |
| El agente responde pero `consultar_gasto` falla | El servidor MCP no está en HTTP | Arráncalo con `MCP_TRANSPORT=http` |
| La instalación de `agente/` descarga gigabytes | torch con CUDA | Instala antes `torch` desde el índice `/whl/cpu` |
| `rag.py` no encuentra nada o todo supera el umbral | Falta indexar | `.venv/bin/python rag.py --indexar` |
| `relation "gastos_fragmentos" does not exist` | La tabla del RAG no existe todavía en esa base | `.venv/bin/python rag.py --indexar`, y comprueba que `DATABASE_URL` apunta a la base correcta |
| Respuestas muy lentas la primera vez | Ollama carga el modelo en memoria | Normal: la segunda es mucho más rápida |
| Error de conexión intermitente contra Neon | Neon duerme las conexiones inactivas | Ya está contemplado: `rag.py` reconecta y el pool valida con `check_connection` |
| `ruff format --check` falla en la CI | Formato | `ruff format .` y vuelve a commitear |
| `ModuleNotFoundError` en la CI y en local todo pasa | `requirements-ci.txt` va recortado (sin `torch`): el import nuevo no está ahí | Añádelo a esa lista y reprodúcelo antes en un venv limpio ([§4.11](#411-calidad-y-ci--evidencia-10)) |
| `aws: [ERROR]: Unknown options: -o, json` | `-o` es de la CLI de **Azure**; `aws` usa `--output` | Ver [§6.4](#64-desplegar): es el error típico al adaptar un script de `azure/` |
| `Your session has expired` en cualquier comando `aws` | Las credenciales de SSO son temporales | `bash aws/acceso.sh` |
| El despliegue en AWS crea recursos en la cuenta equivocada | El perfil de la CLI es un **nombre**, no una cuenta: puede reapuntarse | No puede pasar: los cuatro scripts comparan la identidad con `AWS_ACCOUNT_ID` y paran. Si para, `bash aws/acceso.sh` dice por qué |
| La CD a AWS falla al pedir credenciales, sin mencionar la rama | El `sub` del token OIDC no coincide con la condición del rol | La rama tiene que ser `main`. `git branch -M main`, o relanza `conectar_github.sh` con `RAMA=master` |
| El `curl` final de la CD a AWS nunca responde | La IP cambia en cada despliegue, y el *security group* puede estar cerrado | No hay tal `curl`: la comprobación la hace el `healthCheck` del contenedor ([§6.6](#66-despliegue-continuo-con-github-actions)) |
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` | El `sub` que firma GitHub lleva los IDs numéricos, y la *trust policy* solo admite la forma con nombres | Relanzar `aws/conectar_github.sh`, que admite las dos formas. El diagnóstico está en CloudTrail, no en el log de GitHub ([§6.6](#66-despliegue-continuo-con-github-actions)) |

---

## 10. Sobre los diagramas

- `arquitectura-local.png` — generado por código con
  [`arquitectura-local.py`](arquitectura-local.py): `python3 arquitectura-local.py`.
- `grafo-agente.png` — generado por código con [`grafo-agente.py`](grafo-agente.py):
  `python3 grafo-agente.py`.
- `memoria-hilos.png` — generado por código con [`memoria-hilos.py`](memoria-hilos.py):
  `python3 memoria-hilos.py`.
- `arquitectura-azure.png` — generado por código con
  [`arquitectura-azure.py`](arquitectura-azure.py); es también el `arquitectura.png` del
  repositorio raíz.
- `arquitectura-aws.png` — generado por código con
  [`arquitectura-aws.py`](arquitectura-aws.py); está también en la raíz del repositorio, que es
  la que enseña el despliegue vivo. Es el gemelo del anterior **a propósito**: mismos
  colores, mismas cajas y mismas posiciones, para que al pasar de uno a otro salte a la vista que
  lo único que cambia está en el borde ([§2.7](#27-el-mismo-grafo-en-las-dos-nubes)).

Los cinco requieren `matplotlib`. Regenerarlos tras un cambio de arquitectura es un comando, no un
trabajo de edición manual.
