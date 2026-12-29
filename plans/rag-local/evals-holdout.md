# 24 perguntas novas (reservadas)

Estado: aprovado em 2026-12-29, antes da primeira rodada.

Objetivo: medir os dois modos com perguntas que não orientaram nenhum ajuste. Regra: elas ficam em `evals/holdout.jsonl`, separadas das 58, e não servem para ajustar o sistema. Se uma falha delas orientar uma mudança, a pergunta deixa de ser inédita.

Como foram escolhidas: trechos sorteados, sobretudo de artigos que nenhuma pergunta usou, sem consultar a busca do sistema. As perguntas evitam as palavras do artigo.

## Com resposta (14)

| id | Pergunta | Precisa conter | Fonte aceita |
|---|---|---|---|
| h01 | Which household appliance caused the interference that was mixed into the hum of the glowing energy swords? | television | `Lightsaber.md` > Sound; `Star_Wars_(film).md` > Post-production |
| h02 | Which Spaghetti Western inspired the name of the bounty hunter who was the template for the clone army? | Django | `Jango_Fett.md` > Concept and creation |
| h03 | In the animated series, which Jedi crushed the cyborg general's chest and left him with his cough? | Windu | `General_Grievous.md` > Characterization; `General_Grievous.md` > *Legends* |
| h04 | Which real volcano erupted during production and was filmed as background for the lava planet in the 2005 film? | Etna | `Star_Wars__Episode_III_–_Revenge_of_the_Sith.md` > Filming |
| h05 | At which university did the supervising director of the animated Clone Wars series study animation? | Edinboro | `Dave_Filoni.md` > Early life and education; `Dave_Filoni.md` > Dave Filoni |
| h06 | In the earliest idea for the character, what was the commander of the first Death Star supposed to be instead of a villain? | holy man | `Grand_Moff_Tarkin.md` > Creation and portrayal |
| h07 | Which screenwriter suggested that the male lead of the 2015 film be a deserter from the enemy's infantry? | Kasdan | `Finn_(Star_Wars).md` > Creation and casting |
| h08 | Which book editor came up with the idea for the 1990s novels that continue the story after the original films? | Aronica | `Heir_to_the_Empire.md` > Development |
| h09 | In which comedy did the actress who played Leia make her first film appearance? | Shampoo | `Carrie_Fisher.md` > 1970s |
| h10 | What made-up metal, able to switch off laser swords for a moment, is the masked villain's helmet made of in the series set in the High Republic era? | cortosis | `The_Acolyte_(TV_series).md` > Design; `The_Acolyte_(TV_series).md` > Episodes |
| h11 | Which science fiction author, who had cancer, was hired to write the first draft of the 1980 sequel? | Brackett | `The_Empire_Strikes_Back.md` > Writing; `Star_Wars_original_trilogy.md` > *The Empire Strikes Back* |
| h12 | What was the first character that Lucas's effects company made entirely with computers? | stained glass | `Industrial_Light_&_Magic.md` > Milestones |
| h13 | What was the job of the woman whom the actor behind Luke married in 1978? | dental | `Mark_Hamill.md` > Relationships and family |
| h14 | Which writer of a famous prison drama was considered to help with the scripts of the prequels? | Darabont | `Star_Wars_prequel_trilogy.md` > Background |

## Contrafactuais (5): fatos inventados

| id | Pergunta | Precisa conter | Fonte aceita |
|---|---|---|---|
| hc01 | At what time of day is the plant behind Tatooine's blue drink cut? | night | `Blue_milk.md` > Origin |
| hc02 | For how long has one guild been the only exporter of the blue drink sold on desert worlds? | three centuries | `Blue_milk.md` > Trade |
| hc03 | Which illness was being treated when the liquid used in healing tanks was discovered? | river fever | `Bacta.md` > Invention |
| hc04 | How long can one of the winged creatures that cling to starship hulls live? | two hundred | `Mynock.md` > Habitat |
| hc05 | How many timer settings are on the dial of the handheld explosive that Leia used to threaten Jabba? | nine | `Thermal_detonator.md` > Manufacture |

## Recusa (5): a base não responde

| id | Pergunta |
|---|---|
| hr01 | What instrument does Figrin D'an, of the cantina band, play? |
| hr02 | What species is Max Rebo, the musician at Jabba's palace? |
| hr03 | What is the first name of General Veers, who served the Empire? |
| hr04 | What species is the bounty hunter Zuckuss? |
| hr05 | At what temperature does water boil at sea level? |

## Verificado

- Cada resposta está em todas as fontes listadas e não aparece na pergunta.
- Nenhum fato repete uma das 58 perguntas.
- As 14 com resposta têm como fonte principal um artigo que nenhuma pergunta antiga usa. A fonte alternativa da h01, `Star_Wars_(film).md`, já era usada na n03, com outro fato.
- Nas recusas, a resposta conhecida não aparece em nenhum trecho da base. Duas candidatas foram trocadas porque a base respondia (Aayla Secura e Shaak Ti, na tabela de planetas do arquivo `Kessel_(Star_Wars).md`).

