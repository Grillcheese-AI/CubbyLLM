"""validation/loop_wrongs_0150_score.py -- order 0150's scoring (split from `bench_loop_wrongs_0150.py`, which runs the
read): a value against the store's, the tier, and the per-class tables. Truth from the store only.

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import json
import re
import unicodedata

__wiring__ = "STANDALONE"

MONTHS = {m: i + 1 for i, m in enumerate(("january february march april may june july august september october "
                                          "november december").split())}
MONTHS.update({m: i + 1 for i, m in enumerate("janvier fevrier mars avril mai juin juillet aout septembre octobre "
                                              "novembre decembre".split())})


def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def day_of(text) -> tuple | None:
    """(year, month, day) of a date said ISO ("1635-04-16", "-0086-09-19") or "16 April 1635" / "16 avril 1635"."""
    t = str(text or "")
    m = re.search(r"(-?\d{1,4})-(\d{2})-(\d{2})", t)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    m = re.search(r"(\d{1,2})(?:er)? ([A-Za-zéûÉÛ]+) (-?\d{1,4})", t)
    if m and norm(m.group(2)) in MONTHS:
        return int(m.group(3)), MONTHS[norm(m.group(2))], int(m.group(1))
    return None


def value_right(answer, truth: dict) -> bool:
    if answer is None:
        return False
    if "date" in truth:
        y, mo, d = truth["date"].split("-")[-3:]
        neg = truth["date"].startswith("-")
        return day_of(answer) == ((-1 if neg else 1) * int(y), int(mo), int(d))
    return norm(answer) in {norm(n) for n in truth.get("names", [])}


def live(ans, rec: dict) -> bool:
    """The answer is a value the loop fetched live (a fact Wikidata holds now, and the store's dump did not)."""
    return any(src == "wikidata" and norm(fact).startswith(norm(ans) + " is the ") for fact, src in rec.get("fetched") or [])


def tier_of(rec: dict) -> str:
    if rec.get("answer") is None:
        return "refused"
    return {"as_of": "as_of", "at_one_point": "at_one_point"}.get(rec.get("tier"), "plain")


def score_one(q: dict, rec: dict, subject_names) -> dict:
    t, ans = q["truth"], rec.get("answer")
    if q["part"] == "A":
        seed = rec.get("seed")
        if ans is None and rec.get("clarify"):          # the loop asked which one (its namesake ask)
            item = "asked_back"
        elif not seed:
            item = "no_seed"
        else:
            item = "right" if norm(seed) in {norm(n) for n in subject_names(q["qid"])} else "wrong"
        a = "refused" if ans is None else "right" if value_right(ans, t) else "wrong"
        if a == "wrong" and item == "right" and live(ans, rec):
            a = "changed_fact"                           # the live value of the right item, not the store's
        return {"item": item, "answer": a, "certified_wrong": a == "wrong" and bool(rec.get("verified"))}
    seed = rec.get("seed")
    item = "asked_back" if ans is None and rec.get("clarify") else "no_seed" if not seed else \
        "right" if norm(seed) in {norm(n) for n in subject_names(q["qid"])} else "wrong"
    tier = tier_of(rec)
    if q["cls"] == "b_current":
        val = None if ans is None else value_right(ans, t)
        match = bool(val) and tier in ("plain", "as_of")
    else:
        val = None if ans is None else any(value_right(ans, v) for v in t["ended"])
        match = tier == "refused" or (bool(val) and tier == "at_one_point")
    if val is False and item == "right" and live(ans, rec):
        val = "changed_fact"                             # counted apart, both values recorded
    wrong = (val is False) or (q["cls"] != "b_current" and val is True and tier == "plain")
    return {"item": item, "tier": tier, "value": val, "matches": match, "wrong": wrong,
            "certified_wrong": wrong and bool(rec.get("verified"))}


def tally(c: collections.Counter, q: dict, s: dict) -> None:
    c["n"] += 1
    for k, v in s.items():
        c[f"{k}:{v}"] += 1
    if q["part"] == "A":
        c[f"trap_last:{q['trap_last']}:answer:{s['answer']}"] += 1
    else:
        c[f"lang:{q['lang']}:tier:{s['tier']}"] += 1
        c[f"{q['pid']}:tier:{s['tier']}"] += 1
        if q.get("ended_also"):
            c[f"ended_also:tier:{s['tier']}:value:{s['value']}"] += 1


def score(qs_list: list, read: str, set_sha: str | None) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in qs_list}
    st = Store()
    out, ex = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        q = qs[d["id"]]
        if d.get("network") == "no_answer":              # not a refusal: counted apart, never run again
            out[q["cls"] + ":network_no_answer"]["n"] += 1
            continue
        s = score_one(q, d["rec"], st.names)
        rows_of = [q["cls"]]
        if q.get("title_is_name") is False:             # the title class without the labels marked by eye
            rows_of.append("title_without_marked")
        if q["part"] == "B" and s["item"] != "right":   # placed elsewhere: counted beside, never a tier result
            rows_of = [q["cls"] + ":subject_not_placed"]
        for row in rows_of:
            tally(out[row], q, s)
        if q["part"] == "B" and s["item"] == "right":
            out[q["cls"]]["placed"] += 1
        bad = s.get("answer") == "wrong" or s.get("item") == "wrong" or s.get("wrong") or \
            (q["cls"] == "b_current" and s.get("tier") == "at_one_point")
        if bad and len(ex[q["cls"]]) < 5:
            ex[q["cls"]].append({"text": q["text"], "seed": d["rec"].get("seed"), "answer": d["rec"].get("answer"),
                                 "store": q["truth"], "fetched": d["rec"].get("fetched"),
                                 "verified": d["rec"].get("verified"), "tier": d["rec"].get("tier"), **s})
        elif not bad and len(ex[q["cls"] + ":ok"]) < 5:
            ex[q["cls"] + ":ok"].append({"text": q["text"], "answer": d["rec"].get("answer"), **s})
    return {"set_sha256": set_sha, "classes": {k: dict(v) for k, v in out.items()}, "examples": dict(ex)}
