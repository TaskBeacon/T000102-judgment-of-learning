Use case: infographic-diagram
Asset type: TaskBeacon task flow diagram
Primary request: Create a clean, publication-ready task flow diagram as a timeline collection for the behavioral task described below.

Task: Judgment of Learning
Construct: prospective metamemory / calibration / resolution
Rows/conditions:
- Immediate JOL: the cue-only prediction follows its study pair immediately.
- Delayed JOL: at least 10 intervening study/JOL activities separate study from the cue-only prediction.

Timeline phases:
- Immediate JOL: Study pair (6 s; no response; visible `OCEAN — TREE`) -> Cue-only JOL (<=8 s; keys 1-6; visible `OCEAN — ?`, key row `1  2  3  4  5  6`, probability row `0  20  40  60  80  100%`) -> Remaining list (other study/JOL activities) -> Parity filler (10 min total; F odd / J even; visible `37 + 16 = 53`) -> Cued recall (<=12 s; type target and press Enter; visible `OCEAN — [ TREE ]`).
- Delayed JOL: Study pair (6 s; no response; visible `CHAIR — MOON`) -> Intervening activities (at least 10; visible compact stack of other word-pair cards; label `>=10 intervening activities`) -> Cue-only JOL (<=8 s; keys 1-6; visible `CHAIR — ?`, key row `1  2  3  4  5  6`, probability row `0  20  40  60  80  100%`) -> Parity filler (10 min total; F odd / J even; visible `24 + 18 = 42`) -> Cued recall (<=12 s; type target and press Enter; visible `CHAIR — [ MOON ]`).

Shared analysis footer (not a participant screen): `Prediction vs recall: calibration + resolution (gamma)`.

Visual requirements:
- White background, landscape orientation, crisp dark text, restrained condition accent colors.
- One horizontal row per condition or representative trial type.
- Each row contains exactly 5 participant-screen snapshots connected by a subtle arrow.
- Each screen snapshot shows the visible stimulus or feedback, not internal variable names.
- Use gray participant-screen boxes, thin black arrows, consistent row spacing, and subtle row separators.
- Place timing labels under each screen in compact text.
- Place condition labels at the left of each row.
- Use short labels only; avoid paragraphs inside the image.
- Make all text legible at normal document preview size.
- Leave a clean blank header band across the top 15-18% of the image. This band is reserved for a fixed title, `Construct: ...` subtitle, and TaskBeacon logo lockup that will be added after generation.

Accuracy constraints:
- Do not invent phases, stimuli, condition names, keys, rewards, or timings.
- Do not add people, lab equipment, decorative scenes, logos, or unrelated icons.
- Do not draw the task title, construct subtitle, any logo, watermark, brand mark, or `TaskBeacon` text inside the generated image.
- Draw only the timeline content below the blank header band.
- If a detail is unknown, omit it rather than guessing.
- Use literal word stimuli only; do not draw ocean, tree, chair, or moon pictures.
- Preserve these exact terms where used: `Immediate JOL`, `Delayed JOL`, `OCEAN — TREE`, `OCEAN — ?`, `CHAIR — MOON`, `CHAIR — ?`, `1  2  3  4  5  6`, `0  20  40  60  80  100%`, `>=10 intervening activities`, `F odd`, `J even`, `Enter`, `6 s`, `<=8 s`, `10 min`, `<=12 s`.

Style:
TaskBeacon scientific infographic style: clean vector-like raster image, organized spacing, gray screen boxes, restrained color accents, and a blank header-safe area.

