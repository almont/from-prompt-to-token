# ADR 0002: PostgreSQL com pgvector como banco vetorial

- Status: Aceita
- Data: 2026-12-23

## Contexto

A busca precisa combinar significado (vetores) e termo exato (códigos como "OGLE-2005-BLG-390Lb"). O design de referência na AWS usa Aurora PostgreSQL com pgvector, índice HNSW e índice GIN. Pela ADR 0001, a busca híbrida é escrita à mão, e depois o LlamaIndex precisa conseguir usar o mesmo banco.

## Opções

| Critério | A. Postgres + pgvector | B. Qdrant | C. SQLite + sqlite-vec + FTS5 |
|---|---|---|---|
| Igual ao design AWS | Sim | Não | Não |
| Busca híbrida à mão | Sim, em SQL | Pronta na API | Sim |
| LlamaIndex | `PGVectorStore` com `hybrid_search` | `enable_hybrid` | Não verificado |
| Infraestrutura | 1 container | 1 container | Arquivo |
| Risco | Ajuste de índice e consulta | Outra API | Maturidade não verificada |

## Decisão

A. PostgreSQL com pgvector em Docker. Uma tabela de trechos com texto, título, fonte, vetor e coluna `tsvector` (configuração `english`); índice HNSW no vetor e GIN no `tsvector`. A combinação das duas listas é escrita em SQL ou Python.

## Consequências

- Os índices e a consulta espelham o sistema da AWS.
- A busca híbrida não vem pronta: mais trabalho, mais aprendizado.
- Trocar o modelo de embedding exige recriar os vetores; com a base v1, leva minutos.

## Reversibilidade

Média. Recriar os vetores em outro banco é rápido; a busca em SQL seria reescrita.

## Fontes (consultadas em 2026-12-23)

- pgvector 0.8.7 (2026-10-01) e uma 1.0.0 (2026-12-08) listada apenas no PGXN, não confirmada no GitHub: https://pgxn.org/dist/vector/CHANGELOG.html
- CVE-2026-3172 corrigida na 0.8.2: https://www.postgresql.org/about/news/pgvector-082-released-3245
- Releases: https://www.github.com/pgvector/pgvector/releases
- Qdrant 1.20.3 (2026-12-01): https://qdrant.tech/changelog/
- Busca híbrida no Qdrant: https://qdrant.tech/documentation/search-tuning/hybrid-search/
- LlamaIndex Postgres: https://developers.llamaindex.ai/python/examples/vector_stores/postgres
- LlamaIndex Qdrant híbrido: https://developers.llamaindex.ai/python/examples/vector_stores/qdrant_hybrid

Pendente para o refining: fixar uma tag conferida da imagem Docker do pgvector.
