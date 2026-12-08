# -*- coding: utf-8 -*-
"""Compile a story into a deterministic scene spec.

This is intentionally conservative: it chooses approved assets and produces
matrix/keyframe metadata.  A later creative pass can replace the layout while
keeping the same renderer contract.
"""
from __future__ import annotations

import json
import math
import re

from ..llm import chat_json
from ..svg import matrix as m
from .schema import Story


def _layout(n: int) -> list[tuple[tuple[float, float], float]]:
    if n <= 1:
        return [((960, 540), 0.86)]
    if n == 2:
        return [((620, 540), 0.58), ((1300, 540), 0.58)]
    return [((520, 540), 0.48), ((960, 540), 0.48), ((1400, 540), 0.48)]


def compile(story: Story, assets: list[dict]) -> dict:
    by_id = {a["asset_id"]: a for a in assets}
    fallback = assets[0]["asset_id"] if assets else ""
    shots = []
    for i, shot in enumerate(story.shots):
        chosen = [by_id[a] for a in shot.assets if a in by_id]
        if not chosen and fallback:
            chosen = [by_id[fallback]]
        chosen = chosen[:3]
        placements = []
        for j, (center, scale) in enumerate(_layout(len(chosen))):
            aid = chosen[j]["asset_id"]
            # No decorative rotation or drift. If an asset should rotate, the
            # scientific motion belongs in MOTIONS/parts, not in layout chrome.
            placement = {
                "asset_id": aid,
                "file": chosen[j]["file"],
                "center": [center[0], center[1]],
                "scale": scale,
                "angle_start": 0.0,
                "angle_end": 0.0,
                "opacity": 1.0,
                "matrix_start": list(m.identity()),
                "matrix_end": list(m.identity()),
            }
            if aid in MOTIONS:
                placement["motion"] = MOTIONS[aid]
            placements.append(placement)
        shots.append({
            "id": shot.id,
            "narration": shot.narration,
            "direction": shot.direction,
            "assets": placements,
            "beats": shot.beats,
            "visual_function": shot.visual_function,
            "visual_question": shot.visual_question,
            "visual_stat": shot.visual_stat,
            "chart": shot.chart,
            "annotations": shot.annotations,
        })
    return {
        "version": 1,
        "title": story.title,
        "subtitle": story.subtitle,
        "lang": story.lang,
        "shots": shots,
    }


