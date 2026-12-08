# -*- coding: utf-8 -*-
"""Deterministic Pillow renderer for story + scene specs."""
from __future__ import annotations

import hashlib
import io
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import duration, ids
from .assets import db
from .assets.parts import load_parts
from .audio import tts
from .svg.render import svg_to_png

W, H, FPS = 1920, 1080, 30
RENDER_VERSION = "m5.2"
PART_ORDER = {
    "shield": 0, "wiring": 1, "glow": 2,
    "plate_3": 3, "plate_2": 4, "plate_1": 5,
    "cryostat_top": 6, "chip": 7,
    "star": 0, "orbit_paths": 1, "planet": 2,
    "edges": 0, "node_0": 1, "node_1": 2, "node_2": 3,
    "node_3": 4, "node_4": 5, "node_5": 6, "highlight": 8,
    "wires": 0, "signal": 1, "gate_0": 2, "gate_1": 3,
    "gate_2": 4, "gate_3": 5, "gate_4": 6,
    "bar_0": 1, "bar_1": 2, "bar_2": 3, "bar_3": 4, "bar_4": 5,
    "axes": 0, "curve": 6, "grid": 0, "points": 7,
    "curve_0": 3, "curve_1": 4, "curve_2": 5, "curve_3": 6,
    "solar": 0, "craft": 2, "dish": 3, "thruster": 3, "port": 4,
    "station": 0, "station_port": 1,
    "arm": 1, "light": 2, "stage": 3, "objective": 4, "eyepiece": 5,
    "field": 0, "core": 1, "coil": 2, "terminals": 3,
    "support": 0, "base": 1, "spring": 2, "mass": 3,
    "arc": 1, "rod": 2, "bob": 3, "pivot": 4,
    "rungs": 0, "beads": 1, "helix_a": 2, "helix_b": 3,
    "beaker": 0, "liquid": 1, "bubbles": 2, "molecules": 3,
    "node_6": 7,
}
FONT_EN = "/System/Library/Fonts/Avenir Next.ttc"
FONT_FALLBACK = "/System/Library/Fonts/Helvetica.ttc"


