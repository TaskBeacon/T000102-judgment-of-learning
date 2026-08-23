# Task Plot Brief

Title: Judgment of Learning

Construct: prospective metamemory / calibration / resolution

## Evidence basis

- Canonical source: `config/config.yaml`, `assets/word_pairs.yaml`, `src/utils.py`, `src/run_trial.py`, and `references/task_logic_audit.md`.
- Task: Judgment of Learning.
- Construct: prospective metamemory / calibration / resolution.
- Conditions: immediate cue-only JOL versus delayed cue-only JOL.
- Study timing: each unrelated English cue-target pair appears for 6 s.
- JOL response: keys `1`-`6` encode `0%`, `20%`, `40%`, `60%`, `80%`, `100%`; the operational response window is 8 s maximum.
- Delayed-JOL spacing: at least 10 intervening study/JOL activities separate study and judgment in the full schedule.
- Retention filler: 120 parity problems at 5 s each (`F` odd, `J` even), approximately 10 min total.
- Final cued recall: the cue plus a text-entry field is visible for 12 s maximum; Enter submits the target.

## Representative timeline rows

1. Immediate JOL: study `OCEAN — TREE`, immediately judge future recall from `OCEAN — ?`, then continue through the remaining list and parity filler before final typed cued recall.
2. Delayed JOL: study `CHAIR — MOON`, complete at least 10 intervening study/JOL activities, then judge future recall from `CHAIR — ?`, followed by the same parity filler and final typed cued recall.

The final analysis compares each item's predicted recall probability with binary recall accuracy. Calibration is summarized by signed/absolute error and Brier score; resolution is summarized by Goodman-Kruskal gamma. These are analysis outputs, not participant-facing feedback, so they should appear only as one compact shared footer annotation, not as a task screen.

## Phase sequence to depict

- Immediate JOL: Study pair (`OCEAN — TREE`; 6 s) -> cue-only JOL (`OCEAN — ?`; keys 1-6 = 0%-100%; <=8 s) -> remaining list -> parity filler (`37 + 16 = 53`; F odd / J even; 10 min total) -> cued recall (`OCEAN — [type TREE]`; Enter; <=12 s).
- Delayed JOL: Study pair (`CHAIR — MOON`; 6 s) -> at least 10 intervening activities -> cue-only JOL (`CHAIR — ?`; keys 1-6 = 0%-100%; <=8 s) -> parity filler (`24 + 18 = 42`; F odd / J even; 10 min total) -> cued recall (`CHAIR — [type MOON]`; Enter; <=12 s).

## Visual accuracy constraints

- Preserve exact terms and characters: `Immediate JOL`, `Delayed JOL`, `OCEAN — TREE`, `OCEAN — ?`, `CHAIR — MOON`, `CHAIR — ?`, `1  2  3  4  5  6`, `0  20  40  60  80  100%`, `>=10 intervening activities`, `F odd`, `J even`, `Enter`, `6 s`, `<=8 s`, `10 min`, `<=12 s`.
- Use literal word stimuli only; do not replace words with ocean, tree, chair, or moon pictures.
- The target is hidden on every JOL screen and visible only during study or when typed into recall.
- Do not imply immediate final recall: both conditions complete the remaining list and parity filler before final recall.
- Do not add fixation, feedback, confidence-after-response, rewards, people, devices, or perceptual stimuli.
- Leave the top 15-18% entirely blank for deterministic title/logo post-processing.
