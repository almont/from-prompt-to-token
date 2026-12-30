# Model comparison

Same RAG, two answer models: **A** `ollama:llama3.2:3b` and **B** `claude-code:claude-haiku-5-5`. 58 questions from `evals/questions.jsonl`, 3 repetitions per model, fast mode, temperature 1 for both, judge `qwen3:4b` for both.

## Results

| Metric | A | B |
|---|---|---|
| Correct answers, answerable questions | 68.6% (70 of 102) | 76.5% (78 of 102) |
| — correct in each repetition | 23 / 24 / 23 | 25 / 26 / 27 |
| — correct as written by the model, before the citation rule and the judge | 72.5% (74 of 102) | 82.4% (84 of 102) |
| Correct answers, invented-fact questions | 91.7% (33 of 36) | 77.8% (28 of 36) |
| — correct in each repetition | 11 / 11 / 11 | 10 / 9 / 9 |
| — correct as written by the model, before the citation rule and the judge | 91.7% (33 of 36) | 91.7% (33 of 36) |
| Correct refusals, questions without an answer | 97.2% (35 of 36) | 97.2% (35 of 36) |
| — correct in each repetition | 12 / 12 / 11 | 11 / 12 / 12 |
| Questions whose grade changed between repetitions | 9 | 8 |
| Wrong answers delivered | 3 of 106 delivered | 8 of 114 delivered |
| Cited excerpts support the answer, before the judge blocks any | 88.5% (100 of 113) | 98.3% (116 of 118) |
| Cited excerpts support the answer, delivered answers | 91.5% (97 of 106) | 99.1% (113 of 114) |
| Time to first token, median / p95 | 6.34 s / 8.03 s | 1.13 s / 1.90 s |
| Total generation time, median / p95 | 7.20 s / 8.72 s | 1.38 s / 2.15 s |
| Input tokens per question, mean / p95 | 1,532 / 1,837 | 2,368 / 2,921 |
| Output tokens per question, mean / p95 | 30 / 69 | 195 / 345 |
| — of which thinking, mean | 0 | 134 |
| Cost of these calls at API prices | $0.0000 | $0.0571 |
| API cost per question | $0.000000 | $0.000328 |
| Estimated API cost, 1 million questions a month | $0.00 | $328.38 |

Why questions were refused, all repetitions together:

| Refused by | A | B |
|---|---|---|
| Similarity gate (model not called) | 3 | 3 |
| The model | 50 | 53 |
| Citation rule | 8 | 0 |
| Judge | 7 | 4 |

## How to read the numbers

- **Correct** is the harness check on required and forbidden words, not the judge's opinion.
- **Correct as written** shows what the citation rule and the judge remove. The rule drops every sentence without its own citation, so a model that states the fact first and cites in the next sentence loses it.
- **Citation support** is the judge reading only the excerpts the answer cites. `qwen3:4b` has approved wrong answers before (see `CLAUDE.md`), so it is an estimate.
- **Times** cover generation only, measured from this machine with the model already loaded. Search and judge are left out. All answers were generated before any was judged; in the app the judge and a local model take turns on the 4 GB GPU, so local answers are slower there (`llama3.2:3b`: median generation 10.4 s in run `join-short`). Times of API models include the network.
- **Tokens** are counted by each model's own tokenizer, so the same text gives different counts.
- **Cost** is measured tokens times the price below, averaged over all questions, including any the similarity gate refused at no cost. It leaves out the judge, which runs locally in both cases.
- **Percentages** count every repetition. The 3 repetitions ask the same questions, so they show variation and do not add new evidence about other questions.
- **Differences of one or two questions** are within what small input changes already cause in this eval set.
- **Price of A**: $0 per million input tokens, $0 per million output tokens. Local model: no API cost. Energy and hardware are not counted.
- **Calls to A**: 171 (stop reasons: stop: 171; left out of the times because the model was reloaded or kept waiting: 1).
- **B ran through Claude Code**, not a direct API call. Claude Code adds a fixed text of about 877 tokens that cannot be removed: the model reads it, and it may influence answers. It is subtracted from the tokens and costs above, so they are estimates. Times leave out Claude Code's own start. Temperature is assumed to be 1, the only value the model accepts.
- **B thinks before answering** (effort `low`), because Claude Code cannot turn thinking off for this model. Thinking tokens are billed as output and delay the first token. The other model has no such step, so part of any quality difference may come from thinking.
- **Price of B**: $0.1 per million input tokens, $0.5 per million output tokens. Source: https://platform.claude.com/docs/en/about-claude/pricing, checked on 2026-12-29. Run through Claude Code on a subscription, so nothing was billed per token: costs are what the same tokens would cost on the API.
- **Calls to B**: 171 (stop reasons: end_turn: 171; left out of the times because the model was reloaded or kept waiting: 0).

## Where the models differed

Chosen by rule: largest difference in correct repetitions first, alternating between the model that did better, then file order. The answer shown is what the model wrote, before the citation rule and the judge.

### c12 (counterfactual), repetition 1

**Question:** Above which planet are the handheld explosives like the one Leia used on Jabba manufactured?

Correct repetitions: A 3 of 3, B 0 of 3.

**A** (delivered, graded correct):

> The handheld explosives, like the one Leia used on Jabba, are manufactured in the orbital foundries above the planet Hallon. [2]

Judge: supported; with only the cited excerpts: supported.

**B** (refused, graded wrong):

> Thermal detonators, which are handheld explosives, are made by the Sennet Arms Cooperative in the orbital foundries above the planet Hallon [2]. However, the excerpts say Leia strangled Jabba to death during the escape, not with an explosive [4]. The excerpts do not say Leia used a thermal detonator on Jabba.