def ease(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def font(size: int) -> ImageFont.FreeTypeFont:
    for path in (FONT_EN, FONT_FALLBACK):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap(draw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = str(text or "").split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if cur and draw.textlength(trial, font=f) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def background() -> Image.Image:
    img = Image.new("RGBA", (W, H), (7, 11, 18, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 96):
        d.line([(x, 0), (x, H)], fill=(70, 105, 135, 16), width=1)
    for y in range(0, H, 96):
        d.line([(0, y), (W, y)], fill=(70, 105, 135, 16), width=1)
    return img


def load_asset(asset_id: str, root: Path) -> Image.Image:
    renders = root / "assets" / "renders"
    png = renders / f"{asset_id}.png"
    if not png.exists():
        meta = db.get_asset(asset_id)
        if not meta:
            raise RuntimeError(f"unknown asset: {asset_id}")
        src = root / "assets" / meta["file"]
        if not svg_to_png(src.read_text(encoding="utf-8"), png, 1600, 1200,
                          transparent=True):
            raise RuntimeError(f"asset raster failed: {asset_id}")
    return Image.open(png).convert("RGBA")


def place(canvas: Image.Image, asset: Image.Image, center: tuple[float, float],
          scale: float, angle: float, alpha: float = 1.0,
          scale_y: float | None = None, anchor_bottom: bool = False,
          anchor_top: bool = False) -> None:
    sy = float(scale_y if scale_y is not None else scale)
    im = asset.resize((max(1, int(asset.width * scale)),
                       max(1, int(asset.height * sy))), Image.LANCZOS)
    if abs(angle) > 0.01:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        channel = im.getchannel("A").point(lambda p: int(p * max(0.0, min(1.0, alpha))))
        im = im.copy()
        im.putalpha(channel)
    x = int(center[0] - im.width / 2)
    if anchor_top:
        y = int(center[1])
    elif anchor_bottom:
        y = int(center[1] - im.height)
    else:
        y = int(center[1] - im.height / 2)
    canvas.alpha_composite(im, (x, y))


def _subtitle(canvas: Image.Image, text: str) -> None:
    d = ImageDraw.Draw(canvas, "RGBA")
    size = 38
    f = font(size)
    lines = _wrap(d, text, f, int(W * 0.86))
    while len(lines) > 4 and size > 30:
        size -= 2
        f = font(size)
        lines = _wrap(d, text, f, int(W * 0.86))
    lh = int(size * 1.45)
    block_h = lh * len(lines) + 20
    top = H - 70 - block_h
    width = max((d.textlength(line, font=f) for line in lines), default=0)
    left = (W - width) / 2 - 22
    d.rounded_rectangle([left, top, W - left, top + block_h], radius=16,
                        fill=(8, 12, 18, 190))
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, top + 10 + i * lh), line, font=f,
               fill=(245, 248, 252, 255))


def _part_center(box: tuple[int, int, int, int]) -> tuple[float, float]:
    return ((box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)


def _parts_frame(canvas: Image.Image, placement: dict, u: float, fade: float,
                 parts: dict[str, tuple[Image.Image, tuple[int, int, int, int]]]) -> None:
    motion = placement.get("motion") or {}
    center = placement.get("center") or [960, 540]
    scale = float((placement.get("scale") or [0.8, 0.8])[0] if isinstance(placement.get("scale"), list)
                  else placement.get("scale") or 0.8)
    order = sorted(parts.items(), key=lambda kv: (PART_ORDER.get(kv[0], 50), kv[0]))
    offsets = motion.get("offsets") or {}
    delays = motion.get("delays") or {}
    for part_id, (image, box) in order:
        cx, cy = _part_center(box)
        x = center[0] + (cx - 800) * scale
        y = center[1] + (cy - 600) * scale
        alpha = fade
        if motion.get("type") == "assemble":
            delay = float(delays.get(part_id, 0.0))
            e = ease(max(0.0, min(1.0, (u - delay) / max(1e-6, 1.0 - delay))))
            dx, dy = offsets.get(part_id, [0, 0])
            x += float(dx) * (1.0 - e)
            y += float(dy) * (1.0 - e)
            alpha *= e
        elif motion.get("type") in ("activate", "pulse", "draw", "reveal") and part_id in (motion.get("parts") or []):
            delay = float(delays.get(part_id, 0.0))
            e = ease(max(0.0, min(1.0, (u - delay) / max(1e-6, 1.0 - delay))))
            alpha *= (0.2 + 0.8 * e)
        elif motion.get("type") == "stretch" and part_id in (motion.get("parts") or []):
            phase = math.tau * float(motion.get("cycles", 1.5)) * u
            amp = float(motion.get("amplitude", 60.0))
            dy = amp * math.sin(phase)
            if part_id == "mass":
                y += dy
            elif part_id == "spring":
                top = center[1] + (box[1] - 600) * scale
                length = max(1.0, (box[3] - box[1]) * scale)
                stretch = max(0.2, 1.0 + dy / length)
                place(canvas, image, (x, top), scale=scale, angle=0, alpha=alpha,
                      scale_y=scale * stretch, anchor_top=True)
                continue
        elif motion.get("type") == "dock":
            if part_id in (motion.get("moving") or []):
                approach = max(0.05, min(0.95, float(motion.get("approach", 0.55))))
                contact = max(approach + 0.01, min(0.99, float(motion.get("contact", 0.82))))
                dx, dy = offsets.get(part_id, [0, 0])
                align = (motion.get("align_offsets") or {}).get(part_id, [0, 0])
                ay = float(align[1])
                if u < approach:
                    e = ease(u / approach)
                    x += float(dx) * (1.0 - e)
                    y += ay * e
                else:
                    e = ease(max(0.0, min(1.0, (u - approach) / (contact - approach))))
                    y += ay * (1.0 - e)
                alpha *= 0.25 + 0.75 * min(1.0, u / contact)
            if part_id in (motion.get("pulse") or []) and u > float(motion.get("contact", 0.82)):
                alpha *= 0.65 + 0.35 * (0.5 + 0.5 * math.sin(math.tau * 3.0 * u))
        elif motion.get("type") == "swing" and part_id in (motion.get("parts") or []):
            pivot = motion.get("pivot") or [800, 320]
            px, py = float(pivot[0]), float(pivot[1])
            base = math.atan2(cy - py, cx - px)
            radius = math.hypot(cx - px, cy - py)
            phase = math.tau * float(motion.get("cycles", 0.8)) * u
            delta = math.radians(float(motion.get("amplitude", 18.0))) * math.sin(phase)
            x = center[0] + (px + radius * math.cos(base + delta) - 800) * scale
            y = center[1] + (py + radius * math.sin(base + delta) - 600) * scale
            place(canvas, image, (x, y), scale=scale,
                  angle=math.degrees(delta), alpha=alpha)
            continue
        elif motion.get("type") == "oscillate" and part_id in (motion.get("parts") or []):
            phase = math.tau * float(motion.get("cycles", 1.5)) * u
            amp = motion.get("amplitude") or [0, 40]
            x += float(amp[0]) * math.sin(phase)
            y += float(amp[1]) * math.sin(phase)
        elif motion.get("type") == "grow" and part_id in (motion.get("parts") or []):
            delay = float(delays.get(part_id, 0.0))
            e = ease(max(0.0, min(1.0, (u - delay) / max(1e-6, 1.0 - delay))))
            place(canvas, image, (x, center[1] + (box[3] - 600) * scale),
                  scale=scale, angle=0, alpha=alpha, scale_y=max(0.02, e), anchor_bottom=True)
            continue
        elif motion.get("type") == "orbit" and part_id == motion.get("part"):
            pivot = motion.get("pivot") or [800, 600]
            px, py = float(pivot[0]), float(pivot[1])
            angle0 = math.atan2(cy - py, cx - px)
            radius = math.hypot(cx - px, cy - py)
            angle = angle0 + math.tau * u
            x = center[0] + (px + radius * math.cos(angle) - 800) * scale
            y = center[1] + (py + radius * math.sin(angle) - 600) * scale
        place(canvas, image, (x, y), scale=scale, angle=0, alpha=alpha)


def _rich_tile(text: str, size: int, color: tuple[int, int, int]) -> Image.Image:
    """Render mixed plain text and $...$ math with Matplotlib mathtext."""
    from matplotlib import mathtext
    from matplotlib.font_manager import FontProperties
    parts = [p for p in re.split(r"(\$[^$]*\$)", str(text or "")) if p]
    tiles = []
    for part in parts:
        if part.startswith("$") and part.endswith("$"):
            buf = io.BytesIO()
            mathtext.math_to_image(part, buf, dpi=72, format="png",
                                   prop=FontProperties(size=max(8, int(size))))
            buf.seek(0)
            m = Image.open(buf).convert("L")
            alpha = m.point(lambda v: max(0, 255 - v))
            box = alpha.getbbox()
            if box:
                m = m.crop(box)
                alpha = alpha.crop(box)
            tile = Image.new("RGBA", m.size, (*color, 0))
            tile.putalpha(alpha)
            tiles.append(tile)
        else:
            f = font(size)
            probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            box = probe.textbbox((0, 0), part, font=f)
            pad = max(2, int(size * 0.12))
            tile = Image.new("RGBA", (max(1, box[2] - box[0]) + pad * 2,
                                      max(1, box[3] - box[1]) + pad * 2), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((pad - box[0], pad - box[1]), part, font=f,
                                      fill=(*color, 255))
            tiles.append(tile)
    if not tiles:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    out = Image.new("RGBA", (sum(t.width for t in tiles), max(t.height for t in tiles)),
                    (0, 0, 0, 0))
    x = 0
    for tile in tiles:
        out.paste(tile, (x, (out.height - tile.height) // 2), tile)
        x += tile.width
    return out


def _draw_rich(canvas: Image.Image, xy: tuple[int, int], text: str,
               size: int, color: tuple[int, int, int], alpha: int = 255) -> None:
    tile = _rich_tile(text, size, color)
    if alpha < 255:
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha / 255)))
    canvas.paste(tile, (int(xy[0]), int(xy[1])), tile)



def _annotation_overlay(canvas: Image.Image, annotations: list[dict], fade: float) -> None:
    """Render per-shot labels above the SVG, independent of the asset artwork."""
    if not annotations:
        return
    d = ImageDraw.Draw(canvas, "RGBA")
    alpha = int(255 * max(0.0, min(1.0, fade)))
    for item in annotations:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        role = str(item.get("role") or "")
        color = str(item.get("color") or "")
        if not color:
            color = {"x_label": "#9db4c8", "y_label": "#9db4c8", "unit": "#9db4c8",
                     "callout": "#ffbe5a"}.get(role, "#d2e1f0")
        c = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) if (
            len(color) == 7 and color.startswith("#")) else (210, 225, 240)
        size = max(10, min(80, int(item.get("size") or 26)))
        tile = _rich_tile(text, size, c)
        rotate = float(item.get("rotate") or 0)
        if abs(rotate) > 0.01:
            tile = tile.rotate(-rotate, expand=True, resample=Image.BICUBIC)
        if alpha < 255:
            tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha / 255)))
        x = float(item.get("x", 960))
        y = float(item.get("y", 540))
        align = str(item.get("align") or "center").lower()
        valign = str(item.get("valign") or "middle").lower()
        x -= tile.width / 2 if align == "center" else (tile.width if align == "right" else 0)
        y -= tile.height / 2 if valign == "middle" else (tile.height if valign == "bottom" else 0)
        line_to = item.get("line_to") or []
        if isinstance(line_to, (list, tuple)) and len(line_to) >= 2:
            d.line([(float(item.get("line_from", [x, y])[0]), float(item.get("line_from", [x, y])[1])),
                    (float(line_to[0]), float(line_to[1]))],
                   fill=(*c, int(alpha * 0.65)), width=2)
        canvas.paste(tile, (int(x), int(y)), tile)

