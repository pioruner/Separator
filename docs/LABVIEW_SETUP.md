# LabVIEW 2023 Q3 x64: Installation and User Guide

## 1. Supported target

This instruction is for:

- Windows 10/11 x64;
- LabVIEW 2023 Q3 x64;
- desktop Windows target (not LabVIEW Real-Time or FPGA);
- grayscale U8 frames;
- Python Node integration.

NI requires Python bitness to match LabVIEW bitness. LabVIEW 2023 supports Python 3.10 and virtual environments. Sources:

- [NI: Integrating Python Code in LabVIEW](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z0000015C6tSAE&l=en-US)
- [NI: LabVIEW 2023 Q1 Python 3.10 and venv support](https://www.ni.com/docs/fr-FR/bundle/labview/page/labview-2023q1-changes.html)

## 2. Download Python

Use CPython 3.10.11 x64. Python 3.10.11 is the final Python 3.10 release with an official Windows binary installer.

- [Python 3.10.11 release page](https://www.python.org/downloads/release/python-31011/)
- [Direct Windows x64 installer](https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe)

During installation:

1. Select the 64-bit installer.
2. Enable `Add python.exe to PATH` (recommended for easier command-line setup).
3. Install for all users if permitted by local IT policy; otherwise a per-user installation is acceptable.
4. Finish installation.

Verify in Command Prompt:

```bat
py -3.10-64 --version
```

Expected major/minor version:

```text
Python 3.10.x
```

## 3. Place the project

Use a short path without spaces, for example:

```text
C:\Separator
```

The folder must contain at least:

```text
C:\Separator\
├── detector\
├── docs\
├── labview_api.py
├── requirements.txt
└── scripts\verify_environment.py
```

## 4. Create the virtual environment

### Automatic setup (recommended)

On the target computer, double-click `C:\Separator\setup_windows.bat`, or run:

```bat
cd /d C:\Separator
setup_windows.bat
```

The script:

1. Checks for the official CPython 3.10 x64 interpreter.
2. Checks the required project files.
3. Creates `C:\Separator\venv` on the target computer.
4. Reuses an existing environment only after validating its Python version and bitness.
5. Asks before deleting an invalid environment.
6. Installs the pinned dependencies from `requirements.txt`.
7. Runs the environment self-test and all unit tests.
8. Prints the paths required by LabVIEW.

To deliberately delete and rebuild an environment without a confirmation prompt:

```bat
setup_windows.bat --recreate
```

Do not copy the `venv` directory from another computer. Python documents
virtual environments as non-portable because generated scripts contain
absolute interpreter and environment paths. Copy the project, then run
`setup_windows.bat` separately on every target computer.

Source: [Python documentation: Creation of virtual environments](https://docs.python.org/3.10/library/venv.html)

### Manual setup

Open Command Prompt:

```bat
py -3.10-64 -m venv C:\Separator\venv
```

Do not install packages globally. The venv isolates the detector dependencies from other Python software on the computer.

Upgrade pip inside the venv:

```bat
C:\Separator\venv\Scripts\python.exe -m pip install --upgrade pip
```

Install the pinned runtime dependencies:

```bat
C:\Separator\venv\Scripts\python.exe -m pip install -r C:\Separator\requirements.txt
```

The installation should download Windows x64 wheels; it should not need to compile NumPy, SciPy or PyMaxflow.

## 5. Verify the Python environment

Run:

```bat
cd /d C:\Separator
C:\Separator\venv\Scripts\python.exe scripts\verify_environment.py
```

The script resolves `C:\Separator` from its own location, so importing
`labview_api.py` does not depend on the current working directory.

Successful output ends with:

```text
Environment verification passed
```

Run unit tests:

```bat
C:\Separator\venv\Scripts\python.exe -m unittest discover -s tests -v
```

All tests must report `ok`.

If PyMaxflow cannot import, confirm that the active executable is exactly:

```text
C:\Separator\venv\Scripts\python.exe
```

## 6. LabVIEW data preparation

The Python API accepts grayscale U8 only.

Preferred input:

- LabVIEW 2D U8 array;
- first dimension: rows (`height`);
- second dimension: columns (`width`).

If the camera API provides an IMAQ reference or another image object, convert it to a numeric grayscale U8 array before the Python Node. The exact conversion VI depends on the installed Vision/IMAQ version and is therefore not specified here.

Required scalar inputs:

```text
width   : I32
height  : I32
stride  : I32
roi_x   : I32
roi_y   : I32
roi_w   : I32
roi_h   : I32
```

For a normal contiguous 2D array:

```text
stride = width
```

For a flat buffer with row padding, `stride` is the number of U8 elements occupied by one source row.

## 7. ROI setup

ROI is installation-specific. It must be configured for every camera/lens/vessel setup and passed on every detector call.

ROI coordinates are full-frame pixels:

```text
roi_x = left edge
roi_y = top edge
roi_w = width
roi_h = height
```

The ROI should:

- contain the entire expected vertical movement range of the phase boundary;
- include enough central vessel width to establish a continuous boundary;
- exclude vessel walls and unrelated high-contrast structures where practical;
- remain completely inside the input frame.

Use the debug API while selecting ROI. A wide incorrect ROI can make the automatic Y-band lock onto unrelated illumination transitions.

## 8. Open the Python venv in LabVIEW

In the block diagram:

1. Place `Open Virtual Environment Session`.
2. Select the venv configuration.
3. Set the environment path to:

   ```text
   C:\Separator\venv
   ```

4. Open the session once before the frame-processing loop.
5. Pass the session reference through the loop.
6. Close the Python session when the application stops.

Do not open and close Python for every frame.

## 9. Configure the production Python Node

Use the following values:

```text
module path  = C:\Separator\labview_api.py
function     = detect_level
```

Add eight function inputs in this exact order:

1. `image` — U8 array.
2. `width` — I32.
3. `height` — I32.
4. `stride` — I32.
5. `roi_x` — I32.
6. `roi_y` — I32.
7. `roi_w` — I32.
8. `roi_h` — I32.

Right-click the numeric image input terminal and select `Marshal to NumPy Array`. NI documents this option for numeric arrays in the Python Node: [Python Node documentation](https://www.ni.com/docs/da-DK/bundle/labview-api-ref/page/functions/python-node.html).

## 10. Create the production return cluster

Python Node has one return terminal. The Python function returns a tuple, and LabVIEW converts it to a cluster.

Create a cluster with fields in this exact order:

1. `valid` — Boolean.
2. `center_y` — DBL.
3. `quality` — DBL.
4. `error_code` — I32.
5. `error_message` — String.

Wire this cluster constant to the Python Node `return type` terminal. Then use `Unbundle by Name` after the node.

NI documents cluster/tuple conversion here: [Passing Python structures to/from LabVIEW](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA03q000000oyaHCAQ&l=en-US).

Interpretation:

- use `center_y` only when `valid=True` and `error_code=0`;
- `quality` is diagnostic and not yet a calibrated probability;
- log `error_code` and `error_message` whenever `valid=False`.

## 11. Configure the debug Python Node

For setup and diagnostics:

```text
module path  = C:\Separator\labview_api.py
function     = detect_level_with_debug
```

Inputs are identical to the production call.

The return cluster adds a sixth field:

6. `debug_image` — 2D U8 array.

The debug image contains:

- ROI rectangle;
- thick white detected boundary;
- thick center marker.

For every valid input image and valid ROI, the function returns a full debug
image with the ROI rectangle even when no boundary is found. In that case
`valid` is false, and the boundary curve and center marker are not drawn. An
empty `debug_image` (`[[]]`) is returned only when the image or ROI itself is
invalid and the ROI cannot be drawn safely.

The debug function converts the complete image to a Python nested list for LabVIEW. This adds copying overhead, so use `detect_level` for normal processing unless target measurements show that permanent debug output is acceptable.

## 12. Error codes

```text
0 = OK
1 = invalid image, dimensions, stride or ROI
2 = required Python dependency is unavailable
3 = unexpected processing error
```

Error behavior:

```text
valid = False
center_y = -1.0
quality = 0.0
```

## 13. Initial commissioning procedure

1. Open one representative camera frame.
2. Convert it to 2D grayscale U8.
3. Choose an ROI around the expected phase-boundary zone.
4. Call `detect_level_with_debug`.
5. Confirm visually that the thick white boundary follows one stable optical edge.
6. Move the camera/phase boundary through the expected operating range.
7. Confirm that the detector does not switch to another edge.
8. Save the ROI values as installation configuration.
9. Switch the normal loop to `detect_level`.
10. Measure complete LabVIEW call time, including array marshaling.

## 14. Troubleshooting

### Python session does not open

- Confirm LabVIEW is 64-bit.
- Confirm Python is CPython 3.10 x64.
- Confirm the venv path is `C:\Separator\venv`.
- Run `scripts\verify_environment.py` with the venv Python.

### Error code 2

Run:

```bat
C:\Separator\venv\Scripts\python.exe -c "import numpy, scipy, maxflow; print('OK')"
```

If it fails, reinstall:

```bat
C:\Separator\venv\Scripts\python.exe -m pip install -r C:\Separator\requirements.txt
```

### Error code 1

Check:

- `stride >= width`;
- declared width/height match the array;
- ROI is inside the frame;
- ROI width and height are positive;
- input is grayscale numeric U8-compatible data.

### Detector follows the wrong boundary

This is normally an ROI/setup problem, not a transport problem:

- display the debug image;
- narrow or reposition ROI;
- exclude unrelated strong transitions;
- verify behavior across the full camera travel range.

## 15. Production acceptance still required

Before deployment, repeat tests on the target Windows computer using real sequences for the intended phase pairs (for example kerosene/water or oil/water). Synthetic unit tests prove the software contract, not real-world detection accuracy.
