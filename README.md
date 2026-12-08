# Proyecto final · El asistente de la mesa de gastos, en producción

**Máster AI Engineer · Sesión 20.** Un chatbot web interno que atiende a los empleados de una empresa: consulta sus notas de gasto, convierte importes a otras divisas, responde con la política de gastos y viajes, y recuerda cada conversación. Todo el máster junto en un solo proyecto, desplegado en **AWS** y en **Azure** con **CI/CD**.

> 🔗 **Repositorio:** <https://github.com/jlmartinez1981/thepower-ai-engineer-final-project>
>
> 📘 **La documentación completa del proyecto está en [`entregable/jlmartinez_entrega_proyecto_final.md`](entregable/jlmartinez_entrega_proyecto_final.md)**: arquitectura explicada, diagramas, instalación local paso a paso y la batería de comprobaciones que respalda la memoria.

**Desplegado hoy en AWS** · ECS/Fargate en `eu-north-1`, acceso público. La IP cambia en cada arranque de la tarea: `bash aws/apagar.sh 1` imprime la vigente.

![Arquitectura del proyecto final en AWS](arquitectura-aws.png)

El mismo código corre también en Azure, que fue el primer destino. Las cajas de dentro son las mismas; lo que cambia está en el borde (ver [§2.7 del documento de entrega](entregable/jlmartinez_entrega_proyecto_final.md)):

![Arquitectura del proyecto final en Azure](arquitectura.png)

```
                 Navegador (tú, o cualquiera desde el móvil)
                         │  https://chatbot-tienda.<...>.azurecontainerapps.io
 ┌───────────────────────▼──────────────── AZURE ─────────────────────────────┐
 │  chatbot-tienda  (Container App, pública)                                   │
 │     web.py + agente LangGraph: router → gasto | precio | rag | charla       │
 │        │                       │                                            │
 │        ▼                       ▼                                            │
 │  El LLM                 mcp-tienda  (Container App, INTERNA: solo la ve     │
 │  gpt-4.1-mini (Azure)   el chatbot) · tools consultar_gasto y               │
 │  o gemini-3.5-flash-lite  convertir_precio                                  │
 └───────────┬───────────────────────────────────────────────┬────────────────┘
             ▼                                               ▼
     Neon (Postgres): memoria de cada                LangFuse Cloud:
     conversación + RAG con PGVector                 una traza por mensaje
```

| Pieza | Sesión | Dónde está |
|---|---|---|
| Grafo con estado, router y nodos | S5, S14 | `agente/agente.py`, `agente/router.py` |
| Selector de modelo en la web | S20 | `agente/config.py`, `agente/static/index.html` |
| Memoria persistente (checkpointer en Postgres) | S9 | Neon |
| RAG con PGVector | S9, S10 | `agente/rag.py`, `agente/docs/` |
| Herramientas por MCP | S15 | `mcp/server.py` |
| Trazas | S6 | LangFuse |
| Tests, ruff, secretos, CI | S18 | `.github/workflows/ci.yml` |
| Contenedores y nube | S16 | `agente/Dockerfile`, `mcp/Dockerfile`, `azure/` |
| **CD: despliegue automático** | S20 | `.github/workflows/cd-aws.yml` (activo) · `cd.yml` (Azure, hoy solo a mano) |

### Qué contesta

| Pregunta del empleado | Ruta | Cómo la resuelve |
|---|---|---|
| «¿Cómo va mi nota de gastos 1234?» | `gasto` | Tool MCP `consultar_gasto` |
| «¿Y eso en dólares?» | `precio` | Tool MCP `convertir_precio`, con el importe que recuerda de la pregunta anterior |
| «¿Cuánto puedo gastar en una cena?» | `rag` | Búsqueda vectorial sobre la política de gastos |
| «Hola, soy Ana» | `charla` | Solo el modelo |

> Los recursos de Azure conservan los nombres originales del ejercicio (`rg-tienda-final`, `chatbot-tienda`, `mcp-tienda`). Renombrarlos obligaría a rehacer la identidad federada de GitHub y los Secrets del repositorio sin ganar nada funcional.

## Estructura