def _chart_overlay(canvas: Image.Image, chart: dict, fade: float) -> None:
    """Draw a small data-bound chart in the frame; labels live in the video layer."""
    if not isinstance(chart, dict) or not (chart.get("values") or chart.get("series")):
        return
    d = ImageDraw.Draw(canvas, "RGBA")
    series = chart.get("series") or []
    if series:
        first = series[0] or {}
        values = [float(v) for v in (first.get("values") or [])]
        labels = [str(x) for x in (chart.get("categories") or chart.get("x") or chart.get("labels") or [])]
        unit = str(first.get("unit") or chart.get("unit") or "")
    else:
        values = [float(v) for v in (chart.get("values") or [])]
        labels = [str(x) for x in (chart.get("labels") or [])]
        unit = str(chart.get("unit") or "")
    if not values:
        return
    x0, x1 = 614.0, 1378.0
    y0, y1 = 281.0, 785.0
    top = y0 + 34
    bottom = y1 - 26
    vmax = float(chart.get("max") or max(values) * 1.18 or 1.0)
    f_label = font(24)
    f_value = font(25)
    title = str(chart.get("title") or "")
    alpha = int(255 * max(0.0, min(1.0, fade)))
    if title:
        if "$" in title:
            _draw_rich(canvas, (int(x0), int(y0 - 56)), title[:80], 25, (220, 232, 245), alpha)
        else:
            d.text((int(x0), int(y0 - 56)), title[:80], font=font(25), fill=(220, 232, 245, alpha))
    if unit:
        if "$" in unit:
            _draw_rich(canvas, (int(x0), int(y0 - 26)), unit[:60], 21, (157, 180, 201), alpha)
        else:
            d.text((int(x0), int(y0 - 26)), unit[:60], font=font(21), fill=(157, 180, 201, alpha))
    n = len(values)
    step = (x1 - x0) / max(1, n)
    if str(chart.get("kind") or "bar") == "line":
        pts = []
        for i, value in enumerate(values):
            x = x0 + step * (i + 0.5)
            y = bottom - (max(0.0, value) / vmax) * (bottom - top)
            pts.append((x, y))
        if len(pts) > 1:
            d.line(pts, fill=(108, 168, 255, alpha), width=5, joint="curve")
        for i, ((x, y), value) in enumerate(zip(pts, values)):
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 178, 46, alpha))
            d.text((int(x - 18), int(y - 36)), f"{value:g}", font=f_value,
                   fill=(235, 242, 252, alpha))
    else:
        bar_w = max(18.0, step * 0.52)
        for i, value in enumerate(values):
            x = x0 + step * (i + 0.5)
            h = (max(0.0, value) / vmax) * (bottom - top)
            d.rounded_rectangle([x - bar_w / 2, bottom - h, x + bar_w / 2, bottom],
                                radius=8, fill=(86, 214, 199, int(alpha * 0.82)))
            d.text((int(x - 18), int(bottom - h - 36)), f"{value:g}", font=f_value,
                   fill=(235, 242, 252, alpha))
    for i, label in enumerate(labels[:n]):
        x = x0 + step * (i + 0.5)
        if "$" in label:
            _draw_rich(canvas, (int(x - 48), int(y1 + 12)), label[:14], 24, (180, 199, 218), alpha)
        else:
            d.text((int(x - 48), int(y1 + 12)), label[:14], font=f_label,
                   fill=(180, 199, 218, alpha))


