"""CLI: load Markdown files into the store (concepts: chunking, embedding, vector database).

    uv run python -m rag.ingest docs/Hoth.md
    uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt
    uv run python -m rag.ingest --force --list plans/rag-local/corpus-v1.txt   # after changing clean/chunk
    uv run python -m rag.ingest --prune --list <list>   # also remove every stored document not in this command

A file that fails is skipped and the others continue; the exit code is then 1.
"""

import argparse
import hashlib
import sys
from pathlib import Path

import httpx

from rag import ollama, store
from rag.chunk import chunk_document
from rag.clean import parse_markdown

BATCH = 32


def ingest_file(conn, path: Path, force: bool = False) -> str:
    raw = path.read_text(encoding="utf-8")
    content_hash = hashlib.sha256(raw.encode()).hexdigest()
    if not force and store.document_hash(conn, path.name) == content_hash:
        return "unchanged"
    doc = parse_markdown(raw, fallback_title=path.stem)
    chunks = chunk_document(doc)
    if not chunks:  # do not leave the previous version searchable
        return "empty, removed from the store" if store.delete_document(conn, path.name) else "empty"
    texts = [f"{c.heading_path}\n\n{c.text}" for c in chunks]
    embeddings = [e for i in range(0, len(texts), BATCH) for e in ollama.embed(texts[i:i + BATCH], "document")]
    store.replace_document(conn, path.name, doc.title, doc.source_url, content_hash, chunks, embeddings)
    return f"{len(chunks)} chunks"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--list", type=Path, help="text file with one file name per line, read from --docs")
    parser.add_argument("--docs", type=Path, default=Path("docs"))
    parser.add_argument("--force", action="store_true",
                        help="re-ingest unchanged files, e.g. after changing the cleaning or chunking code")
    parser.add_argument("--prune", action="store_true",
                        help="remove stored documents that are not in this command (needs --list; "
                             "does nothing if any file was skipped)")
    args = parser.parse_args(argv)
    paths = list(args.files)
    if args.list:
        paths += [args.docs / name for name in args.list.read_text().split()]
    if not paths:
        parser.error("give files or --list")
    if args.prune and not args.list:
        parser.error("--prune needs --list: it removes every stored document not in this command")

    skipped = 0

    with store.connect() as conn:
        store.init_schema(conn)
        for path in paths:
            try:
                print(f"{path.name}: {ingest_file(conn, path, args.force)}")
            except (OSError, UnicodeDecodeError, httpx.HTTPError) as error:
                skipped += 1
                print(f"{path.name}: skipped ({error})", file=sys.stderr)
        if args.prune and not skipped:
            for file in sorted(set(store.document_files(conn)) - {path.name for path in paths}):
                store.delete_document(conn, file)
                print(f"{file}: removed")
    if skipped:
        print(f"{skipped} of {len(paths)} files skipped" + ("; nothing pruned" if args.prune else ""), file=sys.stderr)
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
