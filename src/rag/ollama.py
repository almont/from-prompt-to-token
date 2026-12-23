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


def chat(system: str, user: str, model: str = config.ANSWER_MODEL, json_mode: bool = False) -> str:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "options": {"temperature": 0},
    }
    if json_mode:
        body["format"] = "json"
    response = _client.post("/api/chat", json=body)
    response.raise_for_status()
    return response.json()["message"]["content"]
