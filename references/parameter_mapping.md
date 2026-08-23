# Parameter Mapping

## Mapping Table

| Parameter ID | Config Path | Implemented Value | Source Paper ID | Evidence (quote/figure/table) | Decision Type | Notes |
|---|---|---|---|---|---|---|
| `conditions` | `task.conditions` | `immediate_jol`, `delayed_jol` | `W2006172948`, `W2091832534` | Both protocols manipulate whether each item's JOL immediately follows study or follows intervening items. | `direct` | Within-participant timing factor. |
| `total_blocks` | `task.total_blocks` | `2` | `W2006172948`, `W2091832534` | Methods divide the 60 scored pairs into two blocks of 30. | `direct` | QA/sim keep two smaller blocks. |
| `practice_pairs` | `task.practice_pairs` | `6` | `W2006172948`, `W2091832534` | The first six pairs are a primacy/practice buffer and are not recalled. | `direct` | QA/sim use two for preview. |
| `scored_pairs` | `task.scored_pairs` | `60` | `W2006172948`, `W2091832534` | Two scored blocks contain 30 pairs each. | `direct` | Human profile only. |
| `timing_balance` | schedule generator | `15 immediate + 15 delayed per block; no run >3` | `W2006172948`, `W2091832534` | List construction fixes equal counts and limits same-timing runs. | `direct` | Deterministic participant-seeded preplan. |
| `delayed_groups` | schedule generator | `three successive randomized thirds` | `W2091832534` | Delayed JOLs are randomized within the first, second, then final third of delayed items. | `direct` | Ensures at least ten intervening activities at human counts. |
| `study_duration_s` | `task.study_duration_s` | `6.0` | `W2091832534` | Procedure presents each pair for six seconds. | `direct` | Primary protocol takes precedence over the 1991 eight-second rate. |
| `jol_values` | `task.jol_values` | `[0, 20, 40, 60, 80, 100]` | `W2006172948`, `W2091832534` | The prospective recall question uses six numeric likelihood values from definitely not to definitely will recall. | `direct` | Keys 1-6 map left-to-right to these probabilities. |
| `jol_cue` | `stimuli.jol_cue`, `stimuli.jol_unknown_target` | cue word alone plus question mark | `W2091832534` | The stimulus-alone branch presents the first word without the target and produces the robust delayed-JOL effect. | `direct` | Chosen over the cue-target branch. |
| `jol_response_window_s` | `task.jol_response_window_s` | `8.0` | `W2091832534` | Classic JOLs are participant paced. | `inferred` | Finite computer deadline supports unattended execution while preserving response semantics. |
| `filler_duration_s` | `task.filler_duration_s` | `600.0` | `W2091832534` | A ten-minute unrelated filler separates the final JOL from recall. | `direct` | Human profile implements 120 five-second problems. |
| `filler_content` | `stimuli.filler_*` | arithmetic parity | `W2091832534` | The article names an unrelated filler activity but does not specify its content. | `inferred` | Text-only parity decisions suppress rehearsal without adding memory materials. |
| `recall_format` | `stimuli.recall_*` | typed second word from first-word cue | `W2091832534` | Recall trials show the stimulus word and require typing the response word. | `direct` | TextBox input; Return submits. |
| `recall_response_window_s` | `task.recall_response_window_s` | `12.0` | `W2091832534` | Classic recall is participant paced and omissions are disallowed. | `inferred` | Bounded runtime scores timeout as incorrect. |
| `prefix_scoring_letters` | `task.prefix_scoring_letters` | `3` | `W2091832534` | Answers are correct when their first three letters match, minimizing spelling-error influence. | `direct` | Case and nonletters are normalized before comparison. |
| `calibration` | item reducer / summary | signed bias, absolute error, calibration bins | `W2006172948`, `W2091832534` | Absolute accuracy aggregates equal predictions and compares actual recall with predicted probability. | `direct` | Brier score is also emitted as an auditable proper-score supplement. |
| `resolution` | item summary | Goodman-Kruskal gamma | `W2006172948`, `W2061235287` | Original and meta-analytic reports use gamma between JOL rank and later recall. | `direct` | Tied prediction/outcome pairs do not enter the concordant/discordant denominator. |

