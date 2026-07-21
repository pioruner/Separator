from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter

from .config import GraphCutConfig


@dataclass(frozen=True)
class DetectionResult:
    center_y: float
    quality: float
    curve_x: np.ndarray
    curve_y: np.ndarray
    roi: tuple[int, int, int, int]


class DependencyUnavailableError(RuntimeError):
    pass


def prepare_grayscale_image(
    image: object,
    width: int,
    height: int,
    stride: int,
) -> np.ndarray:
    """Convert a LabVIEW U8 array to a validated 2D grayscale view."""
    width = int(width)
    height = int(height)
    stride = int(stride)
    if width <= 0 or height <= 0 or stride < width:
        raise ValueError("width/height must be positive and stride must be >= width")

    array = np.asarray(image)
    if not np.issubdtype(array.dtype, np.number):
        raise ValueError("image must contain numeric U8-compatible values")

    if array.ndim == 1:
        required = stride * height
        if array.size < required:
            raise ValueError(f"flat image buffer has {array.size} elements, expected at least {required}")
        array = array[:required].reshape(height, stride)[:, :width]
    elif array.ndim == 2:
        if array.shape[0] != height or array.shape[1] < width:
            raise ValueError(
                f"2D image shape is {array.shape}, expected height={height} and width>={width}"
            )
        array = array[:, :width]
    else:
        raise ValueError("image must be a flat or 2D grayscale array")

    return np.clip(array, 0, 255).astype(np.uint8, copy=False)


def validate_roi(
    image: np.ndarray,
    roi_x: int,
    roi_y: int,
    roi_w: int,
    roi_h: int,
) -> tuple[int, int, int, int]:
    roi = tuple(int(v) for v in (roi_x, roi_y, roi_w, roi_h))
    x, y, width, height = roi
    image_height, image_width = image.shape
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        raise ValueError("ROI x/y must be non-negative and ROI width/height must be positive")
    if x + width > image_width or y + height > image_height:
        raise ValueError(
            f"ROI {roi} is outside image bounds width={image_width}, height={image_height}"
        )
    return roi


def _auto_y_band(score: np.ndarray, config: GraphCutConfig) -> tuple[int, int]:
    height = score.shape[0]
    row_energy = np.median(score, axis=1)
    center = int(np.argmax(row_energy))
    half = max(
        config.minimum_auto_band_half_height,
        int(height * config.auto_band_half_fraction),
    )
    y0 = max(0, center - half)
    y1 = min(height, center + half)
    if y1 - y0 < config.minimum_auto_band_height:
        return 0, height
    return y0, y1


def _build_and_solve_graph(normalized: np.ndarray, config: GraphCutConfig) -> np.ndarray:
    try:
        import maxflow
    except ImportError as exc:
        raise DependencyUnavailableError(
            "PyMaxflow is not installed in the active Python environment"
        ) from exc

    height, full_width = normalized.shape
    stride = max(1, int(config.x_stride))
    sparse = normalized[:, ::stride]
    height, width = sparse.shape

    graph = maxflow.Graph[float]()
    nodes = graph.add_grid_nodes((height, width))

    for y in range(height):
        for x in range(width):
            if x + 1 < width:
                weight = 1.0 / (1e-3 + abs(float(sparse[y, x]) - float(sparse[y, x + 1])))
                graph.add_edge(nodes[y, x], nodes[y, x + 1], weight, weight)
            if y + 1 < height:
                weight = 1.0 / (1e-3 + abs(float(sparse[y, x]) - float(sparse[y + 1, x])))
                graph.add_edge(nodes[y, x], nodes[y + 1, x], weight, weight)

    top_seed_height = max(3, int(config.seed_band_fraction * height))
    bottom_seed_height = max(3, int(config.seed_band_fraction * height))
    for y in range(height):
        for x in range(width):
            source_capacity = config.infinite_capacity if y >= height - bottom_seed_height else 0.0
            sink_capacity = config.infinite_capacity if y < top_seed_height else 0.0
            graph.add_tedge(nodes[y, x], source_capacity, sink_capacity)

    graph.maxflow()
    segmentation = graph.get_grid_segments(nodes)

    sparse_y = np.zeros(width, dtype=np.float32)
    for x in range(width):
        column = segmentation[:, x]
        boundary_y = height // 2
        for y in range(1, height):
            if column[y - 1] and not column[y]:
                boundary_y = y
                break
        sparse_y[x] = boundary_y

    sparse_y = gaussian_filter(sparse_y, sigma=config.curve_smoothing_sigma)
    sparse_x = np.arange(width, dtype=np.float32) * stride
    full_x = np.arange(full_width, dtype=np.float32)
    return np.interp(full_x, sparse_x, sparse_y).astype(np.float32)


