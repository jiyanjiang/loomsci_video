# -*- coding: utf-8 -*-
"""Duration policy for the one-minute format."""
from __future__ import annotations

TARGET_S = 60.0
MIN_S = 40.0
GUIDE_MAX_S = 120.0
TECH_MAX_S = 300.0
PREFERRED_MIN_S = 55.0
PREFERRED_MAX_S = 75.0


def valid(seconds: float) -> bool:
    """Technically acceptable duration; 120s is not a hard narrative limit."""
    return MIN_S <= float(seconds) <= TECH_MAX_S


def within_guidance(seconds: float) -> bool:
    return MIN_S <= float(seconds) <= GUIDE_MAX_S


def long_form(seconds: float) -> bool:
    return float(seconds) > GUIDE_MAX_S


def preferred(seconds: float) -> bool:
    return PREFERRED_MIN_S <= float(seconds) <= PREFERRED_MAX_S


def estimate(words: int, *, words_per_second: float = 2.3,
             intro_s: float = 3.0, outro_s: float = 2.0) -> float:
    return max(1.0, float(words) / max(0.1, words_per_second)) + intro_s + outro_s


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0
