# -*- coding: utf-8 -*-
"""M1 synthetic frame: scene graph + matrices + SVG raster smoke test."""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.svg import components as c  # noqa: E402
from loomsci_video.svg import matrix as m  # noqa: E402
from loomsci_video.svg import render  # noqa: E402
from loomsci_video.svg import scene  # noqa: E402


def build() -> scene.Scene:
    sc = scene.Scene(background="#070b12")
    sc.add(scene.Static("ambient", [
        c.circle(960, 520, 380, stroke="#183047", width=2),
        c.circle(960, 520, 300, stroke="#183047", width=1),
        c.circle(960, 520, 220, stroke="#183047", width=1),
        c.line(300, 850, 1620, 850, stroke="#183047", width=2),
    ]))
    # A 2.5D-style cryostat: stacked plates, each with its own affine matrix.
    plates = []
    for i, (y, w, h, color) in enumerate([
        (430, 260, 46, "#d6a84f"),
        (500, 340, 54, "#b9893e"),
        (580, 430, 62, "#8c652e"),
    ]):
        plates.append(c.rect(960 - w / 2, y, w, h, rx=12,
                             fill=color, stroke="#f0c977", width=2))
    sc.add(scene.Animated(
        "cryostat", plates,
        [scene.Keyframe(0.0, m.identity()),
         scene.Keyframe(0.5, m.around((960, 520), m.compose(m.translate(0, -14), m.rotate(0.015)))),
         scene.Keyframe(1.0, m.around((960, 520), m.compose(m.translate(0, -24), m.rotate(0.03))))],
        easing="sine",
    ))
    # Chip under the plates.
    sc.add(scene.Animated(
        "chip",
        [c.rect(870, 660, 180, 18, rx=4, fill="#3dd6c6", stroke="#a5fff2", width=2),
         c.line(900, 678, 900, 730, stroke="#3dd6c6", width=3),
         c.line(960, 678, 960, 730, stroke="#3dd6c6", width=3),
         c.line(1020, 678, 1020, 730, stroke="#3dd6c6", width=3)],
        [scene.Keyframe(0.0, m.identity()),
         scene.Keyframe(0.7, m.translate(0, 8)),
         scene.Keyframe(1.0, m.translate(0, 0))],
        easing="cubic",
    ))
    # Orbit ring and marker demonstrate arbitrary group rotation.
    ring = [c.circle(960, 520, 250, stroke="#6ca8ff", width=2, opacity=0.35)]
    sc.add(scene.Animated(
        "orbit", ring,
        [scene.Keyframe(0.0, m.identity()),
         scene.Keyframe(1.0, m.around((960, 520), m.rotate(math.pi * 2 / 3)))],
        easing="linear",
    ))
    sc.add(scene.Animated(
        "marker",
        [c.circle(1210, 520, 9, fill="#ffb22e", stroke=None)],
        [scene.Keyframe(0.0, m.identity()),
         scene.Keyframe(1.0, m.around((960, 520), m.rotate(math.pi * 2 / 3)))],
    ))
    sc.add(scene.Static("labels", [
        c.text(960, 930, "PROCEDURAL SVG / MATRIX ANIMATION", size=24, fill="#9fb3c8"),
    ]))
    return sc


def main() -> int:
    sc = build()
    svg = sc.svg(0.5)
    out = ROOT / "examples"
    render.write_svg(svg, out / "m1_frame.svg")
    ok = render.svg_to_png(svg, out / "m1_frame.png")
    for t in (0.0, 0.5, 1.0):
        render.write_svg(sc.svg(t), out / f"m1_frame_{t:.1f}.svg")
    print({"svg": str(out / "m1_frame.svg"), "png": ok,
           "size": (out / "m1_frame.png").stat().st_size if ok else 0})
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
