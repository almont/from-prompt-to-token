# Arquitetura: RAG local sobre Markdown

- Status: Aprovada (sem decisões materiais em aberto)
- Data: 2026-12-23
- Plano: [planning.md](planning.md)

## Atributos de qualidade

| Atributo | Meta |
|---|---|
| Aprendizado | Cada um dos 14 conceitos visível em uma função própria |
| Qualidade | Trecho certo no top 5 em ≥ 80%; respostas corretas com fonte em ≥ 80%; recusa em 100% das perguntas sem resposta |
| Execução | Tudo local, sem chamadas externas em tempo de uso |
| Hardware | 8 núcleos, 19 GB de RAM, GTX 1650 com 4 GB |
| Latência | Sem meta numérica; medida por etapa no harness |
| Custo | Zero além da máquina |
| Escala | Base v1 com 100 artigos; base completa (1.882) como experimento |

## Contexto (C4 nível 1)

```mermaid
flowchart LR
  user([Pessoa que pergunta])
  dev([Pessoa que estuda e mede])
  sys[RAG local]
  md[(docs/*.md<br/>Wikipedia Star Wars)]
  user -- pergunta em inglês --> sys
  sys -- resposta com fonte --> user
  dev -- roda ingestão e evals --> sys
  md -- lidos na ingestão --> sys
```

## Containers (C4 nível 2)

```mermaid
flowchart LR
  user([Pessoa])
  subgraph host[Máquina local]
    ui[Interface Streamlit<br/>Python]
    core[Núcleo RAG<br/>Python, escrito à mão<br/>chunk, embed, busca híbrida,<br/>orquestração, grounding]
    ingest[Ingestão<br/>CLI Python]
    harness[Harness de evals<br/>CLI Python]
    docs[(docs/*.md)]
    evals[(evals/*.jsonl<br/>e relatórios)]
    subgraph compose[docker compose]
      pg[(PostgreSQL + pgvector<br/>HNSW + GIN)]
      ollama[Ollama com GPU<br/>LLM de resposta, LLM de checagem,<br/>modelo de embedding]
    end
  end
  user --> ui --> core
  ingest -- lê --> docs
  ingest -- vetores e texto --> pg
  ingest -- embeddings --> ollama
  core -- busca --> pg
  core -- embedding e geração --> ollama
  harness -- perguntas --> core
  harness -- lê e grava --> evals
```

Na fase final da ADR 0001, uma segunda implementação do núcleo com LlamaIndex usa o mesmo Postgres, o mesmo Ollama e o mesmo harness.

## Fluxo de uma pergunta

1. A interface envia a pergunta ao núcleo.
2. O núcleo gera o embedding da pergunta.
3. Busca por significado (HNSW) e por termo exato (`tsvector`/GIN) no Postgres; as duas listas são combinadas.
4. Trechos abaixo da nota mínima são descartados. Se nada sobrar: "não encontrei".
5. System prompt, trechos e pergunta vão ao LLM de resposta.
6. Um LLM diferente checa se a resposta está sustentada pelos trechos.
7. A resposta volta com as fontes (`title` e `source_url`).

## Convenções

- Servidor de modelos: Ollama em Docker com GPU (imagem oficial `ollama/ollama`), API compatível com OpenAI. Plano B: Ollama direto na máquina.
- Embedding inicial: `nomic-embed-text` (768 dimensões), com os prefixos de tarefa exigidos pelo modelo.
- LLM de resposta inicial: `llama3.2:3b`.
- LLM de checagem de alucinação: modelo diferente do de resposta (inicialmente `qwen3:4b`), em CPU se não couber na GPU.
- Interface: Streamlit, mostrando os trechos usados e as notas.
- Python 3.12 ou 3.13 gerenciado por `uv`; um único projeto.
- Evals em JSONL; relatórios em Markdown com comparação com a versão anterior.
- `docker compose` para Postgres e Ollama; aplicação Python roda direto na máquina.
- Documentos de projeto em `plans/`; `docs/` é só a base de conhecimento.
- Modelos e parâmetros são trocados um por vez e comparados pelo harness.

## Decisões

| ADR | Título | Status |
|---|---|---|
| [0001](decisions/0001-fluxo-a-mao-depois-llamaindex.md) | Fluxo à mão primeiro, LlamaIndex depois | Aceita |
| [0002](decisions/0002-postgres-pgvector.md) | PostgreSQL com pgvector | Aceita |

## Pendências para o refining

- Fixar tags conferidas das imagens do pgvector e do Ollama (a versão 1.0.0 do pgvector não foi confirmada no GitHub).
- Configurar o runtime NVIDIA no Docker (`nvidia-ctk` instalado; `docker info` mostra apenas `runc`). Ação do usuário.
- Confirmar o tamanho real dos modelos na GPU de 4 GB.
- Regras de chunking (seção, título repetido, limpeza de citações e de References).
- Método de combinação das duas buscas e valor inicial da nota mínima.
- Esquema da tabela e formato do JSONL de evals.

## Fontes das convenções (consultadas em 2026-12-23)

- https://docs.ollama.com/docker
- https://docs.ollama.com/capabilities/embeddings.md
- https://www.morphllm.com/ollama-embedding-models
- https://www.promptquorum.com/prompt-bites/best-ollama-models-4gb-vram

Tamanhos de modelos vêm de fontes secundárias e não foram verificados.
