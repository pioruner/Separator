# Changelog

## Denser graph sampling

- Preserved the LabVIEW API and return cluster layouts.
- Changed internal graph column stride from `4` to `2`, reversing part of the
  earlier aggressive speed optimization so each graph uses twice as many
  source columns.
- Local five-frame checks changed `center_y` by no more than `0.43 px`; measured
  single-call times ranged from approximately `17 ms` to `67 ms` on the current
  development machine. Target Windows timing remains to be measured.

## Quality continuity sensitivity

- Preserved both LabVIEW function signatures and return cluster layouts.
- Changed only the internal continuity component of `quality`: localized curve
  excursions now affect the 90th-percentile step metric instead of disappearing
  behind a median dominated by long flat segments.
- Did not alter graph-cut search, `center_y` or debug rendering.

## Automated Windows environment setup

- Added `setup_windows.bat` for checked creation of the target-local Python
  3.10 x64 virtual environment, dependency installation and verification.
- Added safe validation of an existing environment and an explicit
  `--recreate` mode.

## Debug ROI fallback

- Made the debug API return the full frame with a thick ROI rectangle whenever
  the image and ROI are valid, including when no boundary can be detected.
- Added a regression test using a uniform ROI with no usable boundary.

## Environment verification import fix

- Made `scripts/verify_environment.py` resolve the project root itself, so it
  can import `labview_api.py` when launched by file path on Windows.

## Graph-cut-only LabVIEW integration

- Removed experimental `edge_dp` and column-baseline implementation from the production tree.
- Added stable Python Node API with normal and debug entry points.
- Changed ROI from fractional experimental defaults to explicit full-frame pixel inputs.
- Added pinned CPython 3.10 Windows runtime dependencies.
- Added synthetic unit tests and environment verifier.
- Added detailed LabVIEW user setup guide and AI/developer handoff.
- Added Git ignores for camera frames, generated outputs, virtual environments and caches.

## meniscus_tracking_spec1.md (v2 rewrite)

### Added
- New project framing: primary objective is stable tracking of the same boundary over time, not absolute physical volume reconstruction.
- Current dual-algorithm strategy documented explicitly:
  - `graph_cut`
  - `edge_dp`
- Validation plan for real liquid pairs (`oil/water`, `kerosene/water`, etc.).
- Final algorithm selection criteria (stability, failure behavior, latency budget, confidence behavior).
- Technology direction note: optimization first, language rewrite only if needed.
- Links to active artifacts (`future_work_plan.md`, benchmark/report files, implementation paths).

### Changed
- ROI section updated from implicit/static wording to explicit operational policy:
  - ROI is always installation-specific and configurable.
  - ROI is not a hardcoded constant of the algorithm.
  - For integration (including DLL scenarios), ROI must be an input parameter.
- Current ROI values and tuning rationale rewritten as “current working setup”, not universal defaults.

### Removed / De-prioritized
- `column_baseline` removed from primary candidate set (kept only as historical/simple baseline in experiments).
- Older generic stack discussion replaced by current tested architecture and decision flow.

### Notes
- This rewrite reflects current practical progress and test workflow in the repository, not only initial concept intent.
