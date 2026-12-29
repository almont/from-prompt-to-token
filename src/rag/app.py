"""Question interface (concept: orchestration made visible).

Run with: uv run streamlit run src/rag/app.py
Shows the answer, why it was refused, the judge's verdict and the excerpts behind it.
"""

import streamlit as st

from rag import config, pipeline
from rag.grounding import CITATION

REASONS = {
    "no_results": "A busca não encontrou nenhum trecho.",
    "below_threshold": f"Nenhum trecho chegou à similaridade mínima ({config.MIN_SIMILARITY}). A pergunta parece fora da base.",
    "model": "O modelo disse que os trechos não respondem à pergunta.",
    "citation_rule": "Nenhuma frase com citação válida, ou o modelo disse na própria resposta que não encontrou.",
    "judge": "O juiz encontrou afirmações sem apoio nos trechos, então a resposta foi bloqueada.",
}


def cited_numbers(answer: str | None) -> set[int]:
    return {int(n) for n in CITATION.findall(answer or "")}


def scores(chunk) -> str:
    parts = []
    if chunk.dense_sim is not None:
        parts.append(f"similaridade {chunk.dense_sim:.3f}")
    if chunk.lexical_rank is not None:
        parts.append(f"termo {chunk.lexical_rank:.3f}")
    if chunk.rrf is not None:
        parts.append(f"RRF {chunk.rrf:.4f}")
    return " · ".join(parts) or "sem nota"


st.set_page_config(page_title="RAG local", layout="wide")
st.title("Pergunte à base Star Wars")

with st.sidebar:
    precise = st.radio("Modo", ["Rápido", "Preciso"],
                       help=f"Preciso: reescreve a pergunta para a busca e responde com {config.PRECISE_MODEL}. "
                            "Acerta mais, mas leva cerca de 1 minuto por pergunta.") == "Preciso"
    use_judge = st.toggle("Juiz LLM", value=config.USE_JUDGE,
                          help=f"{config.JUDGE_MODEL} confere se os trechos apoiam a resposta. Dobra o tempo por pergunta.")
    st.caption(f"Busca: {config.SEARCH_MODE} · top {config.TOP_K} · similaridade mínima {config.MIN_SIMILARITY}")
    st.caption(f"Resposta: {config.PRECISE_MODEL if precise else config.ANSWER_MODEL} · embedding: {config.EMBED_MODEL}")

with st.form("ask"):
    question = st.text_input("Pergunta (em inglês, como a base)")
    asked = st.form_submit_button("Perguntar")

if asked and question.strip():
    with st.spinner("Buscando e gerando..."):
        result = pipeline.answer(question.strip(), use_judge=use_judge, precise=precise)

    if result.refused:
        st.warning(result.answer)
        st.caption(f"Motivo da recusa: {REASONS.get(result.refusal_reason, result.refusal_reason)}")
        if result.refusal_reason in ("citation_rule", "judge") and result.raw_answer:
            with st.expander("Resposta bloqueada"):
                st.text(result.raw_answer)
    else:
        st.success(result.answer)
        if result.raw_answer and result.answer != result.raw_answer.strip():
            st.caption("Frases sem citação foram retiradas da resposta.")
            with st.expander("Resposta completa do modelo"):
                st.text(result.raw_answer)

    if result.judge:
        if result.judge["supported"]:
            st.caption("Juiz: aprovada. O juiz também erra; confira os trechos citados.")
        else:
            claims = result.judge.get("unsupported_claims") or [result.judge.get("error", "sem detalhe")]
            st.markdown("**Afirmações sem apoio, segundo o juiz:**\n" + "\n".join(f"- {c}" for c in claims))
    elif not result.refused:
        st.caption("Juiz desligado: a resposta só passou pela regra de citação.")

    cited = cited_numbers(result.raw_answer if result.refused else result.answer)
    if result.chunks:
        sent = result.refusal_reason not in ("no_results", "below_threshold")
        st.subheader("Trechos enviados ao modelo" if sent else "Trechos encontrados (não enviados ao modelo)")
    for i, chunk in enumerate(result.chunks, 1):
        mark = " · citado" if i in cited else ""
        with st.expander(f"[{i}] {chunk.heading_path}{mark}", expanded=i in cited):
            source = f"[{chunk.title}]({chunk.source_url})" if chunk.source_url else f"`{chunk.file}` (sem link)"
            st.caption(f"{scores(chunk)} · fonte: {source}")
            st.markdown(chunk.text)

    st.caption(" · ".join(f"{k} {v / 1000:.1f} s" for k, v in result.timings_ms.items()))
