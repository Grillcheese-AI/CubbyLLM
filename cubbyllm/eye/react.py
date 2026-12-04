"""What a watch does to Cubby's mood (order 0096): the watch record reaches Cubby's own hormone model
(`cubbyllm.affect.neurochem`) as drives, through an appraiser beside `afferent`'s. CubeMind's own neurochemistry is
read (its valence and arousal over the scenes), never adopted: Cubby's mood stays Cubby's.

  novelty   the cutting: cuts a minute over the part watched, full at 20 a minute;
  valence   the valence CubeMind met, sign kept (it is Cubby's own experience, not a person's mood to transfer);
  surge     the arousal it met, above its resting level;
  focus     watching is attending: a small, fixed amount.

Each drive is capped at `CAP` and the drives run one message's frames (`step_message`, as a chat turn's do), so a video
moves the mood no more than a conversation turn can, and the mood settles after it as it does after a turn.

Wired: WIRED (`cubby_serve.watch`).
"""
from __future__ import annotations

from ..affect import mood

__wiring__ = "WIRED"

CAP = 0.5                         # a turn's drives run to 1.0; a watch's stop at half
PACE_FULL = 20.0                  # cuts a minute that give the full novelty
REST_AROUSAL = 0.35               # CubeMind's arousal with nothing happening (its scenes' floor on still clips)
FOCUS = 0.2


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def drives(rec: dict) -> dict:
    minutes = max(float(rec.get("covered_s") or rec.get("duration_s") or 0.0) / 60.0, 1 / 60)
    pace = float(rec.get("cuts") or 0) / minutes
    arousal = float(rec.get("arousal") or 0.0)
    return {"novelty": round(CAP * _clip(pace / PACE_FULL, 0.0, 1.0), 4),
            "valence": round(_clip(float(rec.get("valence") or 0.0), -CAP, CAP), 4),
            "surge": round(CAP * _clip((arousal - REST_AROUSAL) / (1 - REST_AROUSAL), 0.0, 1.0), 4),
            "focus": FOCUS}


def react(chem, rec: dict) -> dict:
    """Run the watch's drives on `chem` -> {"drives", "before", "after", "moved"}: the eight scales before and after,
    and the ones that moved (`moved`, the `Watch:` line's "While watching: ...")."""
    before = mood.scales(chem)
    d = drives(rec)
    chem.step_message(d)
    after = mood.scales(chem)
    moved = {p: after[p] - before[p] for p in mood.ORDER if after[p] != before[p]}
    return {"drives": d, "before": before, "after": after, "moved": moved}
