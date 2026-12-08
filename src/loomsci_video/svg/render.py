# -*- coding: utf-8 -*-
"""Optional SVG rasterization helpers.

The public core uses a browser only to rasterize an SVG frame or an approved
asset once; animation itself is deterministic Python.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
)


def chrome_path() -> str | None:
    explicit = os.environ.get("LOOM_CHROME", "").strip()
    if explicit:
        return explicit
    for item in CHROME_CANDIDATES:
        if Path(item).exists():
            return item
    return shutil.which("chrome") or shutil.which("chromium")


def write_svg(svg: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")
    return path


def svg_to_png(svg: str, out: Path, width: int = 1920, height: int = 1080,
               timeout: int = 60, transparent: bool = False) -> bool:
    browser = chrome_path()
    if not browser:
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    bg = "transparent" if transparent else "#070b12"
    with tempfile.TemporaryDirectory() as td:
        html = Path(td) / "frame.html"
        html.write_text(
            "<!doctype html><meta charset='utf-8'>"
            f"<style>html,body{{margin:0;background:{bg};overflow:hidden}}"
            f"svg{{display:block;width:{width}px;height:{height}px}}</style>"
            + svg,
            encoding="utf-8",
        )
        cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
               f"--window-size={width},{height}", f"--screenshot={out}", html.as_uri()]
        if transparent:
            cmd.insert(1, "--default-background-color=00000000")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except Exception:
            return False
    return proc.returncode == 0 and out.is_file() and out.stat().st_size > 1000
