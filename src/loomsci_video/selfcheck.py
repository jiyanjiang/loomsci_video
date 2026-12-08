# -*- coding: utf-8 -*-
"""Offline self-check with no LLM, network, TTS, or API keys."""
from __future__ import annotations

import json
from pathlib import Path

from . import duration, paths
from .assets import db
from .story import scene as scene_builder
from .story.schema import from_dict, validate

FIXTURES = paths.ROOT / "tests" / "fixtures"


def run() -> dict:
    checks = []
    built = db.build_db()
    approved_rows = db.list_assets(status="approved")
    checks.append({"name": "assets", "pass": not built["errors"],
                   "detail": f"{len(approved_rows)} approved assets"})
    story_data = json.loads((FIXTURES / "story.json").read_text(encoding="utf-8"))
    story = from_dict(story_data)
    approved = {a["asset_id"] for a in approved_rows}
    check = validate(story, approved)
    checks.append({"name": "story", "pass": check["pass"], "detail": check})
    compiled, mode = scene_builder.plan(story, db.list_assets(status="approved"),
                                        use_llm=False)
    errors = scene_builder.validate(compiled, story, approved)
    checks.append({"name": "scene", "pass": not errors,
                   "detail": {"mode": mode, "errors": errors,
                              "shots": len(compiled.get("shots") or [])}})
    estimated = check.get("estimated_s") or duration.estimate(check.get("total_words", 0))
    checks.append({"name": "duration", "pass": duration.valid(estimated),
                   "detail": {"estimated_s": estimated,
                              "long_form": duration.long_form(estimated)}})
    return {"pass": all(c["pass"] for c in checks), "checks": checks}
