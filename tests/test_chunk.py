from pathlib import Path

from rag.chunk import chunk_document
from rag.clean import parse_markdown

SAMPLE = (Path(__file__).parent / "fixtures" / "sample.md").read_text(encoding="utf-8")


def test_each_chunk_carries_its_heading_path():
    chunks = chunk_document(parse_markdown(SAMPLE), join_below=0)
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


def _doc(*sections):
    """sections: (heading line, number of words); the article title is always T."""
    return parse_markdown("# T\n\n" + "\n\n".join(
        f"{heading}\n\n{' '.join([f'w{i}'] * words)}" if heading else " ".join([f"w{i}"] * words)
        for i, (heading, words) in enumerate(sections)) + "\n")


def _shape(*sections, **options):
    return [(c.heading_path, c.sections, c.n_words) for c in chunk_document(_doc(*sections), **options)]


def test_a_short_chunk_joins_the_one_before_it():
    assert _shape((None, 100), ("## A", 39), ("## B", 100)) == [
        ("T", ["T", "T > A"], 139), ("T > B", ["T > B"], 100)]


def test_a_short_first_chunk_joins_the_one_after_it():
    assert _shape((None, 10), ("## A", 100)) == [("T", ["T", "T > A"], 110)]


def test_chunks_at_the_limit_stay_apart():
    assert [n for *_, n in _shape((None, 40), ("## A", 40))] == [40, 40]


def test_joining_never_exceeds_the_word_limit():
    assert [n for *_, n in _shape((None, 230), ("## A", 21), ("## B", 230))] == [230, 21, 230]
    assert [n for *_, n in _shape((None, 230), ("## A", 20))] == [250]


def test_a_joined_chunk_keeps_the_heading_path_its_parts_share():
    joined = _shape(("## A", 100), ("### X", 100), ("### Y", 10))[-1]
    assert joined == ("T > A", ["T > A > X", "T > A > Y"], 110)


def test_joined_text_keeps_every_paragraph_and_the_order():
    chunks = chunk_document(_doc((None, 2), ("## A", 2), ("## B", 2)))
    assert [(c.ord, c.text) for c in chunks] == [(0, "w0 w0\n\nw1 w1\n\nw2 w2")]
