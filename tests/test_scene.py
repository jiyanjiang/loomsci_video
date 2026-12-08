from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.assets import db  # noqa: E402
from loomsci_video.story import scene  # noqa: E402
from loomsci_video.story.schema import from_dict  # noqa: E402


class SceneCompileTest(unittest.TestCase):
    def test_compiles_assets_and_matrices(self):
        story = from_dict({
            "title": "Test", "subtitle": "Test", "thesis": "Test", "lang": "en",
            "hook": {"expected": "a", "observed": "b", "question": "c"},
            "shots": [
                {"id": "hook", "narration": "A " * 18, "direction": "x",
                 "assets": ["tech.quantum_computer", "phys.atom"]},
            ],
        })
        out, mode = scene.plan(story, db.list_assets(status="approved"), use_llm=False)
        self.assertEqual(mode, "layout")
        self.assertEqual(len(out["shots"]), 1)
        self.assertEqual(len(out["shots"][0]["assets"]), 2)
        for p in out["shots"][0]["assets"]:
            self.assertEqual(len(p["matrix_start"]), 6)
            self.assertEqual(len(p["matrix_end"]), 6)


    def test_chart_requires_measurable_question(self):
        story = from_dict({
            "title": "Test", "subtitle": "Test", "thesis": "Test", "lang": "en",
            "hook": {"expected": "a", "observed": "b", "question": "c"},
            "shots": [
                {"id": "evidence", "narration": "A " * 18, "direction": "x",
                 "assets": ["data.axes"], "visual_function": "mechanism",
                 "visual_question": ""},
            ],
        })
        scene_spec = {"shots": [{"id": "evidence", "assets": [{"asset_id": "data.axes"}]}]}
        errors = scene._visual_errors(scene_spec, story)
        self.assertTrue(any("numeric question" in e for e in errors))
        self.assertTrue(any("measurable visual_question" in e for e in errors))
        story.shots[0].visual_function = "comparison"
        story.shots[0].visual_question = "How many edges are cut at radius two?"
        self.assertEqual(scene._visual_errors(scene_spec, story), [])

    def test_motion_parts_resolve(self):
        for asset_id, motion in scene.MOTIONS.items():
            meta = db.get_asset(asset_id)
            if meta is None:
                # public core pack intentionally omits private/showcase motions
                continue
            declared = {p["part_id"] for p in meta.get("parts") or []}
            for part_id in (motion.get("parts") or []) + (motion.get("moving") or []):
                self.assertIn(part_id, declared, f"{asset_id}: missing {part_id}")

    def test_visual_fields_roundtrip(self):
        story = from_dict({
            "title": "Test", "subtitle": "Test", "thesis": "Test", "lang": "en",
            "hook": {"expected": "a", "observed": "b", "question": "c"},
            "shots": [
                {"id": "hook", "narration": "A " * 18, "direction": "x",
                 "assets": ["phys.atom"], "visual_function": "mechanism",
                 "visual_question": "How large is the gap?"},
            ],
        })
        self.assertEqual(story.shots[0].visual_function, "mechanism")
        self.assertEqual(story.shots[0].visual_question, "How large is the gap?")
        self.assertEqual(story.to_dict()["shots"][0]["visual_question"], "How large is the gap?")

    def test_chart_spec_roundtrip(self):
        story = from_dict({
            "title": "Test", "subtitle": "Test", "thesis": "Test", "lang": "en",
            "hook": {"expected": "a", "observed": "b", "question": "c"},
            "shots": [
                {"id": "evidence", "narration": "A " * 18, "direction": "x",
                 "assets": ["data.chart_frame"], "visual_function": "comparison",
                 "visual_question": "Which rule cuts more edges at radius two?",
                 "chart": {"kind": "bar", "labels": ["QAOA", "top-three"],
                           "values": [0.667, 0.758], "unit": "cut fraction"}},
            ],
        })
        self.assertEqual(story.shots[0].chart["values"], [0.667, 0.758])

    def test_annotations_roundtrip(self):
        story = from_dict({
            "title": "Test", "subtitle": "Test", "thesis": "Test", "lang": "en",
            "hook": {"expected": "a", "observed": "b", "question": "c"},
            "shots": [
                {"id": "hook", "narration": "A " * 18, "direction": "x",
                 "assets": ["phys.wave"],
                 "annotations": [{"text": "radius $r$", "x": 960, "y": 835,
                                  "role": "x_label"}]},
            ],
        })
        self.assertEqual(story.shots[0].annotations[0]["role"], "x_label")
        self.assertEqual(story.to_dict()["shots"][0]["annotations"][0]["text"], "radius $r$")


if __name__ == "__main__":
    unittest.main()
