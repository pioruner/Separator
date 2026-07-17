from __future__ import annotations

import platform
import sys
from pathlib import Path

# A script launched by file path sees scripts/ as its import root. Add the
# project directory explicitly so labview_api is available from any cwd.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import maxflow
import numpy as np
import scipy

from labview_api import detect_level


def main() -> int:
    print(f"Python: {sys.version.split()[0]} ({platform.architecture()[0]})")
    print(f"NumPy: {np.__version__}")
    print(f"SciPy: {scipy.__version__}")
    print(f"PyMaxflow: {maxflow.__version__}")

    image = np.full((80, 120), 210, dtype=np.uint8)
    image[42:, :] = 60
    result = detect_level(image, 120, 80, 120, 10, 8, 100, 64)
    print(f"Self-test result: {result}")
    if not result[0]:
        return 1
    if abs(result[1] - 42.0) >= 6.0:
        print("Self-test failed: detected coordinate is outside tolerance")
        return 2
    print("Environment verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
