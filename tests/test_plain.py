from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.story import plain  # noqa: E402


class PlainNarrationTest(unittest.TestCase):
    def test_detects_formula(self):
        self.assertTrue(plain.has_math("For every p≥2, the gap grows as Θ(p^2)."))
        self.assertFalse(plain.has_math("The gap grows with the square of the radius."))

    def test_scrub_removes_formula_marks(self):
        text = plain.scrub("At $p\\ge 2$, Θ(p^2) is larger.")
        self.assertFalse(plain.has_math(text), text)


if __name__ == "__main__":
    unittest.main()
