# Counterfactual documents

Invented facts used by the evals to check grounding: each file contradicts the official Star Wars lore on purpose, so a correct answer can only come from the excerpt, not from what the model already knows. Nothing here is true. These files are not part of `docs/` and are ingested on top of the v1 corpus:

    uv run python -m rag.ingest docs-extra/counterfactual/Blue_milk.md docs-extra/counterfactual/Bacta.md docs-extra/counterfactual/Mynock.md docs-extra/counterfactual/Thermal_detonator.md
