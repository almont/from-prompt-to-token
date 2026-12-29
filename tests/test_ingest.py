"""Ingestion rules, with a fake store and a fake model server (no services)."""

import hashlib
from contextlib import nullcontext

import httpx
import pytest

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


@pytest.fixture
def stored(monkeypatch):
    """The fake store: file name -> content hash. embed fails for texts that mention BROKEN."""
    files = {}

    def embed(texts, kind):
        if any("BROKEN" in t for t in texts):
            raise httpx.ConnectError("model server is down")
        return [[0.0]] * len(texts)

    monkeypatch.setattr(ingest.ollama, "embed", embed)
    monkeypatch.setattr(ingest.store, "connect", lambda: nullcontext())
    monkeypatch.setattr(ingest.store, "init_schema", lambda conn: None)
    monkeypatch.setattr(ingest.store, "document_hash", lambda conn, name: files.get(name))
    monkeypatch.setattr(ingest.store, "replace_document",
                        lambda conn, name, title, url, content_hash, *_: files.update({name: content_hash}))
    monkeypatch.setattr(ingest.store, "delete_document", lambda conn, name: files.pop(name, None) is not None,
                        raising=False)
    monkeypatch.setattr(ingest.store, "document_files", lambda conn: sorted(files), raising=False)
    return files


def _write(folder, **texts):
    for name, text in texts.items():
        (folder / f"{name}.md").write_text(text)
    names = folder / "list.txt"
    names.write_text("\n".join(f"{name}.md" for name in texts))
    return ["--docs", str(folder), "--list", str(names)]


def test_a_file_that_became_empty_leaves_the_store(tmp_path, stored):
    args = _write(tmp_path, A="# A\n\nText.\n")
    assert ingest.main(args) == 0 and list(stored) == ["A.md"]
    (tmp_path / "A.md").write_text("---\ntitle: A\n---\n")
    assert ingest.main(args) == 0
    assert stored == {}


@pytest.mark.parametrize("bad", ["missing", "not utf-8", "model server error"])
def test_a_failed_file_does_not_stop_the_others_and_the_exit_code_says_so(tmp_path, stored, capsys, bad):
    args = _write(tmp_path, A="# A\n\nText.\n", B="# B\n\nBROKEN\n", C="# C\n\nText.\n")
    if bad == "missing":
        (tmp_path / "B.md").unlink()
    elif bad == "not utf-8":
        (tmp_path / "B.md").write_bytes(b"\xff\xfe\xfa")
    assert ingest.main(args) == 1
    assert sorted(stored) == ["A.md", "C.md"]
    assert "B.md: skipped" in capsys.readouterr().err


def test_documents_outside_the_command_stay_unless_pruned(tmp_path, stored, capsys):
    stored["Old.md"] = "hash"
    args = _write(tmp_path, A="# A\n\nText.\n")
    assert ingest.main(args) == 0 and "Old.md" in stored
    assert ingest.main([*args, "--prune"]) == 0
    assert list(stored) == ["A.md"]
    assert "Old.md: removed" in capsys.readouterr().out


def test_prune_removes_nothing_when_a_file_failed(tmp_path, stored):
    stored["Old.md"] = "hash"
    args = _write(tmp_path, A="# A\n\nText.\n", B="# B\n\nBROKEN\n")
    assert ingest.main([*args, "--prune"]) == 1
    assert sorted(stored) == ["A.md", "Old.md"]


def test_prune_needs_a_list(tmp_path, stored):
    """ingest --prune docs/Hoth.md would otherwise empty the rest of the knowledge base."""
    stored["Old.md"] = "hash"
    _write(tmp_path, A="# A\n\nText.\n")
    with pytest.raises(SystemExit) as stopped:
        ingest.main([str(tmp_path / "A.md"), "--prune"])
    assert stopped.value.code == 2 and list(stored) == ["Old.md"]
