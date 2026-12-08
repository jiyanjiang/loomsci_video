# -*- coding: utf-8 -*-
"""Part-level motion prototype: assemble the 2.5D dilution refrigerator."""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from loomsci_video.assets.parts import load_parts  # noqa: E402

W, H, FPS = 1920, 1080, 30
DURATION = 10.0
OUT = ROOT / "examples" / "motion_quantum.mp4"
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def font(size):
    return ImageFont.truetype(FONT, size) if Path(FONT).exists() else ImageFont.load_default()


def background():
    img = Image.new("RGBA", (W, H), (7, 11, 18, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 96):
        d.line([(x, 0), (x, H)], fill=(70, 105, 135, 16), width=1)
    for y in range(0, H, 96):
        d.line([(0, y), (W, y)], fill=(70, 105, 135, 16), width=1)
    return img


def place(canvas, image, center, scale=1.0, angle=0.0, alpha=1.0):
    im = image
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.getchannel("A").point(lambda p: int(p * max(0, min(1, alpha))))
        im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(center[0] - im.width / 2), int(center[1] - im.height / 2)))


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def main():
    parts = load_parts("tech.quantum_computer")
    # order: enclosure / wiring first, stages bottom-to-top, chip last
    order = ["shield", "wiring", "glow", "plate_3", "plate_2", "plate_1", "cryostat_top", "chip"]
    offsets = {
        "cryostat_top": (-300, -38, 0.0),
        "plate_1": (-230, -26, 0.04),
        "plate_2": (-160, -14, 0.08),
        "plate_3": (-90, -4, 0.12),
        "chip": (100, 0, 0.18),
        "wiring": (-230, 0, 0.02),
        "glow": (0, 0, 0.0),
        "shield": (0, 0, 0.0),
    }
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", str(OUT)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in range(int(DURATION * FPS)):
        t = frame / FPS
        canvas = background()
        d = ImageDraw.Draw(canvas, "RGBA")
        d.text((90, 70), "LOOMSCI", font=font(30), fill=(86, 214, 199, 255))
        d.text((275, 76), "· PART-LEVEL MOTION", font=font(22), fill=(159, 179, 200, 255))
        # assembly 0-3s; cooling pulse 3-8s; settle 8-10s
        for part in order:
            if part not in parts:
                continue
            image, box = parts[part]
            cx = (box[0] + box[2]) / 2
            cy = (box[1] + box[3]) / 2
            dx, dy, delay = offsets.get(part, (0, 0, 0))
            u = ease(max(0.0, min(1.0, (t - delay) / 2.4)))
            x = 960 + (cx - 800) * 0.54 * u + dx * (1 - u)
            y = 540 + (cy - 600) * 0.54 * u + dy * (1 - u)
            alpha = 0.25 + 0.75 * u
            angle = 0.0
            if part == "glow":
                pulse = 0.5 + 0.5 * math.sin((t - 2.0) * 3.0)
                alpha *= 0.45 + 0.35 * pulse
            if part == "chip" and t > 3:
                y += 6 * math.sin((t - 3.0) * 4.0)
            place(canvas, image, (x, y), scale=0.54, angle=angle, alpha=alpha)
        d.text((90, 930), "ASSEMBLE / COOL / PULSE", font=font(34), fill=(244, 247, 251, 255))
        d.text((90, 978), "PART-LEVEL SVG PARTS / NO RASTER IMAGE GENERATION",
               font=font(18), fill=(120, 150, 180, 255))
        d.line([(90, 910), (1830, 910)], fill=(86, 214, 199, 160), width=2)
        proc.stdin.write(canvas.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    print({"video": str(OUT), "bytes": OUT.stat().st_size})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
