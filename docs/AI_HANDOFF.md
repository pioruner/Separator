# Technical Handoff: Graph-Cut Phase Boundary Detector

## 1. Purpose

This repository implements image-based tracking of a liquid phase boundary (meniscus/interface) for an existing LabVIEW automation system. LabVIEW already owns camera acquisition, servo motion, encoder handling, control logic, UI and logging. This module processes one grayscale frame and returns a stable vertical boundary coordinate.

The control system measures relative boundary movement. It does not require absolute physical volume reconstruction. The detector must consistently lock onto the same visible boundary family over time. Locking to the upper or lower optical edge can both be acceptable if the selection remains stable.

## 2. Confirmed deployment scenario

- Target OS: Windows.
- LabVIEW: 2023 Q3 x64.
- Invocation: one function call when a new frame arrives.
- Typical rate: approximately 1 FPS after positioning; up to approximately 5 FPS during initial positioning.
- Desired processing budget: no more than approximately 100 ms per frame.
- Daily operation: approximately 8–10 hours.
- Input is grayscale U8 or a flat BMP-like grayscale buffer.
- ROI is always configured for the specific camera, lens, vessel geometry and field of view. ROI is not an algorithm constant.

## 3. Decision history

Early experiments compared:

- column-wise gradient peak plus polynomial fit;
- edge tracking with dynamic programming (`edge_dp`);
- graph segmentation using max-flow/min-cut (`graph_cut`).

The column baseline was rejected because independent per-column maxima and global polynomial fitting could produce physically inconsistent curves. `edge_dp` performed reasonably but was slower and degraded under aggressive Y downsampling. `graph_cut` remained stable under X stride optimization and became the selected implementation candidate.

The current repository intentionally contains only `graph_cut`. Historical experimental code remains available in Git history, not in the production tree.

## 4. Empirical observations (not universal guarantees)

Development measurements were made on a Mac using local Python, not on the target Windows/LabVIEW computer:

- with the earlier `x_stride=4`, the three-frame experiment averaged approximately 28 ms per graph-cut call;
- the current reliability-oriented setting is `x_stride=2`; a five-frame local
  comparison changed `center_y` by no more than 0.43 px and measured roughly
  17-67 ms per call, depending on ROI size;
- on `new1.png`, a camera-specific medium ROI produced `center_y=629.0` and one measured call of approximately 18 ms;
- the same `new1.png` failed with the old wide/default ROI because strong external illumination gradients dominated the automatic search band.

These images and generated outputs are intentionally not committed. Measurements must be repeated on the target Windows computer.

## 5. Current graph-cut algorithm

The implementation is in `detector/graph_cut.py`.

Processing stages:

1. Validate grayscale image dimensions and ROI.
2. Crop the installation-specific ROI.
3. Remove slow illumination variation:

   ```text
   high_pass = roi - gaussian_blur(roi, sigma=8)
   ```

4. Compute vertical edge energy:

   ```text
   score = abs(d(high_pass) / dy)
   ```

5. Find the dominant row-energy region and restrict processing to an automatic Y band around it.
6. Normalize the high-pass image inside that band.
7. Subsample columns with `x_stride=2`. This is the current
   reliability-oriented setting; the earlier aggressive value `4` was faster
   but used only half as many source columns.
8. Build a four-connected graph:
   - adjacent similar pixels receive high edge capacity;
   - pixels with a large intensity transition receive lower cut cost;
   - top rows are forced to one terminal;
   - bottom rows are forced to the other terminal.
9. Run PyMaxflow max-flow/min-cut.
10. Extract the first terminal transition in each sparse column.
11. Smooth the sparse boundary and interpolate it back to every ROI column.
12. Calculate `center_y` as the median boundary coordinate across the central 30% of ROI width.

The algorithm does not explicitly know whether the selected boundary is the upper or lower physical meniscus edge. The system-level requirement is consistent tracking of the same boundary.

## 6. Quality value

`quality` is a diagnostic heuristic in the range `[0, 1]`. It combines median
local gradient support with boundary continuity based on the 90th percentile
of adjacent curve steps. Using a high percentile makes localized bends visible
to the metric without penalizing the total height range of a smooth meniscus.
It is not a calibrated probability and must not yet be used as a safety
threshold without validation on real phase datasets.

## 7. Public Python API

The LabVIEW-facing module is `labview_api.py`.

### Normal call

```python
detect_level(
    image,
    width,
    height,
    stride,
    roi_x,
    roi_y,
    roi_w,
    roi_h,
)
```

Returns one tuple (mapped to a LabVIEW cluster):

