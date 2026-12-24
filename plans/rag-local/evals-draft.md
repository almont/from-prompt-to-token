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