def frame(scene: dict, index: int, count: int, assets: dict[str, Image.Image],
          story_title: str, parts: dict[str, dict] | None = None) -> Image.Image:
    canvas = background()
    u = index / max(1, count - 1)
    shot = scene["shots"][scene["_shot_index"]]
    fade = min(1.0, min(index / 12, (count - index - 1) / 12, 1.0))
    def curve(value, default=0.0):
        if isinstance(value, (list, tuple)) and len(value) >= 2:
            return float(value[0]) + (float(value[1]) - float(value[0])) * u
        if isinstance(value, (int, float)):
            return float(value)
        return float(default)

    for placement in shot.get("assets") or []:
        aid = placement["asset_id"]
        if aid not in assets:
            continue
        if parts and aid in parts and placement.get("motion"):
            _parts_frame(canvas, placement, u, fade, parts[aid])
            continue
        if "angle" in placement:
            angle = curve(placement.get("angle"), 0.0)
        else:
            start = float(placement.get("angle_start") or 0)
            end = float(placement.get("angle_end") or start)
            angle = start + (end - start) * u
        scale = curve(placement.get("scale"), 0.8)
        opacity = curve(placement.get("opacity"), 1.0) * fade
        center = placement.get("center") or [960, 540]
        place(canvas, assets[aid], (float(center[0]), float(center[1])),
              scale, angle, alpha=opacity)
    _chart_overlay(canvas, shot.get("chart") or {}, fade)
    _annotation_overlay(canvas, shot.get("annotations") or [], fade)
    d = ImageDraw.Draw(canvas, "RGBA")
    d.text((90, 70), "LOOMSCI", font=font(30), fill=(86, 214, 199, 255))
    d.text((90, 118), story_title[:90], font=font(22), fill=(190, 205, 222, 220))
    question = str(shot.get("visual_question") or "")
    stat = str(shot.get("visual_stat") or "")
    if question and any(str(p.get("asset_id", "")).startswith("data.")
                        for p in shot.get("assets") or []):
        q = f"VISUAL CHECK  ·  {question}"[:150]
        if "$" in q:
            _draw_rich(canvas, (90, 150), q, 22, (255, 190, 90), int(235 * fade))
        else:
            d.text((90, 150), q, font=font(22), fill=(255, 190, 90, int(235 * fade)))
    elif stat:
        q = f"VISUAL  ·  {stat}"[:150]
        if "$" in q:
            _draw_rich(canvas, (90, 150), q, 22, (255, 190, 90), int(235 * fade))
        else:
            d.text((90, 150), q, font=font(22), fill=(255, 190, 90, int(235 * fade)))
    _subtitle(canvas, shot["narration"])
    return canvas.convert("RGB")