MOTIONS = {
    "tech.quantum_computer": {
        "type": "assemble",
        "offsets": {
            "cryostat_top": [0, -260],
            "plate_1": [0, -190],
            "plate_2": [0, -120],
            "plate_3": [0, -55],
            "wiring": [0, -150],
            "chip": [0, 90],
        },
        "delays": {
            "cryostat_top": 0.0,
            "plate_1": 0.10,
            "plate_2": 0.20,
            "plate_3": 0.30,
            "wiring": 0.10,
            "chip": 0.42,
        },
    },
    "phys.orbit": {"type": "orbit", "part": "planet", "pivot": [800, 600]},
    "cs.graph": {
        "type": "activate",
        "parts": ["node_0", "node_1", "node_2", "node_3", "node_4", "node_5"],
        "delays": {"node_0": 0.0, "node_1": 0.12, "node_2": 0.24,
                   "node_3": 0.36, "node_4": 0.48, "node_5": 0.60},
    },
    "cs.cycle": {
        "type": "activate",
        "parts": ["node_0", "node_1", "node_2", "node_3", "node_4", "node_5", "highlight"],
        "delays": {"node_0": 0.0, "node_1": 0.10, "node_2": 0.20,
                   "node_3": 0.30, "node_4": 0.40, "node_5": 0.50,
                   "highlight": 0.55},
    },
    "phys.wave": {
        "type": "draw",
        "parts": ["curve_0", "curve_1", "curve_2", "curve_3"],
        "delays": {"curve_0": 0.0, "curve_1": 0.14, "curve_2": 0.28, "curve_3": 0.42},
    },
    "data.distribution": {
        "type": "grow",
        "parts": ["bar_0", "bar_1", "bar_2", "bar_3", "bar_4"],
        "delays": {"bar_0": 0.0, "bar_1": 0.08, "bar_2": 0.16, "bar_3": 0.24, "bar_4": 0.32},
    },
    "quantum.circuit": {
        "type": "pulse",
        "parts": ["gate_0", "gate_1", "gate_2", "gate_3", "gate_4"],
        "delays": {"gate_0": 0.0, "gate_1": 0.12, "gate_2": 0.24,
                   "gate_3": 0.36, "gate_4": 0.48},
    },
    "tech.spacecraft": {
        "type": "assemble",
        "offsets": {"solar": [-260, 0], "craft": [0, 90], "dish": [0, -220],
                    "thruster": [220, 0], "port": [190, 0]},
        "delays": {"solar": 0.0, "craft": 0.12, "dish": 0.24,
                   "thruster": 0.30, "port": 0.40},
    },
    "tech.docking": {
        "type": "dock",
        "moving": ["craft", "solar", "thruster", "port"],
        "offsets": {"craft": [520, 0], "solar": [520, 0], "thruster": [520, 0], "port": [520, 0]},
        "align_offsets": {"craft": [0, 44], "solar": [0, 44], "thruster": [0, 44], "port": [0, 44]},
        "approach": 0.58,
        "pulse": ["station_port", "port"],
        "contact": 0.84,
    },
    "tech.satellite": {
        "type": "assemble",
        "offsets": {"solar": [-260, 0], "body": [0, 80], "dish": [0, -200],
                    "antenna": [0, -260], "thruster": [0, 160]},
        "delays": {"solar": 0.0, "body": 0.12, "dish": 0.24, "antenna": 0.34, "thruster": 0.42},
    },
    "bio.synapse": {
        "type": "pulse", "parts": ["vesicles", "neurotransmitters", "receptors"],
        "delays": {"vesicles": 0.0, "neurotransmitters": 0.18, "receptors": 0.36},
    },
    "chem.reaction": {
        "type": "pulse", "parts": ["hydrogen", "chlorine", "arrow", "products"],
        "delays": {"hydrogen": 0.0, "chlorine": 0.10, "arrow": 0.22, "products": 0.40},
    },
    "data.chart_frame": {
        "type": "reveal", "parts": ["grid", "axes", "ticks", "baseline"],
        "delays": {"grid": 0.0, "axes": 0.12, "ticks": 0.24, "baseline": 0.36},
    },
    "tech.microscope": {
        "type": "assemble",
        "offsets": {"base": [0, 150], "arm": [-130, 0], "stage": [0, 120],
                    "objective": [0, -120], "eyepiece": [160, -80], "light": [0, 90]},
        "delays": {"base": 0.0, "arm": 0.12, "stage": 0.20,
                   "objective": 0.30, "eyepiece": 0.38, "light": 0.46},
    },
    "phys.coil": {
        "type": "pulse",
        "parts": ["field", "coil", "terminals"],
        "delays": {"coil": 0.0, "field": 0.16, "terminals": 0.35},
    },
    "phys.spring": {
        "type": "stretch", "parts": ["spring", "mass"], "amplitude": 64.0, "cycles": 1.6,
    },
    "phys.pendulum": {
        "type": "swing", "parts": ["rod", "bob"], "pivot": [800, 320],
        "amplitude": 19.0, "cycles": 0.9,
    },
    "bio.dna": {
        "type": "reveal",
        "parts": ["rungs", "beads", "helix_a", "helix_b", "highlight"],
        "delays": {"rungs": 0.0, "beads": 0.10, "helix_a": 0.16,
                   "helix_b": 0.24, "highlight": 0.45},
    },
    "chem.beaker": {
        "type": "pulse",
        "parts": ["bubbles", "molecules", "liquid"],
        "delays": {"liquid": 0.0, "bubbles": 0.12, "molecules": 0.28},
    },
    "cs.tree": {
        "type": "activate",
        "parts": ["node_0", "node_1", "node_2", "node_3", "node_4", "node_5", "node_6", "highlight"],
        "delays": {"node_0": 0.0, "node_1": 0.10, "node_2": 0.18, "node_3": 0.28,
                   "node_4": 0.36, "node_5": 0.44, "node_6": 0.52, "highlight": 0.58},
    },
}


SYSTEM = (
    "You are a scientific motion director. Return strict JSON only. "
    "Use the approved SVG assets as actors and give each shot a precise visual score."
)

