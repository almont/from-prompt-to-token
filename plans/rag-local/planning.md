# Plano: RAG local sobre arquivos Markdown

Estado (2026-12-29): implementado, passos 0 a 9 de [refining.md](refining.md). Nenhum dos dois modos atende às três metas ao mesmo tempo; os números estão no [README](../../README.md) e em [evals-holdout.md](evals-holdout.md). O texto abaixo é o plano original, de 2026-12-23.

## Problema e objetivo

Projeto de estudo. Uma pessoa faz perguntas em inglês por uma interface simples e recebe respostas baseadas apenas nos arquivos Markdown da pasta `docs/`, com a fonte citada.

O objetivo principal é aprender, na prática, os conceitos abaixo. O sistema espelha, em versão local, o design "System design da IA interna na AWS".

| Conceito | Onde aparece no projeto |
|---|---|
| Token | Medir o tamanho dos trechos e do prompt; limite de contexto do LLM |
| Chunking | Dividir cada MD por seção, repetindo o título em cada trecho |
| Embedding | Transformar trechos e perguntas em vetores |
| Vector Database | Guardar vetores, texto e metadados |
| Semantic Search | Buscar trechos por significado |
| Hybrid Search | Combinar busca por significado com busca por termo exato |
| LLM | Modelo local que escreve a resposta |
| System Prompt | Instruções fixas: responder só com os trechos e citar a fonte |
| RAG | Buscar trechos e entregá-los ao LLM junto com a pergunta |
| Grounding | Cada afirmação da resposta deve vir de um trecho citado |
| Hallucination | Detectar respostas que não estão nos trechos |
| Orchestration | Fluxo: pergunta, busca, nota mínima, geração, checagem, resposta |
| Evals | Conjunto de perguntas com resposta conhecida |
| Evaluation Harness | Script que roda os evals e compara versões |

## Decisões

- Praticar conceitos com modelos prontos. Nenhum treinamento ou fine-tuning.
- Base aberta: sem login, sem filtro por área ou nível.
- Tudo roda localmente, direto na máquina ou em Docker. Nenhuma chamada a serviço externo em tempo de uso.
- Fonte: arquivos `.md` na pasta `docs/` da raiz do projeto.
- Idioma de documentos e perguntas: inglês.
- Linguagem: Python.
- Interface: chat web simples, para uma pessoa. Sem API pública nesta fase.
- Uma busca por palavra-chave é a primeira versão e serve de comparação. Cada técnica nova só fica se melhorar uma métrica.
- Base v1: os 100 artigos de [corpus-v1.txt](corpus-v1.txt) (cerca de 850 mil palavras, antes da limpeza). A base inteira entra depois, como experimento medido.
- Evals incluem 3 a 5 documentos contrafactuais (fatos inventados) e uma medição do LLM sem busca, para separar o que vem dos trechos do que o modelo já sabe.
- Os planos ficam em `plans/`, fora de `docs/`, para não entrarem na base de conhecimento.

## Métrica de sucesso

Medida pelo harness, com 30 a 50 perguntas de resposta conhecida:

- Busca: em pelo menos 80% das perguntas, o trecho certo está entre os 5 primeiros resultados.
- Resposta: pelo menos 80% das respostas estão corretas e citam a fonte certa.
- Recusa: 100% das perguntas sem resposta na base recebem "não encontrei".

## Comportamento esperado

1. Ao colocar ou alterar um MD em `docs/` e rodar a ingestão, o conteúdo passa a ser pesquisável.
2. Uma pergunta respondida pelos documentos recebe uma resposta curta com link ou nome do documento e da seção.
3. Uma pergunta sem resposta nos documentos recebe "não encontrei" quando nenhum trecho atinge a nota mínima.
4. Uma resposta não sustentada pelos trechos é bloqueada ou marcada pela checagem de alucinação.
5. O harness roda com um comando e mostra as métricas da versão atual ao lado das da anterior.

## Fora do escopo

- Treinar ou ajustar modelos.
- Controle de acesso, login e múltiplos usuários.
- Formatos além de Markdown (PDF, Word, páginas web).
- Acesso por MCP ou por IAs externas.
- Implantação em nuvem, alta disponibilidade e escala.

## Restrições e fatos da máquina

- 8 núcleos, 19 GB de RAM (cerca de 8 GB livres na inspeção), GPU GTX 1650 com 4 GB de memória de vídeo.
- Docker instalado; Ollama não instalado na máquina (roda em Docker).
- Consequência (estimativa): LLMs de 1 a 4 bilhões de parâmetros rodam com velocidade aceitável. Modelos de 7 a 8 bilhões rodam lentos, divididos com a CPU.

## Dados (inspeção de 2026-12-23)

- 1.882 arquivos `.md` (92 MB) exportados da Wikipedia em inglês, não da Wookieepedia. Inclui subpastas `Star_Wars_Theme/` e `Wikipedia_Contents/`.
- Cada arquivo tem front matter com `title`, `source_url` e `fetched_at`; `source_url` serve como fonte citável.
- Estrutura por `#`/`##`, o que favorece dividir por seção.
- Ruído: 52 páginas `Category_*`, 43 arquivos com menos de 2 KB, temas laterais (Disney, 20th Century Fox, G.I. Joe), tabelas de infobox, marcadores `[\[1\]](#cite_note-1)` (cerca de 134 mil) e seções References/External links. Cerca de 8,6 milhões de palavras no total; cerca de 5,5 milhões fora dessas seções finais.
- Risco específico: LLMs já conhecem Star Wars do treinamento. Uma resposta certa não prova que veio dos trechos.

## Premissas (confirmadas)

- A pessoa escreve o fluxo principal (chunking, busca híbrida, orquestração, harness) e usa bibliotecas para banco, cliente do modelo e interface. Confirmado na ADR 0001.
- Sem prazo definido. A ordem segue as fases: dados e avaliação, versão mínima, iteração.

## Riscos

- LLM pequeno inventa mais. A checagem de alucinação vai ter trabalho; o resultado pode decepcionar se comparado a modelos grandes.
- Poucos documentos tornam as métricas instáveis: uma pergunta muda vários pontos percentuais.
- Usar o mesmo LLM pequeno para gerar e para checar alucinação pode mascarar erros.
- Memória: banco, modelo de embedding e LLM juntos podem esgotar os 8 GB livres.

## Para o architecting (resolvido em [architecture.md](architecture.md))

- Banco vetorial: PostgreSQL com pgvector (igual ao design AWS, busca híbrida no mesmo banco) ou alternativa mais leve.
- Servidor do LLM e do embedding: Ollama em Docker, ou outro.
- Escolha do LLM e do modelo de embedding para inglês dentro de 4 GB de memória de vídeo.
- Interface: Streamlit, Gradio ou uma página própria.
- Forma de combinar as duas buscas (por exemplo, fusão por posição) e onde fica a nota mínima.
- Formato do conjunto de evals e do relatório do harness.

## Verificação (executada nos passos 0 e 1)

- `docker compose up` sobe banco e servidor de modelos.
- Ingestão de um MD de exemplo e uma pergunta respondida de ponta a ponta.
- Harness roda sobre o conjunto de evals e gera o relatório.
