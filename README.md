# from-prompt-to-token

A local RAG (retrieval-augmented generation) system over Markdown files, written by hand to learn how each piece works: chunking, embeddings, a vector database, keyword, semantic and hybrid search, prompts, grounding checks and evals.

Everything runs on one machine: PostgreSQL with pgvector and Ollama in Docker, and the Python app directly on the host.

## Status

Step 0 (walking skeleton) of [the refinement](plans/rag-local/refining.md): keyword search only, answer model without grounding checks, harness with one question. Design documents live in [plans/rag-local/](plans/rag-local/).

## Knowledge base

`docs/` holds Markdown pages exported from English Wikipedia (CC BY-SA 4.0). Only the 100 articles listed in [plans/rag-local/corpus-v1.txt](plans/rag-local/corpus-v1.txt) are tracked in git; the rest of `docs/` is ignored.

## Run it

Requirements: Docker with NVIDIA GPU access, [uv](https://docs.astral.sh/uv/).

```sh
docker compose up -d
docker compose exec ollama ollama pull llama3.2:3b
docker compose exec ollama ollama pull nomic-embed-text
uv sync --python 3.13

uv run python -m rag.ingest docs/Hoth.md                       # one file
uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt  # v1 base
uv run python -m rag.pipeline "Which real exoplanet did Space.com compare Hoth to?"
uv run python -m evals.harness --label my-run [--compare evals/runs/<previous>.json]
```

Postgres listens on `127.0.0.1:5433` and Ollama on `127.0.0.1:11434`. Override with `RAG_DATABASE_URL` and `RAG_OLLAMA_URL`.

## Tests

```sh
uv run pytest -q                 # unit tests (also in CI)
uv run pytest -q -m integration  # end to end; needs the services and models
```
