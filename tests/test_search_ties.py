"""Tied results keep the same order whatever order the rows were stored in. Needs Postgres.

Temporary tables shadow the real ones for this connection only, so the knowledge base is not touched.
"""

import pytest

from rag import config, ollama, store

pytestmark = pytest.mark.integration

ROWS = [("A.md", 1), ("A.md", 2), ("B.md", 1), ("C.md", 1), ("C.md", 2)]


def tied_store(rows):
    conn = store.connect()
    conn.execute(f"""
        CREATE TEMP TABLE documents (id int, file text, title text, source_url text);
        CREATE TEMP TABLE chunks (id bigserial, document_id int, ord int, heading_path text, text text, sections text[],
                                  embedding vector({config.EMBED_DIM}), tsv tsvector);
    """)
    vector = "[" + ",".join(["1"] * config.EMBED_DIM) + "]"
    files = list(dict.fromkeys(file for file, _ in rows))
    for i, file in enumerate(files):
        conn.execute("INSERT INTO documents VALUES (%s, %s, %s, NULL)", (i, file, file))
    for file, ord_ in rows:
        conn.execute("INSERT INTO chunks (document_id, ord, heading_path, text, sections, embedding, tsv) "
                     "VALUES (%s, %s, %s, 'Hoth', %s, %s, to_tsvector('english', 'Hoth'))",
                     (files.index(file), ord_, f"{file}#{ord_}", [file, f"{file} > S"], vector))
    return conn


@pytest.mark.parametrize("search", [store.search_lexical, store.search_dense])
@pytest.mark.parametrize("rows", [ROWS, ROWS[::-1]], ids=["stored in order", "stored in reverse"])
def test_ties_are_ordered_by_file_and_position(monkeypatch, search, rows):
    monkeypatch.setattr(ollama, "embed", lambda texts, kind: [[1.0] * config.EMBED_DIM])
    with tied_store(rows) as conn:
        assert [c.heading_path for c in search(conn, "Hoth")] == [f"{f}#{o}" for f, o in ROWS]
        assert search(conn, "Hoth")[0].sections == ["A.md", "A.md > S"]
        if search is store.search_lexical:
            assert [c.heading_path for c in search(conn, "Hoth", limit=2)] == ["A.md#1", "A.md#2"]
