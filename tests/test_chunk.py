from pathlib import Path

from rag.chunk import chunk_document
from rag.clean import parse_markdown

SAMPLE = (Path(__file__).parent / "fixtures" / "sample.md").read_text(encoding="utf-8")


def test_each_chunk_carries_its_heading_path():
    chunks = chunk_document(parse_markdown(SAMPLE))
    paths = [c.heading_path for c in chunks]
    assert "Sample Planet" in paths
    assert "Sample Planet > Description" in paths
    assert "Sample Planet > Description > Climate" in paths
    climate = next(c for c in chunks if c.heading_path.endswith("Climate"))
    assert climate.text == "It snows every day."


def test_packs_paragraphs_up_to_the_word_limit():
    paragraphs = "\n\n".join(" ".join(["word"] * 100) for _ in range(5))
    doc = parse_markdown(f"# T\n\n## S\n\n{paragraphs}\n")
    chunks = chunk_document(doc, max_words=250)
    assert [c.n_words for c in chunks] == [200, 200, 100]


def test_splits_an_oversized_paragraph_at_sentence_ends():
    sentence = " ".join(["word"] * 49) + " end."
    doc = parse_markdown("# T\n\n" + " ".join([sentence] * 12) + "\n")
    chunks = chunk_document(doc, max_words=250)
    assert all(c.n_words <= 250 for c in chunks)
    assert sum(c.n_words for c in chunks) == 600
    assert all(c.text.endswith("end.") for c in chunks)


def test_chunks_are_numbered_in_document_order():
    chunks = chunk_document(parse_markdown(SAMPLE))
    assert [c.ord for c in chunks] == list(range(len(chunks)))
