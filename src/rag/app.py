"""Question interface (concept: orchestration made visible).

Run with: uv run streamlit run src/rag/app.py
Shows the answer, why it was refused, the judge's verdict and the excerpts behind it.
"""

import streamlit as st

from rag import config, pipeline
from rag.grounding import CITATION

REASONS = {
    "no_results": "The search found no excerpts.",
    "below_threshold": f"No excerpt reached the minimum similarity ({config.MIN_SIMILARITY}). The question seems to be outside the knowledge base.",
    "model": "The model said the excerpts do not answer the question.",
    "citation_rule": "No sentence had a valid citation, or the model said in its own answer that it did not find one.",
    "judge": "The judge found claims the excerpts do not support, so the answer was blocked.",
}


def cited_numbers(answer: str | None) -> set[int]:
    return {int(n) for n in CITATION.findall(answer or "")}


def scores(chunk) -> str:
    parts = []
    if chunk.dense_sim is not None:
        parts.append(f"similarity {chunk.dense_sim:.3f}")
    if chunk.lexical_rank is not None:
        parts.append(f"keyword {chunk.lexical_rank:.3f}")
    if chunk.rrf is not None:
        parts.append(f"RRF {chunk.rrf:.4f}")
    return " · ".join(parts) or "no score"


st.set_page_config(page_title="Local RAG", layout="wide")
st.title("Ask the Star Wars knowledge base")

with st.sidebar:
    precise = st.radio("Mode", ["Fast", "Precise"],
                       help=f"Precise: rewrites the question for the search and answers with {config.PRECISE_MODEL}. "
                            "More accurate, but takes about 1 minute per question.") == "Precise"
    use_judge = st.toggle("LLM judge", value=config.USE_JUDGE,
                          help=f"{config.JUDGE_MODEL} checks whether the excerpts support the answer. Doubles the time per question.")
    st.caption(f"Search: {config.SEARCH_MODE} · top {config.TOP_K} · minimum similarity {config.MIN_SIMILARITY}")
    st.caption(f"Answer: {config.PRECISE_MODEL if precise else config.ANSWER_MODEL} · embedding: {config.EMBED_MODEL}")

with st.form("ask"):
    question = st.text_input("Question (in English)")
    asked = st.form_submit_button("Ask")

if asked and question.strip():
    with st.spinner("Searching and generating..."):
        result = pipeline.answer(question.strip(), use_judge=use_judge, precise=precise)

    if result.refused:
        st.warning(result.answer)
        st.caption(f"Reason for refusal: {REASONS.get(result.refusal_reason, result.refusal_reason)}")
        if result.refusal_reason in ("citation_rule", "judge") and result.raw_answer:
            with st.expander("Blocked answer"):
                st.text(result.raw_answer)
    else:
        st.success(result.answer)
        if result.raw_answer and result.answer != result.raw_answer.strip():
            st.caption("Sentences without a citation were removed from the answer.")
            with st.expander("Full model answer"):
                st.text(result.raw_answer)

    if result.judge:
        if result.judge["supported"]:
            st.caption("Judge: approved. The judge also makes mistakes; check the cited excerpts.")
        else:
            claims = result.judge.get("unsupported_claims") or [result.judge.get("error", "no details")]
            st.markdown("**Unsupported claims, according to the judge:**\n" + "\n".join(f"- {c}" for c in claims))
    elif not result.refused:
        st.caption("Judge off: the answer only passed the citation rule.")

    cited = cited_numbers(result.raw_answer if result.refused else result.answer)
    if result.chunks:
        sent = result.refusal_reason not in ("no_results", "below_threshold")
        st.subheader("Excerpts sent to the model" if sent else "Excerpts found (not sent to the model)")
    for i, chunk in enumerate(result.chunks, 1):
        mark = " · cited" if i in cited else ""
        with st.expander(f"[{i}] {chunk.heading_path}{mark}", expanded=i in cited):
            source = f"[{chunk.title}]({chunk.source_url})" if chunk.source_url else f"`{chunk.file}` (no link)"
            st.caption(f"{scores(chunk)} · source: {source}")
            st.markdown(chunk.text)

    st.caption(" · ".join(f"{k} {v / 1000:.1f} s" for k, v in result.timings_ms.items()))
