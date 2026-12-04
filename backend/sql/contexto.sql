CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS rag;
CREATE TABLE IF NOT EXISTS rag.fragmentos (
    id text PRIMARY KEY, fuente text NOT NULL, contenido text NOT NULL,
    embedding vector(384) NOT NULL
);
GRANT USAGE ON SCHEMA rag TO readonly_user;
GRANT SELECT ON rag.fragmentos TO readonly_user;
