"""LlamaIndex flow (ADR 0001, step 9) without services: node building and result mapping."""

from llama_index.core.schema import NodeWithScore, TextNode

from rag import config, llamaindex_flow as li

DOC = """---
title: "Hoth"
source_url: "https://en.wikipedia.org/wiki/Hoth"
---
# Hoth

Hoth is an ice planet.

## Scientific accuracy

Space.com compared Hoth to OGLE-2005-BLG-390Lb.

### Asteroids

""" + " ".join(["word"] * 400) + ".\n"


def test_nodes_carry_heading_path_and_source_and_respect_the_word_limit(tmp_path):
    path = tmp_path / "Hoth.md"
    path.write_text(DOC)
    nodes = li.build_nodes(path)

    paths = [n.metadata["heading_path"] for n in nodes]
    assert paths[0] == "Hoth"
    assert "Hoth > Scientific accuracy" in paths
    assert "Hoth > Scientific accuracy > Asteroids" in paths
    assert paths.count("Hoth > Scientific accuracy > Asteroids") >= 2  # 400 words split at 250
    assert all(len(n.text.split()) <= li.MAX_WORDS for n in nodes)
    assert {n.metadata["file"] for n in nodes} == {"Hoth.md"}
    assert nodes[0].metadata["source_url"] == "https://en.wikipedia.org/wiki/Hoth"
    embedded = nodes[1].get_content(metadata_mode="embed")
    assert "heading_path: Hoth > Scientific accuracy" in embedded and "source_url" not in embedded


def _node(node_id, file, heading, score):
    node = TextNode(id_=node_id, text=f"text {node_id}",
                    metadata={"file": file, "title": "T", "source_url": None, "heading_path": heading})
    return NodeWithScore(node=node, score=score)


def test_fused_nodes_become_scored_chunks_with_dense_similarity(monkeypatch):
    fused = [_node("b", "B.md", "B > S", 0.032), _node("a", "A.md", "A", 0.016)]
    dense = [_node("a", "A.md", "A", 0.71)]
    monkeypatch.setattr(li, "retrieve", lambda question: (fused, dense))
    monkeypatch.setattr(li, "generate", lambda system, user: "Text b [1].")

    result = li.answer("Q?", use_judge=False)

    assert [(c.file, c.heading_path) for c in result.chunks] == [("B.md", "B > S"), ("A.md", "A")]
    assert result.chunks[0].rrf == 0.032 and result.chunks[0].dense_sim is None
    assert result.chunks[1].dense_sim == 0.71
    assert not result.refused and result.answer == "Text b [1]."


def test_below_threshold_is_refused_without_calling_the_model(monkeypatch):
    weak = [_node("a", "A.md", "A", 0.40)]
    monkeypatch.setattr(li, "retrieve", lambda question: (weak, weak))
    monkeypatch.setattr(li, "generate", lambda *a: (_ for _ in ()).throw(AssertionError("LLM called")))

    result = li.answer("How do I bake bread?", use_judge=False)

    assert result.refused and result.refusal_reason == "below_threshold"
    assert result.answer == config.REFUSAL


def test_italic_h1_is_not_repeated_after_the_title(tmp_path):
    path = tmp_path / "Star_Wars_Holiday_Special.md"
    path.write_text('---\ntitle: "Star Wars Holiday Special"\n---\n# *Star Wars Holiday Special*\n\n'
                    "A 1978 TV special.\n\n## Production\n\nCBS pitched it.\n")
    paths = [n.metadata["heading_path"] for n in li.build_nodes(path)]
    assert paths == ["Star Wars Holiday Special", "Star Wars Holiday Special > Production"]