def _quality_score(
    score: np.ndarray,
    curve_y: np.ndarray,
    config: GraphCutConfig,
) -> float:
    x = np.arange(curve_y.size)
    y = np.clip(np.rint(curve_y).astype(np.int32), 0, score.shape[0] - 1)
    support = float(np.median(score[y, x]))
    reference = float(np.percentile(score, 95)) + 1e-6
    edge_support = float(np.clip(support / reference, 0.0, 1.0))
    local_step = (
        float(np.percentile(np.abs(np.diff(curve_y)), config.quality_step_percentile))
        if curve_y.size > 1
        else 0.0
    )
    continuity = 1.0 / (1.0 + local_step)
    return float(np.clip(0.7 * edge_support + 0.3 * continuity, 0.0, 1.0))


def detect_graph_cut(
    image: np.ndarray,
    roi: tuple[int, int, int, int],
    config: GraphCutConfig | None = None,
) -> DetectionResult:
    """Detect one stable phase boundary inside an installation-specific ROI."""
    config = config or GraphCutConfig()
    roi_x, roi_y, roi_w, roi_h = validate_roi(image, *roi)
    roi_image = image[roi_y : roi_y + roi_h, roi_x : roi_x + roi_w].astype(np.float32)

    high_pass = roi_image - gaussian_filter(roi_image, sigma=config.gaussian_sigma)
    score = np.abs(np.gradient(high_pass, axis=0)).astype(np.float32)
    band_y0, band_y1 = _auto_y_band(score, config)

    band = high_pass[band_y0:band_y1, :]
    minimum = float(band.min())
    maximum = float(band.max())
    if maximum - minimum <= 1e-6:
        raise ValueError("ROI has no usable intensity variation")
    normalized = (band - minimum) / (maximum - minimum)

    curve_in_band = _build_and_solve_graph(normalized, config)
    curve_in_roi = curve_in_band + band_y0
    curve_x = np.arange(roi_w, dtype=np.float32) + roi_x
    curve_y = curve_in_roi + roi_y

    start = int(config.center_start_fraction * roi_w)
    end = int(config.center_end_fraction * roi_w)
    if end <= start:
        raise ValueError("invalid center extraction interval")
    center_y = float(np.median(curve_y[start:end]))
    quality = _quality_score(score[:, :roi_w], curve_in_roi, config)

    return DetectionResult(
        center_y=center_y,
        quality=quality,
        curve_x=curve_x,
        curve_y=curve_y,
        roi=(roi_x, roi_y, roi_w, roi_h),
    )


def render_roi_overlay(
    image: np.ndarray,
    roi: tuple[int, int, int, int],
    config: GraphCutConfig | None = None,
) -> np.ndarray:
    """Return a grayscale U8 frame with a visible ROI rectangle."""
    config = config or GraphCutConfig()
    debug = image.copy()
    roi_x, roi_y, roi_w, roi_h = validate_roi(debug, *roi)
    thickness = max(1, min(int(config.debug_roi_thickness), roi_w, roi_h))

    debug[roi_y : roi_y + thickness, roi_x : roi_x + roi_w] = 255
    debug[roi_y + roi_h - thickness : roi_y + roi_h, roi_x : roi_x + roi_w] = 255
    debug[roi_y : roi_y + roi_h, roi_x : roi_x + thickness] = 255
    debug[roi_y : roi_y + roi_h, roi_x + roi_w - thickness : roi_x + roi_w] = 255
    return debug


def render_debug_overlay(
    image: np.ndarray,
    result: DetectionResult,
    config: GraphCutConfig | None = None,
) -> np.ndarray:
    """Return a grayscale U8 frame with ROI, boundary and center marker."""
    config = config or GraphCutConfig()
    debug = render_roi_overlay(image, result.roi, config)
    image_height, image_width = debug.shape
    roi_x, roi_y, roi_w, roi_h = result.roi

    half_thickness = max(0, config.debug_curve_thickness // 2)
    for x_value, y_value in zip(result.curve_x, result.curve_y):
        x = int(round(float(x_value)))
        y = int(round(float(y_value)))
        y0 = max(0, y - half_thickness)
        y1 = min(image_height, y + half_thickness + 1)
        if 0 <= x < image_width:
            debug[y0:y1, x] = 255

    center_x = roi_x + roi_w // 2
    center_y = int(round(result.center_y))
    marker = config.debug_marker_size
    thickness = config.debug_marker_thickness
    debug[
        max(0, center_y - thickness) : min(image_height, center_y + thickness + 1),
        max(0, center_x - marker) : min(image_width, center_x + marker + 1),
    ] = 255
    debug[
        max(0, center_y - marker) : min(image_height, center_y + marker + 1),
        max(0, center_x - thickness) : min(image_width, center_x + thickness + 1),
    ] = 255
    return debug
