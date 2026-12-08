# -*- coding: utf-8 -*-
"""Machine-checkable subset of SVG QA."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from .validate import validate_file

FORBIDDEN = {"script", "image", "foreignobject", "iframe", "object", "embed"}


def _tag(el: ET.Element) -> str:
    return (el.tag or "").split("}")[-1].lower()


def stats(path: Path) -> dict:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    for el in root.iter():
        tag = _tag(el)
        counts[tag] = counts.get(tag, 0) + 1
    return {
        "view_box": root.attrib.get("viewBox", ""),
        "elements": sum(counts.values()),
        "groups": counts.get("g", 0),
        "paths": counts.get("path", 0),
        "gradients": counts.get("lineargradient", 0) + counts.get("radialgradient", 0),
        "filters": counts.get("filter", 0),
        "text": counts.get("text", 0),
        "forbidden": sorted(k for k in counts if k in FORBIDDEN),
    }


def check(path: Path, required_parts: list[str] | None = None,
          tier: str = "B") -> dict:
    errors = validate_file(path, required_parts)
    try:
        s = stats(path)
    except Exception as exc:  # noqa: BLE001
        return {"pass": False, "errors": errors + [str(exc)], "stats": {}}
    min_groups = 3 if tier == "A" else 1
    if s["groups"] < min_groups:
        errors.append(f"groups {s['groups']} < {min_groups} for tier {tier}")
    if s["text"]:
        errors.append("text baked into asset")
    if s["forbidden"]:
        errors.append("forbidden elements: " + ", ".join(s["forbidden"]))
    return {"pass": not errors, "errors": sorted(set(errors)), "stats": s}
