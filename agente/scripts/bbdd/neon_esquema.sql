-- =============================================================================
--  Esquema completo del proyecto en Neon (Postgres)
-- =============================================================================
--  Normalmente NO hace falta ejecutar este fichero: el código crea todo solo.
--    · gastos_fragmentos  -> lo crea  agente/rag.py  al correr  python rag.py --indexar
--    · checkpoint*        -> las crea PostgresSaver.setup(), que llaman web.py y agente.py
--
--  Este script existe para poder preparar la base de datos por adelantado, revisar
--  el esquema o recrearlo sin depender de Python. Es idempotente: se puede ejecutar
--  varias veces sin romper nada.
--
--  Uso:  psql "$DATABASE_URL" -f agente/scripts/bbdd/neon_esquema.sql     (desde la raiz del repo)
--        o pegarlo en el SQL Editor de la consola de Neon.
--
--  Todo se crea en el esquema  public  de la base de datos de la cadena de conexión
--  (en Neon, por defecto  neondb ). El código no cualifica esquemas ni toca search_path.
-- =============================================================================


-- -----------------------------------------------------------------------------
--  1. Extensión pgvector
-- -----------------------------------------------------------------------------
--  Disponible en Neon sin pedir nada. En el código la ejecuta rag.py:32 (conectar()).
CREATE EXTENSION IF NOT EXISTS vector;


-- -----------------------------------------------------------------------------
--  2. RAG · tabla de fragmentos          (origen: agente/rag.py:67)
-- -----------------------------------------------------------------------------
--  Un fragmento = una regla de la política de gastos (cada línea "- " de agente/docs/*.txt).
--  El nombre está en config.py: TABLA_RAG = "gastos_fragmentos".
--  384 dimensiones = las del modelo paraphrase-multilingual-MiniLM-L12-v2.
--  OJO: si algún día se cambia el modelo de embeddings, cambia esta dimensión
--  y hay que recrear la tabla y reindexar.
CREATE TABLE IF NOT EXISTS gastos_fragmentos (
    id        serial PRIMARY KEY,
    documento text,
    texto     text,
    embedding vector(384)
);


-- -----------------------------------------------------------------------------
--  3. Memoria del agente · tablas del checkpointer de LangGraph
-- -----------------------------------------------------------------------------
--  Copia fiel de las migraciones de langgraph-checkpoint-postgres 3.2.1
--  (langgraph.checkpoint.postgres.base.MIGRATIONS). Si actualizas esa librería,
--  vuelve a extraerlas en vez de editar esto a mano.

CREATE TABLE IF NOT EXISTS checkpoint_migrations (
    v INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS checkpoints (
    thread_id            TEXT  NOT NULL,
    checkpoint_ns        TEXT  NOT NULL DEFAULT '',
    checkpoint_id        TEXT  NOT NULL,
    parent_checkpoint_id TEXT,
    type                 TEXT,
    checkpoint           JSONB NOT NULL,
    metadata             JSONB NOT NULL DEFAULT '{}',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);

CREATE TABLE IF NOT EXISTS checkpoint_blobs (
    thread_id     TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    channel       TEXT NOT NULL,
    version       TEXT NOT NULL,
    type          TEXT NOT NULL,
    blob          BYTEA,
    PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
);

CREATE TABLE IF NOT EXISTS checkpoint_writes (
    thread_id     TEXT    NOT NULL,
    checkpoint_ns TEXT    NOT NULL DEFAULT '',
    checkpoint_id TEXT    NOT NULL,
    task_id       TEXT    NOT NULL,
    idx           INTEGER NOT NULL,
    channel       TEXT    NOT NULL,
    type          TEXT,
    blob          BYTEA   NOT NULL,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);

--  Migraciones 4 y 9: ajustes sobre tablas ya creadas.
ALTER TABLE checkpoint_blobs  ALTER COLUMN blob DROP NOT NULL;
ALTER TABLE checkpoint_writes ADD COLUMN IF NOT EXISTS task_path TEXT NOT NULL DEFAULT '';

--  Índices. La librería los crea con CREATE INDEX CONCURRENTLY, que sirve para no
--  bloquear una tabla en producción, pero NO puede ejecutarse dentro de una
--  transacción (y el SQL Editor de Neon envuelve el script en una). Aquí se crean
--  de forma normal: en una base recién hecha las tablas están vacías y es inmediato.
CREATE INDEX IF NOT EXISTS checkpoints_thread_id_idx       ON checkpoints(thread_id);
CREATE INDEX IF NOT EXISTS checkpoint_blobs_thread_id_idx  ON checkpoint_blobs(thread_id);
CREATE INDEX IF NOT EXISTS checkpoint_writes_thread_id_idx ON checkpoint_writes(thread_id);

--  Deja constancia de las 10 migraciones (0..9) aplicadas, igual que hace setup().
--  Sin esto, el primer setup() volvería a lanzarlas (son idempotentes, pero sobra).
INSERT INTO checkpoint_migrations (v)
SELECT generate_series(0, 9)
ON CONFLICT (v) DO NOTHING;


-- -----------------------------------------------------------------------------
--  4. Comprobación
-- -----------------------------------------------------------------------------
--  Deben aparecer 5 tablas: checkpoint_blobs, checkpoint_migrations, checkpoints,
--  checkpoint_writes y gastos_fragmentos.
SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;

--  gastos_fragmentos estará VACÍA hasta que ejecutes:  python rag.py --indexar
--  (entonces tendrá 23 filas, una por regla de agente/docs/).
SELECT count(*) AS fragmentos FROM gastos_fragmentos;
