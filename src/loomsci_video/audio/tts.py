# -*- coding: utf-8 -*-
"""English TTS adapter (Edge TTS by default)."""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
import os
import shutil

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None

VOICE = "en-US-AndrewNeural"
RATE = os.environ.get("LOOM_TTS_RATE", "-10%")
LAST_ENGINE = ""


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd) + "\n" + (r.stderr or "")[-800:])


def duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float((r.stdout or "0").strip() or 0)


def _say(text: str, out_wav: Path) -> float:
    global LAST_ENGINE
    if not shutil.which("say"):
        raise RuntimeError("local say fallback is unavailable")
    aiff = out_wav.with_suffix(".aiff")
    say_rate = os.environ.get("LOOM_SAY_RATE", "175")
    _run(["say", "-v", "Samantha", "-r", say_rate, "-o", str(aiff), text])
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(aiff),
          "-ar", "48000", "-ac", "2", str(out_wav)])
    aiff.unlink(missing_ok=True)
    LAST_ENGINE = "say:Samantha"
    return duration(out_wav)


def synthesize(text: str, out_wav: Path, *, voice: str = VOICE,
               rate: str = RATE) -> float:
    global LAST_ENGINE
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if os.environ.get("LOOM_TTS_ENGINE", "").lower() == "say":
        return _say(text, out_wav)
    if edge_tts is None:
        raise RuntimeError("edge-tts is required for TTS")
    mp3 = out_wav.with_suffix(".mp3")
    last = None
    for attempt in range(3):
        try:
            asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mp3)))
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < 2:
                import time
                time.sleep(1.5 * (attempt + 1))
    else:
        # Local development fallback; public users can install a TTS provider.
        if os.environ.get("LOOM_TTS_FALLBACK", "0") == "1" and shutil.which("say"):
            aiff = out_wav.with_suffix(".aiff")
            _run(["say", "-v", "Samantha", "-r", "180", "-o", str(aiff), text])
            _run(["ffmpeg", "-v", "error", "-y", "-i", str(aiff),
                  "-ar", "48000", "-ac", "2", str(out_wav)])
            aiff.unlink(missing_ok=True)
            LAST_ENGINE = "say:Samantha"
            return duration(out_wav)
        raise RuntimeError(f"edge tts failed: {last}")
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3),
          "-ar", "48000", "-ac", "2", str(out_wav)])
    mp3.unlink(missing_ok=True)
    LAST_ENGINE = "edge:" + voice
    return duration(out_wav)
