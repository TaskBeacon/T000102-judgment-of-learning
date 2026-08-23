# Judgment of Learning Task Logic Audit

This audit was derived from the cited papers before task code was written. The local implementation uses the cue-only branch of Dunlosky and Nelson (1992), because that branch produced the robust delayed-JOL effect and directly measures prospective memory monitoring rather than post-decision perceptual confidence.

## 1. Paradigm Intent

- Task: Judgment of Learning (JOL), paired-associate delayed-JOL paradigm.
- Primary construct: prospective metamemory monitoring of future cued recall.
- Manipulated factors: JOL timing (`immediate_jol` versus `delayed_jol`) within participant; JOL cue is always the first word alone.
- Dependent measures: item-level predicted recall probability, final cued-recall correctness, signed calibration bias, absolute calibration error, Brier score, calibration curve, and Goodman-Kruskal gamma resolution.
- Key citations: Nelson and Dunlosky (1991; `W2006172948`), Dunlosky and Nelson (1992; `W2091832534`), Rhodes and Tauber (2011; `W2061235287`).

## 2. Block/Trial Workflow

### Block Structure

- Total blocks: two scored study/JOL blocks of 30 pairs, preceded by six primacy-buffer practice pairs; the final recall phase tests all 60 scored pairs.
- Trials per block: 30 study presentations, 15 immediate JOLs interleaved after their study item, then 15 delayed JOLs after all study presentations in that block. Final recall proceeds in six groups of ten, randomized within each group.
- Randomization/counterbalancing: each scored block assigns exactly 15 pairs to each JOL timing, prevents more than three same-timing assignments in succession, and randomizes delayed JOLs within successive thirds. Recall order is randomized anew within successive groups of ten.
- Condition weight policy: not represented by independent weighted labels; exact within-block counts and lag constraints require a prebuilt schedule.
- Condition generation method: custom deterministic schedule in `src/utils.py`, passed to `BlockUnit.add_condition(...)` as frozen `TrialSpec` objects. Simple labels cannot encode the immediate interleaving, delayed thirds, or item identity linkage across study, JOL, and recall.
- Generated condition shape: `stage`, `condition_id`, `pair_id`, `cue`, `target`, `jol_timing`, `source_block`, `source_position`, `is_practice`, and optional arithmetic correctness fields.
- Runtime-generated trial values: none in `src/run_trial.py`; word-pair assignment, stage order, JOL timing, recall order, and filler problems are precomputed from the participant-derived plan seed.

### Trial State Machine

1. `study_pair`
   - Onset trigger: `study_immediate_onset` or `study_delayed_onset`.
   - Stimuli shown: first word at the left and second word at the right, separated spatially by a dash.
   - Valid keys: none.
   - Timeout behavior: advances after 6 seconds.
   - Next state: immediate cue-only JOL for immediate items; next study item for delayed items.
2. `jol_rating`
   - Onset trigger: `jol_immediate_onset` or `jol_delayed_onset`.
   - Stimuli shown: first word alone, a question mark in the target position, the future-recall question, and six probability options.
   - Valid keys: `1` through `6`, mapped to `0, 20, 40, 60, 80, 100` percent.
   - Timeout behavior: adapted computer deadline records a missing JOL and advances.
   - Next state: next scheduled study/JOL event.
3. `filler_problem`
   - Onset trigger: `filler_onset`.
   - Stimuli shown: one arithmetic expression and separated `F = odd`, `J = even` labels.
   - Valid keys: `f`, `j`.
   - Timeout behavior: records omission and advances; the full human filler phase lasts approximately 10 minutes.
   - Next state: next filler problem, then recall instructions.
4. `cued_recall`
   - Onset trigger: `recall_immediate_onset` or `recall_delayed_onset` according to the item's prior JOL timing.
   - Stimuli shown: first word alone, an editable response box, and a submit hint.
   - Valid key: `return` submits the typed second word.
   - Timeout behavior: records an omission and advances.
   - Next state: intertrial fixation or task summary.

## 3. Condition Semantics

- Condition ID: `immediate_jol`.
  - Participant-facing meaning: after studying a pair, the cue-only prediction screen appears immediately.
  - Concrete stimulus realization: unrelated concrete English noun pair at study, followed by `CUE — ?` and the six probability choices.
  - Outcome rules: JOL is later paired with cued-recall accuracy for calibration and resolution.
- Condition ID: `delayed_jol`.
  - Participant-facing meaning: after studying a pair, at least ten other study/JOL events intervene before the cue-only prediction screen.
  - Concrete stimulus realization: same visual materials as the immediate condition; timing within the precomputed schedule differs.
  - Outcome rules: identical scoring, analyzed separately from immediate JOLs.
- Participant-facing text source: all instructions, prompts, option labels, and screen labels are defined in `config/*.yaml`; dynamic nouns and numeric expressions are inserted through `StimBank.get_and_format(...)`.
- Auditability: static wording and layout remain reviewable and localizable without changing trial code.
- Localization strategy: Chinese instructions and labels use `SimHei`; English noun materials use `Arial` because they are the to-be-learned paired associates.

