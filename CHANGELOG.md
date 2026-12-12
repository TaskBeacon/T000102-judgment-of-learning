# CHANGELOG

## Unreleased · 2026-12-13

### Fixed

- Require submission for recall credit. Keep unsubmitted text as a draft with null RT.
- Compare predictions with outcomes on the same rated items and retain overall recall separately.
- Reject mixed profiles and incomplete or mismatched item records. Remove unsupported configuration inheritance.
- Clarify that judgments concern the final test. Shorten simulation timings and align synthetic practice instructions with the configured counts.

### Added

- Record run mode, participant, synthetic status and schedule seed. Link each item to its three PsyFlow presentation IDs and test profile isolation, lag, joining and scoring.

## [0.1.0] - 2026-08-23

### Added

- Added the literature-derived immediate/delayed cue-only Judgment of Learning protocol.
- Added six practice and sixty scored unrelated concrete noun pairs, deterministic constrained scheduling, a ten-minute arithmetic filler, and typed cued recall.
- Added item-level calibration bias/error, Brier score, calibration bins, and Goodman-Kruskal gamma resolution.
- Added separate human, QA, scripted-simulation, and sampler-simulation profiles.
- Added TAPS v0.2.0 metadata, trigger mapping, reference bundle, parameter/stimulus traceability, and paradigm logic audit.

### Changed

- Adapted the participant-paced classic procedure to bounded computerized response windows.

### Fixed

- No fixes in the initial release.
