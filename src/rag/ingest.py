"""CLI: load Markdown files into the store (concepts: chunking, embedding, vector database).

    uv run python -m rag.ingest docs/Hoth.md
    uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt
    uv run python -m rag.ingest --force --list plans/rag-local/corpus-v1.txt   # after changing clean/chunk
"""

import argparse
import hashlib
import sys
from pathlib import Path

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
    if not chunks:
        return "empty"
    texts = [f"{c.heading_path}\n\n{c.text}" for c in chunks]
    embeddings = [e for i in range(0, len(texts), BATCH) for e in ollama.embed(texts[i:i + BATCH], "document")]
    store.replace_document(conn, path.name, doc.title, doc.source_url, content_hash, chunks, embeddings)
    return f"{len(chunks)} chunks"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--list", type=Path, help="text file with one file name per line, read from --docs")
    parser.add_argument("--docs", type=Path, default=Path("docs"))
    parser.add_argument("--force", action="store_true",
                        help="re-ingest unchanged files, e.g. after changing the cleaning or chunking code")
    args = parser.parse_args()
    paths = list(args.files)
    if args.list:
        paths += [args.docs / name for name in args.list.read_text().split()]
    if not paths:
        parser.error("give files or --list")

    with store.connect() as conn:
        store.init_schema(conn)
        for path in paths:
            try:
                print(f"{path.name}: {ingest_file(conn, path, args.force)}")
            except (OSError, UnicodeDecodeError) as error:
                print(f"{path.name}: skipped ({error})", file=sys.stderr)


if __name__ == "__main__":
    main()