```text
(
    valid: bool,
    center_y: float,
    quality: float,
    error_code: int,
    error_message: str,
)
```

### Debug call

`detect_level_with_debug` has the same inputs and returns:

```text
(
    valid,
    center_y,
    quality,
    error_code,
    error_message,
    debug_image: 2D U8-compatible nested list,
)
```

If the image and ROI are valid, `debug_image` always contains the full frame
and ROI rectangle. This remains true when boundary detection fails; only an
invalid image or invalid ROI produces the `[[]]` fallback.

The debug call performs a full image-to-list conversion and should be used for setup, diagnostics and logging rather than every production frame unless measured overhead is acceptable.

## 8. Error codes

Defined in `labview_api.ErrorCode`:

- `0`: OK.
- `1`: invalid image dimensions, stride, type or ROI.
- `2`: runtime dependency unavailable (usually PyMaxflow).
- `3`: unexpected processing failure.

On error, `valid=False` and `center_y=-1.0`.

## 9. Image memory contract

Accepted image forms:

- 2D numeric grayscale array with shape `[height, width]` (or at least the declared width);
- flat numeric array containing at least `stride * height` elements.

For a flat buffer, each row occupies `stride` elements and only the first `width` elements are image pixels. This supports row padding.

RGB/RGBA images are not part of the LabVIEW runtime contract. Camera/IMAQ data must be converted to grayscale U8 before calling Python.

## 10. ROI contract

ROI is expressed in full-frame pixels:

```text
roi_x, roi_y, roi_w, roi_h
```

Requirements:

- `roi_x >= 0`, `roi_y >= 0`;
- `roi_w > 0`, `roi_h > 0`;
- ROI must remain inside the frame.

ROI must contain the expected phase boundary and should exclude vessel walls, unrelated bright fields and external structures as far as practical. A new installation requires ROI setup and validation using debug output.

## 11. Dependencies

Runtime pins for CPython 3.10 x64 are in `requirements.txt`:

- NumPy 1.26.4;
- SciPy 1.15.3;
- PyMaxflow 1.3.2.

Pillow is intentionally not a runtime dependency. LabVIEW supplies arrays directly and debug drawing is implemented with NumPy.

## 12. Tests

On each target Windows computer, run `setup_windows.bat` from the project root.
It checks CPython 3.10 x64, creates or validates the target-local `venv`,
installs `requirements.txt`, runs the self-test and then runs the unit tests.
The `--recreate` argument deliberately deletes and rebuilds the environment.

Never deploy a copied `venv`; deploy the source tree and recreate the
environment on the target. Python virtual environments are not portable and
contain paths tied to their creation location and base interpreter.

`tests/test_graph_cut.py` contains image-free synthetic tests for:

- detection of a known horizontal interface;
- flat input buffer with row padding;
- tuple shape expected by LabVIEW;
- debug output dimensions;
- ROI-only debug fallback when no boundary is detected;
- invalid ROI handling;
- debug overlay type and shape.

Run:

```bat
python -m unittest discover -s tests -v
```

`scripts/verify_environment.py` prints versions and runs a synthetic end-to-end self-test.

## 13. Known limitations and next work

- No validated temporal filter in this module yet.
- No calibrated confidence/quality threshold.
- Automatic Y-band selection can lock to an unrelated dominant transition if ROI is configured too broadly.
- Real datasets for kerosene/water, oil/water and other target phases are still required.
- Target Windows timing, array marshaling overhead and long-run stability have not yet been measured.
- Returning debug images through Python Node adds a potentially large data copy.
- Graph construction still contains Python loops; native DLL/Go/Rust/C++ remains a future option only if measurements justify it.

## 14. Rules for future changes

1. Do not hardcode ROI for a camera installation.
2. Do not change graph weights or automatic band parameters without running all regression data.
3. Keep Python and any future DLL API semantically identical.
4. Preserve error codes and tuple field order for LabVIEW compatibility.
5. Never claim accuracy from synthetic tests alone.
6. Keep camera images and generated outputs outside Git unless a reviewed, licensed regression dataset is deliberately introduced.

## 15. External technical sources

- [NI: Integrating Python Code in LabVIEW](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z0000015C6tSAE&l=en-US)
- [NI: Python Node data types](https://www.ni.com/docs/da-DK/bundle/labview-api-ref/page/functions/python-node.html)
- [NI: Passing Python structures to/from LabVIEW](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA03q000000oyaHCAQ&l=en-US)
- [Python 3.10.11 Windows release](https://www.python.org/downloads/release/python-31011/)
- [PyMaxflow 1.3.2 Windows CPython 3.10 wheel](https://pypi.org/project/PyMaxflow/)