```
proyecto-final/
├── agente/                el chatbot
│   ├── agente.py          el grafo (router, nodos, memoria, trazas)
│   ├── web.py             la web: FastAPI + static/index.html
│   ├── router.py rag.py herramientas.py config.py
│   ├── docs/              la política de gastos y viajes (el RAG): 23 reglas
│   ├── scripts/bbdd/      neon_esquema.sql: el DDL completo, sin pasar por Python
│   ├── tests/             40 tests sin LLM, sin base de datos y sin red
│   └── Dockerfile
├── mcp/                   el servidor MCP de las herramientas
│   ├── server.py  datos/  tests/  Dockerfile
├── azure/
│   ├── desplegar.sh       crea TODO en Azure con un comando
│   ├── conectar_github.sh da permiso a GitHub Actions para desplegar (sin contraseñas)
│   └── apagar.sh          lo borra TODO
├── aws/                   el segundo destino: ECR → ECS/Fargate, solo con Gemini
│   ├── acceso.sh          entra y comprueba que es el proyecto correcto
│   ├── desplegar.sh       construye, sube y arranca la tarea
│   ├── conectar_github.sh da permiso a GitHub Actions por OIDC (sin claves)
│   ├── apagar.sh          0 tareas (Fargate no escala a cero solo)
│   └── limpiar.sh         lo borra TODO, pieza por pieza
├── .github/workflows/
│   ├── ci.yml             en cada push: ruff + pytest de las dos piezas + secretos
│   ├── cd-aws.yml         si la CI sale verde: construye, sube a ECR y mueve el servicio de Fargate
│   ├── cd.yml             el mismo trabajo en Azure. Disparador automático quitado: solo "Run workflow"
│   └── cd-aws.yml         lo mismo, pero a ECR + ECS/Fargate
├── entregable/            la documentación del proyecto y sus diagramas
└── .env.example           la plantilla de tus claves
```

## Paso 0 · Lo que necesitas

- Python 3.12 y VS Code.
- Una cuenta de **Neon** (S9) y una de **LangFuse Cloud** (S6), con sus claves.
- Una suscripción de **Azure** y la **Azure CLI** (`az login`), o la Cloud Shell del portal.
- Una cuenta de **GitHub**.

```bash
cp .env.example .env      # y rellena DATABASE_URL y las claves de LangFuse
```

Opcional: `GEMINI_API_KEY` añade un segundo modelo al desplegable de la web. Con `CLOUD=aws` es obligatoria, porque allí es el único.

En Neon conviene crear una base de datos **propia y vacía** (por ejemplo `neondb_final_project`) en lugar de la `neondb` por defecto: el proyecto crea sus tablas en `public` y así no se mezclan con las de otros ejercicios.

## Paso 1 · En local

```bash
# Terminal 1: las herramientas
cd mcp
python3.12 -m venv .venv
source .venv/bin/activate                            # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
MCP_TRANSPORT=http .venv/bin/python server.py        # Windows: set MCP_TRANSPORT=http && python server.py

# Terminal 2: el chatbot
cd agente
python3.12 -m venv .venv
source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu   # antes que nada: torch solo-CPU
pip install -r requirements.txt
.venv/bin/python rag.py --indexar                    # una vez: los documentos a Neon
.venv/bin/python -m uvicorn web:app --port 8080      # abre http://localhost:8080
```

Dos detalles que ahorran disgustos:

- **Invoca el intérprete por su ruta** (`.venv/bin/python`). El repo tiene dos entornos virtuales hermanos y encadenar activaciones provoca `ModuleNotFoundError: No module named 'httpx'`.
- **Instala `torch` solo-CPU antes que `requirements.txt`**, igual que hace el `Dockerfile`: si no, pip descarga la versión con CUDA (~2,5 GB en vez de ~200 MB).

Si en el `.env` falta `AZURE_OPENAI_ENDPOINT` **o** `AZURE_OPENAI_API_KEY`, el modelo por defecto es **llama3.1 con Ollama** en tu portátil. Con los dos puestos, es **Azure OpenAI**. El grafo es el mismo: solo cambia `config.crear_llm()`. Así el `.env` puede conservar las líneas de Azure vacías o con el placeholder sin tener que comentarlas.

