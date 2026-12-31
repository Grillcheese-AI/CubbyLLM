"""dash_state -- order 0182's dashboard: the state a box writes for its page, one JSON file, and what the page derives.

Item 5's fields, each a key of the state (the kit writes them; 0182's step 2):
- ``job``: ``id``, ``order``, ``block``, ``until``; ``step`` and ``steps_total``; ``steps_per_s``;
- ``loss``: every logged point, ``{"step", "train", "val"}`` (``val`` null where none was read);
- ``tokens_per_s``; ``card``: ``use_pct``, ``mem_used_gb``, ``mem_total_gb``; ``box``: ``type``, ``started`` (ISO, UTC);
- ``spend``: ``job_usd``, ``ceiling_usd``, ``program_usd``, ``price_usd_h``, and ``envelopes``, the ledger's
  ``{"name", "usd"}``: the program's line is their sum ($1,140 in five, Nick 2026-12-31), read from them and never
  written into the page (Cowork, 2026-12-31 00:00);
- ``probe``: ``every`` (500 unless the kit widened it to keep 3% of the wall time), ``share_pct``, ``widened``;
- ``generations``: ``{"step", "style", "id", "lang", "prompt", "output"}``, with ``turns`` (the earlier turns, for a
  multi-turn probe, and ``at_turn``), ``source_id`` (a listed item's id), ``ref`` (an answer for the reader's eye,
  compared with nothing) and ``expect_lang`` where they apply (``gen_probe_0182``);
- ``written`` (ISO, UTC) and ``sample`` (true on a made state: the page then says "sample" in every view);
- optional (Nick, 2026-12-31): ``run``, the run the training fields come from; ``latest``, its last step record
  (``step``, ``phase``, ``loss``, ``lr``, ``gnorm``, ``tok_s``, ``tokens``, ``hours``, ``mfu``, ``eta_h``); ``val_latest``,
  its last validation (``step``, ``mix``, ``copy``, ``domains``). Absent, the page is as before (``dash_detail``).

Wired: STANDALONE (read by dash_page.py and dash_view.py; the kit's writer is 0182's step 2).
"""
from __future__ import annotations

import datetime
import json

__wiring__ = "STANDALONE"

STYLES = (("chat", "Chat turns"), ("multi_turn", "Multi-turn chats"), ("bilingual", "Bilingual"),
          ("historical", "Historical"), ("facts", "Facts"), ("instructions", "Instructions"), ("maths", "Maths"),
          ("programs", "Programs"))
NUM = (int, float)
TOP = {"written": str, "job": dict, "step": int, "steps_total": int, "steps_per_s": NUM, "loss": list,
       "tokens_per_s": NUM, "card": dict, "box": dict, "spend": dict, "probe": dict, "generations": list}
PARTS = {"job": {"id": str, "order": str, "block": str, "until": str},
         "card": {"use_pct": NUM, "mem_used_gb": NUM, "mem_total_gb": NUM},
         "box": {"type": str, "started": str},
         "spend": {"job_usd": NUM, "ceiling_usd": NUM, "program_usd": NUM, "price_usd_h": NUM},
         "probe": {"every": int, "share_pct": NUM, "widened": bool}}
GEN = {"step": int, "style": str, "id": str, "lang": str, "prompt": str, "output": str}


def _kind(v, t) -> bool:
    """isinstance, with a bool never taken for a number (True is an int to Python)."""
    return isinstance(v, bool) if t is bool else isinstance(v, t) and not isinstance(v, bool)


