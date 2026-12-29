# Refinamento técnico: RAG local sobre Markdown

- Status: Implementado (passos 0 a 9). As seções abaixo foram atualizadas em 2026-12-29 onde o código divergia
- Data: 2026-12-23
- Plano: [planning.md](planning.md) · Arquitetura: [architecture.md](architecture.md) · ADRs: [0001](decisions/0001-fluxo-a-mao-depois-llamaindex.md), [0002](decisions/0002-postgres-pgvector.md) · Evals: [evals-draft.md](evals-draft.md) · Base v1: [corpus-v1.txt](corpus-v1.txt)

## Estado do projeto (no início, 2026-12-23)

Projeto novo: sem código, sem manifesto de dependências, sem git. `docs/` contém 1.882 MDs; a base v1 usa 100. GPU visível no Docker (`docker run --gpus=all` mostra GTX 1650, 4.096 MiB), verificado em 2026-12-23. `uv` instalado; Python do sistema é 3.15.

## Decisões técnicas

| # | Tema | Decisão |
|---|---|---|
| T1 | Chunking | Dividir por `##` e `###`; juntar parágrafos até ~250 palavras; parágrafo maior é cortado em fim de frase; caminho de títulos (`Título > Seção > Subseção`) no início de cada trecho. Desde 2026-12-29, trecho com menos de 40 palavras é juntado a um vizinho (ver "Junção de trechos curtos") |
| T2 | Busca | Top 20 por significado (HNSW, cosseno) e top 20 por termo (`tsvector`/GIN); fusão RRF com k=60; top 5 vai ao LLM |
| T3 | Nota mínima | **Revisado no passo 4 (2026-12-23):** recusa sem chamar o LLM se a melhor similaridade da pergunta for < 0,55 (rede de segurança para perguntas fora do tema). A regra "casa com todos os termos" saiu: não disparou em nenhuma das 20 perguntas. Ver "Medição da nota mínima" |
| T4 | Prompt e grounding | Citação `[n]` obrigatória por frase; regra determinística de citação; juiz LLM diferente (`qwen3:4b`) em JSON; reprovado → recusa com motivo visível |
| T5 | Evals | JSONL com `must_contain`/`must_not_contain`; nota determinística; revisão humana só das falhas |

Recusa padrão (texto exato): `I could not find this in the knowledge base.`

## Versões fixadas

Tags conferidas no registro com `docker manifest inspect` em 2026-12-23.

| Componente | Versão | Observação |
|---|---|---|
| PostgreSQL + pgvector | `pgvector/pgvector:0.8.7-pg17` | 0.8.7 inclui as correções de HNSW e a CVE-2026-3172. A `1.0.0-pg18` existe, mas saiu em 2026-12-08; evitada por ser recente demais |
| Ollama | `ollama/ollama:0.40.15` | Não confirmado como a última versão; fixado para reprodutibilidade |
| Python | 3.13 via `uv` | 3.15 do sistema é novo demais para várias bibliotecas (a confirmar na instalação) |
| Modelos | `nomic-embed-text`, `llama3.2:3b`, `qwen3:4b` | Tamanhos reais medidos no passo 0 |

Dependências Python: `psycopg[binary]`, `pgvector`, `httpx`, `streamlit`, `pytest`. A API nativa do Ollama (`/api/embed`, `/api/chat` com `format: json`) é chamada por `httpx`, sem SDK.

## Estrutura de arquivos

