"""exp_0094_events_read -- order 0094's read: 50 event questions (when, where, who) to the served brain with the merged
events loaded (``--world events``), each answer spoken or refused, the flagged dates worded as the record has them.

The brain is ``exp_0092_serving.boot`` (the ``cubby`` preset as 0079's drafting server runs it, no history, no chat
store, the Wikidata cache a run's own empty folder) with ``--world events``. The questions are drawn (seeded) from the
merged file's events no test uses (``test`` empty): 30 "when" -- every approx and tradition event the draw can hold
first, up to 8 of each, then plain ones; the act titles asked by the thing ("When was Rome founded?") -- 10 "where",
10 "who". The gold is the record: a "when" answer must hold the start year (a range event: any year inside its range),
a "where" one a region, a "who" one an actor. Spoken and not the gold is WRONG (the gate: 0); refused is a result.

Rows: ``validation/logs/_exp_0094_events.rows.jsonl`` (untracked). ``--report`` ->
``validation/logs/exp_0094_events_<date>.json`` (counts; the wrong and the wording misses by event id).

  <grilly2's python> validation/exp_0094_events_read.py --run
  <grilly2's python> validation/exp_0094_events_read.py --report

Wired: STANDALONE (order 0094's read).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import random
import re
import sys
import time
from types import SimpleNamespace

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
ROWS = LOGS / "_exp_0094_events.rows.jsonl"
ASK_ACT = {"inception": "When was {} founded?", "time of discovery or invention": "When was {} invented?",
           "date of death": "When did {} die?", "date of birth": "When was {} born?",
           "dissolved, abolished or demolished date": "When did the {} fall?"}


def the(title: str) -> str:
    return title if title.lower().startswith("the ") else f"the {title}"


def when_q(r: dict) -> str:
    from cubbyllm.worlds.events_world import act
    on = act(r["title"])
    if on and on[1] in ASK_ACT:
        return ASK_ACT[on[1]].format(on[0])
    if r.get("end") is not None and r["start"] is not None and r["end"] > r["start"]:
        return f"When did {the(r['title'])} begin?"
    return f"When did {the(r['title'])} happen?"


def questions(recs: list[dict], seed: int) -> list[dict]:
    rng = random.Random(seed)
    free = [r for r in recs if not r.get("test") and r.get("start") is not None]
    rng.shuffle(free)
    trad = [r for r in free if r.get("tradition")][:8]
    approx = [r for r in free if r.get("approx") and not r.get("tradition")][:8]
    used = {r["id"] for r in trad + approx}
    plain = [r for r in free if r["id"] not in used]
    when = trad + approx + plain[:30 - len(trad) - len(approx)]
    rest = [r for r in plain[30:] if r.get("region") and r.get("actors")]
    out = [{"kind": "when", "id": r["id"], "q": when_q(r)} for r in when]
    out += [{"kind": "where", "id": r["id"], "q": f"Where did {the(r['title'])} take place?"} for r in rest[:10]]
    out += [{"kind": "who", "id": r["id"], "q": f"Who took part in {the(r['title'])}?"} for r in rest[10:20]]
    return out


def years_in(text: str) -> set[int]:
    """The years a reply states, signed ("753 BC" -> -753)."""
    out = set()
    for m in re.finditer(r"\b(\d{1,4})(?:\s*(BC|BCE|B\.C\.))?", text or ""):
        y = int(m.group(1))
        out.add(-y if m.group(2) else y)
    return out


def judge(kind: str, r: dict, said: str) -> str:
    """correct / WRONG against the record (said: the spoken answer or reply)."""
    low = (said or "").lower()
    if kind == "when":
        lo, hi = (r["range"] if r.get("range") else (r["start"], r["start"]))
        return "correct" if any(lo <= y <= hi for y in years_in(said)) else "WRONG"
    vals = r.get("region") if kind == "where" else r.get("actors")
    return "correct" if any(v.lower() in low or low in v.lower() for v in vals or [] if v) else "WRONG"


def trace_facts(rec: dict) -> list[str]:
    """The facts an answer rests on: the record's trace is a list of fact strings (a profile's, a dict's "fact")."""
    return [s if isinstance(s, str) else s.get("fact") for s in rec.get("trace") or [] if s]


def run(a) -> None:
    from exp_0092_serving import boot
    from cubbyllm.worlds.events_world import default_path
    recs = {r["id"]: r for r in map(json.loads, open(default_path(), encoding="utf-8"))}
    qs = questions(list(recs.values()), a.seed)
    cache = LOGS / f"_0094_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    brain, boot_s, _ = boot(SimpleNamespace(arm="on", web=a.web), cache, extra=("--world", "events"))
    ew = next(o for o in brain.ask_loop.world.others if getattr(o, "name", "") == "events")
    with ROWS.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"boot_s": round(boot_s, 2), "n": len(qs), "date": datetime.date.today().isoformat()}}) + "\n")
        for i, q in enumerate(qs):
            t = time.perf_counter()
            rec = brain.ask_loop.ask(q["q"])
            r = recs[q["id"]]
            said = (rec.get("reply") or rec.get("answer")) if rec.get("verified") and rec.get("answer") else None
            facts = trace_facts(rec)
            row = {**q, "s": round(time.perf_counter() - t, 2), "verified": bool(rec.get("verified")),
                   "answer": rec.get("answer"), "reply": rec.get("reply"), "tier": rec.get("tier"),
                   "reason": rec.get("reason"), "flag": "tradition" if r.get("tradition") else "approx" if r.get("approx") else None,
                   "match": judge(q["kind"], r, said) if said else None,
                   "from_events": any(f in ew for f in facts if f)}
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            print(f"{i:2d} {q['kind']:5s} {row['s']:5.2f}s {row['match'] or row['reason']!s:22s} {q['q'][:60]}", flush=True)
    print("->", ROWS, flush=True)


def report(out: str | None) -> None:
    lines = [json.loads(l) for l in ROWS.open(encoding="utf-8")]
    head, rows = lines[0]["head"], lines[1:]
    spoken = [r for r in rows if r["match"]]
    flagged = [r for r in spoken if r["flag"] and r["kind"] == "when"]
    rep = {"order": "0094", "head": head, "n": len(rows),
           "by_kind": {k: {"asked": sum(r["kind"] == k for r in rows), "spoken": sum(r["kind"] == k for r in spoken),
                           "correct": sum(r["kind"] == k and r["match"] == "correct" for r in spoken),
                           "WRONG": sum(r["kind"] == k and r["match"] == "WRONG" for r in spoken)} for k in ("when", "where", "who")},
           "WRONG": [{k: r[k] for k in ("id", "kind", "answer", "tier")} for r in spoken if r["match"] == "WRONG"],
           "refused": dict(collections.Counter((r["reason"] or "?").split(":")[0] for r in rows if not r["match"])),
           "flagged_spoken": len(flagged),
           "flagged_worded": sum(r["tier"] == "event" for r in flagged),
           "flagged_not_worded": [{k: r[k] for k in ("id", "flag", "tier", "answer")} for r in flagged if r["tier"] != "event"],
           "median_s": sorted(r["s"] for r in rows)[len(rows) // 2] if rows else None}
    path = pathlib.Path(out or LOGS / f"exp_0094_events_{datetime.date.today().isoformat()}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1), "\n->", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--web", default=None)
    ap.add_argument("--seed", type=int, default=94)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.report:
        return report(a.out)
    if not a.run:
        ap.error("--run or --report")
    run(a)


if __name__ == "__main__":
    main()
