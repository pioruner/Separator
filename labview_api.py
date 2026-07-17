from __future__ import annotations

from enum import IntEnum

from detector import GraphCutConfig, detect_graph_cut
from detector.graph_cut import (
    DependencyUnavailableError,
    prepare_grayscale_image,
    render_debug_overlay,
)


class ErrorCode(IntEnum):
    OK = 0
    INVALID_INPUT = 1
    DEPENDENCY_UNAVAILABLE = 2
    PROCESSING_FAILED = 3


def _run_detection(
    image: object,
    width: int,
    height: int,
    stride: int,
    roi_x: int,
    roi_y: int,
    roi_w: int,
    roi_h: int,
):
    grayscale = prepare_grayscale_image(image, width, height, stride)
    config = GraphCutConfig()
    result = detect_graph_cut(
        grayscale,
        (int(roi_x), int(roi_y), int(roi_w), int(roi_h)),
        config,
    )
    return grayscale, result, config


def detect_level(
    image: object,
    width: int,
    height: int,
    stride: int,
    roi_x: int,
    roi_y: int,
    roi_w: int,
    roi_h: int,
):
    """LabVIEW production API: returns one tuple mapped to a LabVIEW cluster."""
    try:
        _, result, _ = _run_detection(
            image, width, height, stride, roi_x, roi_y, roi_w, roi_h
        )
        return True, float(result.center_y), float(result.quality), int(ErrorCode.OK), ""
    except DependencyUnavailableError as exc:
        return False, -1.0, 0.0, int(ErrorCode.DEPENDENCY_UNAVAILABLE), str(exc)
    except (TypeError, ValueError) as exc:
        return False, -1.0, 0.0, int(ErrorCode.INVALID_INPUT), str(exc)
    except Exception as exc:
        return False, -1.0, 0.0, int(ErrorCode.PROCESSING_FAILED), str(exc)


def detect_level_with_debug(
    image: object,
    width: int,
    height: int,
    stride: int,
    roi_x: int,
    roi_y: int,
    roi_w: int,
    roi_h: int,
):
    """LabVIEW tuning API: scalar result plus a 2D U8 debug image."""
    try:
        grayscale, result, config = _run_detection(
            image, width, height, stride, roi_x, roi_y, roi_w, roi_h
        )
        debug = render_debug_overlay(grayscale, result, config)
        return (
            True,
            float(result.center_y),
            float(result.quality),
            int(ErrorCode.OK),
            "",
            debug.tolist(),
        )
    except DependencyUnavailableError as exc:
        return False, -1.0, 0.0, int(ErrorCode.DEPENDENCY_UNAVAILABLE), str(exc), [[]]
    except (TypeError, ValueError) as exc:
        return False, -1.0, 0.0, int(ErrorCode.INVALID_INPUT), str(exc), [[]]
    except Exception as exc:
        return False, -1.0, 0.0, int(ErrorCode.PROCESSING_FAILED), str(exc), [[]]
