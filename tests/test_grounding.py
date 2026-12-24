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
