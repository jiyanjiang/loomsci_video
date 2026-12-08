# -*- coding: utf-8 -*-
"""Repository and asset path resolution."""
from __future__ import annotations

import os
from pathlib import Path


def _root() -> Path:
    explicit = os.environ.get("LOOMSCI_VIDEO_HOME", "").strip()
    candidates = [Path(explicit).expanduser()] if explicit else []
    candidates += [Path(__file__).resolve().parents[2], Path.cwd()]
    for candidate in candidates:
        if (candidate / "assets" / "manifest.yaml").is_file():
            return candidate
    return Path(__file__).resolve().parents[2]


ROOT = _root()
ASSETS = Path(os.environ.get("LOOMSCI_VIDEO_ASSETS", str(ROOT / "assets"))).expanduser()