## 4. Response and Scoring Rules

- Response mapping: JOL keys `1..6` map in config order to `0..100` by 20-point steps; filler `f/j` maps to odd/even; recall text is submitted with Return.
- Response key source: config fields `jol_keys`, `jol_values`, `filler_keys`, and `submit_key`.
- Missing-response policy: missing JOL is excluded from JOL accuracy metrics but retained as an item-level omission; missing recall is scored incorrect.
- Correctness logic: final recall is correct when the normalized typed response's first three letters match the first three letters of the target, following Dunlosky and Nelson (1992).
- Reward/penalty updates: none.
- Running metrics: recall rate; mean JOL; signed bias (`mean predicted probability - recall rate`); absolute calibration error; Brier score; Goodman-Kruskal gamma; and per-rating calibration bins.

## 5. Stimulus Layout Plan

- Screen name: `study_pair`.
  - Stimulus IDs: `study_cue`, `study_separator`, `study_target`.
  - Layout anchors: cue `[-4, 0]`, separator `[0, 0]`, target `[4, 0]` degrees.
  - Size/spacing: word height `0.9`, each word has an independent wrap width.
  - Readability/overlap checks: 8-degree cue-target separation at 1280 x 800; inspect QA screenshots.
  - Rationale: reproduces a concrete noun-noun pair without exposing internal labels.
- Screen name: `jol_rating`.
  - Stimulus IDs: `jol_cue`, `jol_unknown_target`, `jol_question`, six `jol_option_*` labels.
  - Layout anchors: cue/question in upper and central bands; six options form a single row from x=-7.5 to x=7.5 at y=-3.0.
  - Size/spacing: options use compact two-line labels with 3-degree center spacing.
  - Readability/overlap checks: explicit anchors and wrap widths; verify in QA and task-flow image.
  - Rationale: makes the numeric probability scale visually explicit while keeping the response mnemonic short.
- Screen name: `filler_problem`.
  - Stimulus IDs: `filler_problem`, `filler_left_label`, `filler_right_label`.
  - Layout anchors: problem `[0, 1.0]`, labels `[-4, -2.0]` and `[4, -2.0]`.
  - Readability/overlap checks: independent positions and widths.
- Screen name: `cued_recall`.
  - Stimulus IDs: `recall_cue`, `recall_unknown_target`, `recall_entry`, `recall_submit_hint`.
  - Layout anchors: cue pair at y=2.2; response box centered at y=-0.2; hint at y=-3.0.
  - Readability/overlap checks: response box height and hint separation verified in QA.

## 6. Trigger Plan

- Experiment lifecycle: `experiment_start=1`, `experiment_end=99`.
- Block lifecycle: `block_start=10`, `block_end=19`.
- Study: immediate `20`, delayed `21`.
- JOL onset: immediate `30`, delayed `31`; JOL response keys `40..45`; timeout `46`.
- Filler: onset `50`; odd/even response `51/52`; timeout `53`.
- Recall onset: prior-immediate `60`, prior-delayed `61`; submit `62`; timeout `63`.
- Fixation: `70`; instruction/summary screens use lifecycle markers only.

## 7. Architecture Decisions (Auditability)

- `main.py` runtime flow style: a single explicit sequence for practice, two study/JOL blocks, filler, recall, reduction, and summary.
- `utils.py` used: yes, only for the literature-required constrained schedule, arithmetic filler plan, response normalization, item reduction, and calibration/resolution summaries.
- Custom controller used: no.
- Why PsyFlow-native labels are insufficient: an item's JOL must occur immediately or after a constrained lag and later be joined to the same item's recall result.
- Legacy/backward-compatibility fallback logic required: no.

## 8. Inference Log

- Decision: use 6 seconds per study pair.
  - Why inference was required: the 1991 paper used 8 seconds; the selected 1992 cue-only replication used 6 seconds and is the primary protocol.
  - Citation-supported rationale: `W2091832534`, Method, Procedure.
- Decision: reconstruct 66 unrelated common concrete English noun pairs.
  - Why inference was required: the articles specify the material class and an example but do not publish the full item list.
  - Citation-supported rationale: `W2006172948` and `W2091832534` both specify 66 unrelated concrete noun-noun pairs.
- Decision: use arithmetic parity as the unrelated filler activity.
  - Why inference was required: the 1992 paper specifies a 10-minute unrelated filler without naming its content.
  - Citation-supported rationale: duration and placement from `W2091832534`; parity judgments prevent covert rehearsal and use only text primitives.
- Decision: impose finite 8-second JOL and 12-second recall windows.
  - Why inference was required: the classic protocol was participant paced, whereas automated QA/simulation and unattended runs require bounded stages.
  - Citation-supported rationale: response semantics and six-value scale remain exact; only the operational deadline is adapted.
- Decision: shorten counts and filler duration only in QA/simulation profiles.
  - Why inference was required: mechanism-complete automated tests must finish quickly.
  - Citation-supported rationale: preview-only reduction does not alter single-item semantics.