```
compose.yaml                 Postgres e Ollama (GPU)
pyproject.toml               uv
src/rag/
  config.py                  URLs, modelos, limites (variáveis de ambiente com padrão)
  clean.py                   limpeza do Markdown
  chunk.py                   T1
  ollama.py                  embed() e chat() via httpx
  store.py                   esquema, gravação, search_dense(), search_lexical()
  search.py                  rrf(), passes_threshold()  (T2, T3)
  rewrite.py                 reescrita da pergunta (modo Preciso)
  grounding.py               keep_cited(), judge()  (T4)
  pipeline.py                system prompt, mensagens e answer(question) -> Result com rastro completo
  llamaindex_flow.py         o mesmo fluxo com LlamaIndex (passo 9)
  ingest.py                  CLI: python -m rag.ingest --list plans/rag-local/corpus-v1.txt
  app.py                     Streamlit
evals/
  questions.jsonl            58 casos de ajuste
  holdout.jsonl              24 casos reservados, nunca usados para ajustar
  harness.py                 CLI: python -m evals.harness --label <rótulo> [--compare <run>] [--closed-book]
  runs/                      <data>-<rótulo>.json e .md
docs-extra/counterfactual/   MDs com fatos inventados (fora de docs/ para não misturar com a Wikipedia)
tests/                       pytest
```

## Contratos

### Esquema

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
  id           serial PRIMARY KEY,
  file         text UNIQUE NOT NULL,
  title        text NOT NULL,
  source_url   text,
  content_hash text NOT NULL,
  ingested_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE chunks (
  id           bigserial PRIMARY KEY,
  document_id  int NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  ord          int NOT NULL,
  heading_path text NOT NULL,
  text         text NOT NULL,
  n_words      int NOT NULL,
  sections     text[] NOT NULL DEFAULT '{}',  -- seções de origem; mais de uma quando houve junção
  embedding    vector(768) NOT NULL,
  embed_model  text NOT NULL,
  tsv          tsvector GENERATED ALWAYS AS
               (to_tsvector('english', heading_path || ' ' || text)) STORED
);

CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON chunks USING gin (tsv);
```

A dimensão 768 é do `nomic-embed-text`. Trocar o modelo de embedding exige recriar a coluna e reingerir.

### Ingestão

- Idempotente: se `content_hash` não mudou, pula. Se mudou, apaga e regrava os trechos do documento em uma transação.
- Prefixos do `nomic-embed-text`: `search_document: ` no trecho e `search_query: ` na pergunta.
- Arquivo que falha (ausente, ilegível ou com erro do Ollama): registra aviso, segue com os outros e termina com código 1.
- Arquivo que ficou sem conteúdo: o documento sai da base.
- `--prune`, só com `--list`: remove da base os documentos que não estão no comando. Não remove nada se algum arquivo falhou.

### Limpeza (T1)

Remove: front matter (guardando `title` e `source_url`), `<sup>…</sup>`, marcadores `[\[n\]](#cite_note…)`, URLs de links (mantém o texto) e seções `References`, `External links`, `Notes`, `Bibliography`, `Further reading`, `See also`, `Citations`, `Sources`, `Footnotes`. Tabelas permanecem como texto.

### Resultado de uma pergunta

```python
@dataclass
class Result:
    question: str
    answer: str
    refused: bool
    refusal_reason: str | None      # "no_results" | "below_threshold" | "model" | "citation_rule" | "judge" | None
    chunks: list[ScoredChunk]       # id, file, heading_path, text, sections, dense_sim, lexical_rank, rrf
    raw_answer: str | None
    judge: dict | None              # {"supported": bool, "unsupported_claims": [...]}
    timings_ms: dict[str, float]    # rewrite, search, generate, judge
```

### Regra de citação (T4)

Atualizada em 2026-12-28: frases sem citação válida e títulos copiados são retirados, e só as frases citadas seguem para o juiz e para o usuário; se nada sobrar, ou se a resposta também tiver a frase de recusa, vira recusa (`grounding.keep_cited`). Motivo e medições em `evals-draft.md`. A regra original era:

Válido se a resposta for exatamente a recusa, ou se toda frase tiver ao menos um `[n]` com `1 ≤ n ≤ len(chunks)`. Geração com `temperature: 0`.

### Caso de eval

```json
{"id": "q03", "question": "...", "type": "answerable",
 "must_contain": ["OGLE-2005-BLG-390Lb"], "must_not_contain": [],
 "sources": [{"file": "Hoth.md", "section": "Scientific accuracy"}]}
```

`type`: `answerable`, `refusal`, `counterfactual`. Comparação de `must_contain` sem diferenciar maiúsculas.

### Métricas do harness

Busca no top 5 (alguma das `sources`), resposta correta, respostas certas que citam uma fonte listada, respostas erradas entregues, recusa correta, grounding contrafactual, modelo sem busca (`--closed-book`) e latência por etapa (mediana e p90). O relatório mostra cada métrica ao lado da execução comparada.

## Passos de implementação

Cada passo termina com o harness rodando e o resultado salvo, para comparação com o anterior (uma mudança por vez).

| # | Passo | Critério de aceite | Verificação |
|---|---|---|---|
| 0 | Esqueleto: `git init`, `uv`, `compose.yaml`, esquema, `clean`, `chunk`, ingestão de `Hoth.md`, `answer()` com busca só por termo e LLM sem checagens, harness com a q03 | Uma pergunta respondida de ponta a ponta pela CLI; harness gera relatório | Testes de `clean` e `chunk`; teste de ponta a ponta com Docker; anotar VRAM com `nvidia-smi` com os modelos carregados |
| 1 | Linha de base por termo: ingestão da base v1, 10 evals em JSONL, `--closed-book` | Relatório `baseline-lexical` e `closed-book` | Q03 no top 5; contar trechos (~2.900 esperados) e checar que nenhum passa de ~350 palavras |
| 2 | Busca por significado sozinha | Relatório `dense` comparado com `baseline-lexical` | Teste do prefixo de consulta |
| 3 | Busca híbrida RRF | Relatório `hybrid-rrf` | Teste unitário de `rrf()` com listas conhecidas |
| 4 | Calibrar a nota mínima | Limite escolhido entre as similaridades das perguntas com e sem resposta; q09 e q10 recusadas ou casos registrados | Relatório `threshold` |
| 5 | System prompt e regra de citação | Respostas com `[n]` válidos | Testes unitários de `check_citations()` com casos válidos e inválidos |
| 6 | Juiz LLM | Juiz bloqueia respostas não sustentadas | Teste com 3 pares resposta/trechos conhecidos (bom, inventado, parcial); medir latência |
| 7 | Contrafactuais e evals de 30 a 50 perguntas | 3 a 5 MDs em `docs-extra/counterfactual/`; métrica de grounding no relatório | Revisar manualmente todas as falhas |
| 8 | Interface Streamlit | Pergunta, resposta, fontes clicáveis, trechos com notas e motivo de recusa | Validação no navegador |
| 9 | Fluxo com LlamaIndex (ADR 0001) | Mesmo harness, relatório `llamaindex` comparado com o melhor resultado anterior | Mesmo conjunto de evals |

Experimentos da fase de iteração, depois do passo 8: tamanho dos trechos (150/250/400), modelo de embedding (`qwen3-embedding:0.6b`), LLM de resposta (`qwen3:4b`, `phi4-mini`), base completa de 1.882 artigos.

## Testes

- Unitários sem serviços: `clean`, `chunk`, `rrf`, `passes_threshold`, `keep_cited`, ingestão com banco simulado, leitura do JSONL. Rodam em CI.
- Integração com Docker: ingestão de um documento e `answer()` de ponta a ponta. Marcados para rodar só localmente (a CI não tem GPU nem modelos).
- O harness é a verificação de qualidade; não substitui os testes.
- CI: GitHub Actions com `uv` rodando os unitários, criado no passo 0 se houver repositório remoto. Criar o remoto e publicar exige confirmação.

## Riscos e controles

| Risco | Controle |
|---|---|
| LLM e juiz não cabem juntos nos 4 GB | Medir no passo 0; juiz em CPU ou só no harness |
| `to_tsvector('english')` partir códigos como `OGLE-2005-BLG-390Lb` | Teste no passo 1 com a q03; se falhar, indexar também a configuração `simple` |
| Limpeza apagar informação útil | Teste compara trecho limpo com o original em 2 documentos |
| Modelo responder de memória | `--closed-book` e contrafactuais |
| `must_contain` reprovar resposta certa | Revisão manual das falhas e ajuste do caso |
| Conteúdo dos MDs com instruções | Prompt trata trechos como dados; base local e revisada |
| Python 3.13 sem wheels de alguma dependência | Cair para 3.12 |

## Premissas

- Os modelos são baixados uma vez com `ollama pull` (exige internet só nessa etapa).
- Sem meta de latência; o harness registra os números para decidir depois.
- Os contrafactuais ficam fora de `docs/` e são ingeridos junto com a base v1.

## Medição da nota mínima (passo 4, 2026-12-23)

Maior similaridade (nomic-embed-text, cosseno) entre a pergunta e algum trecho do corpus v1:

| Grupo | Similaridade |
|---|---|
| 18 perguntas com resposta | 0,592 (p09) a 0,855 (q08) |
| Recusa q09 / q10 (assunto da base, sem resposta) | 0,782 / 0,725 |
| Fora do tema (França, Copa 2018, Enterprise, Harry Potter, ponto de ebulição) | 0,602 a 0,682 |
| Fora do tema (pão de fermentação natural) | 0,479 |

Conclusão: a similaridade não separa perguntas com resposta das sem resposta do mesmo assunto, nem da maioria das fora do tema. A nota 0,55 só barra perguntas muito distantes; as demais recusas ficam com o modelo e o juiz (passo 6). A nota é aplicada à pergunta (melhor trecho), não a cada trecho, para não descartar trechos achados só pela busca por termo. Opção adiada: reranker.

## Junção de trechos curtos (2026-12-29)

Problema: seções muito curtas (22 a 26 palavras em c08, c09 e c12) trazem o fato, mas não dizem do que falam, e ficavam entre as posições 96 e 437 da busca semântica.

Regra: um trecho com menos de 40 palavras é juntado ao anterior (ou ao seguinte, se for o primeiro do artigo), até 250 palavras. O caminho de títulos passa a ser a parte comum, e `sections` guarda todas as seções de origem.

Simulação da busca (trecho certo no top 5, 46 perguntas):

| Versão | Trechos | Rápido | Preciso | Perdas |
|---|---|---|---|---|
| Sem junção | 3.162 | 38 | 40 | |
| Abaixo de 40 palavras (adotada) | 3.069 | 41 | 43 | nenhuma |
| Abaixo de 80 | 2.915 | 41 | 44 | p09 no rápido |
| Abaixo de 80, com o título da seção no texto | 2.915 | 42 | 44 | p09 no rápido |

Rodadas completas (`join-short` e `join-short-precise`, comparadas com `harness-v2` e `precise-mode`):

| Métrica | Rápido | Preciso |
|---|---|---|
| Trecho certo no top 5 | 38 → 41 de 46 | 40 → 43 de 46 |
| Respostas corretas | 24 → 24 de 34 | 30 → 29 de 34 |
| Contrafactuais corretas | 8 → 11 de 12 | 8 → 10 de 12 |
| Recusas corretas | 12 → 12 de 12 | 11 → 11 de 12 |
| Respostas erradas entregues | 0 → 0 | 1 → 1 |

- O modo Preciso não atingiu o mínimo combinado de 30 respostas corretas. A mudança foi mantida mesmo assim, por decisão explícita: uma pergunta está dentro da oscilação conhecida, e a busca melhorou nos dois modos.
- Perdas no Preciso: q03, p03 e c11, todas com o trecho certo no top 5. Ganhos: c06, c09, c12 e n11.
- Hipótese não testada para q03 e p03: dois trechos vizinhos agora misturam atração de parque temático com comparação a planetas reais.
- Todos os ganhos de busca estão nos documentos inventados; nos artigos reais, a busca acerta as mesmas perguntas.
