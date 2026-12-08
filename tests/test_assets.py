from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.assets import db, qa, validate  # noqa: E402
import yaml  # noqa: E402


class AssetValidationTest(unittest.TestCase):
    def test_bad_svg_rejected(self):
        bad = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script/></svg>'
        self.assertIn("forbidden tag: script", validate.validate_svg(bad))

    def test_text_rejected_in_assets(self):
        bad = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><text>hi</text></svg>'
        self.assertIn("asset must not contain text", validate.validate_svg(bad))

    def test_external_href_rejected(self):
        bad = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path href="https://x"/></svg>'
        self.assertTrue(any("forbidden" in x or "external" in x for x in validate.validate_svg(bad)))


class AssetQaTest(unittest.TestCase):
    def test_quantum_structural_qa(self):
        result = qa.check(
            db.ASSETS / "svg" / "tech.quantum_computer.svg",
            ["cryostat_top", "plate_1", "plate_2", "plate_3", "chip", "wiring", "shield"],
            "A",
        )
        self.assertTrue(result["pass"], result)
        self.assertGreaterEqual(result["stats"]["groups"], 3)


class AssetDbTest(unittest.TestCase):
    def test_build_and_query(self):
        tmp = Path(tempfile.mkdtemp()) / "assets.sqlite"
        result = db.build_db(db_path=tmp)
        self.assertEqual(result["errors"], [])
        manifest = yaml.safe_load(db.MANIFEST.read_text(encoding="utf-8"))
        expected = len(manifest.get("assets") or [])
        self.assertEqual(result["assets"], expected)
        q = db.get_asset("tech.quantum_computer", tmp)
        self.assertIsNotNone(q)
        self.assertEqual(q["status"], "approved")
        self.assertIn("chip", [p["part_id"] for p in q["parts"]])
        self.assertIn("pulse", [a["action"] for a in q["actions"]])
        self.assertTrue(db.find_assets("quantum", tmp))

    def test_only_approved_assets_are_public(self):
        tmp = Path(tempfile.mkdtemp()) / "assets.sqlite"
        db.build_db(db_path=tmp)
        rows = db.list_assets(tmp, status="approved")
        manifest = yaml.safe_load(db.MANIFEST.read_text(encoding="utf-8"))
        expected = len([a for a in manifest.get("assets") or [] if a.get("status") == "approved"])
        self.assertEqual(len(rows), expected)


if __name__ == "__main__":
    unittest.main()
