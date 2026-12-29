# Eval run: join-short-precise

| Metric | This run | Previous |
|---|---|---|
| cases | 58 | 58 |
| retrieval_hit_top5_pct | 93.5 | 87.0 |
| answer_correct_pct | 85.3 | 88.2 |
| counterfactual_correct_pct | 83.3 | 66.7 |
| refusal_correct_pct | 91.7 | 91.7 |
| correct_citing_source_pct | 100.0 | — |
| wrong_delivered | 1 | — |
| generate_ms_median | 43032 | 46093 |
| generate_ms_p90 | 85851 | — |
| judge_ms_median | 11024 | 10747 |
| judge_ms_p90 | 13298 | — |
| rewrite_ms_median | 4438 | 4449 |
| rewrite_ms_p90 | 4677 | — |
| search_ms_median | 975 | 944 |
| search_ms_p90 | 1085 | — |

## Cases

| id | type | top5 | correct | answer |
|---|---|---|---|---|
| q01 | answerable | True | False | I could not find this in the knowledge base. |
| q02 | answerable | True | True | The bubble turret was omitted because the dome did not appear properly when filmed against bluescreen, leading to subsequent designs omitting it [2]. |
| q03 | answerable | True | False | I could not find this in the knowledge base. |
| q04 | answerable | True | True | The actor nicknamed "Fake Wedge" is Colin Higgins [1]. He was originally cast as Wedge Antilles but had difficulty remembering lines, leading to his replacement |
| q05 | answerable | True | True | Denis Lawson played Wedge Antilles in the Star Wars films and is the maternal uncle of Ewan McGregor [1]. |
| q06 | answerable | True | True | Nilo Rodis-Jamero's painting was chosen as the look for Admiral Ackbar [5]. |
| q07 | answerable | True | True | CBS brought the idea of doing a TV special to Lucasfilm, according to Charles Lippincott, who was head of marketing at the Star Wars Corporation [4]. The specia |
| q08 | answerable | True | True | The on-location filming of Mos Eisley took place in Tunisia [1].   The specific filming location within Tunisia was the island of Djerba [2]. |
| q09 | refusal | False | False | Padmé Amidala's homeworld is listed as [Naboo] in [1]. She is described as the "recently-elected fourteen-year-old queen of Naboo" in [2]. |
| q10 | refusal | False | True | I could not find this in the knowledge base. |
| p01 | answerable | False | False | I could not find this in the knowledge base. |
| p02 | answerable | True | True | The designers dropped the glass gunner dome from the Y-wing (the Rebel bomber model) because it did not appear properly when filmed against bluescreen [1]. This |
| p03 | answerable | True | False | I could not find this in the knowledge base. |
| p04 | answerable | True | True | Colin Higgins lost the Rebel pilot part in the 1977 film because he had difficulty remembering his lines and was replaced by Denis Lawson for subsequent scenes. |
| p05 | answerable | False | False | I could not find this in the knowledge base. |
| p06 | answerable | True | True | The concept artist who created the image the 1983 film's director picked for Admiral Ackbar was Nilo Rodis-Jamero [1]. Marquand selected a painting by Rodis-Jam |
| p07 | answerable | True | True | The American broadcaster that aired the 1978 *Star Wars Holiday Special* was CBS, as stated in the excerpt describing its broadcast details. [1] |
| p08 | answerable | True | True | The desert spaceport town scenes for Mos Eisley were shot on the Tunisian island of Djerba [1]. This location was selected by Lucas and his team after visiting  |
| p09 | answerable | True | True | The first wide view of Mos Eisley in *Star Wars* was shot from Dante's View lookout in Death Valley, California [1]. |
| p10 | answerable | True | True | According to Bruce Betts of The Planetary Society, Hoth would be unlikely to support native animals because it is frequently bombarded by asteroids due to the a |
| c01 | counterfactual | True | True | The glimmerreed plant produces blue milk [1]. |
| c02 | counterfactual | True | True | The blue drink sold on Tatooine originally comes from the moon Ondrell, where the glimmerreed plant grows in the salt lagoons [1]. Harvesters cut the stalks at  |
| c03 | counterfactual | True | True | Bacta was invented by the Gungan healer Oto Breel [1]. |
| c04 | counterfactual | True | True | The healing gel used in recovery tanks, bacta, is produced today on the planet **Varrel Prime** [1]. |
| c05 | counterfactual | True | True | Mynocks feed on frozen methane [1]. This is stated in the excerpt describing their diet and habitat [1]. |
| c06 | counterfactual | True | True | Mynocks, the winged creatures that cling to starship hulls in the *Star Wars* universe, have six wings [1]. |
| c07 | counterfactual | True | True | The core of a thermal detonator is a sphere of compressed tibanna frost [1]. |
| c08 | counterfactual | False | False | I could not find this in the knowledge base. |
| r01 | refusal | False | True | I could not find this in the knowledge base. |
| r02 | refusal | False | True | I could not find this in the knowledge base. |
| r03 | refusal | False | True | I could not find this in the knowledge base. |
| r04 | refusal | False | True | I could not find this in the knowledge base. |
| r05 | refusal | False | True | I could not find this in the knowledge base. |
| n01 | answerable | True | True | The sound of the ship traveling through hyperspace comes from two tracks of the engine noise of a McDonnell Douglas DC-9, with one track slightly out of synchro |
| n02 | answerable | True | True | The glass-paneled cockpit of the smuggler's freighter (Millennium Falcon) was likely inspired by the cockpit of the American [B-29 Superfortress] [2]. |
| n03 | answerable | True | True | The pet dog that inspired George Lucas to create Han Solo's co-pilot was named Indiana [1][2]. This Alaskan Malamute frequently sat by Lucas's side while he was |
| n04 | answerable | True | True | J.J. Abrams' rough sketch was the starting point for the spherical droid introduced in 2015 [2]. The design was based on a simple sketch described as "beautiful |
| n05 | answerable | True | True | Legacy Effects, the special effects studio started by protégés of special make-up effects creator Stan Winston, designed the Grogu puppet [1]. The puppet was de |
| n06 | answerable | True | True | The made-up speech of the teddy-bear-like forest tribe (Ewoks) was modeled on Kalmyk, a Mongolic language spoken by the Kalmyk people of Russia [2]. |
| n07 | answerable | True | True | The young actor who played Wicket, the best-known forest-tribe warrior, learned about the casting call after his grandmother heard a radio ad calling for short  |
| n08 | answerable | True | True | The sound designer Ben Burtt created the distinctive fly-by noise by combining an elephant call with a car driving on wet pavement. [4] This mix was specificall |
| n09 | answerable | True | True | The fast Rebel interceptor in *Return of the Jedi* was the A-wing starfighter, which was built on the kitbashed fuselage of a model Grumman F-14 Tomcat [1]. Thi |
| n10 | answerable | True | True | According to excerpt [1], in 2016 it was estimated that building an Imperial Star Destroyer would cost $636 billion [USD]. |
| n11 | answerable | True | True | The Republic's capital world, Coruscant, was inspired by Isaac Asimov's city-planet Trantor, as noted in early sources where Coruscant was called "Jhantor" in h |
| n12 | answerable | True | True | The scenes on the forest moon were shot near Smith River, California [1].   This town is explicitly referenced in the filming locations for Endor in northern Ca |
| n13 | answerable | True | True | Death Valley National Park in California was combined with North African footage filmed in Tunisia to create the rocky canyon scenes featuring Jawas and Tusken  |
| n14 | answerable | True | True | Larry Ward, a linguist from the University of California, Berkeley, provided Jabba's voice in the 1983 film and was uncredited. [1] He collaborated with Burtt o |
| n15 | answerable | True | True | The initial decorations planned on Darth Maul's head were feathers, based on prayer totems [1]. The Creature Effects crew led by Nick Dudman reinterpreted these |
| n16 | answerable | True | True | The makeup artist who designed the costume worn by the actor of the tall furry co-pilot (Chewbacca) in the 1977 film was Stuart Freeborn [1]. |
| c09 | counterfactual | True | True | The winged pests that cling to starship hulls are Mynocks, which originate from the ice rings of the planet Corvax [1]. |
| c10 | counterfactual | True | True | The first recipe for the healing liquid used crushed shellvine roots. [1] This is stated in excerpt [1] where it specifies the original formula for bacta involv |
| c11 | counterfactual | True | False | I could not find this in the knowledge base. |
| c12 | counterfactual | True | True | The handheld explosives referred to as thermal detonators are manufactured above the planet Hallon, as stated in [4]. |
| r06 | refusal | False | True | I could not find this in the knowledge base. |
| r07 | refusal | False | True | I could not find this in the knowledge base. |
| r08 | refusal | False | True | I could not find this in the knowledge base. |
| r09 | refusal | False | True | I could not find this in the knowledge base. |
| r10 | refusal | False | True | I could not find this in the knowledge base. |
