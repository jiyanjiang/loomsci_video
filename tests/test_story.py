from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.assets import db  # noqa: E402
from loomsci_video.lexicon import match_assets  # noqa: E402
from loomsci_video.lexicon.inventory import build_demand, read_terms  # noqa: E402
from loomsci_video.source.arxiv import arxiv_id  # noqa: E402
from loomsci_video.story import planner  # noqa: E402
from loomsci_video.story.schema import from_dict, validate  # noqa: E402


def base_story():
    shots = []
    lines = [
        "Most magnets lose their order when heated, but this one keeps a stable magnetic state at 551 kelvin.",
        "That temperature is far above room temperature and it makes the material unusual among magnetic compounds.",
        "The lattice geometry frustrates magnetism and creates a stable state that survives the thermal motion.",
        "Neutrons reveal a Y-shaped dispersion with two small gaps below ten milli-electron-volts in the data.",
        "The team proposes spin chirality as the mechanism behind the extra Hall signal in this material.",
        "The result links geometry to transport and points to a broader design principle for future experiments.",
        "The boundary is one material family, so the next step is a wider survey across related compounds.",
    ]
    for i, sid in enumerate(["hook", "stakes", "evidence", "mechanism", "boundary", "payoff"]):
        shots.append({"id": sid, "narration": lines[i],
                      "direction": "show a scientific object with three beats",
                      "assets": ["phys.atom"]})
    return {"title": "A magnetic anomaly", "subtitle": "Why order survives",
            "thesis": "Geometry stabilizes order.", "lang": "en",
            "hook": {"expected": "heat destroys order", "observed": "order survives 551 K",
                     "question": "what stabilizes it?"}, "shots": shots}


class StorySchemaTest(unittest.TestCase):
    def test_base_story_valid(self):
        assets = {a["asset_id"] for a in db.list_assets(status="approved")}
        result = validate(from_dict(base_story()), assets)
        self.assertTrue(result["pass"], result)

    def test_missing_hook_rejected(self):
        data = base_story()
        data["hook"]["observed"] = ""
        result = validate(from_dict(data))
        self.assertFalse(result["pass"])

    def test_chinese_rejected(self):
        data = base_story()
        data["shots"][0]["narration"] = "这是一段中文旁白。"
        result = validate(from_dict(data))
        self.assertFalse(result["pass"])

    def test_unapproved_asset_rejected(self):
        data = base_story()
        data["shots"][0]["assets"] = ["not.an.asset"]
        result = validate(from_dict(data), {"phys.atom"})
        self.assertFalse(result["pass"])


class HookFallbackTest(unittest.TestCase):
    def test_fallback_runs_without_key(self):
        source = {"title": "A test", "abstract": base_story()["shots"][0]["narration"] * 3}
        story, check = planner.plan(source, db.list_assets(status="approved"), use_llm=False)
        self.assertTrue(check["pass"], check)
        self.assertEqual(story.lang, "en")


class LexiconTest(unittest.TestCase):
    def test_quantum_match(self):
        rows = match_assets("quantum computer and qubit", db.list_assets(status="approved"))
        self.assertIn("tech.quantum_computer", [x["asset_id"] for x in rows])


class LexiconInventoryTest(unittest.TestCase):
    def test_inventory_maps_terms(self):
        from tempfile import NamedTemporaryFile
        with NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write("term,cumulative_freq\nquantum computer,100\nstar formation,80\n")
            path = fh.name
        terms = read_terms(path, 10)
        demand = build_demand(terms, db.list_assets(status="approved"))
        self.assertIn("tech.quantum_computer", [x["asset_id"] for x in demand])


class ArxivIdTest(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(arxiv_id("arXiv:2612.06325"), "2612.06325")
        self.assertEqual(arxiv_id("https://arxiv.org/abs/2612.06325v2"), "2612.06325v2")
        self.assertEqual(arxiv_id("2612.06325"), "2612.06325")


if __name__ == "__main__":
    unittest.main()
