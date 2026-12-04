"""The `Watch:` lines (order 0096): the watch record as the talk seat reads it, beside `Facts:`. Cubby puts them in its
own words; every number in them comes from the record, and the guard (`cubbyllm.eye.guard`) holds a reply to them.

    The video lasts 3 min 12 s.
    I watched the first 3 min 20 s.                     (only when the analyzer stopped before the end)
    14 scenes; the longest lasts 40 s; the cutting is fastest in the last third.
    While watching: joy +2, anticipation +1.
    Taste: liked.
    Closest earlier watch: 2026-12-01.
    What the eye sees: light and change over the frame. It does not see objects, faces or words, nor hear sound.

Wired: WIRED (`cubby_serve.watch`, `cubbyllm.emit.talk_format`).
"""
from __future__ import annotations

__wiring__ = "WIRED"

LIKE = 0.15                       # taste at or above: liked; at or below -LIKE: disliked
LIMITS = ("What the eye sees: light and change over the frame. It does not see objects, faces or words, "
          "nor hear sound.")
_THIRDS = ("the first third", "the middle third", "the last third")


def span(s: float) -> str:
    """Seconds -> "3 min 12 s" / "45 s" / "1 h 2 min"."""
    s = int(round(float(s)))
    h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    if h:
        return f"{h} h {m} min" if m else f"{h} h"
    if m:
        return f"{m} min {sec} s" if sec else f"{m} min"
    return f"{sec} s"


def taste_word(t: float) -> str:
    return "liked" if t >= LIKE else "disliked" if t <= -LIKE else "neither liked nor disliked"


def fastest(rec: dict) -> str | None:
    """The third of the part watched where the cuts come fastest, when there are 3 cuts or more and one third leads."""
    sc, covered = rec.get("scenes") or [], float(rec.get("covered_s") or 0.0)
    if len(sc) < 4 or covered <= 0:
        return None
    counts = [0, 0, 0]
    for s in sc[1:]:
        counts[min(2, int(3 * s["start_s"] / covered))] += 1
    top = max(counts)
    return _THIRDS[counts.index(top)] if counts.count(top) == 1 else None


def lines(rec: dict, moved: dict | None = None) -> list[str]:
    out = [f"The video lasts {span(rec['duration_s'])}."]
    if float(rec.get("covered_s") or 0) + 0.5 < float(rec["duration_s"]):
        out.append(f"I watched the first {span(rec['covered_s'])}.")
    sc = rec.get("scenes") or []
    n = len(sc)
    if n:
        shape = "1 scene, no cut" if n == 1 else f"{n} scenes; the longest lasts {span(max(s['duration_s'] for s in sc))}"
        where = fastest(rec)
        out.append(shape + (f"; the cutting is fastest in {where}." if where else "."))
    if moved:
        out.append("While watching: " + ", ".join(f"{p} {v:+d}" for p, v in moved.items()) + ".")
    out.append(f"Taste: {taste_word(float(rec.get('taste') or 0.0))}.")
    near = rec.get("nearest") or []
    if near:
        out.append(f"Closest earlier watch: {near[0]['date']}.")
    out.append(LIMITS)
    return out
