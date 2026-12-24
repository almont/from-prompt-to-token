"""Walking skeleton end-to-end test. Needs `docker compose up -d` and the models pulled."""

from pathlib import Path

import pytest

from rag import pipeline, store
from rag.ingest import ingest_file

pytestmark = pytest.mark.integration
HOTH = Path(__file__).parents[1] / "docs" / "Hoth.md"


def test_question_is_answered_from_the_ingested_document():
    with store.connect() as conn:
        store.init_schema(conn)
        ingest_file(conn, HOTH)
        result = pipeline.answer("Which real exoplanet did Space.com compare Hoth to?", conn)

    assert any(c.file == "Hoth.md" and "Scientific accuracy" in c.heading_path for c in result.chunks)
    assert "ogle-2005-blg-390lb" in result.answer.lower()


def test_each_document_is_committed_as_soon_as_it_is_ingested():
    sample = Path(__file__).parent / "fixtures" / "sample.md"
    with store.connect() as reader:
        reader.execute("DELETE FROM documents WHERE file = 'sample.md'")
    try:
        with store.connect() as writer, store.connect() as reader:
            ingest_file(writer, sample)
            seen = reader.execute("SELECT count(*) FROM documents WHERE file = 'sample.md'").fetchone()[0]
        assert seen == 1
    finally:
        with store.connect() as cleanup:
            cleanup.execute("DELETE FROM documents WHERE file = 'sample.md'")
