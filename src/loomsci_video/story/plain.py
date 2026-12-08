# -*- coding: utf-8 -*-
"""Turn formula-like narration into spoken English."""
from __future__ import annotations

import json
import re

from ..llm import chat_json
from .schema import Story, from_dict, words

MATH = re.compile(
    r"\$[^$]+\$|\\[A-Za-z]+|[ΘΛΩΦΨ]\s*\([^)]*\)|\b[OΘ]\s*\([^)]*\)|"
    r"\bp\s*[≥>]\s*\d+|\bp\s*\^\s*\d+|\bp\s*≤\s*\d+|[α-ωΑ-Ω]\s*=|"
    r"\b\d*\s*[a-zA-Z]\s*[+\-*/^]\s*\d+|\bO\s*\([^)]*\)|\b(?:1|one)\s*/\s*[a-zA-Z]\s*[²³]?"
)

SYSTEM = (
    "You are a spoken-English science editor. Return the same story JSON, "
    "with narration that a curious teenager can follow."
)

PROMPT = """Rewrite only the narration fields in this story as spoken English.

Keep every shot id, claim, direction, asset, visual_function, visual_question, visual_stat and factual number unchanged.
Keep each narration between 18 and 28 words.
Translate formulae, symbols and variable names into concrete comparisons or a plain statement of what changes.
Say what a result means in everyday words; keep the algebra out of the spoken line.
Return strict JSON with the same shape.

Story:
{story}
"""


def has_math(text: str) -> bool:
    return bool(MATH.search(str(text or "")))


def scrub(text: str) -> str:
    s = str(text or "")
    s = re.sub(r"\$[^$]+\$", "a mathematical relationship", s)
    s = re.sub(r"\\[A-Za-z]+(?:\{[^}]*\})?", "a mathematical relationship", s)
    s = re.sub(r"[ΘΛΩΦΨ]\s*\([^)]*\)", "a scaling law", s)
    s = re.sub(r"\b[OΘ]\s*\([^)]*\)", "a scaling law", s)
    s = re.sub(r"\bO\s*\([^)]*\)", "a scaling law", s)
    s = re.sub(r"\bp\s*[≥>]\s*\d+", "larger radii", s)
    s = re.sub(r"\bp\s*≤\s*\d+", "smaller radii", s)
    s = re.sub(r"\bp\s*\^\s*\d+", "higher powers", s)
    s = re.sub(r"\b\d*\s*[a-zA-Z]\s*[+\-*/^]\s*\d+", "a simple factor", s)
    s = re.sub(r"\([^)]*\b[a-zA-Z]\b[^)]*\)", "a simple bound", s)
    s = re.sub(r"\b(?:1|one)\s*/\s*[a-zA-Z]\s*[²³]?", "a shrinking correction", s, flags=re.I)
    s = re.sub(r"\b\d+\s*/\s*\d+\b", "a specific fraction", s)
    s = re.sub(r"\bO\s*\([^)]*\)", "a scaling law", s)
    s = re.sub(r"[α-ωΑ-Ω]\s*=", "a measured value of", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def fit(text: str, max_words: int = 28) -> str:
    ws = words(text)
    if len(ws) <= max_words:
        return str(text)
    head = " ".join(ws[:max_words])
    cut = max(head.rfind("."), head.rfind("!"), head.rfind("?"))
    if cut >= 16:
        return head[: cut + 1]
    return head.rstrip(" ,;:") + "."


def rewrite(story: Story, *, use_llm: bool = True) -> Story:
    if not any(has_math(s.narration) for s in story.shots):
        return story
    if use_llm:
        try:
            data = chat_json(
                PROMPT.format(story=json.dumps(story.to_dict(), ensure_ascii=False, indent=1)),
                system=SYSTEM, timeout=180, max_tokens=5000, temperature=0.35,
            )
            candidate = from_dict(data)
            if len(candidate.shots) == len(story.shots):
                original = {s.id: s for s in story.shots}
                for shot in candidate.shots:
                    shot.narration = fit(scrub(shot.narration))
                    src = original.get(shot.id)
                    if src:
                        shot.visual_function = shot.visual_function or src.visual_function
                        shot.visual_question = shot.visual_question or src.visual_question
                        shot.visual_stat = shot.visual_stat or src.visual_stat
                        shot.chart = shot.chart or src.chart
                        shot.annotations = shot.annotations or src.annotations
                return candidate
        except Exception:
            pass
    for shot in story.shots:
        shot.narration = fit(scrub(shot.narration))
    return story
