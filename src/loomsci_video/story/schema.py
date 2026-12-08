# -*- coding: utf-8 -*-
"""Story schema for the one-minute English explainer."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .. import duration

CJK = re.compile(r"[\u4e00-\u9fff]")


@dataclass
class Hook:
    expected: str
    observed: str
    question: str


@dataclass
class Shot:
    id: str
    narration: str
    direction: str
    claim: str = ""
    assets: list[str] = field(default_factory=list)
    beats: list[str] = field(default_factory=list)
    visual_function: str = ""
    visual_question: str = ""
    visual_stat: str = ""
    chart: dict = field(default_factory=dict)
    annotations: list[dict] = field(default_factory=list)


@dataclass
class Story:
    title: str
    subtitle: str
    thesis: str
    hook: Hook
    shots: list[Shot]
    lang: str = "en"

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "subtitle": self.subtitle,
            "thesis": self.thesis,
            "lang": self.lang,
            "hook": self.hook.__dict__,
            "shots": [s.__dict__ for s in self.shots],
        }


def from_dict(data: dict) -> Story:
    hook = data.get("hook") or {}
    shots = []
    for item in data.get("shots") or []:
        shots.append(Shot(
            id=str(item.get("id") or ""),
            narration=str(item.get("narration") or ""),
            direction=str(item.get("direction") or ""),
            claim=str(item.get("claim") or ""),
            assets=[str(x) for x in (item.get("assets") or [])],
            beats=[str(x) for x in (item.get("beats") or [])],
            visual_function=str(item.get("visual_function") or ""),
            visual_question=str(item.get("visual_question") or ""),
            visual_stat=str(item.get("visual_stat") or ""),
            chart=dict(item.get("chart") or {}),
            annotations=[dict(x) for x in (item.get("annotations") or []) if isinstance(x, dict)],
        ))
    return Story(
        title=str(data.get("title") or ""),
        subtitle=str(data.get("subtitle") or ""),
        thesis=str(data.get("thesis") or ""),
        hook=Hook(
            expected=str(hook.get("expected") or ""),
            observed=str(hook.get("observed") or ""),
            question=str(hook.get("question") or ""),
        ),
        shots=shots,
        lang=str(data.get("lang") or "en"),
    )


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.-]*", str(text or ""))


def validate(story: Story, approved_assets: set[str] | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    if story.lang != "en":
        errors.append("V1 requires lang=en")
    if not story.title.strip():
        errors.append("title empty")
    if not story.hook.expected.strip() or not story.hook.observed.strip() or not story.hook.question.strip():
        errors.append("hook expected/observed/question required")
    if not (5 <= len(story.shots) <= 8):
        errors.append(f"shot count {len(story.shots)} outside 5–8")
    if story.shots and story.shots[0].id not in {"hook", "anomaly", "opening"}:
        warnings.append("first shot id is not hook/anomaly/opening")
    total_words = 0
    for i, shot in enumerate(story.shots, 1):
        n = len(words(shot.narration))
        total_words += n
        if CJK.search(shot.narration) or CJK.search(shot.direction):
            errors.append(f"{shot.id}: Chinese text in English story")
        if n < 12:
            errors.append(f"{shot.id}: narration too short ({n} words)")
        elif n > 32:
            errors.append(f"{shot.id}: narration too long ({n} words)")
        elif n < 18 or n > 28:
            warnings.append(f"{shot.id}: narration {n} words outside preferred 18–28")
        if shot.narration and not shot.narration.rstrip().endswith((".", "!", "?")):
            errors.append(f"{shot.id}: narration lacks end punctuation")
        if not shot.direction.strip():
            errors.append(f"{shot.id}: direction empty")
        if approved_assets is not None:
            for aid in shot.assets:
                if aid not in approved_assets:
                    errors.append(f"{shot.id}: asset not approved: {aid}")
    if total_words < 70:
        warnings.append(f"total narration short: {total_words} words")
    if total_words > 320:
        warnings.append(f"total narration long: {total_words} words")
    estimated_s = duration.estimate(total_words)
    if not duration.valid(estimated_s):
        errors.append(f"estimated duration {estimated_s:.1f}s outside technical range")
    elif not duration.within_guidance(estimated_s):
        warnings.append(f"estimated duration {estimated_s:.1f}s is long_form")
    elif not duration.preferred(estimated_s):
        warnings.append(f"estimated duration {estimated_s:.1f}s outside preferred 55–75s")
    return {"pass": not errors, "errors": errors, "warnings": warnings,
            "total_words": total_words, "estimated_s": round(estimated_s, 2)}
