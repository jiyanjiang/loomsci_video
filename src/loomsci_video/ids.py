# -*- coding: utf-8 -*-
"""Stable video IDs and isolated run IDs."""
from __future__ import annotations

import hashlib
import re
import secrets
from datetime import UTC, datetime


def slug(value: str, limit: int = 48) -> str:
    out = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return (out or "video")[:limit]


def content_hash(source_id: str, lang: str, prompt_version: str,
                 scene_version: str = "") -> str:
    raw = "|".join([source_id, lang, prompt_version, scene_version])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]


def video_id(source_id: str, lang: str, prompt_version: str,
             scene_version: str = "") -> str:
    source = slug(source_id)
    if source.startswith("arxiv-"):
        source = "arxiv-" + source[len("arxiv-"):]
    elif source.startswith("src-arxiv-"):
        source = "arxiv-" + source[len("src-arxiv-"):]
    return f"lsc-{source}-{slug(lang, 8)}-{content_hash(source_id, lang, prompt_version, scene_version)}"


def run_id() -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{secrets.token_hex(4)}"
