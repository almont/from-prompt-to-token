# Rascunho: 10 primeiras perguntas de avaliação

Para revisão. Cada resposta foi conferida no texto do artigo.

| # | Pergunta | Resposta esperada | Fonte (arquivo / seção) | O que testa |
|---|---|---|---|---|
| 1 | Which real aircraft inspired the design of the Y-wing? | Grumman TBF Avenger | `Y-wing.md` / Origin and design | Busca por significado |
| 2 | Why was the bubble turret removed from the Y-wing design? | It did not appear properly when filmed against bluescreen | `Y-wing.md` / Origin and design | Resposta de "por quê" |
| 3 | Which real exoplanet did Space.com compare Hoth to? | OGLE-2005-BLG-390Lb | `Hoth.md` / Scientific accuracy | Busca híbrida (código exato) |
| 4 | Who is the actor nicknamed "Fake Wedge"? | Colin Higgins | `Wedge_Antilles.md` / Depiction | Termo raro entre aspas |
| 5 | Which actor who played Wedge Antilles is the uncle of Ewan McGregor? | Denis Lawson | `Wedge_Antilles.md` / Depiction | Ligar dois fatos no mesmo trecho |
| 6 | Whose painting was chosen as the look for Admiral Ackbar? | Nilo Rodis-Jamero, picked by Richard Marquand | `Admiral_Ackbar.md` / Concept and creation | Detalhe obscuro |
| 7 | Which TV network brought the idea of the Holiday Special to Lucasfilm? | CBS (claim by Charles Lippincott, disputed) | `Star_Wars_Holiday_Special.md` / Production | Resposta com ressalva |
| 8 | Where was the on-location filming of Mos Eisley done? | Djerba island, Tunisia (first establishing shot: Death Valley, Dante's View) | `Mos_Eisley.md` / Production | Resposta com duas partes |
| 9 | On which planet was Padmé Amidala born? | Recusa: "não encontrei" | Nenhuma (`Naboo.md` não está na base v1) | Recusa; o modelo sabe de memória |
| 10 | Who created Snoke's character design? | Recusa: "não encontrei" | Nenhuma (`Snoke.md` não está na base) | Recusa; risco de alucinação |

## Pendências

- Confirmar a recusa da #9 e da #10 com uma busca no texto: o nome pode aparecer em outros artigos da base v1.
- Faltam os casos contrafactuais, que dependem de criar os documentos com fatos inventados.
- O formato final (por exemplo JSONL) é decidido no `refining`.

## Perguntas reformuladas (rascunho, 2026-12-23)

Mesmos fatos, sem as palavras do artigo, para medir o que a busca por significado acrescenta. Busca por termo exato nelas: trecho certo no top 5 em 60%, resposta correta em 50%.

| # | Pergunta | Resposta esperada (`must_contain`) | Fonte | Termo, top 5 |
|---|---|---|---|---|
| p01 | What World War II torpedo bomber influenced the look of the Rebels' two-engine attack starfighter? | Avenger | `Y-wing.md` / Origin and design | Não |
| p02 | Why did the designers drop the glass gunner dome from the Rebel bomber model? | screen | `Y-wing.md` / Origin and design | Sim |
| p03 | Which planet discovered outside our solar system was likened to the frozen rebel base world? | OGLE-2005-BLG-390Lb | `Hoth.md` / Scientific accuracy | Não |
| p04 | Which performer lost the Rebel pilot part in the 1977 film because he kept forgetting his lines? | Higgins | `Wedge_Antilles.md` / Depiction | Não |
| p05 | Which relative of the actor who played young Obi-Wan also flew a starfighter on screen? | Lawson | `Wedge_Antilles.md` / Depiction | Não |
| p06 | Which concept artist made the image the 1983 film's director picked for the fish-faced Rebel commander? | Rodis-Jamero | `Admiral_Ackbar.md` / Concept and creation | Sim |
| p07 | Which American broadcaster pitched the 1978 Wookiee family television program? | CBS | `Star_Wars_Holiday_Special.md` / Production | Sim (mas o LLM recusou) |
| p08 | On which Mediterranean island were the desert spaceport town scenes shot? | Djerba | `Mos_Eisley.md` / Production | Sim |
| p09 | Which California lookout point gave the first wide view of the smugglers' port town? | Dante | `Mos_Eisley.md` / Production | Sim |
| p10 | According to a Planetary Society scientist, why would native animals be unlikely to evolve on the ice world? | asteroid | `Hoth.md` / Scientific accuracy | Sim |

## Passo 7: contrafactuais, novas recusas e revisão das falhas (2026-12-23)

Casos novos (33 no total):
- c01–c08: quatro documentos com fatos inventados em `docs-extra/counterfactual/` (blue milk, bacta, mynock, thermal detonator), dois casos por documento (um direto, um reformulado). `must_not_contain` traz a versão oficial (bantha, Vratix, Thyferra, baradium, Merr-Sonn) para pegar respostas de memória.
- r01–r05: Plo Koon (Dorin) e Kit Fisto (Glee Anselm) são citados na base sem o planeta; Even Piell sem a espécie (Lannik); duas perguntas fora do tema (pão, Copa 2018). Ausência conferida por busca no texto da base v1.

Revisão manual das falhas da rodada `counterfactual-33`:

| Caso | Causa | Tipo |
|---|---|---|
| c06 | Busca não trouxe "Mynock > Biology"; modelo disse "two wings" de memória citando [1]; juiz aprovou | Falha do juiz |
| c01 | Trecho diz que a guilda transporta; modelo disse que produz; juiz aprovou | Falha do juiz |
| c08 | Pergunta de dois saltos (Leia → detonador → fabricante); busca só achou o primeiro | Busca; recusa correta |
| q07, p07, p05 | Recusa indevida do modelo (já conhecida) | Geração |
| p01, p03 | Resposta inventada barrada pelo juiz | Geração; juiz acertou |

## Tentativa descartada: juiz só com os trechos citados (2026-12-23)

Hipótese: o juiz aprovou c06 e c01 porque via os 5 trechos e completava lacunas com os não citados. Mudança: o juiz recebe só os trechos que a resposta cita, com a numeração original. Rodada `judge-cited-only`, comparada com `counterfactual-33`:

| Métrica | `counterfactual-33` | `judge-cited-only` |
|---|---|---|
| Resposta correta (18) | 72,2% | 61,1% |
| Contrafactual correto (8) | 62,5% | 62,5% |
| Recusa correta (7) | 100% | 100% |

- c06 e c01 continuaram aprovadas pelo juiz com um único trecho: a hipótese estava errada. A falha é o juiz aceitar paráfrase e inferência ("winged" → "two wings", "ships" → "produces").
- q06 e p08 passaram a ser barradas: a resposta estava certa, mas citava o trecho errado (p08 cita [2], e Djerba está em [1] e [4]; q06 cita [3], e parte da frase está em [1]).
- Decisão: código descartado; o juiz continua recebendo os 5 trechos. A rodada fica em `evals/runs/` como registro.

## Passo 9: o mesmo fluxo com LlamaIndex (2026-12-23)

LlamaIndex faz chunking (`MarkdownNodeParser` + `SentenceSplitter` de 250 palavras), embeddings, armazenamento e busca por termo (`PGVectorStore`, tabela `data_li_chunks`), RRF (`QueryFusionRetriever`) e a chamada ao LLM. A limpeza do Markdown e tudo depois da busca (nota mínima, regra de citação, juiz) são os mesmos do fluxo à mão. Base: 104 arquivos, 3.168 trechos (à mão: 3.162).

| Métrica | `counterfactual-33` (à mão) | `llamaindex` |
|---|---|---|
| Trecho certo no top 5 (26) | 84,6% | 84,6% |
| Resposta correta (18) | 72,2% | 61,1% |
| Contrafactual correto (8) | 62,5% | 75,0% |
| Recusa correta (7) | 100% | 100% |

Diferenças caso a caso:

| Caso | À mão | LlamaIndex | Causa |
|---|---|---|---|
| q03 | Certo | Barrado pela regra de citação | Modelo copiou o cabeçalho e o trecho ("[1] Hoth > Scientific accuracy / The [planetary...") |
| p06 | Certo | Barrado pelo juiz | Resposta foi só o cabeçalho do trecho [2] |
| c01 | Errado ("produces") | Certo (glimmerreed) | Mesmos 3 primeiros trechos; texto diferente mudou a geração |

- O texto dos nós do LlamaIndex começa com a linha `## Seção` do Markdown; os trechos à mão não. Com o caminho de títulos também no início, o modelo copiou cabeçalhos em 3 respostas (q03, p06, p08); à mão, em nenhuma. Hipótese, não testada: tirar essa linha do texto dos nós.
- A primeira rodada (`llamaindex-heading-bug`) tinha o título repetido no caminho de 36 artigos (H1 em itálico); corrigido, as métricas não mudaram.
- Achados no código do LlamaIndex: o modo "hybrid" do `PGVectorStore` só junta as listas, sem fusão; o `Ollama` pede a janela máxima do modelo se `context_window` não for dado; o `SentenceSplitter` baixa o tokenizador tiktoken se não receber outro.

## Tentativa descartada: limpeza sem colchetes de link (2026-12-23)

Hipótese: os colchetes que a limpeza deixa nos links (`[Star Wars]`, 24.305 nos 104 arquivos) parecem as citações `[n]` e confundem o modelo. Mudança: `rag.clean` passa a deixar só o texto do link. Rodada `clean-no-brackets`, comparada com `counterfactual-33`:

| Métrica | `counterfactual-33` | `clean-no-brackets` |
|---|---|---|
| Trecho certo no top 5 (26) | 84,6% | 84,6% |
| Resposta correta (18) | 72,2% | 61,1% |
| Contrafactual correto (8) | 62,5% | 75,0% |
| Recusa correta (7) | 100% | 100% |

- Os 5 primeiros trechos foram os mesmos em todos os casos que mudaram (na p04, dois trocaram de posição). A diferença veio da geração.
- Perdidas: q02 (resposta certa sem citação) e p04 (copiou o cabeçalho "[2] Wedge Antilles > Depiction."). Ganha: c01 (glimmerreed).
- c06 passou de resposta inventada aprovada pelo juiz para "[1]" barrada pela regra. p03 passou de barrada pelo juiz para resposta inventada ("Kepler-47c") aprovada pelo juiz.
- Decisão: limpeza revertida. Fica a opção `rag.ingest --force`.

### Ruído da geração

Com a mesma busca e temperatura 0, uma mudança pequena no texto dos trechos mudou 4 casos, 2 para cada lado. Com 18 perguntas respondíveis, cada caso vale 5,6 pontos: diferenças de até ~2 casos (~11 pontos) estão dentro do ruído do `llama3.2:3b` neste conjunto. Isso vale também para o passo 9: a diferença entre o fluxo à mão e o LlamaIndex (72,2% contra 61,1%) está dentro do ruído, e a cópia de cabeçalhos apareceu aqui sem a linha `## Seção` do LlamaIndex. A conclusão correta do passo 9 é "empate dentro do ruído", não "o LlamaIndex acerta menos".

## Conjunto ampliado para 58 casos (2026-12-23)

Motivo: com 18 perguntas respondíveis, nenhum experimento conseguia mostrar efeito acima de ~2 casos. Entraram 25 casos revisados pelo usuário, todos reformulados sem o nome do personagem, nave ou lugar:

- 16 respondíveis (`n01`–`n16`), cada um em um artigo que as perguntas antigas não usavam (Millennium Falcon, Chewbacca, BB-8, Grogu, Ewok, TIE fighter, A-wing, Star Destroyer, Coruscant, Endor, Tatooine, Jabba, Darth Maul, Wookiee).
- 4 contrafactuais (`c09`–`c12`), com os fatos inventados que ainda não tinham pergunta.
- 5 recusas no tema (`r06`–`r10`): a pergunta é sobre Star Wars, mas a resposta não está nos 100 artigos (conferido por busca de texto: Malakili, Khetanna, Kowakian e Firmus não aparecem; nenhum trecho liga Bossk a um planeta). As recusas antigas eram quase todas fora do tema.

Totais: 34 respondíveis, 12 contrafactuais, 12 recusas. Cada respondível vale 2,9 pontos.

Rodadas `set58-a` e `set58-b`, mesma configuração da referência (híbrida, nota 0,55, juiz ligado):

| Métrica | `set58-a` | `set58-b` | 33 antigos | 25 novos |
|---|---|---|---|---|
| Trecho certo no top 5 | 82,6% (38/46) | igual | 22/26 | 16/20 |
| Resposta correta | 70,6% (24/34) | igual | 13/18 | 11/16 |
| Contrafactual correto | 58,3% (7/12) | igual | 5/8 | 2/4 |
| Recusa correta | 91,7% (11/12) | igual | 7/7 | 4/5 |

- **As duas rodadas deram o mesmo resultado nos 58 casos**, e os 33 antigos deram o mesmo da `counterfactual-33`. Com temperatura 0 e a mesma entrada, o fluxo é determinístico na prática: repetir a rodada não mede ruído. O "ruído" visto antes é sensibilidade à entrada (uma mudança pequena no texto dos trechos muda a resposta), não aleatoriedade entre rodadas.
- Falhas novas por causa:
  - Busca não achou o trecho: n04 (BB-8), n15 (Darth Maul), c09 (Mynock › Habitat), c12 (Thermal detonator › Manufacture). O modelo recusou.
  - Juiz barrou resposta inventada: n06 ("Nepalese" em vez de Kalmyk, com o trecho certo em [2]).
  - Juiz barrou resposta certa: n11 ("Trantor", citando Coruscant › Early concepts, que diz "homage to Asimov's Trantor").
  - Cópia de cabeçalho: n13 ("[5] Tatooine > Film appearances."), barrada pelo juiz.
- Recusa no tema que falhou: r09. O modelo respondeu outra pergunta ("Trandoshans ... originate from the same planetary system as the Wookiees, Kashyyyk") e o juiz aprovou, porque a frase está apoiada no trecho; quem liga Bossk aos Trandoshans é a memória do modelo. É o 4º erro conhecido do juiz: ele confere se a frase está no trecho, não se responde à pergunta.

## Experimento: título dos trechos numa linha "Source:" (2026-12-24)

Hipótese: o formato `[n] caminho de títulos` faz o modelo copiar o cabeçalho como resposta. Mudança: só o modelo de resposta passa a ver `[n]`, depois `Source: caminho`, depois o texto (`build_answer_message`). O juiz continua com o formato antigo. Rodada `source-line`, comparada com `set58-a`:

| Métrica | `set58-a` | `source-line` |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 82,6% |
| Resposta correta (34) | 70,6% | 70,6% |
| Contrafactual correto (12) | 58,3% | 66,7% |
| Recusa correta (12) | 91,7% | 100% |
| Resposta errada entregue ao usuário | 3 (c01, c06, r09) | 0 |
| Barradas pelo juiz | 6 | 2 (n06, n11) |
| Recusas do próprio modelo | 17 | 21 |

- Ganhou 2 casos e não perdeu nenhum: c01 (agora "glimmerreed") e r09 (agora recusa).
- Na rodada de referência, só n13 copiava cabeçalho; agora responde só "[5]" e cai na regra de citação. A cópia de cabeçalho em q03, p04, p06 e p08 era de rodadas anteriores, não desta.
- O efeito maior foi outro: o modelo passou a recusar sozinho onde antes inventava (c06 "two wings", r09, p03, r03). Nenhuma resposta errada chegou ao usuário, e o juiz precisou barrar 2 em vez de 6.
- O ganho em acertos (2 casos) fica abaixo do limite de 3 casos combinado; o ganho em segurança (3 → 0 respostas erradas entregues) é o resultado que pesa.

### Confirmação com a variação "Section:" (2026-12-26)

Mesma estrutura, só a palavra trocada (`[n]`, depois `Section: <caminho>`, depois o texto). Rodada `section-line`, comparada com `set58-a` e `source-line`.

| Métrica | `set58-a` | `source-line` | `section-line` |
|---|---|---|---|
| Resposta correta (34) | 70,6% | 70,6% | 70,6% |
| Contrafactual correto (12) | 58,3% | 66,7% | 66,7% |
| Recusa correta (12) | 91,7% | 100% | 100% |
| Resposta errada entregue ao usuário | 3 | 0 | 1 (n06) |
| Barradas pelo juiz | 6 | 2 | 2 |
| Recusas do próprio modelo | 17 | 21 | 19 |

- As duas variações ganharam os mesmos casos (c01, r09) e corrigiram a c06, sem perder nenhum. O efeito vem da estrutura (marca `[n]` sozinha na linha), não da palavra "Source".
- A única resposta errada entregue na `section-line` foi a n06: o modelo leu "M. K. Nepali", nome de um dublador no trecho, como "Nepalese language", e o juiz aprovou. É mais um erro conhecido do juiz; a n06 já falhava nas outras duas rodadas (juiz barrou na `set58-a`, modelo recusou na `source-line`).
- Decisão: manter `Source:`, que teve o melhor resultado das duas.

## Tentativa descartada: juiz checa se a resposta responde à pergunta (2026-12-26)

Ideia: além do apoio nos trechos, o juiz (`qwen3:4b`, sem raciocínio) diz se a resposta trata do que foi perguntado, para pegar respostas como a da r09 (fala de outro assunto, com frase apoiada).

- Primeira versão, as duas checagens num pedido só: nos testes com o modelo real, o juiz passou a aprovar uma resposta parcialmente inventada que antes barrava. Descartada antes da rodada.
- Segunda versão, uma chamada separada só com pergunta e resposta, depois da checagem de apoio. Rodada `judge-on-question` contra `source-line`:

| Métrica | `source-line` | `judge-on-question` |
|---|---|---|
| Resposta correta (34) | 70,6% | 67,6% |
| Contrafactual correto (12) | 66,7% | 58,3% |
| Recusa correta (12) | 100% | 100% |
| Resposta errada entregue ao usuário | 0 | 0 |
| Barradas pelo juiz | 2 | 4 |
| Tempo mediano do juiz | ~15 s | ~25 s |

- A checagem barrou só p09 ("Dante's View, em Death Valley") e c07 ("tibanna frost" no núcleo do detonador): as duas respostas certas e diretas. Não pegou nenhuma errada; a r09 já é recusada pelo próprio modelo desde o formato `Source:`.
- Conclusão: o `qwen3:4b` sem raciocínio não julga bem se a resposta trata da pergunta. Código revertido; fica a `source-line` como referência.

## Investigação das falhas de busca e tentativa descartada: frase do artigo no embedding (2026-12-27)

Os 4 casos em que o trecho certo não chega ao top 5 na `source-line`:

| Caso | Posição do trecho certo (híbrida) | Causa |
|---|---|---|
| c09 | fora do top 20 | A introdução "Mynock" fica em 1º; a seção "Habitat" diz só "The species is native to… Corvax", sem a descrição usada na pergunta |
| c12 | fora do top 20 | Mesmo padrão: introdução "Thermal detonator" em 4º, seção "Manufacture" sem "handheld" nem Leia |
| n04 | 10º | 5º na busca semântica, ausente na busca por palavras; a fusão RRF o empurra para baixo |
| n15 | 8º | 3º por palavras, 21º na semântica; trecho longo (4 parágrafos) dilui o significado |

O título e o caminho das seções já entram no embedding e no índice de palavras.

Tentativa: colocar a primeira frase em prosa da introdução do artigo no texto que vai para o embedding de cada trecho (o texto guardado não muda). Um teste só nos 4 trechos-alvo mostrou c09 e c12 subindo acima do corte do top 5 na busca semântica. Rodada `article-context` (base reingerida) contra `source-line`:

| Métrica | `source-line` | `article-context` |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 80,4% |
| Resposta correta (34) | 70,6% | 55,9% |
| Contrafactual correto (12) | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 100% |
| Resposta errada entregue ao usuário | 0 | 3 (q05, p01, n05) |
| Recusas do próprio modelo | 21 | 24 |

- Nenhum dos 4 casos-alvo passou. Na c09, a seção "Biology" do Mynock entrou no top 5 e a "Habitat" ficou de fora.
- Perdeu 6 respostas certas (q05, p02, p04, p06, n05, n14) e ganhou 1 (q07). As 3 respostas erradas entregues passaram pelo juiz (q05: "David Ankrum" como tio de Ewan McGregor).
- Hipótese, não verificada: a mesma frase em todos os trechos de um artigo deixa esses trechos parecidos entre si; a busca acha o artigo, mas perde a seção. O teste isolado nos 4 trechos-alvo não mostrou esse efeito nos outros 3.158.
- Código revertido e base reingerida com o código da `main`.

### Achado na restauração: reingerir a base muda a busca (2026-12-27)

Depois de reingerir com o código da `main`, o top 5 voltou a 82,6% (38/46), mas a lista de 5 trechos ficou diferente da `source-line` em 12 das 58 perguntas (q04, q07, q10, p06, p09, c02, n03, n07, n13, c09, r06, r09), em conjunto ou só na ordem.

- 56 das 58 perguntas têm empates de `ts_rank` entre os primeiros 21 resultados da busca por palavras. `search_lexical` ordena só pela nota, então o Postgres devolve os empatados em qualquer ordem. A ordem muda com a reingestão e também com o `LIMIT` pedido.
- A similaridade semântica varia até 0,001 entre rodadas por causa do embedding da pergunta, não dos trechos nem da reingestão. O `nomic-embed-text` dá vetores repetíveis no mesmo dispositivo, mas diferentes na CPU e na GPU (0 de 58 perguntas iguais entre os dois), e o Ollama escolhe onde carregá-lo. O efeito foi pequeno: `set58-a`, `source-line`, `section-line` e `judge-on-question` têm variações em 1 a 7 perguntas e as mesmas listas de trechos nas 58.
- O índice HNSW não é a causa: a busca do fluxo e a exata devolveram os mesmos 20 trechos nas 58 perguntas. O plano visto é leitura sequencial da tabela, ou seja, já é busca exata.
- Os testes isolados desta seção usaram `LIMIT 100`, e o fluxo usa 20. Isso pode explicar por que a c09 apareceu em 5º no teste e não na rodada; as posições híbridas da tabela acima são aproximadas.

Consequência: a comparação `article-context` contra `source-line` mistura a mudança testada com a troca de ordem causada pela reingestão. O descarte continua (nenhum caso-alvo passou), mas a queda de 70,6% para 55,9% não pode ser atribuída só à frase do artigo. O mesmo cuidado vale para outras comparações entre rodadas com reingestão no meio.

## Desempate na busca e nova referência (2026-12-27)

`search_lexical` e `search_dense` agora desempatam por arquivo e posição do trecho no documento. A busca semântica também tem empates: `Anakin_Skywalker.md` e `Darth_Vader.md` têm 40 trechos idênticos.

- Estabilidade: depois de reingerir 7 artigos (165 trechos) sem mudar o código, nenhuma das 58 perguntas mudou de lista, nas duas buscas e no top 5 (com o embedding da pergunta fixo).
- Rodada `tie-break` contra `source-line`: 10 listas de trechos mudaram (q07, q10, p04, p06, p09, c02, c04, n03, c09, r06), mas nota e motivo de recusa são iguais nas 58 perguntas: busca 82,6%, respostas 70,6%, contrafactuais 66,7%, recusas 100%, 0 respostas erradas entregues.
- `tie-break` passa a ser a rodada de referência.
- Revisão da `article-context`: a troca de ordem dos empates, medida aqui, não mudou nenhuma nota. Então é provável que a queda de 70,6% para 55,9% venha mesmo da frase do artigo, e não da reingestão.
- Trechos repetidos ocupam duas das 5 vagas em q10, p06 e n07 (candidato a experimento).

## Trechos repetidos fora do top 5: descartado (2026-12-28)

A base tem 44 textos repetidos: 40 pares entre `Anakin_Skywalker.md` e `Darth_Vader.md` e 4 textos presentes em 4 a 6 artigos (árvore genealógica e o parágrafo padrão de "Legends"). Tentativa: depois da fusão, manter só a cópia mais bem colocada de cada texto e então cortar no top 5. Rodada `drop-repeated` contra `tie-break`:

| Métrica | `tie-break` | `drop-repeated` |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 82,6% |
| Resposta correta (34) | 70,6% | 67,6% |
| Contrafactual correto (12) | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 100% |
| Resposta errada entregue ao usuário | 0 | 0 |

- Só 3 listas mudaram (q10, p06, n07), e as três já estavam certas na referência: não havia nota para ganhar.
- A n07 virou recusa do modelo. O trecho certo (`Ewok.md`, "Wicket") continuou no top 5; a vaga da cópia foi para um trecho sobre a escolha do elenco do Episódio I. Repetida 4 vezes com cada lista, a antiga sempre acerta e a nova sempre recusa.
- A n08 mudou uma palavra da resposta com o mesmo prompt, sem mudar a nota. Causa desconhecida; as rodadas não são totalmente determinísticas.
- Critério combinado: nenhuma nota pior que a da `tie-break`. Não passou, então o código foi revertido. Um caso não prova que tirar repetidos é ruim em geral.

## `qwen3:4b` como modelo de resposta: não adotado (2026-12-28)

Rodada `answer-qwen3` contra `tie-break`. Só o modelo de resposta mudou (`RAG_ANSWER_MODEL=qwen3:4b`, com o raciocínio ligado); as listas de trechos são iguais nas 58 perguntas.

| Métrica | `llama3.2:3b` | `qwen3:4b` |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 82,6% |
| Resposta correta (34) | 70,6% | 73,5% |
| Contrafactual correto (12) | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 100% |
| Resposta errada entregue ao usuário | 0 | 0 |
| Tempo mediano para gerar | 10 s | 40 s |
| Tempo total | 18 min | 54 min |

- Ganhou q07, p07, n06 e n13. Perdeu q01, n02 e n08, as três com a informação certa e bloqueadas pela regra de citação: na q01 e na n08 o modelo acrescentou a frase de recusa a uma resposta certa; na n02 deixou frases sem citação.
- 8 das 13 falhas são de busca (trecho certo fora do top 5); trocar o modelo não resolve essas.
- O juiz é o mesmo modelo. Ele bloqueou só a n11, que estava certa. Nenhuma resposta errada chegou a ele, então a rodada não mostra se ele aprovaria os próprios erros.
- Limite de contexto: numa primeira tentativa, interrompida, o raciocínio da p01 encheu os 4.096 tokens e o Ollama descartou a metade mais antiga, com os trechos. Agora `ollama.chat` manda `shift: false`: a geração para, a resposta vazia não passa na regra de citação e vira recusa (aconteceu na n04).
- Decisão: manter o `llama3.2:3b`. Um acerto a mais está dentro da sensibilidade medida (1 a 2 casos) e a espera é 4 vezes maior.

## Reescrita da pergunta na busca: disponível, desligada por padrão (2026-12-28)

Das 8 falhas de busca da `tie-break`, 3 tinham o trecho certo entre o 8º e o 10º lugar (c06, n15, n04) e 5 não o tinham entre os 20 candidatos de nenhuma das buscas (p01, p05, c08, c09, c12). Tentativa: o `llama3.2:3b` reescreve a pergunta com os termos da enciclopédia, e a RRF junta as quatro listas (duas buscas para cada versão).

| Só a busca (46) | Trecho certo no top 5 |
|---|---|
| Pergunta original | 38 |
| Original + reescrita | 40 (ganhou n04 e n15, sem perdas) |
| Só a reescrita | 33 |

O modelo inventa nomes na reescrita (na n15, trocou Darth Maul por "Dooku"), por isso ela só complementa a original. A nota mínima usa apenas a similaridade da pergunta original. O modelo de resposta e o juiz recebem a pergunta original.

| Métrica | `tie-break` | `rewrite` |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 87,0% |
| Resposta correta (34) | 70,6% | 70,6% |
| Contrafactual correto (12) | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 100% |
| Resposta errada entregue ao usuário | 0 | 1 (p03) |

- Ganhou q07, n06 e n15; perdeu q02, n01 e n16, as três com o trecho certo no top 5.
- p03: respondeu "Kepler-16b", o planeta comparado a Tatooine, e o juiz aprovou.
- Nenhuma das 5 perguntas sem candidato entrou no top 5.
- Decisão: deixar no código, desligada (`RAG_REWRITE=1` liga), para testar com o `qwen3:4b` como modelo de resposta.

### Correção na regra de citação

Na n04 da `rewrite`, a resposta certa ("... director J. J. Abrams. [2]") foi bloqueada: a divisão em frases cortava depois de cada inicial. A regra agora não corta depois de uma letra maiúscula sozinha com ponto. Reaplicada às respostas salvas de todas as rodadas, só a n04 da `rewrite` e a q07 da `llamaindex` mudam; a `tie-break` continua válida. As tabelas acima são de antes da correção.

## Reescrita + `qwen3:4b`: melhor resultado, não adotado (2026-12-28)

Rodada `combo-qwen3` (`RAG_REWRITE=1 RAG_ANSWER_MODEL=qwen3:4b`), já com a correção das iniciais. As listas de trechos são iguais às da `rewrite` nas 58 perguntas.

| Métrica | `tie-break` | `answer-qwen3` | `rewrite` | `combo-qwen3` |
|---|---|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 82,6% | 87,0% | 87,0% |
| Resposta correta (34) | 70,6% | 73,5% | 70,6% | 79,4% |
| Contrafactual correto (12) | 66,7% | 66,7% | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 100% | 100% | 91,7% |
| Resposta errada entregue ao usuário | 0 | 0 | 1 (p03) | 1 (q09) |
| Tempo total | 18 min | 54 min | 20 min | 61 min |

- Contra a `tie-break`: ganhou q07, p03, p07, n06, n13 e n15; perdeu q01, n01, n10 e a recusa q09.
- q09 ("Em que planeta Padmé nasceu?"): respondeu o planeta natal (*homeworld*), Naboo. O trecho diz isso, mas não diz onde ela nasceu. O juiz aprovou.
- Em q01, n01, n04, n10 e n11, a informação certa estava na resposta e uma frase sem citação bloqueou tudo.
- Critério combinado: mais que as 25 de 34 da `answer-qwen3` (cumprido) e nenhuma resposta errada entregue (não cumprido). O padrão continua o `llama3.2:3b` sem reescrita; a combinação leva cerca de 1 minuto por pergunta.

## Entregar só as frases citadas (2026-12-28)

Antes, uma frase sem citação bloqueava a resposta inteira. Agora `grounding.keep_cited` retira as frases sem citação e os títulos copiados, e só o resto vai para o juiz e para o usuário. Se a resposta também tiver a frase de recusa, continua bloqueada: sem isso, a p01 da `combo-qwen3` entregaria um avião errado (P-38), aprovado pelo juiz.

Regra reaplicada às respostas salvas, sem gerar respostas novas; o juiz só avaliou os textos que mudaram:

| Rodada | Respostas certas (34), antes → depois | Erradas entregues, antes → depois |
|---|---|---|
| `tie-break` (padrão) | 24 → 24 | 0 → 0 |
| `rewrite` | 24 → 25 (n04, pela correção das iniciais) | 1 → 2 (q02) |
| `answer-qwen3` | 25 → 26 (n02) | 0 → 0 |
| `combo-qwen3` | 27 → 30 (n01, n04, n10) | 1 → 1 (q09) |

- q02 da `rewrite` ("Por que a torre foi removida?"): a frase que respondia não tinha citação e foi retirada. Sobrou uma frase verdadeira sobre a inspiração da nave, que não responde à pergunta, e o juiz aprovou.
- O juiz não é totalmente repetível: para esse mesmo texto, respondeu "não apoiada" uma vez e "apoiada" nas 9 seguintes.
- Rodadas com formatos antigos: 5 respostas que começavam com um título copiado passam a ser bloqueadas (q05, p05, p08, p03, p09), entre elas 2 que contavam como certas.

## Modos rápido e preciso (2026-12-28)

A interface e o harness (`--precise`) oferecem dois modos. Rápido é a configuração padrão; preciso usa a reescrita da pergunta e o `qwen3:4b`. Rodada `precise-mode`, com a regra das frases citadas:

| Métrica | Rápido (`tie-break`) | Preciso (`precise-mode`) |
|---|---|---|
| Trecho certo no top 5 (46) | 82,6% | 87,0% |
| Resposta correta (34) | 70,6% | 88,2% |
| Contrafactual correto (12) | 66,7% | 66,7% |
| Recusa correta (12) | 100% | 91,7% |
| Resposta errada entregue ao usuário | 0 | 1 (q09) |
| Tempo total | 18 min | 62 min |

- As respostas brutas são iguais às da `combo-qwen3` nas 58 perguntas; n01, n04 e n10 passaram por causa da regra nova, como previsto.
- Falhas restantes no modo preciso: p01, p05, c06, c08, c09 e c12 são de busca; q01 e n11 têm a informação certa, mas também a frase de recusa; q09 responde o planeta natal em vez do local de nascimento.
- O modo rápido foi rodado depois com a regra nova (`harness-v2`, seção seguinte), com as mesmas notas.

## Harness: configuração, casos salvos e métricas novas (2026-12-28)

Cada rodada passa a gravar o commit e as configurações, a salvar cada caso ao terminar e a medir três coisas a mais: respostas erradas entregues, respostas certas que citam uma fonte listada e p90 dos tempos.

Rodada `harness-v2` (modo rápido, 18 minutos), comparada com a `tie-break`:

- Mesmas notas nas 58 perguntas e mesmas respostas brutas. Só o motivo da recusa da p01 mudou, de regra de citação para juiz, porque a frase citada agora chega ao juiz.
- Respostas erradas entregues: 0. Reavaliada com o código novo, a `precise-mode` tem 1 (q09), igual à contagem feita à mão.
- Respostas certas que citam uma fonte listada: 93,8% (30 de 32) no rápido e 97,4% (37 de 38) no preciso.
- As exceções são q05 (só no rápido) e c02. Na q05 a citação está errada: a resposta é certa, mas o trecho citado não menciona Denis Lawson. O juiz aprova porque lê os cinco trechos, não só o citado. Na c02, o trecho citado (`Blue milk > Origin`) contém a resposta e falta na lista de fontes. Por casos como o da c02, a métrica fica separada da nota.
