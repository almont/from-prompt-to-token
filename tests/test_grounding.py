import pytest

from rag import config
from rag.grounding import check_citations


@pytest.mark.parametrize("answer", [
    "It was filmed on Djerba [1].",
    "It was filmed on Djerba. [1]",                       # citation after the period
    "[2] Space.com compared Hoth to OGLE-2005-BLG-390Lb.",  # citation before the sentence
    "Lawson is McGregor's uncle [2] [3]. He played Wedge [1].",
    "The town is on [Djerba] in [Tunisia] [1].",          # leftover wiki link brackets are not citations
    "The turret was removed. [1] Later designs omitted it. [2]",  # q02: citation after each period
    "[1] Hoth is cold. [2] It has wampas.",                # citation before each sentence
    config.REFUSAL,
])
def test_valid_answers(answer):
    assert check_citations(answer, n_chunks=3)


@pytest.mark.parametrize("answer", [
    "It was filmed on Djerba.",                          # no citation
    "It was filmed on Djerba [1]. It is in Tunisia.",    # second sentence uncited
    "It was filmed on Djerba [4].",                      # only 3 excerpts
    "It was filmed on Djerba [0].",
    "[1]",                                               # citation with no content (seen in prompt-v2)
    "[1] [2]",
    "",
])
def test_invalid_answers(answer):
    assert not check_citations(answer, n_chunks=3)


from rag.grounding import parse_verdict  # noqa: E402


def test_verdict_parsed_from_judge_json():
    assert parse_verdict('{"supported": true, "unsupported_claims": []}') == {
        "supported": True, "unsupported_claims": []}
    assert parse_verdict('{"supported": false, "unsupported_claims": ["A-wing"]}')["supported"] is False


@pytest.mark.parametrize("raw", ["not json", "{}", '{"supported": "yes"}', "[true]"])
def test_unreadable_verdict_counts_as_unsupported(raw):
    verdict = parse_verdict(raw)
    assert verdict["supported"] is False and "error" in verdict


def test_empty_answer_fails_the_citation_rule():
    """A reasoning model that fills the context before answering returns empty text."""
    from rag.grounding import check_citations

    assert not check_citations("", 5)


def test_initials_in_a_name_do_not_end_the_sentence():
    from rag.grounding import check_citations

    assert check_citations("It was drawn by director J. J. Abrams. [2] The sketch was a ball. [2]", 5)
    assert not check_citations("It was drawn by director J. J. Abrams. The sketch was a ball. [2]", 5)
