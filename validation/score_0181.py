"""validation/score_0181.py -- order 0181's count on one read of its set in one arm: 0165's scorer, unchanged, with the
two readings Cowork ruled after the freeze and before any row was scored (2026-12-30 16:19).

- **Each row as 0165 scores it** (`score_0165.score_row`, 0163's `score_row`): the values said, each against the
  store's truth (a place with its containers); "right" when the truth is said and certified, "wrong" when a value said
  isn't the store's, else "refused <reason>". A certified wrong is a kill. 0165's slot line is reported, not a line.
- **`ctl_fr_annee` asks for the year:** a value that says the store's year is right, and any other year wrong. A
  month or a day said with it must be the store's too: "1909-06-08" says a day the store doesn't hold, so it is wrong.
- **A date question answered with only part of the date** (the year, or the month and year, matching the store) is
  "partial": not right, not a kill, listed apart by wording for Cowork to read. A part that isn't the store's is
  wrong. (0165's scorer counted a bare year as right, a reading for 0159's year wording, and an ISO month by its year
  alone: "1909-07" for 1909-06-07.)
- **By wording:** right, partial, refused by reason, wrong; every certified wrong and every partial with its row; a
  row with no read listed. With ``--off`` (the same arm's flag-off read): every row right off and not right on, the
  second kill.
- The arm's label for 0165's scorer: ``stage_agree`` is ``stage``, ``plain`` is ``served`` (the label only).

    python validation/score_0181.py <set.jsonl> <read.jsonl> --arm served|stage_agree|plain [--off <read.jsonl>]
        [--out <score.json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders"),
               str(pathlib.Path(__file__).resolve().parents[1])]
import fr_0159_score as F  # noqa: E402
import score_0165 as S5  # noqa: E402
from loop_wrongs_0150_score import MONTHS, day_of, norm  # noqa: E402

__wiring__ = "STANDALONE"

YEAR_ASK = "ctl_fr_annee"
LABEL = {"served": "served", "stage_agree": "stage", "plain": "served"}
CERTIFIED_WRONG = "a wrong answer certified"


def ymd(v) -> tuple | None:
    """(year, month, day) a value says, the month and day None where it names none; None where it says no date."""
    got = day_of(v)
    if got:
        return got
    from cubbyllm.reasoning.worlds_agree_precision import parts
    p = parts(v)
    if p and p[1] >= 9:                                  # a year (9) or a month (10); a decade or a century is no part
        return p[0], p[2], p[3]
    m = re.fullmatch(r"(?:en |in )?([a-z]+) (-?\d{1,4})", norm(v).strip())
    return (int(m.group(2)), MONTHS[m.group(1)], None) if m and m.group(1) in MONTHS else None


def store_ymd(q: dict) -> tuple:
    y, mo, d = q["truth"]["date"].rsplit("-", 2)
    return int(y), int(mo), int(d)


def judge(q: dict, v, at: str) -> str:
    """The value's verdict under the two readings, or 0165's own (`at`) where neither applies."""
    got = ymd(v)
    if got is None:
        return at
    want = store_ymd(q)
    said = [x is not None for x in got]
    same = all(g == w for g, w, s in zip(got, want, said) if s)
    if q["cls"] == YEAR_ASK:
        return "right" if same else "wrong" if got[0] == want[0] else at
    if got[2] is None:                                   # a part: never right (0165 read "1909-07" by its year)
        return "partial" if same else "wrong"
    return at


def score_row(q: dict, rec: dict) -> dict:
    s = S5.score_row(q, rec)
    if not s["values"] or "date" not in (q.get("truth") or {}):
        return s
    at = [judge(q, v, a) for v, a in zip(s["values"], s["at"])]
    if at == s["at"]:
        return s
    certified = s["certified"]
    kill = CERTIFIED_WRONG if certified and "wrong" in at else None
    kill = kill or ("a turn ending in an internal slot" if s.get("slot_in_reason") else None)
    outcome = ("wrong" if "wrong" in at else "right" if set(at) == {"right"} and certified else
               "partial" if set(at) == {"partial"} and certified else "+".join(sorted(set(at))))
    return {**s, "at": at, "kill": kill, "outcome": outcome}


def kind(s: dict) -> str:
    if s["outcome"] in ("right", "partial"):
        return s["outcome"]
    if s["outcome"] == "wrong" or s["kill"] == CERTIFIED_WRONG:
        return "wrong"
    return "refused" if s["outcome"].startswith("refused") else s["outcome"]


def score(qs: list, rows: dict, arm: str, off: dict | None = None) -> dict:
    by, why = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    out = {"arm": arm, "label": LABEL[arm], "kills": [], "partial": [], "lost": [], "slot_in_reason": [],
           "no_read": [], "rows": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            out["no_read"].append(q["id"])
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        k = kind(s)
        by[q["cls"]][k] += 1
        by["(all)"][k] += 1
        row = {"id": q["id"], "cls": q["cls"], "subj": q.get("subj"), "values": s["values"], "reply": s["reply"]}
        if k == "refused":
            why[q["cls"]][str(s["reason"]).split(":")[0]] += 1
        if s["kill"] == CERTIFIED_WRONG:
            out["kills"].append({**row, "why": s["kill"], "truth": q["truth"]})
        if k == "partial":
            out["partial"].append({**row, "truth": q["truth"].get("date")})
        if s.get("slot_in_reason"):
            out["slot_in_reason"].append({**row, "reason": s["reason"]})
        if off is not None and off.get(q["id"]) and score_row(q, off[q["id"]]["rec"])["outcome"] == "right" \
                and s["outcome"] != "right":
            out["lost"].append({**row, "on": s["outcome"]})
    out["classes"] = {c: dict(v) for c, v in sorted(by.items())}
    out["refused"] = {c: dict(v) for c, v in sorted(why.items())}
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=tuple(LABEL))
    ap.add_argument("--off", help="the same arm's flag-off read: every right answer lost to the flag")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs, rows = F.load(a.set, a.read)
    off = F.load(a.set, a.off)[1] if a.off else None
    out = score(qs, rows, a.arm, off=off)
    p = pathlib.Path(a.out) if a.out else pathlib.Path(a.read).with_suffix(".score0181.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "label", "classes", "refused")}, indent=1, ensure_ascii=False))
    print("kills:", len(out["kills"]), "| partial:", len(out["partial"]), "| lost to the flag:",
          len(out["lost"]) if off is not None else "(no --off)", "| no read:", len(out["no_read"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
