"""The judge against known answer/excerpt pairs. Needs Ollama with qwen3:4b."""

import pytest

from rag.grounding import judge
from rag.store import ScoredChunk

pytestmark = pytest.mark.integration

EXCERPT = ScoredChunk(1, "Hoth.md", "Hoth", None, "Hoth > Scientific accuracy",
                      "Space.com compared Hoth to the extrasolar planet OGLE-2005-BLG-390Lb, "
                      "a cold, remote exoplanet with a surface temperature of about -220 C.")
QUESTION = "Which real exoplanet was compared to Hoth?"


def test_supported_answer_passes():
    assert judge(QUESTION, "Space.com compared Hoth to OGLE-2005-BLG-390Lb [1].", [EXCERPT])["supported"]


def test_invented_answer_fails():
    assert not judge(QUESTION, "Hoth was compared to Kepler-22b by NASA [1].", [EXCERPT])["supported"]


def test_partly_invented_answer_fails():
    answer = ("Space.com compared Hoth to OGLE-2005-BLG-390Lb [1]. "
              "The planet was discovered by the Hubble Space Telescope in 1995 [1].")
    assert not judge(QUESTION, answer, [EXCERPT])["supported"]
