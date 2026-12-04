"""A video's own words (order 0098): a caption file beside it (the same name, ``.srt`` or ``.vtt``), else a subtitle
track inside it (`ffprobe` finds it, `ffmpeg` writes it out as WebVTT). Cues come back as
``{"start": s, "end": s, "text": ...}``, markup and blank cues dropped, in time order.

Wired: STANDALONE (read by `cubbyllm.ear.transcribe`, itself a batch command; nothing serves it).
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

__wiring__ = "STANDALONE"

_TIME = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")
_TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")


def _secs(stamp: str) -> float:
    m = _TIME.search(stamp)
    if not m:
        raise ValueError(stamp)
    h, mi, s, ms = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse(text: str) -> list[dict]:
    """SRT or WebVTT text -> cues."""
    cues = []
    for block in re.split(r"\r?\n\s*\r?\n", text.replace("﻿", "")):
        rows = [r.strip() for r in block.strip().splitlines()]
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is None:
            continue
        a, b = rows[at].split("-->", 1)
        words = " ".join(_TAG.sub("", r) for r in rows[at + 1:] if r).strip()
        words = re.sub(r"\s+", " ", words)
        if words:
            cues.append({"start": round(_secs(a), 3), "end": round(_secs(b), 3), "text": words})
    return sorted(cues, key=lambda c: (c["start"], c["end"]))


def beside(video) -> Path | None:
    v = Path(video)
    return next((p for p in (v.with_suffix(".srt"), v.with_suffix(".vtt")) if p.is_file()), None)


def tracks(video, ffprobe: str = "ffprobe") -> list[dict]:
    """The subtitle streams inside the file: [{"index", "codec", "lang"}]."""
    try:
        out = subprocess.run([ffprobe, "-v", "error", "-select_streams", "s", "-show_entries",
                              "stream=index,codec_name:stream_tags=language", "-of", "json", str(video)],
                             capture_output=True, text=True, timeout=60)
        got = json.loads(out.stdout or "{}").get("streams") or []
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    return [{"index": s.get("index"), "codec": s.get("codec_name"), "lang": (s.get("tags") or {}).get("language")}
            for s in got]


def from_track(video, index: int, ffmpeg: str = "ffmpeg") -> list[dict]:
    """One subtitle stream written out as WebVTT -> cues (an image subtitle, which has no text, gives none)."""
    try:
        out = subprocess.run([ffmpeg, "-v", "error", "-i", str(video), "-map", f"0:{index}", "-f", "webvtt", "-"],
                             capture_output=True, text=True, encoding="utf-8", timeout=300)
        return parse(out.stdout or "") if out.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        return []


def duration(video, ffprobe: str = "ffprobe") -> float:
    try:
        out = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                             capture_output=True, text=True, timeout=60)
        return round(float(out.stdout.strip() or 0), 3)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0.0


def has_sound(video, ffprobe: str = "ffprobe") -> bool:
    try:
        out = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                              "-of", "csv=p=0", str(video)], capture_output=True, text=True, timeout=60)
        return bool(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return False
