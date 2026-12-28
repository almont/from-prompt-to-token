"""The embedding model needs different task prefixes for documents and questions."""

import httpx

from rag import ollama


def test_query_and_document_embeddings_use_their_own_prefix(monkeypatch):
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(__import__("json").loads(request.content)["input"])
        return httpx.Response(200, json={"embeddings": [[0.0]]})

    monkeypatch.setattr(ollama, "_client", httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler)))
    ollama.embed(["Where is Hoth?"], "query")
    ollama.embed(["Hoth is an ice planet."], "document")

    assert sent == [["search_query: Where is Hoth?"], ["search_document: Hoth is an ice planet."]]


def test_chat_stops_at_the_context_limit_instead_of_dropping_the_excerpts(monkeypatch):
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(__import__("json").loads(request.content))
        return httpx.Response(200, json={"message": {"content": "ok"}})

    monkeypatch.setattr(ollama, "_client", httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler)))
    ollama.chat("system", "user")

    assert sent[0]["shift"] is False
