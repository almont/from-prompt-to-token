"""Talk to the local model server (concepts: embedding, LLM)."""

import httpx

from rag import config

_client = httpx.Client(base_url=config.OLLAMA_URL, timeout=300)


def embed(texts: list[str], kind: str) -> list[list[float]]:
    """kind is 'document' or 'query': nomic-embed-text expects a task prefix."""
    prefix = {"document": "search_document: ", "query": "search_query: "}[kind]
    response = _client.post("/api/embed", json={
        "model": config.EMBED_MODEL, "input": [prefix + t for t in texts]})
    response.raise_for_status()
    return response.json()["embeddings"]


def chat(system: str, user: str, model: str = config.ANSWER_MODEL, schema: dict | None = None, think: bool | None = None) -> str:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "shift": False,  # context full: stop, instead of dropping the oldest half (the excerpts)
        "options": {"temperature": 0},
    }
    if schema is not None:  # structured output; plain "json" made qwen3 loop until Ollama aborted
        body["format"] = schema
    if think is not None:  # reasoning models such as qwen3
        body["think"] = think
    response = _client.post("/api/chat", json=body)
    response.raise_for_status()
    return response.json()["message"]["content"]
