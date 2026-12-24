from pathlib import Path

from rag.clean import parse_markdown

SAMPLE = (Path(__file__).parent / "fixtures" / "sample.md").read_text(encoding="utf-8")


def test_reads_title_and_source_from_front_matter():
    doc = parse_markdown(SAMPLE)
    assert doc.title == "Sample Planet"
    assert doc.source_url == "https://en.wikipedia.org/wiki/Sample_Planet"


def test_removes_citation_markers_and_link_urls_but_keeps_link_text():
    body = parse_markdown(SAMPLE).body
    assert "cite_note" not in body
    assert "<sup>" not in body
    assert "https://" not in body
    assert "fictional planet" in body
    assert "It is cold." in body


def test_drops_reference_sections():
    body = parse_markdown(SAMPLE).body
    assert "must disappear" not in body
    assert "Official site" not in body
    assert "ice caves" in body
