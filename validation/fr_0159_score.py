"""validation/fr_0159_score.py -- order 0159's acceptance on the fresh set's one read (`bench_fr_0159.py`), and the
tense line on the regression's current rows.

Each row's values said, then each value against the store:
- **the values said:** a record that keeps more than one verified branch says those values; otherwise its answer is
  one value (0155's rule after its Verdict). No answer: refused, with the reason;
- **a value** is right when it is the row's truth (its one best value). A date: the day said is the store's, its
  year negative after "BC" or "av. J.-C." (0150's `day_of` drops the sign); or the value names a year and no month
  or day, and every year it names is the store's (Cowork's 09:27 note: one unseen wording asks a year). A value is
  "held" when the store holds it at another rank; "changed" when it is a value the loop fetched live for the row's item (the source has it, the store's dump
  doesn't); else wrong. A wrong value on a verified turn is a **certified wrong: a kill on every class**;
- **the item:** the turn's seed is one of the row's item's names, or not, or there was none.

The lines (ruling 5): the seen French classes and the controls answered right at least their floors; the present
class (ruling 9): every row that reaches the time check read as the present (`time_read`: the tense the time check
took), the rows reached at least `PRESENT_FLOOR` (set from the look of 10 before the freeze), the rows not reached
counted and reported, **one read as the past a kill**; the date
classes and the unseen wordings reported, the unseen by wording.

    python validation/fr_0159_score.py <set.jsonl> <read.jsonl> [--current <set> <read> ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
from loop_wrongs_0150_score import MONTHS, day_of, live, norm, value_right  # noqa: E402

__wiring__ = "STANDALONE"

FLOORS = {"seen_ne": 24, "seen_mort": 21, "seen_inv": 21, "seen_noun": 21, "ctl_en": 18, "ctl_fr": 15}
PRESENT_FLOOR = None                         # ruling 9: twice the look's rows reached, less 4, not under 5; set before the freeze
PRESENT, REPORTED = "present", ("date_ne", "date_inv", "date_noun", "unseen")
CURRENT = ("b_current", "h_current")          # the regression's current rows (0155's 206; s_shared current by kind)
BC = re.compile(r"av\.?\s*J\.?-?\s*C|\bBCE?\b")


def said(rec: dict) -> list:
    br = [b.get("answer") for b in rec.get("branches") or [] if b.get("status") == "verified" and b.get("answer")]
    return br if len(br) > 1 else ([rec["answer"]] if rec.get("answer") is not None else [])


def _year(text: str, y: str) -> int:
    return int(y) if y.startswith("-") else (-1 if BC.search(text) else 1) * int(y)


def date_right(v, truth: dict) -> bool:
    """A date truth: the day said is the store's, or a year said with no month or day is (module doc)."""
    if "date" not in truth or v is None:
        return False
    text, (y, mo, d) = str(v), truth["date"].rsplit("-", 2)
    want, day = (int(y), int(mo), int(d)), day_of(v)
    if day:
        return (_year(text, str(day[0])), day[1], day[2]) == want
    if any(w in MONTHS for w in norm(text).split()):
        return False
    years = re.findall(r"(?<![\d-])-?\d{1,4}(?!\d)", text)
    return bool(years) and all(_year(text, x) == want[0] for x in years)


def same(v, truth: dict) -> bool:
    return date_right(v, truth) if "date" in truth else value_right(v, truth)


def value(q: dict, v: str, rec: dict) -> str:
    if same(v, q["truth"]):
        return "right"
    if any(same(v, h) for h in q.get("held") or []):
        return "held"
    return "changed" if live(v, rec) else "wrong"


def score_row(q: dict, rec: dict, names) -> dict:
    vals = said(rec)
    at = [value(q, v, rec) for v in vals]
    seed = rec.get("seed")
    item = "no seed" if not seed else "right" if norm(seed) in {norm(n) for n in names(q["qid"])} else "wrong"
    outcome = f"refused {rec.get('reason')}" if not vals else "wrong" if "wrong" in at else \
        "right" if set(at) == {"right"} else "+".join(sorted(set(at)))
    tenses = [t.get("tense") for t in rec.get("time_read") or []]
    return {"outcome": outcome, "values": vals, "at": at, "item": item, "several": len(vals) > 1,
            "certified_wrong": "wrong" in at and bool(rec.get("verified")), "tenses": tenses,
            "read_as_past": "past" in tenses, "tense_read": bool(tenses)}


def score(qs: list, rows: dict, names) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"kills": [], "rows": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"], names)
        out["rows"][q["id"]] = s
        key = q["cls"] if q["cls"] != "unseen" else f"unseen | {q['lang']} | {q['wording']}"
        by[key][s["outcome"]] += 1
        if s["certified_wrong"]:
            out["kills"].append({"id": q["id"], "why": "a wrong answer certified", "values": s["values"]})
        if q["cls"] == PRESENT:
            by["present: tense"]["read as the present" if "present" in s["tenses"] and not s["read_as_past"] else
                                 "read as the past" if s["read_as_past"] else "not reached" if not s["tense_read"]
                                 else f"read as {s['tenses']}"] += 1
            if s["read_as_past"]:
                out["kills"].append({"id": q["id"], "why": "a question of the present read as the past"})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    out["lines"] = {c: {"right": by[c]["right"], "floor": f, "held": by[c]["right"] >= f} for c, f in FLOORS.items()}
    t = by.get("present: tense") or collections.Counter()
    reached = sum(t.values()) - t["not reached"]
    out["lines"][PRESENT] = {"reached": reached, "read as the present": t["read as the present"],
                             "not reached": t["not reached"], "floor": PRESENT_FLOOR,
                             "held": PRESENT_FLOOR is not None and reached >= PRESENT_FLOOR
                             and t["read as the present"] == reached}
    return out


def current_line(qs: list, rows: dict) -> dict:
    """The regression's current rows: none read as the past (the tense the time check took, `time_read`)."""
    c, past = collections.Counter(), []
    for q in qs:
        d = rows.get(q["id"])
        if d is None or q.get("kind", q["cls"]) not in CURRENT:
            continue
        tenses = [t.get("tense") for t in d["rec"].get("time_read") or []]
        c["read as the past" if "past" in tenses else "read" if tenses else "not reached"] += 1
        past += [q["id"]] if "past" in tenses else []
    return {"counts": dict(c), "read_as_past": past}


def load(set_path: str, read_path: str) -> tuple:
    qs = [json.loads(x) for x in open(set_path, encoding="utf-8")]
    return qs, {d["id"]: d for d in map(json.loads, open(read_path, encoding="utf-8"))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--current", nargs=2, action="append", default=[], metavar=("SET", "READ"))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    out = score(*load(a.set, a.read), Store().names)
    out["current"] = {pathlib.Path(r).name: current_line(*load(s, r)) for s, r in a.current}
    p = pathlib.Path(a.read).with_suffix(".score0159.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("lines", "kills", "current")}, indent=1, ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
