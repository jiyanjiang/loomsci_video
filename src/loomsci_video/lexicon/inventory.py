# -*- coding: utf-8 -*-
"""Turn a lexicon CSV into SVG asset demand.

The full lexicon is an external, optional data source.  This module only reads
``term``/frequency columns and maps recognizable scientific phrases to the
local approved SVG catalog.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", str(text or "").lower()).split())


def read_terms(path: str | Path, limit: int = 5000) -> list[tuple[str, int]]:
    rows = []
    with Path(path).open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            term = str(row.get("term") or "").strip()
            if not term:
                continue
            raw = row.get("cumulative_freq") or row.get("frequency") or row.get("freq") or 0
            try:
                freq = int(float(raw))
            except (TypeError, ValueError):
                freq = 0
            rows.append((term, freq))
            if len(rows) >= limit:
                break
    return rows


def asset_aliases(assets: list[dict]) -> list[tuple[str, str]]:
    out = []
    for asset in assets:
        try:
            values = json.loads(asset.get("aliases_json") or "[]")
        except Exception:
            values = []
        for value in values:
            out.append((_norm(value), asset["asset_id"]))
        out.append((_norm(asset.get("asset_id", "").split(".")[-1].replace("_", " ")),
                    asset["asset_id"]))
    return out


def build_demand(terms: list[tuple[str, int]], assets: list[dict], limit: int = 100) -> list[dict]:
    aliases = asset_aliases(assets)
    out = []
    for term, freq in terms:
        n = _norm(term)
        if len(n) < 4:
            continue
        matches = [(len(alias), alias, aid) for alias, aid in aliases
                   if alias and (alias in n or n in alias)]
        if matches:
            _, alias, aid = max(matches)
            out.append({"term": term, "frequency": freq, "asset_id": aid,
                        "matched_alias": alias})
    out.sort(key=lambda x: (-x["frequency"], x["term"]))
    return out[:limit]
