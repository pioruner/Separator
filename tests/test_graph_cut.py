from __future__ import annotations

import unittest

import numpy as np

from detector import GraphCutConfig, detect_graph_cut
from detector.graph_cut import _quality_score, prepare_grayscale_image, render_debug_overlay
from labview_api import ErrorCode, detect_level, detect_level_with_debug


def synthetic_interface(width: int = 160, height: int = 120, boundary_y: int = 62) -> np.ndarray:
    image = np.full((height, width), 205, dtype=np.uint8)
    image[boundary_y:, :] = 65
    x = np.arange(width, dtype=np.float32)
    illumination = (20.0 * np.sin(x / 31.0))[None, :]
    return np.clip(image.astype(np.float32) + illumination, 0, 255).astype(np.uint8)


class GraphCutTests(unittest.TestCase):
    def test_detects_synthetic_interface(self):
        image = synthetic_interface()
        result = detect_graph_cut(image, (10, 12, 140, 96), GraphCutConfig())
        self.assertLess(abs(result.center_y - 62.0), 6.0)
        self.assertGreaterEqual(result.quality, 0.0)
        self.assertLessEqual(result.quality, 1.0)

    def test_flat_buffer_with_padding(self):
        image = synthetic_interface(width=80, height=70, boundary_y=36)
        padded = np.zeros((70, 88), dtype=np.uint8)
        padded[:, :80] = image
        prepared = prepare_grayscale_image(padded.reshape(-1), 80, 70, 88)
        np.testing.assert_array_equal(prepared, image)

    def test_labview_api_returns_cluster_compatible_tuple(self):
        image = synthetic_interface()
        result = detect_level(image, 160, 120, 160, 10, 12, 140, 96)
        self.assertEqual(len(result), 5)
        self.assertTrue(result[0])
        self.assertEqual(result[3], int(ErrorCode.OK))

    def test_debug_api_returns_2d_u8_compatible_list(self):
        image = synthetic_interface()
        result = detect_level_with_debug(image, 160, 120, 160, 10, 12, 140, 96)
        self.assertTrue(result[0])
        debug = np.asarray(result[5], dtype=np.uint8)
        self.assertEqual(debug.shape, image.shape)

    def test_debug_api_returns_roi_when_boundary_is_not_found(self):
        image = np.full((80, 120), 128, dtype=np.uint8)
        result = detect_level_with_debug(image, 120, 80, 120, 10, 8, 100, 64)
        self.assertFalse(result[0])
        debug = np.asarray(result[5], dtype=np.uint8)
        self.assertEqual(debug.shape, image.shape)
        self.assertTrue(np.all(debug[8:11, 10:110] == 255))
        self.assertEqual(debug[40, 60], 128)

    def test_invalid_roi_returns_error(self):
        image = synthetic_interface()
        result = detect_level(image, 160, 120, 160, 150, 10, 40, 40)
        self.assertFalse(result[0])
        self.assertEqual(result[3], int(ErrorCode.INVALID_INPUT))

    def test_debug_overlay_does_not_change_shape(self):
        image = synthetic_interface()
        result = detect_graph_cut(image, (10, 12, 140, 96))
        debug = render_debug_overlay(image, result)
        self.assertEqual(debug.shape, image.shape)
        self.assertEqual(debug.dtype, np.uint8)

    def test_quality_penalizes_localized_curve_excursion(self):
        score = np.ones((100, 100), dtype=np.float32)
        flat_curve = np.full(100, 50.0, dtype=np.float32)
        excursion = flat_curve.copy()
        excursion[40:50] = np.linspace(50.0, 70.0, 10, dtype=np.float32)
        excursion[50:60] = np.linspace(70.0, 50.0, 10, dtype=np.float32)

        flat_quality = _quality_score(score, flat_curve, GraphCutConfig())
        excursion_quality = _quality_score(score, excursion, GraphCutConfig())

        self.assertGreater(flat_quality, excursion_quality)
        self.assertLess(excursion_quality, 0.9)


if __name__ == "__main__":
    unittest.main()
