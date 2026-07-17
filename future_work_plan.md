# Future Work Plan

## Validation priority

1. Collect real sequences for kerosene/water, oil/water and other target phase pairs.
2. Define a consistent annotation rule for the tracked optical edge.
3. Measure boundary switches, temporal jitter, failure rate and complete LabVIEW call time.
4. Validate operation across full camera movement and illumination variation.

## Graph-cut accuracy

- Evaluate automatic Y-band failures on broad ROIs.
- Add temporal guidance only after sequence data is available.
- Calibrate or replace the current diagnostic `quality` heuristic.
- Add outlier gating before control output.
- Evaluate subpixel refinement around the graph-cut boundary.

## Performance

- Profile target Windows execution by stage.
- Measure Python Node array marshaling separately from algorithm time.
- Avoid debug image transfer in the normal loop.
- Reuse graph/buffer allocations if profiling shows allocation cost is significant.
- Vectorize or replace Python graph-construction loops if target measurements require it.
- Consider a native DLL only after the Python implementation and dataset are stable.

## Possible native implementation

A future Go/Rust/C++ DLL must preserve the public API and be checked against saved Python golden outputs. NumPy/SciPy/PyMaxflow functionality would need native equivalents; the Python packages cannot simply be embedded as Go libraries.

## Integration hardening

- Long-run 8–10 hour soak test.
- Python session recovery after exceptions.
- Structured logging of error code, quality, ROI and timing.
- Version reporting for Python and detector package.
- Installation packaging after target validation.
