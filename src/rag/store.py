"""PostgreSQL + pgvector storage and search (concepts: vector database, keyword search)."""

from dataclasses import dataclass, field

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector

from rag import config

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id           serial PRIMARY KEY,
  file         text UNIQUE NOT NULL,
  title        text NOT NULL,
  source_url   text,
  content_hash text NOT NULL,
  ingested_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
  id           bigserial PRIMARY KEY,
  document_id  int NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  ord          int NOT NULL,
  heading_path text NOT NULL,
  text         text NOT NULL,
  n_words      int NOT NULL,
  embedding    vector({config.EMBED_DIM}) NOT NULL,
  embed_model  text NOT NULL,
  tsv          tsvector GENERATED ALWAYS AS
               (to_tsvector('english', heading_path || ' ' || text)) STORED
);

-- Heading paths of the parts of a joined chunk. Empty for rows stored before the column existed.
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS sections text[] NOT NULL DEFAULT '{{}}';

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv);
"""


@dataclass
class ScoredChunk:
    id: int
    file: str
    title: str
    source_url: str | None
    heading_path: str
    text: str
    sections: list[str] = field(default_factory=list)
    lexical_rank: float | None = None
    dense_sim: float | None = None
    rrf: float | None = None


def connect() -> psycopg.Connection:
    conn = psycopg.connect(config.DATABASE_URL, autocommit=True)  # each conn.transaction() is a real commit
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn


def init_schema(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA)
    conn.commit()


def document_hash(conn: psycopg.Connection, file: str) -> str | None:
    row = conn.execute("SELECT content_hash FROM documents WHERE file = %s", (file,)).fetchone()
    return row[0] if row else None


def document_files(conn: psycopg.Connection) -> list[str]:
    return [row[0] for row in conn.execute("SELECT file FROM documents ORDER BY file")]


def delete_document(conn: psycopg.Connection, file: str) -> bool:
    """Remove a document and its chunks; False if it was not stored."""
    return conn.execute("DELETE FROM documents WHERE file = %s", (file,)).rowcount > 0


def replace_document(conn, file, title, source_url, content_hash, chunks, embeddings) -> None:
    """Delete and rewrite one document's chunks in a single transaction (idempotent re-ingestion)."""
    with conn.transaction():
        conn.execute("DELETE FROM documents WHERE file = %s", (file,))
        doc_id = conn.execute(
            "INSERT INTO documents (file, title, source_url, content_hash) VALUES (%s, %s, %s, %s) RETURNING id",
            (file, title, source_url, content_hash),
        ).fetchone()[0]
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (document_id, ord, heading_path, text, n_words, sections, embedding, embed_model)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                [(doc_id, c.ord, c.heading_path, c.text, c.n_words, c.sections, e, config.EMBED_MODEL)
                 for c, e in zip(chunks, embeddings, strict=True)],
            )


def search_lexical(conn: psycopg.Connection, question: str, limit: int = 20) -> list[ScoredChunk]:
    """Keyword search: any question term may match (OR), ranked by ts_rank.

    ts_rank ties are common; file and position break them, so re-ingesting does not reorder results.
    """
    rows = conn.execute(
        """
        WITH q AS (
          SELECT to_tsquery('english', string_agg(lexeme, ' | ')) AS query
          FROM unnest(to_tsvector('english', %s))
        )
        SELECT c.id, d.file, d.title, d.source_url, c.heading_path, c.text, c.sections, ts_rank(c.tsv, q.query)
        FROM chunks c JOIN documents d ON d.id = c.document_id, q
        WHERE c.tsv @@ q.query
        ORDER BY 8 DESC, d.file, c.ord
        LIMIT %s
        """,
        (question, limit),
    ).fetchall()
    return [ScoredChunk(*row[:7], lexical_rank=row[7]) for row in rows]


def search_dense(conn: psycopg.Connection, question: str, limit: int = 20) -> list[ScoredChunk]:
    """Semantic search: nearest chunks by cosine distance.

    Same tie-breaker as search_lexical, for articles that repeat the same text.
    """
    from rag import ollama

    vector = Vector(ollama.embed([question], "query")[0])
    rows = conn.execute(
        """
        SELECT c.id, d.file, d.title, d.source_url, c.heading_path, c.text, c.sections, 1 - (c.embedding <=> %s) AS sim
        FROM chunks c JOIN documents d ON d.id = c.document_id
        ORDER BY c.embedding <=> %s, d.file, c.ord
        LIMIT %s
        """,
        (vector, vector, limit),
    ).fetchall()
    return [ScoredChunk(*row[:7], dense_sim=row[7]) for row in rows]