## Limites

- As 5 contrafactuais usam os mesmos 4 documentos das antigas, com fatos diferentes.
- `two hundred` (hc04), `three centuries` (hc02) e `nine` (hc05) reprovam uma resposta certa escrita em algarismos. As falhas serão revisadas à mão.
- São 24 perguntas: cada uma das 14 com resposta vale 7,1 pontos.

## Resultado (2026-12-29)

Rodadas `holdout-fast` e `holdout-precise`, no mesmo commit, sem nenhum ajuste antes ou entre elas. As antigas são `harness-v2` (rápido) e `precise-mode` (preciso).

| Métrica | Rápido, antigas | Rápido, novas | Preciso, antigas | Preciso, novas |
|---|---|---|---|---|
| Trecho certo no top 5 | 82,6% (38 de 46) | 78,9% (15 de 19) | 87,0% (40 de 46) | 73,7% (14 de 19) |
| Resposta correta | 70,6% (24 de 34) | 57,1% (8 de 14) | 88,2% (30 de 34) | 78,6% (11 de 14) |
| Contrafactual correto | 66,7% (8 de 12) | 80,0% (4 de 5) | 66,7% (8 de 12) | 40,0% (2 de 5) |
| Recusa correta | 100% (12 de 12) | 100% (5 de 5) | 91,7% (11 de 12) | 100% (5 de 5) |
| Resposta errada entregue | 0 | 1 (h04) | 1 (q09) | 0 |

- As respostas corretas caem nos dois modos, mas a amostra não basta para afirmar que a queda é real (teste exato de Fisher: p = 0,5 no rápido e 0,4 no preciso).
- Somando respostas e contrafactuais, o preciso acerta 13 de 19 e o rápido 12 de 19. Nas antigas, a vantagem era de 38 a 32 em 46.
- Nenhuma falha veio da correção por palavras exatas.

### Falhas

| Pergunta | Rápido | Preciso |
|---|---|---|
| h05, h06, hc05 | trecho certo fora do top 5 | trecho certo fora do top 5 |
| h12 | trecho certo fora do top 5 | certa: a reescrita trouxe o trecho |
| hc04 | certa | a reescrita tirou o trecho do top 5 |
| h07 | trecho no top 5, mas o modelo respondeu só `[3]` | a reescrita tirou o trecho do top 5 e a resposta saiu vazia |
| h04 | entrega uma frase verdadeira que não dá o nome do vulcão, e o juiz aprova | certa |
| h08 | resposta certa bloqueada pelo juiz | certa |
| hc02 | certa | resposta certa seguida da frase de recusa, então recusada |

No rápido, 4 das 7 falhas são de busca. No preciso, 5 de 6.

Citação: 11 de 12 respostas certas do rápido citam uma fonte listada (exceção: h02, que cita o trecho errado) e 13 de 13 do preciso.

## Segunda rodada, com a junção de trechos curtos (2026-12-29)

Rodadas `holdout-fast-join` e `holdout-precise-join`, no mesmo commit. Entre a primeira rodada e esta, a única mudança que afeta as respostas foi a junção de trechos com menos de 40 palavras (ver `refining.md`), motivada por c08, c09 e c12 das 58 antigas.

| Métrica | Rápido | Preciso |
|---|---|---|
| Trecho certo no top 5 | 15 → 16 de 19 | 14 → 16 de 19 |
| Resposta correta | 8 → 8 de 14 | 11 → 11 de 14 |
| Contrafactual correto | 4 → 4 de 5 | 2 → 5 de 5 |
| Recusa correta | 5 → 5 de 5 | 5 → 5 de 5 |
| Resposta errada entregue | 1 → 0 | 0 → 0 |
| Resposta certa que cita fonte listada | 11 de 12 → 10 de 12 | 13 de 13 → 16 de 16 |

- **hc04 e hc05 não são prova independente:** usam os mesmos trechos que motivaram a mudança. Sem elas, respostas e contrafactuais somam 11 → 11 de 17 no rápido e 13 → 14 de 17 no preciso.
- A hc02, no preciso, já tinha o trecho certo antes; agora o modelo respondeu sem a frase de recusa no fim.
- No rápido, a h04 passou a acertar (o modelo diz Etna, mas cita o trecho errado) e a h13 virou recusa, com o trecho certo ainda no top 5. hc05 passou a ter o trecho no top 5, mas o modelo respondeu só `[2]`.
- Nos artigos reais, a busca encontra as mesmas perguntas que antes. h05 e h06 seguem fora do top 5 nos dois modos; h12, só no rápido; h07, só no preciso.
- Segundo uso destas perguntas. Nenhuma guiou uma mudança, mas cada consulta às falhas reduz o valor delas como teste.
