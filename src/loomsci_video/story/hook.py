# -*- coding: utf-8 -*-
"""Deterministic hook extraction used for offline fallback."""
from __future__ import annotations

import re

from .schema import Hook

NUM = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|percent|K|km|eV|meV|Hz|kHz|MHz|GHz|s|years?|days?|degrees?)\b", re.I)
CONTRAST = re.compile(r"\b(but|however|yet|although|despite|surprisingly|unexpectedly|whereas)\b", re.I)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", " ".join(str(text or "").split()))
    return [p.strip() for p in parts if p.strip()]


def extract_hook(text: str) -> Hook:
    sents = sentences(text)
    if not sents:
        return Hook("a conventional expectation", "an unexpected observation",
                    "what explains the difference?")
    expected = sents[0]
    observed = sents[1] if len(sents) > 1 else sents[0]
    for s in sents[:4]:
        if NUM.search(s) or CONTRAST.search(s):
            observed = s
            break
    question = "what explains this unexpected result?"
    return Hook(expected[:220].rstrip("."), observed[:220].rstrip("."), question)
