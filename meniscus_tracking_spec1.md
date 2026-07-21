# Meniscus / Phase Interface Tracking Module (v3)

## Goal

Detect and track one stable visible liquid-phase boundary in grayscale laboratory-camera frames and return its full-frame vertical coordinate to an existing LabVIEW control system.

The control system measures relative movement. Consistent tracking of the same optical edge is more important than identifying an absolute physical upper/lower interface.

## Deployment

- Windows desktop.
- LabVIEW 2023 Q3 x64.
- Python Node with CPython 3.10 x64 virtual environment.
- Function call on each new frame.
- Typical rate: approximately 1 FPS; up to approximately 5 FPS during positioning.
- Operation: approximately 8–10 hours/day.
- Target processing budget: approximately 100 ms/frame.

## Algorithm

Only `graph_cut` is implemented in the current production tree.

Main stages:

1. Installation-specific ROI crop.
2. Slow illumination suppression with Gaussian high-pass normalization.
3. Vertical transition energy.
4. Automatic vertical search band.
5. Sparse-X graph construction (`x_stride=2`).
6. Max-flow/min-cut through PyMaxflow.
7. Boundary extraction, smoothing and interpolation.
8. Median center coordinate from the central ROI region.

## Input contract

- Grayscale numeric U8-compatible frame.
- Flat buffer or 2D array.
- `width`, `height`, `stride`.
- ROI in full-frame pixels: `roi_x`, `roi_y`, `roi_w`, `roi_h`.

ROI is never a universal constant. It must be configured for each camera, lens, vessel geometry and field of view, and passed to every detector call.

## Output contract

Production API:

```text
valid, center_y, quality, error_code, error_message
```

Debug API adds:

```text
debug_image (2D U8)
```

`quality` combines median edge support and a continuity term based on the 90th
percentile of adjacent curve steps. It is diagnostic, not a calibrated
probability.

## Integration files

- `labview_api.py`: Python Node entry points.
- `detector/graph_cut.py`: graph-cut implementation.
- `detector/config.py`: stable algorithm parameters.
- `requirements.txt`: Windows CPython 3.10 dependency pins.
- `docs/LABVIEW_SETUP.md`: operator/integration instructions.
- `docs/AI_HANDOFF.md`: full engineering context.
- `tests/test_graph_cut.py`: synthetic contract tests.

## Validation status

- Synthetic API/algorithm tests exist and pass in the development environment.
- Previous camera-frame experiments showed promising graph-cut behavior and processing time.
- Target Windows timing is not yet measured.
- Real phase-pair datasets (kerosene/water, oil/water and others) remain mandatory before production acceptance.
