# -*- coding: utf-8 -*-
"""M2 vertical slice: five approved SVG assets in a 22-second teaser.

This is a renderer smoke test, not a final story.  It proves the asset DB,
transparent SVG rasterization, affine placement and per-frame compositing.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.assets import db  # noqa: E402
from loomsci_video.svg.render import svg_to_png  # noqa: E402

W, H, FPS = 1920, 1080, 30
DURATION = 22.0
RENDERS = ROOT / "assets" / "renders"
OUT = ROOT / "examples" / "m2_slice.mp4"
CONTACT = ROOT / "examples" / "m2_storyboard.png"
FONT_EN = "/System/Library/Fonts/Avenir Next.ttc"
FONT_FALLBACK = "/System/Library/Fonts/Helvetica.ttc"


def font(size: int) -> ImageFont.FreeTypeFont:
    for path in (FONT_EN, FONT_FALLBACK):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def prepare_assets() -> dict[str, Image.Image]:
    db.build_db()
    out = {}
    for asset in db.list_assets(status="approved"):
        aid = asset["asset_id"]
        png = RENDERS / f"{aid}.png"
        if not png.exists():
            src = ROOT / "assets" / asset["file"]
            ok = svg_to_png(src.read_text(encoding="utf-8"), png, 1600, 1200,
                            transparent=True)
            if not ok:
                raise RuntimeError(f"raster failed: {aid}")
        out[aid] = Image.open(png).convert("RGBA")
    return out


def background() -> Image.Image:
    img = Image.new("RGBA", (W, H), (7, 11, 18, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 96):
        d.line([(x, 0), (x, H)], fill=(70, 105, 135, 18), width=1)
    for y in range(0, H, 96):
        d.line([(0, y), (W, y)], fill=(70, 105, 135, 18), width=1)
    return img


def place(canvas: Image.Image, asset: Image.Image, center: tuple[float, float],
          scale: float, angle: float = 0.0, alpha: float = 1.0) -> None:
    img = asset
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                         Image.LANCZOS)
    if abs(angle) > 0.01:
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = img.getchannel("A").point(lambda p: int(p * max(0.0, min(1.0, alpha))))
        img = img.copy()
        img.putalpha(a)
    x = int(center[0] - img.width / 2)
    y = int(center[1] - img.height / 2)
    canvas.alpha_composite(img, (x, y))


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def shot_at(t: float) -> tuple[str, str]:
    if t < 5:
        return "tech.quantum_computer", "QUANTUM PROCESSOR"
    if t < 9:
        return "phys.atom", "ATOMIC ORBIT"
    if t < 13:
        return "phys.wave", "WAVE FUNCTION"
    if t < 17:
        return "phys.orbit", "ORBITAL GEOMETRY"
    return "data.axes", "EVIDENCE"


def frame(t: float, assets: dict[str, Image.Image]) -> Image.Image:
    canvas = background()
    aid, title = shot_at(t)
    local = (t % 4.0) / 4.0
    if aid == "tech.quantum_computer":
        place(canvas, assets[aid], (960, 560), 0.84 + 0.025 * math.sin(t * 0.8),
              -3 + 6 * ease(local), 1.0)
    elif aid == "phys.atom":
        place(canvas, assets[aid], (960, 560), 0.62, 12 * ease(local), 1.0)
    elif aid == "phys.wave":
        place(canvas, assets[aid], (960 + 40 * math.sin(t), 560), 0.76, 0, 1.0)
    elif aid == "phys.orbit":
        place(canvas, assets[aid], (960, 560), 0.72, -8 + 16 * ease(local), 1.0)
    else:
        place(canvas, assets[aid], (960, 560), 0.72, 0, 1.0)
    d = ImageDraw.Draw(canvas, "RGBA")
    d.text((90, 70), "LOOMSCI", font=font(30), fill=(86, 214, 199, 255))
    d.text((270, 76), "· ONE MINUTE VIDEO", font=font(22), fill=(159, 179, 200, 255))
    d.text((90, 930), title, font=font(34), fill=(244, 247, 251, 255))
    d.text((90, 978), "2.5D SVG / MATRIX ANIMATION / ZERO IMAGE GENERATION",
           font=font(18), fill=(120, 150, 180, 255))
    d.line([(90, 910), (1830, 910)], fill=(86, 214, 199, 160), width=2)
    return canvas.convert("RGB")


def main() -> int:
    assets = prepare_assets()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = int(DURATION * FPS)
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", str(OUT),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    contact = []
    for i in range(frames):
        t = i / FPS
        im = frame(t, assets)
        if i in {0, 120, 240, 360, 480, 600}:
            contact.append(im.copy())
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    # contact sheet
    thumbs = [im.resize((640, 360), Image.LANCZOS) for im in contact]
    sheet = Image.new("RGB", (640 * 3, 360 * 2), (7, 11, 18))
    for i, im in enumerate(thumbs[:6]):
        sheet.paste(im, ((i % 3) * 640, (i // 3) * 360))
    sheet.save(CONTACT)
    print({"video": str(OUT), "bytes": OUT.stat().st_size, "contact": str(CONTACT)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
