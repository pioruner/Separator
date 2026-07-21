from dataclasses import dataclass


@dataclass(frozen=True)
class GraphCutConfig:
    """Stable algorithm parameters; installation-specific ROI is passed per call."""

    gaussian_sigma: float = 8.0
    auto_band_half_fraction: float = 0.22
    minimum_auto_band_half_height: int = 20
    minimum_auto_band_height: int = 40
    x_stride: int = 4
    seed_band_fraction: float = 0.10
    infinite_capacity: float = 1_000_000.0
    curve_smoothing_sigma: float = 2.0
    center_start_fraction: float = 0.35
    center_end_fraction: float = 0.65
    quality_step_percentile: float = 90.0
    debug_roi_thickness: int = 3
    debug_curve_thickness: int = 3
    debug_marker_size: int = 16
    debug_marker_thickness: int = 2
