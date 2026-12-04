"""Words on the eye's timeline (order 0098): each cue of a transcript record goes to the scene of a watch record
(`cubbyllm.eye.record`) it starts in, cut to cut, so the record answers "what was said while this was on screen". A
cue starting before the first scene goes to the first; one starting at or after the last scene's end, to the last.

Wired: STANDALONE (`validation/ear_pilot_0098.py`; stage 2 of 0097 reads it; nothing serves it).
"""
from __future__ import annotations

from bisect import bisect_right

__wiring__ = "STANDALONE"


def scene_of(start: float, scenes: list[dict]) -> int:
    starts = [s["start_s"] for s in scenes]
    return max(0, min(len(scenes) - 1, bisect_right(starts, start) - 1))


def join(transcript: dict, watch: dict) -> list[dict]:
    """-> one entry a scene: {"start_s", "end_s", "cues": [the cues starting in it], "text": their words joined}."""
    scenes = watch.get("scenes") or []
    out = [{"start_s": s["start_s"], "end_s": s["end_s"], "cues": []} for s in scenes]
    if not out:
        return []
    for c in transcript.get("cues") or []:
        out[scene_of(float(c["start"]), scenes)]["cues"].append(c)
    for s in out:
        s["text"] = " ".join(c["text"] for c in s["cues"])
    return out
