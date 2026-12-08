from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video import duration  # noqa: E402
from loomsci_video import ids  # noqa: E402
from loomsci_video.svg import components as c  # noqa: E402
from loomsci_video.svg import matrix as m  # noqa: E402
from loomsci_video.svg import scene  # noqa: E402


class MatrixTest(unittest.TestCase):
    def test_translate_then_rotate(self):
        mat = m.compose(m.translate(10, 0), m.rotate(3.141592653589793 / 2))
        x, y = m.apply(mat, (1, 0))
        self.assertAlmostEqual(x, 0, places=6)
        self.assertAlmostEqual(y, 11, places=6)

    def test_around_pivot(self):
        mat = m.around((10, 10), m.rotate(3.141592653589793 / 2))
        x, y = m.apply(mat, (10, 10))
        self.assertAlmostEqual(x, 10, places=6)
        self.assertAlmostEqual(y, 10, places=6)
        x, y = m.apply(mat, (11, 10))
        self.assertAlmostEqual(x, 10, places=6)
        self.assertAlmostEqual(y, 11, places=6)

    def test_inverse(self):
        mat = m.compose(m.translate(4, -3), m.rotate(0.3), m.scale(2, 0.5))
        inv = m.invert(mat)
        x, y = m.apply(inv, m.apply(mat, (7, 9)))
        self.assertAlmostEqual(x, 7, places=6)
        self.assertAlmostEqual(y, 9, places=6)

    def test_interpolate(self):
        mid = m.interpolate(m.identity(), m.translate(10, 20), 0.5)
        self.assertEqual(mid[4], 5)
        self.assertEqual(mid[5], 10)


class ComponentTest(unittest.TestCase):
    def test_group_transform_and_escape(self):
        svg = c.group([c.circle(1, 2, 3), c.text(0, 0, "<A&B>")],
                      id="layer", matrix=m.translate(4, 5))
        self.assertIn('id="layer"', svg)
        self.assertIn("matrix(", svg)
        self.assertIn("&lt;A&amp;B&gt;", svg)
        self.assertNotIn("<A&B>", svg)


class SceneTest(unittest.TestCase):
    def test_keyframe_midpoint(self):
        layer = scene.Animated(
            "chip", [c.circle(0, 0, 10)],
            [scene.Keyframe(0, m.identity()), scene.Keyframe(1, m.translate(100, 0))],
            easing="linear",
        )
        self.assertEqual(layer.matrix_at(0.5)[4], 50)
        self.assertIn("matrix(", layer.to_svg(0.5))

    def test_document_is_svg(self):
        sc = scene.Scene().add(scene.Static("bg", [c.circle(10, 10, 5)]))
        svg = sc.svg(0.0)
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("viewBox=\"0 0 1920 1080\"", svg)
        self.assertNotIn("<script", svg)


class DurationTest(unittest.TestCase):
    def test_range(self):
        self.assertTrue(duration.valid(40))
        self.assertTrue(duration.valid(120))
        self.assertTrue(duration.valid(120.1))
        self.assertFalse(duration.valid(39.9))
        self.assertFalse(duration.valid(300.1))
        self.assertTrue(duration.within_guidance(80))
        self.assertFalse(duration.within_guidance(120.1))
        self.assertTrue(duration.long_form(121))
        self.assertTrue(duration.preferred(60))
        self.assertFalse(duration.preferred(80))

    def test_estimate(self):
        self.assertGreater(duration.estimate(140), 55)
        self.assertLess(duration.estimate(140), 75)


class IdTest(unittest.TestCase):
    def test_video_id_is_stable_and_safe(self):
        one = ids.video_id("arXiv:2612.06423", "en", "story-v1", "scene-v1")
        two = ids.video_id("arXiv:2612.06423", "en", "story-v1", "scene-v1")
        self.assertEqual(one, two)
        self.assertTrue(one.startswith("lsc-arxiv-2612-06423-en-"))
        self.assertRegex(one, r"^[a-z0-9-]+$")

    def test_run_id_unique(self):
        self.assertNotEqual(ids.run_id(), ids.run_id())


if __name__ == "__main__":
    unittest.main()
