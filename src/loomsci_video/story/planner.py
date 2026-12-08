# -*- coding: utf-8 -*-
"""English story planner and deterministic fallback."""
from __future__ import annotations

import json
import re

from ..llm import chat_json
from .hook import extract_hook
from . import plain
from .schema import Hook, Shot, Story, from_dict, validate, words

SYSTEM = (
    "You are an English science-film writer and visual director. "
    "Return strict JSON only. You are allowed to be imaginative and specific."
)

PROMPT = """Write a one-minute English scientific explainer from the paper below.

Creative direction:
- Begin inside a tension: show what was expected, then what happened instead, and ask the question the rest of the film answers.
- A concise conventional setup sentence is welcome when it quickly turns into that tension.
- Build a causal chain: anomaly -> stakes -> evidence -> mechanism -> boundary -> payoff.
- Use six or seven shots. Each shot advances one relationship and ends with a question the next shot answers.
- Give the director concrete visual instructions in `direction`.
- Narration is for the audience; direction is for the renderer.
- English only. 18–28 words per shot. Complete sentences.
- Narration is spoken English for a curious teenager. Translate every symbol or equation into a concrete comparison or a plain statement of what changes.
- Say what a result means in everyday words: for example, "the advantage gets stronger as the radius grows" instead of reading the algebra aloud.
- Every number and claim comes from the source, with a traceable span.
- Choose assets only from the approved catalog below. Use 1–2 assets per shot.
- For every shot set `visual_function` to one of: structure, mechanism, evidence, comparison, boundary, anomaly, refinement, payoff.
- Use a `data.*` chart only when that shot answers a measurable visual question. In that case set `visual_function` to evidence, comparison, boundary or anomaly, and write a concrete `visual_question` containing a number, fraction, percentage, ratio or explicit comparison.
- For structural shots, set `visual_question` to an empty string and use instruments, graphs, lattices, molecules or other structural assets. Do not add a chart just to decorate a mechanism.
- `visual_stat` is optional: one short, concrete number or comparison that the video layer can set in large type. Use it when a spoken number deserves emphasis; otherwise leave it empty.
- `annotations` is optional: per-shot axis labels, units, callouts or notes rendered by the video layer, never baked into SVG. Keep them few and specific to this film.

Approved assets:
{assets}

Return this JSON shape:
{{
  "title": "...",
  "subtitle": "...",
  "thesis": "...",
  "hook": {{"expected": "...", "observed": "...", "question": "..."}},
  "shots": [
    {{"id": "hook", "narration": "...", "direction": "...", "claim": "...", "assets": ["..."], "beats": ["...", "...", "..."], "visual_function": "anomaly", "visual_question": "", "visual_stat": "", "annotations": [{{"text": "axis / unit / callout", "x": 960, "y": 835, "role": "x_label", "size": 24}}]}}
  ]
}}

Source:
Title: {title}
Categories: {categories}
Abstract:
{abstract}
"""


def _asset_lines(assets: list[dict]) -> str:
    return "\n".join(
        f"- {a['asset_id']}: {a.get('caption') or ''} | aliases: {a.get('aliases_json') or ''}"
        for a in assets
    )


def plan(source: dict, assets: list[dict], *, use_llm: bool = True) -> tuple[Story, dict]:
    prompt = PROMPT.format(
        assets=_asset_lines(assets),
        title=source.get("title") or "",
        categories=", ".join(source.get("categories") or []),
        abstract=source.get("abstract") or source.get("body") or "",
    )
    if use_llm:
        data = chat_json(prompt, system=SYSTEM, timeout=240, max_tokens=6500,
                         temperature=0.65)
        story = from_dict(data)
        result = validate(story, {a["asset_id"] for a in assets})
        if result["pass"]:
            story = plain.rewrite(story, use_llm=True)
            result = validate(story, {a["asset_id"] for a in assets})
            if result["pass"]:
                return story, result
        # One repair pass with the exact structural errors; no phrase blacklist.
        repair = prompt + "\n\nStructural issues to repair:\n" + "\n".join(result["errors"])
        data = chat_json(repair, system=SYSTEM, timeout=240, max_tokens=6500,
                         temperature=0.55)
        story = from_dict(data)
        result = validate(story, {a["asset_id"] for a in assets})
        if result["pass"]:
            story = plain.rewrite(story, use_llm=False)
            result = validate(story, {a["asset_id"] for a in assets})
            if result["pass"]:
                return story, result
        raise ValueError("planner produced invalid story: " + "; ".join(result["errors"]))
    story = fallback(source, assets)
    return story, validate(story, {a["asset_id"] for a in assets})


def fallback(source: dict, assets: list[dict]) -> Story:
    text = source.get("abstract") or source.get("body") or ""
    hook = extract_hook(text)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sents:
        sents = ["The paper reports an unexpected result."]
    while len(sents) < 6:
        sents.append(sents[-1])
    names = [a["asset_id"] for a in assets[:3]] or []
    shots = []
    roles = ["hook", "stakes", "evidence", "mechanism", "boundary", "payoff"]
    for i, role in enumerate(roles):
        raw = sents[i] if i < len(sents) else sents[-1]
        ws = words(raw)
        if len(ws) > 28:
            raw = " ".join(ws[:28]).rstrip(",;:") + "."
        if len(words(raw)) < 18:
            raw = (raw.rstrip(".") + " This is the question the next step addresses.").strip()
        shots.append(Shot(
            id=role,
            narration=raw,
            direction="Use a clear scientific object, a visible state change and three timed beats.",
            claim=raw,
            assets=[names[i % len(names)]] if names else [],
            beats=["start", "transition", "reveal"],
        ))
    return Story(
        title=source.get("title") or "One Minute Science",
        subtitle=hook.question,
        thesis=hook.observed,
        hook=Hook(hook.expected, hook.observed, hook.question),
        shots=shots,
        lang="en",
    )