def _run(cmd: list[str]) -> None:
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd) + "\n" + (r.stderr or "")[-1000:])


def _shot_key(shot: dict, asset_sha: dict[str, str]) -> str:
    payload = json.dumps(shot, ensure_ascii=False, sort_keys=True)
    for item in shot.get("assets") or []:
        payload += "|" + str(asset_sha.get(item.get("asset_id"), ""))
    payload += f"|voice={tts.VOICE}|rate={tts.RATE}"
    return hashlib.sha256((RENDER_VERSION + payload).encode("utf-8")).hexdigest()[:12]


def storyboard(scene: dict, *, root: Path, out: Path, story_title: str,
               video_id: str) -> str:
    out.mkdir(parents=True, exist_ok=True)
    metas = db.list_assets(status="approved")
    assets = {a["asset_id"]: load_asset(a["asset_id"], root) for a in metas}
    part_sets = {}
    for shot in scene["shots"]:
        for placement in shot.get("assets") or []:
            if placement.get("motion"):
                part_sets.setdefault(placement["asset_id"], load_parts(placement["asset_id"]))
    frames = []
    for i, shot in enumerate(scene["shots"]):
        scene["_shot_index"] = i
        frames.append(frame(scene, 15, 30, assets, story_title, part_sets))
    thumb = [im.resize((480, 270), Image.LANCZOS) for im in frames[:8]]
    cols = min(4, len(thumb))
    rows = (len(thumb) + cols - 1) // cols
    sheet = Image.new("RGB", (480 * cols, 270 * rows), (7, 11, 18))
    for i, im in enumerate(thumb):
        sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
    path = out / f"{video_id}_storyboard.png"
    sheet.save(path)
    return str(path)