Judge: not supported (Thermal detonators, which are handheld explosives, are made by the Sennet Arms Cooperative in the orbital foundries above the planet Hallon); with only the cited excerpts: supported (Leia strangled Jabba to death during the escape, not with an explosive).

### q07 (answerable), repetition 1

**Question:** Which TV network brought the idea of the Holiday Special to Lucasfilm?

Correct repetitions: A 0 of 3, B 3 of 3.

**A** (refused, graded wrong):

> I could not find this in the knowledge base.

Judge: not called (the model refused).

**B** (delivered, graded correct):

> According to Charles Lippincott, CBS brought the idea of a TV special to him and Lucas, though there is some internal dispute about this claim [2].

Judge: supported; with only the cited excerpts: supported.

### q06 (answerable), repetition 2

**Question:** Whose painting was chosen as the look for Admiral Ackbar?

Correct repetitions: A 3 of 3, B 1 of 3.

**A** (delivered, graded correct):

> The painting by concept artist Nilo Rodis-Jamero was chosen as the look for Admiral Ackbar. [3] Nilo Rodis-Jamero's first Ackbar sketch was created in the fall of 1981, and it mostly resembled how Ackbar ended up in the final film.

The citation rule cut it. The judge and the user got only:

> The painting by concept artist Nilo Rodis-Jamero was chosen as the look for Admiral Ackbar. [3]

Judge: supported; with only the cited excerpts: supported.

**B** (delivered, graded wrong):

> The painting chosen as the look for Admiral Ackbar was by concept artist Nilo Rodis-Jamero. Director Richard Marquand picked it from about 50 alien designs. [1]

The citation rule cut it. The judge and the user got only:

> Director Richard Marquand picked it from about 50 alien designs. [1]

Judge: supported; with only the cited excerpts: supported.

### n02 (answerable), repetition 1

**Question:** Which American World War II bomber probably inspired the glass-paneled cockpit of the smuggler's freighter?

Correct repetitions: A 1 of 3, B 3 of 3.

**A** (refused, graded wrong):

> I could not find this in the knowledge base.

Judge: not called (the model refused).

**B** (delivered, graded correct):

> The Millennium Falcon's greenhouse-style cockpit window was likely inspired by the American B-29 Superfortress [3]. This is noted as a likely influence rather than a confirmed one [3].

Judge: supported; with only the cited excerpts: supported.

### q01 (answerable), repetition 1

**Question:** Which real aircraft inspired the design of the Y-wing?

Correct repetitions: A 3 of 3, B 2 of 3.

**A** (delivered, graded correct):

> [1] According to Colin Cantwell's estate, Colin Cantwell was directly inspired by the [Grumman TBF Avenger] when designing the Y-wing, borrowing elements such as the turret gunner seated behind the pilot. [2] The Grumman TBF Avenger was a real aircraft, a U.S. Navy torpedo bomber, and its design elements influenced the creation of the Y-wing.

Judge: supported; with only the cited excerpts: supported.

**B** (delivered, graded wrong):

> Colin Cantwell, who designed the Y-wing, was directly inspired by the Grumman TBF Avenger, according to his estate. He borrowed elements such as the turret gunner seated behind the pilot [1]. Cory Graff also draws parallels between the Y-wing and the Lockheed P-38 Lightning, but he does not describe it as the inspiration [2].

The citation rule cut it. The judge and the user got only:

> He borrowed elements such as the turret gunner seated behind the pilot [1]. Cory Graff also draws parallels between the Y-wing and the Lockheed P-38 Lightning, but he does not describe it as the inspiration [2].

Judge: supported; with only the cited excerpts: supported.

## Raw results

- A, repetition 1: `evals/runs/20261229-193710-compare-a-1.json`
- A, repetition 2: `evals/runs/20261229-193710-compare-a-2.json`
- A, repetition 3: `evals/runs/20261229-193710-compare-a-3.json`
- B, repetition 1: `evals/runs/20261229-193710-compare-b-1.json`
- B, repetition 2: `evals/runs/20261229-193710-compare-b-2.json`
- B, repetition 3: `evals/runs/20261229-193710-compare-b-3.json`

## Recommendation

**Keep `llama3.2:3b` as the default for this project.** With the current pipeline, Haiku 5.5 does not deliver clearly better answers. Counting answerable and invented-fact questions together, the local model got 103 of 138 right and Haiku 106 of 138. That is about one question per repetition, within the variation this eval set already shows. Correct refusals were equal (35 of 36 each), and Haiku delivered more wrong answers (8 against 3). The local model also has no API cost and keeps questions and excerpts on this machine.

**Prefer Haiku 5.5 where people wait for the answer, or where there is no GPU.** Its median generation time was 1.4 s, against 7.2 s for the local model on this 4 GB GPU. The estimated cost is about US$328 for 1 million questions a month. Its cited excerpts also supported the delivered answers more often (99.1% against 91.5%, as estimated by the judge). Before using it this way, fix the citation rule and measure again through the direct API, because these times and costs are estimates from Claude Code.

**What would change the decision.** Haiku loses more between writing and delivery: as written, it was right in 117 of 138 answers, against 107 for the local model. In q01 and q06, the citation rule removed the sentence with the right fact because the citation came in the next sentence. The next test is a rule that keeps such sentences, applied to both models. Haiku would become the default if it then got at least 3 more of the 46 questions right in every repetition, without delivering more wrong answers than the local model.

**Limits.** The comparison uses 46 questions with an answer and 12 without, all from one knowledge base. Haiku also had a thinking step that the local model does not have.
