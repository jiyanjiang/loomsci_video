# -*- coding: utf-8 -*-
"""Export the curated public SVG starter pack.

Usage:
    python tools/export_public_core.py --out dist/loomsci-video-core

The private asset DB is not copied. Only the explicit core allowlist is exported.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CORE = ASSETS / "public_core.yaml"
MANIFEST = ASSETS / "manifest.yaml"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist" / "loomsci-video-core"))
    ap.add_argument("--showcase", action="store_true", help="also export optional showcase assets")
    args = ap.parse_args()
    out = Path(args.out).expanduser()
    if out.exists():
        shutil.rmtree(out)
    (out / "assets" / "svg").mkdir(parents=True)
    public = yaml.safe_load(CORE.read_text(encoding="utf-8"))
    all_assets = {a["asset_id"]: a for a in yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))["assets"]}
    selected = []
    for item in public["core"]:
        aid = item["asset_id"]
        src = all_assets[aid]
        shutil.copy2(ASSETS / src["file"], out / "assets" / "svg" / Path(src["file"]).name)
        selected.append({**src, "status": "approved", "public_tier": "core",
                         "public_reason": item["why"]})
    if args.showcase:
        for aid in public.get("showcase") or []:
            src = all_assets[aid]
            shutil.copy2(ASSETS / src["file"], out / "assets" / "svg" / Path(src["file"]).name)
            selected.append({**src, "public_tier": "showcase"})
    (out / "assets" / "manifest.yaml").write_text(
        yaml.safe_dump({"version": 1, "assets": selected}, allow_unicode=True, sort_keys=False),
        encoding="utf-8")
    shutil.copy2(ROOT / "LICENSE", out / "LICENSE")
    shutil.copy2(ROOT / "THIRD_PARTY.md", out / "THIRD_PARTY.md")
    (out / "README.md").write_text(
        "# LoomSci Video Public Core\n\n"
        "Curated SVG starter pack exported from `loomsci_video`.\n"
        "Core assets and optional showcase assets are listed in "
        "`assets/manifest.yaml`; the private DB is not included.\n",
        encoding="utf-8")
    print(f"exported {len(selected)} assets -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
