# -*- coding: utf-8 -*-
"""Tiny deterministic SVG scene graph with affine keyframes."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable

from . import matrix as m
from . import components as c


def ease(name: str | None, t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    if name in (None, "linear"):
        return t
    if name == "cubic":
        return 1.0 - (1.0 - t) ** 3
    if name == "sine":
        return 0.5 - 0.5 * math.cos(math.pi * t)
    return t


@dataclass(frozen=True)
class Keyframe:
    t: float
    matrix: m.Matrix = m.IDENTITY


@dataclass
class Animated:
    id: str
    children: list[str] = field(default_factory=list)
    keyframes: list[Keyframe] = field(default_factory=lambda: [Keyframe(0.0), Keyframe(1.0)])
    easing: str = "cubic"
    opacity: float = 1.0

    def matrix_at(self, t: float) -> m.Matrix:
        frames = sorted(self.keyframes, key=lambda k: k.t)
        if not frames:
            return m.IDENTITY
        if t <= frames[0].t:
            return frames[0].matrix
        if t >= frames[-1].t:
            return frames[-1].matrix
        for a, b in zip(frames, frames[1:]):
            if a.t <= t <= b.t:
                span = max(1e-9, b.t - a.t)
                u = ease(self.easing, (t - a.t) / span)
                return m.interpolate(a.matrix, b.matrix, u)
        return frames[-1].matrix

    def to_svg(self, t: float) -> str:
        return c.group(self.children, id=self.id, matrix=self.matrix_at(t),
                       opacity=self.opacity)


@dataclass
class Static:
    id: str
    children: list[str] = field(default_factory=list)
    matrix: m.Matrix = m.IDENTITY
    opacity: float = 1.0

    def to_svg(self, t: float) -> str:
        return c.group(self.children, id=self.id, matrix=self.matrix, opacity=self.opacity)


@dataclass
class Scene:
    width: int = 1920
    height: int = 1080
    background: str = "#070b12"
    defs: str = ""
    layers: list[Animated | Static] = field(default_factory=list)

    def add(self, layer: Animated | Static) -> "Scene":
        self.layers.append(layer)
        return self

    def svg(self, t: float) -> str:
        body = "".join(layer.to_svg(t) for layer in self.layers)
        return c.document(self.width, self.height, body,
                          background=self.background, defs=self.defs)


def orbit_points(cx: float, cy: float, rx: float, ry: float, n: int) -> list[tuple[float, float]]:
    return [
        (cx + rx * math.cos(2 * math.pi * i / n),
         cy + ry * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def keyframes(points: Iterable[tuple[float, m.Matrix]]) -> list[Keyframe]:
    return [Keyframe(t, mat) for t, mat in points]