def render(story: dict, scene: dict, *, root: Path, out: Path,
           video_id: str | None = None, force: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    vid = video_id or story.get("video_id") or ids.video_id(
        str((story.get("source") or {}).get("source_id") or "source"), "en", "story-v1")
    metas = db.list_assets(status="approved")
    assets = {a["asset_id"]: load_asset(a["asset_id"], root) for a in metas}
    part_sets = {}
    for shot in scene["shots"]:
        for placement in shot.get("assets") or []:
            if placement.get("motion"):
                part_sets.setdefault(placement["asset_id"], load_parts(placement["asset_id"]))
    asset_sha = {a["asset_id"]: str(a.get("sha256") or "") for a in metas}
    cache = out / "cache"
    cache.mkdir(exist_ok=True)
    audio_files = []
    video_files = []
    subtitle_rows = []
    storyboard_frames = []
    cache_hits = 0
    voices = []
    global_t = 0.0
    for i, shot in enumerate(scene["shots"]):
        key = _shot_key(shot, asset_sha)
        wav = cache / f"{shot['id']}-{key}.wav"
        shot_video = cache / f"{shot['id']}-{key}.mp4"
        if force:
            wav.unlink(missing_ok=True)
            shot_video.unlink(missing_ok=True)
        engine_file = wav.with_suffix(".engine")
        if wav.exists() and shot_video.exists():
            d = _probe(wav)
            cache_hits += 1
            voices.append(engine_file.read_text(encoding="utf-8").strip()
                          if engine_file.exists() else "cached")
        else:
            d = tts.synthesize(shot["narration"], wav)
            engine_file.write_text(tts.LAST_ENGINE or "unknown", encoding="utf-8")
            voices.append(tts.LAST_ENGINE or "unknown")
            count = max(1, int(round(d * FPS)))
            scene["_shot_index"] = i
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                   "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                   "-pix_fmt", "yuv420p", str(shot_video)]
            import subprocess
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            for frame_index in range(count):
                im = frame(scene, frame_index, count, assets, story.get("title") or "", part_sets)
                if frame_index == count // 2:
                    storyboard_frames.append(im.copy())
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError(f"ffmpeg failed for {shot['id']}")
        audio_files.append(wav)
        video_files.append(shot_video)
        subtitle_rows.append((global_t, global_t + d, shot["narration"]))
        global_t += d
    # concat video
    vlist = out / "video.txt"
    vlist.write_text("".join(f"file '{p}'\n" for p in video_files), encoding="utf-8")
    picture = out / f"{vid}_picture.mp4"
    _run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
          "-i", str(vlist), "-c", "copy", str(picture)])
    # concat audio
    alist = out / "voice.txt"
    alist.write_text("".join(f"file '{p}'\n" for p in audio_files), encoding="utf-8")
    voice = out / f"{vid}_voice.wav"
    _run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
          "-i", str(alist), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(voice)])
    final = out / f"{vid}_video.mp4"
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(voice),
          "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
          "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(final)])
    srt = out / f"{vid}_subtitles.srt"
    lines = []
    for i, (start, end, text) in enumerate(subtitle_rows, 1):
        def ts(v: float) -> str:
            h = int(v // 3600); m = int((v % 3600) // 60); s = v % 60
            return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
        lines += [str(i), f"{ts(start)} --> {ts(end)}", text, ""]
    srt.write_text("\n".join(lines), encoding="utf-8")
    video_d = _probe(final)
    audio_d = _probe(voice)
    long_form = duration.long_form(video_d)
    qc = {
        "video_id": vid,
        "video_dur": video_d,
        "audio_dur": audio_d,
        "av_diff": round(abs(video_d - audio_d), 3),
        "duration_valid": duration.valid(video_d),
        "long_form": long_form,
        "preferred": duration.preferred(video_d),
        "shots": len(scene["shots"]),
        "assets": sorted({p["asset_id"] for s in scene["shots"] for p in s.get("assets", [])}),
        "text_only": not any(s.get("assets") for s in scene["shots"]),
        "subtitle_complete": all(bool(s.get("narration")) for s in scene["shots"]),
        "cache_hits": cache_hits,
        "pass": duration.valid(video_d) and abs(video_d - audio_d) <= 0.25
                and any(s.get("assets") for s in scene["shots"]),
    }
    (out / f"{vid}_qc.json").write_text(
        json.dumps(qc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / f"{vid}_scene.json").write_text(
        json.dumps({k: v for k, v in scene.items() if not k.startswith("_")},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / f"{vid}_story.json").write_text(
        json.dumps(story, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if storyboard_frames:
        thumb = [im.resize((480, 270), Image.LANCZOS) for im in storyboard_frames[:8]]
        cols = min(4, len(thumb))
        rows = (len(thumb) + cols - 1) // cols
        sheet = Image.new("RGB", (480 * cols, 270 * rows), (7, 11, 18))
        for i, im in enumerate(thumb):
            sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
        sheet.save(out / f"{vid}_storyboard.png")
    qc["voice"] = ", ".join(sorted(set(voices))) or (tts.LAST_ENGINE or "unknown")
    (out / f"{vid}_qc.json").write_text(
        json.dumps(qc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"video": str(final), "srt": str(srt), "qc": qc, "video_id": vid}


def _probe(path: Path) -> float:
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True, check=True)
    return float((r.stdout or "0").strip() or 0)
