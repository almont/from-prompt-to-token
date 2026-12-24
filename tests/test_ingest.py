"""ingest_file skips unchanged files unless forced (no services)."""

import hashlib

from rag import ingest


def test_force_reingests_a_file_whose_hash_is_unchanged(tmp_path, monkeypatch):
    path = tmp_path / "Hoth.md"
    path.write_text("# Hoth\n\nHoth is an ice planet.\n")
    monkeypatch.setattr(ingest.store, "document_hash", lambda conn, name: hashlib.sha256(path.read_bytes()).hexdigest())
    monkeypatch.setattr(ingest.ollama, "embed", lambda texts, kind: [[0.0]] * len(texts))
    saved = []
    monkeypatch.setattr(ingest.store, "replace_document", lambda *args: saved.append(args[1]))

    assert ingest.ingest_file(None, path) == "unchanged"
    assert ingest.ingest_file(None, path, force=True) == "1 chunks"
    assert saved == ["Hoth.md"]
