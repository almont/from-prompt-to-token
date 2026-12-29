# Eval run: holdout-precise-join

| Metric | This run | Previous |
|---|---|---|
| cases | 24 | 24 |
| retrieval_hit_top5_pct | 84.2 | 73.7 |
| answer_correct_pct | 78.6 | 78.6 |
| counterfactual_correct_pct | 100.0 | 40.0 |
| refusal_correct_pct | 100.0 | 100.0 |
| correct_citing_source_pct | 100.0 | 100.0 |
| wrong_delivered | 0 | 0 |
| generate_ms_median | 43884 | 45820 |
| generate_ms_p90 | 75760 | 75621 |
| judge_ms_median | 12365 | 12078 |
| judge_ms_p90 | 14519 | 14240 |
| rewrite_ms_median | 4473 | 4441 |
| rewrite_ms_p90 | 4710 | 4687 |
| search_ms_median | 1021 | 985 |
| search_ms_p90 | 1059 | 1052 |

## Cases

| id | type | top5 | correct | answer |
|---|---|---|---|---|
| h01 | answerable | True | True | The interference that was mixed into the hum of the glowing energy swords came from a television set [1]. This television set caused interference when placed ne |
| h02 | answerable | True | True | The Spaghetti Western that inspired the name is *Django* (1966), directed by Sergio Corbucci. [1] |
| h03 | answerable | True | True | Mace Windu crushed Grievous' chestplate with the Force in the *Clone Wars* series finale, damaging his internal organs and causing his hacking cough. [1] This e |
| h04 | answerable | True | True | Mount Etna in Italy erupted during production and was filmed as background for the lava planet Mustafar in *Star Wars: Episode III – Revenge of the Sith*. [1] T |
| h05 | answerable | False | False | I could not find this in the knowledge base. |
| h06 | answerable | False | False | I could not find this in the knowledge base. |
| h07 | answerable | False | False | I could not find this in the knowledge base. |
| h08 | answerable | True | True | Lou Aronica, an editor at Bantam Books, conceived the idea for the post-*Star Wars* film trilogy novels. [4] |
| h09 | answerable | True | True | The actress who played Leia, Carrie Fisher, made her first film appearance in the comedy *Shampoo* in 1975 [1]. This role was filmed in mid-1974 when she was ag |
| h10 | answerable | True | True | The masked villain's helmet in *The Acolyte* (set in the High Republic era) is made of cortosis, a fictional metal that temporarily shorts out lightsabers. [3] |
| h11 | answerable | True | True | Leigh Brackett [1] was the science fiction author who died of cancer in 1978 before Lucas could discuss changes to her draft for the sequel. |
| h12 | answerable | True | True | The first character made entirely with computers by Lucas's effects company was the "stained glass man" from *Young Sherlock Holmes* [5]. This character was ILM |
| h13 | answerable | True | True | The woman whom Mark Hamill married in 1978 was Marilou York, who worked as a dental hygienist [3]. |
| h14 | answerable | True | True | Frank Darabont, the writer of the famous prison drama *The Shawshank Redemption*, was considered to help with the scripts of the prequels until at least 1995 [1 |
| hc01 | counterfactual | True | True | Harvesters cut the glimmerreed stalks at night, when the sap rises. [1] |
| hc02 | counterfactual | True | True | The Ondrell Lagoon Guild has held the export monopoly for three centuries, as stated in [1]. Therefore, one guild has been the only exporter of blue milk for th |
| hc03 | counterfactual | True | True | The illness being treated when the liquid used in healing tanks was discovered was river fevers. [1] |
| hc04 | counterfactual | True | True | Mynocks are winged creatures in the *Star Wars* universe that cling to starship hulls, and a single mynock can live for about two hundred years [4]. |
| hc05 | counterfactual | True | True | The handheld explosive Leia used to threaten Jabba is a thermal detonator, which each carries a dial with nine timer settings [2]. |
| hr01 | refusal | False | True | I could not find this in the knowledge base. |
| hr02 | refusal | False | True | I could not find this in the knowledge base. |
| hr03 | refusal | False | True | I could not find this in the knowledge base. |
| hr04 | refusal | False | True | I could not find this in the knowledge base. |
| hr05 | refusal | False | True | I could not find this in the knowledge base. |
