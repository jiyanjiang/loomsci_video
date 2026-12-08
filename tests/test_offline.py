from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video import selfcheck  # noqa: E402


class OfflineSelfcheckTest(unittest.TestCase):
    def test_offline_pipeline_contract(self):
        result = selfcheck.run()
        self.assertTrue(result["pass"], result)
        names = {c["name"] for c in result["checks"]}
        self.assertEqual(names, {"assets", "story", "scene", "duration"})


if __name__ == "__main__":
    unittest.main()
