# -*- coding: utf-8 -*-
"""Concept tags from the asset catalog (lexicon integration point)."""
from __future__ import annotations

import re


def _haystack(asset: dict) -> str:
    return " ".join([
        str(asset.get("asset_id") or ""),
        str(asset.get("caption") or ""),
        str(asset.get("aliases_json") or ""),
        str(asset.get("tags_json") or ""),
    ]).lower()


def match_assets(text: str, assets: list[dict], limit: int = 5) -> list[dict]:
    """Return approved assets whose aliases/tags occur in the source text."""
    low = " ".join(str(text or "").lower().split())
    scored = []
    for asset in assets:
        terms = [t for t in re.split(r"[^a-z0-9]+", _haystack(asset)) if len(t) >= 4]
        hits = {t for t in terms if re.search(rf"\b{re.escape(t)}\b", low)}
        if hits:
            scored.append((len(hits), asset))
    scored.sort(key=lambda x: (-x[0], x[1]["asset_id"]))
    return [a for _, a in scored[:limit]]