PROMPT = """Design the scene score for a one-minute scientific explainer.

Story:
{story}

Approved assets:
{assets}

For every story shot, choose one to three assets and place them in a 1920x1080 frame.
Keep Tier A instruments large enough to read: use a scale of at least 0.4, preferably 0.55–0.9.
Use motion that carries the scientific relationship: approach, separate, align,
orbit, reveal, compress, expand, or transfer. Give each asset a start and end
value for center, scale, angle (degrees) and opacity. Keep all values finite.
Do not rotate or drift an asset unless rotation itself explains the science;
prefer part-level motion and a stable, readable composition.

Return JSON:
{{
  "version": 1,
  "style": "scientific-svg",
  "shots": [
    {{
      "id": "hook",
      "assets": [
        {{
          "asset_id": "tech.quantum_computer",
          "center": [960, 540],
          "scale": [0.80, 0.86],
          "angle": [-4, 4],
          "opacity": [0.0, 1.0]
        }}
      ]
    }}
  ]
}}

Use the exact shot ids from the story. Keep the visual language coherent across shots.
Use a data chart only when the shot's visual_question is a measured comparison or distribution;
otherwise use an instrument, graph, lattice, molecule or other structural asset.
"""


def _pair(value, default):
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        try:
            return [float(value[0]), float(value[1])]
        except (TypeError, ValueError):
            return [default, default]
    try:
        v = float(value)
        return [v, v]
    except (TypeError, ValueError):
        return [default, default]


def _normalise_asset(item: dict) -> dict:
    aid = str(item.get("asset_id") or "")
    out = {
        "asset_id": aid,
        "center": _pair(item.get("center"), 960),
        "scale": _pair(item.get("scale"), 0.8),
        "angle": _pair(item.get("angle"), 0),
        "opacity": _pair(item.get("opacity"), 1),
    }
    motion = item.get("motion") or MOTIONS.get(aid)
    if motion:
        out["motion"] = motion
    return out


def _replace_unjustified_data(scene: dict, story: Story, assets: list[dict]) -> None:
    """Do not let a chart appear in a shot with no measurable question."""
    by_shot = {s.id: s for s in story.shots}
    structural = [a["asset_id"] for a in assets if not a["asset_id"].startswith("data.")]
    for shot in scene.get("shots") or []:
        src = by_shot.get(str(shot.get("id") or ""))
        if not src or src.visual_question:
            continue
        for item in shot.get("assets") or []:
            aid = str(item.get("asset_id") or "")
            if not aid.startswith("data."):
                continue
            candidate = next((a for a in src.assets if not a.startswith("data.")), "")
            if not candidate and structural:
                candidate = structural[0]
            if candidate:
                item["asset_id"] = candidate
                item["motion"] = MOTIONS.get(candidate)
        seen = set()
        unique = []
        for item in shot.get("assets") or []:
            aid = str(item.get("asset_id") or "")
            if aid and aid not in seen:
                seen.add(aid)
                unique.append(item)
        shot["assets"] = unique


def validate(scene: dict, story: Story, approved: set[str]) -> list[str]:
    errors = []
    if not isinstance(scene.get("shots"), list):
        return ["scene.shots must be a list"]
    by_id = {s.id: s for s in story.shots}
    seen = []
    for shot in scene["shots"]:
        sid = str(shot.get("id") or "")
        if sid not in by_id:
            errors.append(f"unknown shot id: {sid}")
            continue
        seen.append(sid)
        assets = shot.get("assets") or []
        if not (1 <= len(assets) <= 3):
            errors.append(f"{sid}: need 1-3 assets")
        for item in assets:
            aid = str(item.get("asset_id") or "")
            if aid not in approved:
                errors.append(f"{sid}: unapproved asset {aid}")
                continue
            item.update(_normalise_asset(item))
            if not all(math.isfinite(v) for v in item["center"]):
                errors.append(f"{sid}: non-finite center")
            if not (0.05 <= item["scale"][0] <= 2.5 and 0.05 <= item["scale"][1] <= 2.5):
                errors.append(f"{sid}: scale out of range")
            if not (-180 <= item["angle"][0] <= 180 and -180 <= item["angle"][1] <= 180):
                errors.append(f"{sid}: angle out of range")
            if not (0 <= item["opacity"][0] <= 1 and 0 <= item["opacity"][1] <= 1):
                errors.append(f"{sid}: opacity out of range")
    missing = [s.id for s in story.shots if s.id not in seen]
    if missing:
        errors.append("missing shots: " + ", ".join(missing))
    return errors


