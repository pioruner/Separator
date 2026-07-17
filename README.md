# Separator Meniscus Detector

Graph-cut detector for tracking a stable liquid phase boundary in grayscale laboratory-camera frames. The current integration target is LabVIEW 2023 Q3 x64 on Windows through the LabVIEW Python Node.

## Current scope

- One production algorithm: `graph_cut`.
- Installation-specific ROI is required on every call.
- Input: flat or 2D grayscale `U8` image.
- Output: `valid`, `center_y`, diagnostic `quality`, error code and message.
- Optional debug call returns a full 2D `U8` overlay.

## Entry points

- `labview_api.detect_level`: normal processing without debug image.
- `labview_api.detect_level_with_debug`: tuning/diagnostic processing with debug image.

## Quick verification

On the target Windows computer, run:

```bat
setup_windows.bat
```

The script validates Python 3.10 x64, creates the local `venv`, installs the
pinned dependencies and runs both the environment check and unit tests. Use
`setup_windows.bat --recreate` only when the environment must be rebuilt.

Equivalent manual commands:

```bat
py -3.10-64 -m venv C:\Separator\venv
C:\Separator\venv\Scripts\python.exe -m pip install -r requirements.txt
C:\Separator\venv\Scripts\python.exe scripts\verify_environment.py
C:\Separator\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Detailed documents:

- [LabVIEW installation and integration](docs/LABVIEW_SETUP.md)
- [Technical handoff for another AI/model/developer](docs/AI_HANDOFF.md)
- [Current system specification](meniscus_tracking_spec1.md)
- [Future improvement backlog](future_work_plan.md)
