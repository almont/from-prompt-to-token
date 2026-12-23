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
