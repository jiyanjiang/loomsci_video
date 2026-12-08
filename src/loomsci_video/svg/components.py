# -*- coding: utf-8 -*-
"""Small SVG component primitives.

Components return SVG markup strings. They have no external references and are
safe to compose into a scene document.
"""
from __future__ import annotations

import html
from typing import Iterable, Sequence

from . import matrix as m

WHITE = "#f4f7fb"
DIM = "#9fb3c8"
CYAN = "#56d6c7"
AMBER = "#ffb22e"
PINK = "#ff608c"
BLUE = "#6ca8ff"
GREEN = "#78dc96"


def _attrs(**kwargs) -> str:
    out = []
    for key, value in kwargs.items():
        if value is None:
            continue
        key = key.rstrip("_").replace("_", "-")
        if isinstance(value, float):
            value = f"{value:.3f}".rstrip("0").rstrip(".")
        out.append(f'{key}="{html.escape(str(value), quote=True)}"')
    return (" " + " ".join(out)) if out else ""


def group(children: Iterable[str], *, id: str | None = None,
          matrix: m.Matrix | None = None, opacity: float | None = None) -> str:
    attrs = []
    if id:
        attrs.append(f'id="{html.escape(id, quote=True)}"')
    if matrix is not None and not m.is_identity(matrix):
        attrs.append(f'transform="{m.svg(matrix)}"')
    if opacity is not None:
        attrs.append(f'opacity="{max(0.0, min(1.0, float(opacity))):.3f}"')
    return f"<g {' '.join(attrs)}>{''.join(children)}</g>" if attrs else f"<g>{''.join(children)}</g>"


def circle(cx: float, cy: float, r: float, *, fill: str = "none",
           stroke: str | None = CYAN, width: float = 2.0,
           opacity: float | None = None) -> str:
    return f"<circle{_attrs(cx=cx, cy=cy, r=r, fill=fill, stroke=stroke, stroke_width=width, opacity=opacity)}/>"


def rect(x: float, y: float, w: float, h: float, *, rx: float = 0,
         fill: str = "none", stroke: str | None = CYAN, width: float = 2.0,
         opacity: float | None = None) -> str:
    return f"<rect{_attrs(x=x, y=y, width=w, height=h, rx=rx, fill=fill, stroke=stroke, stroke_width=width, opacity=opacity)}/>"


def line(x1: float, y1: float, x2: float, y2: float, *, stroke: str = CYAN,
         width: float = 2.0, opacity: float | None = None,
         dash: str | None = None) -> str:
    return f"<line{_attrs(x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=width, stroke_dasharray=dash, opacity=opacity)}/>"


def polygon(points: Sequence[tuple[float, float]], *, fill: str = "none",
            stroke: str | None = CYAN, width: float = 2.0,
            opacity: float | None = None) -> str:
    value = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
    return f"<polygon{_attrs(points=value, fill=fill, stroke=stroke, stroke_width=width, opacity=opacity)}/>"


def path(d: str, *, fill: str = "none", stroke: str | None = CYAN,
         width: float = 2.0, opacity: float | None = None) -> str:
    return f"<path{_attrs(d=d, fill=fill, stroke=stroke, stroke_width=width, opacity=opacity)}/>"


def text(x: float, y: float, value: str, *, size: float = 28,
         fill: str = WHITE, anchor: str = "middle", weight: int = 600,
         family: str = "'Avenir Next','DejaVu Sans',sans-serif") -> str:
    attrs = _attrs(x=x, y=y, font_family=family, font_size=size,
                   font_weight=weight, fill=fill, text_anchor=anchor)
    return f"<text{attrs}>{html.escape(str(value))}</text>"


def arrow(x1: float, y1: float, x2: float, y2: float, *, stroke: str = CYAN,
          width: float = 2.0, head: float = 12.0) -> str:
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - head * math.cos(angle - 0.45), y2 - head * math.sin(angle - 0.45))
    p2 = (x2 - head * math.cos(angle + 0.45), y2 - head * math.sin(angle + 0.45))
    return (line(x1, y1, x2, y2, stroke=stroke, width=width)
            + polygon([(x2, y2), p1, p2], fill=stroke, stroke=None))


def axes(x: float, y: float, w: float, h: float, *, stroke: str = DIM,
         width: float = 2.0) -> str:
    return (line(x, y, x, y - h, stroke=stroke, width=width)
            + line(x, y, x + w, y, stroke=stroke, width=width))


def document(width: int, height: int, body: str, *, background: str = "#070b12",
             defs: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">'
        f"<defs>{defs}</defs>"
        f'<rect width="{width}" height="{height}" fill="{background}"/>'
        f"{body}</svg>"
    )