def _visual_errors(scene: dict, story: Story) -> list[str]:
    shots = {s.id: s for s in story.shots}
    errors = []
    numeric = re.compile(
        r"\b(?:number|percent|percentage|fraction|rate|threshold|distribution|"
        r"compare|comparison|higher|lower|larger|smaller|more|less|increase|"
        r"decrease|exceed|exceeds|versus|vs|ratio|gap|error|how\s+many|how\s+much)\b", re.I)
    for shot in scene.get("shots") or []:
        src = shots.get(str(shot.get("id") or ""))
        if not src:
            continue
        for item in shot.get("assets") or []:
            aid = str(item.get("asset_id") or "")
            if not aid.startswith("data."):
                continue
            question = str(getattr(src, "visual_question", "") or "")
            function = str(getattr(src, "visual_function", "") or "")
            if function not in {"evidence", "comparison", "boundary", "anomaly"}:
                errors.append(f"{shot.get('id')}: data asset used for {function or 'unknown'} without a numeric question")
            if not numeric.search(question):
                errors.append(f"{shot.get('id')}: data asset needs a measurable visual_question")
    return errors


def _scale_errors(scene: dict, assets: list[dict]) -> list[str]:
    tiers = {a["asset_id"]: a.get("tier") for a in assets}
    errors = []
    for shot in scene.get("shots") or []:
        for item in shot.get("assets") or []:
            if tiers.get(item.get("asset_id")) != "A":
                continue
            sc = item.get("scale")
            values = sc if isinstance(sc, (list, tuple)) else [sc]
            try:
                low = min(float(x) for x in values)
            except (TypeError, ValueError):
                continue
            if low < 0.35:
                errors.append(f"{shot.get('id')}: Tier A {item.get('asset_id')} scale {low:.2f} < 0.35")
    return errors


def _merge(story: Story, scene: dict) -> dict:
    by_id = {s.id: s for s in story.shots}
    shots = []
    for item in scene.get("shots") or []:
        sid = str(item.get("id") or "")
        src = by_id.get(sid)
        if not src:
            continue
        shots.append({
            "id": sid,
            "narration": src.narration,
            "direction": src.direction,
            "assets": [_normalise_asset(a) for a in (item.get("assets") or [])],
            "beats": src.beats,
            "visual_function": src.visual_function,
            "visual_question": src.visual_question,
            "visual_stat": src.visual_stat,
            "chart": src.chart,
            "annotations": src.annotations,
        })
    return {
        "version": 1,
        "style": "scientific-svg",
        "title": story.title,
        "subtitle": story.subtitle,
        "lang": story.lang,
        "shots": shots,
    }


def plan(story: Story, assets: list[dict], *, use_llm: bool = True) -> tuple[dict, str]:
    approved = {a["asset_id"] for a in assets}
    if not use_llm:
        return compile(story, assets), "layout"
    catalog = [
        {"asset_id": a["asset_id"], "caption": a.get("caption") or "",
         "aliases": a.get("aliases_json") or ""}
        for a in assets if a.get("status") == "approved"
    ]
    prompt = PROMPT.format(
        story=json.dumps(story.to_dict(), ensure_ascii=False, indent=1),
        assets=json.dumps(catalog, ensure_ascii=False, indent=1),
    )
    try:
        raw = chat_json(prompt, system=SYSTEM, timeout=180, max_tokens=4500,
                        temperature=0.65)
        _replace_unjustified_data(raw, story, assets)
        errors = validate(raw, story, approved)
        errors += _visual_errors(raw, story) + _scale_errors(raw, assets)
        if errors:
            repair = prompt + "\n\nStructural issues to repair:\n" + "\n".join(errors)
            raw = chat_json(repair, system=SYSTEM, timeout=180, max_tokens=4500,
                            temperature=0.5)
            _replace_unjustified_data(raw, story, assets)
            errors = validate(raw, story, approved) + _visual_errors(raw, story) + _scale_errors(raw, assets)
        if not errors:
            return _merge(story, raw), "creative"
        compiled = compile(story, assets)
        compiled["_scene_error"] = "validation: " + "; ".join(errors)
        return compiled, "layout"
    except Exception as exc:  # keep the deterministic fallback, but expose why it happened
        compiled = compile(story, assets)
        compiled["_scene_error"] = f"{type(exc).__name__}: {exc}"
        return compiled, "layout"
    compiled = compile(story, assets)
    compiled["_scene_error"] = "creative scene failed validation"
    return compiled, "layout"
