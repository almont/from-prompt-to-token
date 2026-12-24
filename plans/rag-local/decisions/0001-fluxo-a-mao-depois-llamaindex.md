# ADR 0001: Fluxo RAG escrito à mão primeiro, LlamaIndex depois

- Status: Aceita
- Data: 2026-12-23

## Contexto

O projeto existe para praticar 14 conceitos (chunking, embedding, busca híbrida, orquestração, evals e outros). Frameworks de RAG escondem esses passos. Ao mesmo tempo, o mercado usa LangChain/LangGraph e LlamaIndex, e saber usá-los tem valor.

## Opções

| Opção | Aprendizado | Valor de mercado | Custo |
|---|---|---|---|
| A. Só à mão, bibliotecas nas bordas | Alto | Médio | Menor |
| B. Só LlamaIndex | Médio | Médio-alto | Menor no início; depuração difícil |
| A + B. À mão primeiro, LlamaIndex no fim com os mesmos evals | Alto | Alto | Uma fase extra |

## Decisão

A + B. O fluxo principal (chunking, embedding, busca híbrida, nota mínima, prompt, geração, checagem de grounding, harness) é escrito à mão, com uma função por conceito. Bibliotecas só para acesso ao banco, cliente HTTP dos modelos e interface. Em uma fase final, o mesmo fluxo é refeito com LlamaIndex e comparado pelo mesmo harness.

## Consequências

- Cada resposta pode ser rastreada até o passo que falhou.
- Recursos prontos (re-ranking, integrações) dão mais trabalho.
- O harness e o conjunto de evals precisam ser independentes da implementação, para servir às duas versões.

## Reversibilidade

Adotar o framework antes é possível mantendo o harness; o código do fluxo seria descartado.

## Fontes (consultadas em 2026-12-23)

Não há pesquisa com método publicado sobre adoção em produção; as fontes abaixo são opinião de praticantes.

- https://www.ovaledge.com/blog/rag-frameworks?hs_amp=true
- https://dev.to/triaxo_dev_58d0695abd39a8/production-rag-in-2026-what-actually-works-59ac
- https://blog.premai.io/langchain-vs-llamaindex-2026-complete-production-rag-comparison
- https://dev.to/lycore/langchain-vs-llamaindex-in-2026-what-we-actually-use-and-why-52eb
