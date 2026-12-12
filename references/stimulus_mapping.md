# Stimulus Mapping

## Mapping Table

| Condition | Stage/Phase | Stimulus IDs | Participant-Facing Content | Source Paper ID | Evidence (quote/figure/table) | Implementation Mode | Asset References | Notes |
|---|---|---|---|---|---|---|---|---|
| `immediate_jol` | `study_pair` | `study_cue`, `study_separator`, `study_target` | Two unrelated concrete English nouns shown as a left-right pair for six seconds. | `W2091832534` | Materials and Procedure specify 66 concrete unrelated noun-noun pairs presented for six seconds each. | `psychopy_builtin` | `assets/word_pairs.yaml` | Full published list was unavailable; item set is an open reconstruction of the specified material class. |
| `delayed_jol` | `study_pair` | `study_cue`, `study_separator`, `study_target` | Same pair display as immediate items. | `W2091832534` | JOL timing, not study display, distinguishes the conditions. | `psychopy_builtin` | `assets/word_pairs.yaml` | Schedule controls the later lag. |
| `immediate_jol` | `jol_rating` | `jol_cue`, `jol_unknown_target`, `jol_question`, `jol_option_1..6` | Immediately after study: first word, hidden target, future-recall question, and six probability choices. | `W2006172948`, `W2091832534` | Methods define an immediate cue-only JOL and the 0-to-100 scale in 20-point steps. | `psychopy_builtin` | `n/a` | All wording and option layout are config-defined. |
| `delayed_jol` | `jol_rating` | `jol_cue`, `jol_unknown_target`, `jol_question`, `jol_option_1..6` | After at least ten intervening activities: the same cue-only prediction display. | `W2091832534` | Delayed cue-only JOLs occur in successive randomized thirds after all study events in a block. | `psychopy_builtin` | `n/a` | No target is re-exposed. |
| `immediate_jol` | `cued_recall` | `recall_cue`, `recall_unknown_target`, `recall_entry`, `recall_submit_hint` | First word plus editable field for typing the paired second word. | `W2091832534` | Final recall presents the stimulus and asks participants to type the response word. | `psychopy_builtin` | `n/a` | The condition label is never shown. |
| `delayed_jol` | `cued_recall` | `recall_cue`, `recall_unknown_target`, `recall_entry`, `recall_submit_hint` | Identical typed cued-recall screen. | `W2091832534` | Recall procedure is shared across timing conditions. | `psychopy_builtin` | `n/a` | Prior JOL timing is retained only in data and trigger identity. |
| `filler_odd` | `filler_problem` | `filler_problem`, `filler_left_label`, `filler_right_label` | Arithmetic equality with separated odd/even key labels. | `W2091832534` | The protocol places a ten-minute unrelated filler before recall; content is unspecified. | `psychopy_builtin` | `n/a` | Parity content is an explicitly documented inference. |
| `filler_even` | `filler_problem` | `filler_problem`, `filler_left_label`, `filler_right_label` | Same arithmetic display; correct category is even. | `W2091832534` | Same filler-stage evidence as odd problems. | `psychopy_builtin` | `n/a` | Seeded operands determine parity. Counts can vary. |

Allowed implementation modes used here:

- `psychopy_builtin`