def check(state: dict) -> list[str]:
    """What is missing or of the wrong kind; empty when the page can show every field."""
    bad = [f"{k}: missing" if k not in state else f"{k}: not {getattr(t, '__name__', 'a number')}"
           for k, t in TOP.items() if k not in state or not _kind(state[k], t)]
    for part, keys in PARTS.items():
        if isinstance(state.get(part), dict):
            bad += [f"{part}.{k}: missing or wrong" for k, t in keys.items() if not _kind(state[part].get(k), t)]
    env = state["spend"].get("envelopes") if isinstance(state.get("spend"), dict) else None
    if not (isinstance(env, list) and env and all(isinstance(e, dict) and _kind(e.get("name"), str)
                                                  and _kind(e.get("usd"), NUM) for e in env)):
        bad.append("spend.envelopes: the ledger's envelopes, each a name and its dollars")
    for i, p in enumerate(state.get("loss") or []):
        if not (isinstance(p, dict) and _kind(p.get("step"), int) and _kind(p.get("train"), NUM)
                and (p.get("val") is None or _kind(p.get("val"), NUM))):
            bad.append(f"loss[{i}]: a point is step, train and val (or null)")
    if "run" in state and not _kind(state["run"], str):
        bad.append("run: not str")
    for k in ("latest", "val_latest"):
        if k in state and not (isinstance(state[k], dict) and _kind(state[k].get("step"), int)):
            bad.append(f"{k}: a record with its step")
    styles = {s for s, _ in STYLES}
    for i, g in enumerate(state.get("generations") or []):
        bad += [f"generations[{i}].{k}: missing or wrong" for k, t in GEN.items() if not _kind(g.get(k), t)]
        if g.get("style") not in styles:
            bad.append(f"generations[{i}].style: {g.get('style')!r} is not one of item 5's styles")
    for k in ("written",) + (("started",) if isinstance(state.get("box"), dict) else ()):
        v = state.get(k) if k == "written" else state["box"].get(k)
        if isinstance(v, str) and when(v) is None:
            bad.append(f"{k}: not an ISO time")
    return bad


def when(iso: str) -> datetime.datetime | None:
    try:
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def derived(state: dict) -> dict:
    """The numbers the page shows that the state does not hold: ages, shares and the time left."""
    sp, price = state["spend"], state["spend"]["price_usd_h"]
    left_usd = max(0.0, sp["ceiling_usd"] - sp["job_usd"])
    to_ceiling = left_usd / price if price else None
    known_total = state["steps_per_s"] and state["steps_total"] > 0      # 0: the trainer has not said (dash_box)
    to_done = (state["steps_total"] - state["step"]) / state["steps_per_s"] / 3600 if known_total else None
    vals = [p for p in state["loss"] if p.get("val") is not None]
    program = float(sum(e["usd"] for e in sp["envelopes"]))     # the program's line: the envelopes' sum
    known = [x for x in (to_ceiling, to_done) if x is not None]
    return {"box_age_h": (when(state["written"]) - when(state["box"]["started"])).total_seconds() / 3600,
            "job_share": sp["job_usd"] / sp["ceiling_usd"] if sp["ceiling_usd"] else None,
            "program_usd": program, "program_share": sp["program_usd"] / program if program else None,
            "left_usd": left_usd, "to_ceiling_h": to_ceiling, "to_done_h": to_done,
            "time_left_h": min(known) if known else None,
            "binds": "the ceiling" if to_ceiling is not None and (to_done is None or to_ceiling < to_done) else "done",
            "train": state["loss"][-1]["train"] if state["loss"] else None,
            "val": vals[-1]["val"] if vals else None, "val_step": vals[-1]["step"] if vals else None}


def by_style(state: dict) -> dict:
    """Item 5's styles in order, each its probes; a probe's outputs newest step first, the earlier ones kept."""
    out = {s: {} for s, _ in STYLES}
    for g in state["generations"]:
        keep = ("id", "lang", "prompt", "turns", "at_turn", "source_id", "ref", "expect_lang")
        p = out[g["style"]].setdefault(g["id"], {k: g.get(k) for k in keep} | {"runs": []})
        p["runs"].append((g["step"], g["output"]))
    for probes in out.values():
        for p in probes.values():
            p["runs"].sort(key=lambda r: -r[0])
    return {s: list(v.values()) for s, v in out.items()}


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)
