# -*- coding: utf-8 -*-
"""Render addressable SVG groups as transparent PNG parts."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image

from .. import paths
from ..svg.render import svg_to_png
from . import db


def part_ids(asset_id: str) -> list[str]:
    meta = db.get_asset(asset_id)
    return [p["part_id"] for p in (meta or {}).get("parts") or []]


def _isolated_svg(svg: str, part_id: str) -> str:
    style = f"<style>svg > g{{display:none}} svg > g#{part_id}{{display:inline}}</style>"
    return svg.replace(">", ">" + style, 1)


def render_part(asset_id: str, part_id: str, *, out_dir: Path | None = None,
                width: int = 1600, height: int = 1200) -> Path:
    meta = db.get_asset(asset_id)
    if not meta:
        raise KeyError(asset_id)
    out_dir = Path(out_dir or paths.ASSETS / "renders" / "parts" / asset_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{part_id}.png"
    src = paths.ASSETS / meta["file"]
    if (out.is_file() and out.stat().st_size > 500
            and out.stat().st_mtime >= src.stat().st_mtime):
        return out
    svg = src.read_text(encoding="utf-8")
    if not svg_to_png(_isolated_svg(svg, part_id), out, width, height, transparent=True):
        raise RuntimeError(f"part raster failed: {asset_id}/{part_id}")
    return out


def load_parts(asset_id: str) -> dict[str, tuple[Image.Image, tuple[int, int, int, int]]]:
    out = {}
    for part in part_ids(asset_id):
        img = Image.open(render_part(asset_id, part)).convert("RGBA")
        box = img.getbbox()
        if not box:
            continue
        out[part] = (img.crop(box), box)
    return out