**Y el modelo se elige desde la web.** La cabecera tiene un desplegable que ofrece el modelo del entorno más **`gemini-3.5-flash-lite`** si el `.env` trae `GEMINI_API_KEY` (gratis en <https://aistudio.google.com/apikey>):

Qué ofrece el desplegable lo decide la variable `CLOUD` (`local` por defecto; `azure/desplegar.sh` la pone a `azure`):

| `CLOUD` | Desplegable |
|---|---|
| `local` | `llama3.1` (Ollama) + `gemini-3.5-flash-lite` |
| `azure` | `gpt-4.1-mini` + `gemini-3.5-flash-lite` |
| `aws` | solo `gemini-3.5-flash-lite` — allí no hay Ollama ni recurso de Azure, aunque el `.env` traiga sus claves |

Se puede cambiar a mitad de conversación: la memoria está en Neon, no en el cliente del modelo. Por terminal es `--modelo`: `.venv/bin/python agente.py --hilo ana --modelo gemini-3.5-flash-lite "Hola"`.

También funciona por terminal, como en clase: `.venv/bin/python agente.py --hilo ana "Hola, soy Ana"`.

La prueba de extremo a extremo, en el mismo hilo: **«¿Cómo va mi nota de gastos 1234?»** y después **«¿Y eso en dólares?»**. Si la segunda responde con el importe correcto, es que el estado viajó a Neon y volvió.

## Paso 2 · Todo a Azure, con un comando

```bash
az login
bash azure/desplegar.sh
```

El script, en este orden:
1. Crea el grupo de recursos `rg-tienda-final`.
2. Crea **Azure OpenAI** con el modelo `gpt-4.1-mini` (tope de 50.000 tokens/min).
3. Crea un **registro de imágenes** y construye las dos imágenes **en la nube**. No necesitas Docker.
4. Crea el **entorno de Container Apps** y dos apps:
   - `mcp-tienda` con **ingress interno**: desde internet no existe; el chatbot la llama por `http://mcp-tienda`.
   - `chatbot-tienda` con **ingress externo**: HTTPS público. Las claves van como **secretos** de la app, nunca dentro de la imagen.
5. Imprime la URL del chatbot.

Las dos apps **escalan a cero**: sin visitas no hay contenedor encendido, y la primera visita tarda ~1 minuto en despertarlo.

## Paso 3 · GitHub y la CI

Crea un repositorio **vacío** en github.com/new y súbelo (S18):

```bash
git init && git add . && git commit -m "Proyecto final"
git branch -M main
git remote add origin https://github.com/jlmartinez1981/thepower-ai-engineer-final-project.git
git push -u origin main
```

En **Settings → Secrets and variables → Actions**:
- Secrets `LANGFUSE_PUBLIC_KEY` y `LANGFUSE_SECRET_KEY`.
- Variable `LANGFUSE_HOST`.

Cada push lanza `ci.yml`: ruff y pytest de las dos piezas (**40 + 8 = 48 tests**) más el smoke test de los secretos.

## Paso 4 · La CD: push y se despliega solo

```bash
REPO=jlmartinez1981/thepower-ai-engineer-final-project bash azure/conectar_github.sh
```

Imprime tres valores. Guárdalos como Secrets del repositorio: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` y `AZURE_SUBSCRIPTION_ID`.

Desde ahí: **push → CI verde → `cd.yml` construye las imágenes con la etiqueta del commit → actualiza las dos apps → comprueba `/salud`**. Si la CI sale roja, no se despliega nada.

> ⚠️ **`cd.yml` ya no se lanza solo.** Los créditos de Azure caducan a los 30 días y con ellos la suscripción; desde ese momento `azure/login` falla y el workflow sale en rojo en cada push aunque el código esté bien. Un aspa roja que no significa nada enseña a ignorar el aspa, así que se le ha quitado el `workflow_run` — las cuatro líneas siguen comentadas en el fichero, listas para devolverlas. Sigue lanzable a mano desde *Actions → CD → Run workflow*. El despliegue automático vivo es el de AWS.

¿Por qué no hay contraseña de Azure en GitHub? Por **OIDC**: Azure confía en los tokens que GitHub firma para la rama `main` de *este* repositorio. Además, la identidad solo puede tocar el grupo `rg-tienda-final`.

## Paso 5 bis · O desplegarlo en AWS

Segundo destino, por si los créditos de Azure caducan o la cuota de Azure OpenAI no llega. Allí el modelo es **solo Gemini** (`CLOUD=aws`), los dos contenedores van en **una sola tarea de Fargate** (el chatbot llama al MCP por `localhost:8001`) y no hay balanceador: IP pública abierta solo a tu IP.

```bash
bash aws/acceso.sh        # login + comprueba perfil, identidad y permisos
bash aws/desplegar.sh     # ECR → build → push → Secrets Manager → ECS/Fargate
bash aws/apagar.sh        # PARAR: 0 tareas. Fargate NO escala a cero solo. No borra nada
bash aws/apagar.sh 1      # REARRANCAR: ~1 minuto. Imprime la URL nueva
bash aws/limpiar.sh       # lo borra todo
```

> ⚠️ **La URL cambia cada vez que se rearranca.** La IP pública es de la tarea, no del servicio: sin balanceador no hay nada delante que mantenga una dirección estable. Por eso `apagar.sh 1` la imprime al terminar.

Y la CD, una sola vez: `REPO=jlmartinez1981/thepower-ai-engineer-final-project bash aws/conectar_github.sh`. Crea el proveedor OIDC, un rol que solo confía en la rama `main` de este repositorio, y la política mínima; imprime el Secret `AWS_ROLE_ARN` y las Variables `AWS_REGION` y `AWS_NOMBRE`. Sin ninguna `AWS_SECRET_ACCESS_KEY` en GitHub.

Detalles y diferencias con Azure en [§6 del entregable](entregable/jlmartinez_entrega_proyecto_final.md#6-despliegue-en-aws-paso-a-paso).

## Paso 5 · Apagarlo

```bash
bash azure/apagar.sh
```

Borra el grupo de recursos entero y comprueba que no queda nada. El entorno de Container Apps tarda 20-30 minutos en borrarse. Neon y LangFuse siguen en sus capas gratuitas.

## Lo que cuesta (orientativo)

| Recurso | Coste |
|---|---|
| Container Apps (escalan a cero) | Céntimos por hora de uso real |
| Azure OpenAI `gpt-4.1-mini` | Céntimos por cientos de preguntas |
| Gemini `gemini-3.5-flash-lite` | Capa gratuita de Google AI |
| Registro de imágenes (Basic) | El único fijo: unos pocos euros al mes. **Bórralo al terminar** |

## Si algo falla

| Síntoma | Causa típica |
|---|---|
| La primera pregunta da error o tarda | La app estaba en cero réplicas: espera un minuto y repite |
| `consultar_gasto` falla en Azure | `mcp-tienda` sin ingress o `MCP_URL` distinto de `http://mcp-tienda` |
| `relation "gastos_fragmentos" does not exist` | Falta indexar: `.venv/bin/python rag.py --indexar` |
| El desplegable ofrece un modelo que no existe allí | Falta `CLOUD` en el entorno: `/salud` lo devuelve, comprueba que no diga `local` en la nube |
| `ModuleNotFoundError` al arrancar en local | El entorno virtual no está activo: usa `.venv/bin/python` |
| La CD falla en «Entrar en Azure» | Faltan los 3 Secrets de Azure, o los créditos caducaron y ya no hay suscripción |
| La CD de AWS falla con `Not authorized to perform sts:AssumeRoleWithWebIdentity` | GitHub firma el `sub` con los IDs numéricos (`usuario@id/repo@id`). Relanza `aws/conectar_github.sh`, que admite las dos formas |
| La CI sale roja en `secretos` | Faltan los Secrets de LangFuse o la variable `LANGFUSE_HOST` |

Más casos, con su diagnóstico, en [`entregable/jlmartinez_entrega_proyecto_final.md`](entregable/jlmartinez_entrega_proyecto_final.md#9-problemas-frecuentes).
