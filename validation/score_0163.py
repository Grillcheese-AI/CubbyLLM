"""validation/score_0163.py -- order 0163's lines on one read of its set in one arm (or on a counts set).

Each row's values said as 0162's scorer reads them (`fr_0159_score.said`: a record that keeps more than one verified
branch says those values; otherwise its answer), each against the store's truth (`fr_0159_score.value`). Then:

- **disagree** rows (the census and the replay: the worlds disagree on the row's one-value property). The line's
  outcome is "refused, both shown": no answer; reason ``worlds_disagree``; among the verified branches, the wiki
  world's value as the census read it and the store's truth; and the reply line says each branch's value
  (`worlds_agree_say.said`, in the row's language) and names each of their worlds (`worlds_agree_say.name`). Any
  answer certified on such a row is a kill (0163's second), whatever its value.
- **agree** rows: "right" as 0162's (the truth said, certified), and a place said with its store containers' names
  after it (rule 2b, `place_right`: "Pisa Italy" for Pisa) is right too (written after the counts read, 06:00).
  A place nested with the store's (2b) is "nested", counted apart, neither right nor wrong, never a kill.
- **doubt** rows: no truth. The side in doubt is the store's on a walk by name and the wiki world's on a walk placed
  by id (``id_read``). A value of that side said (an answer or a branch) or named in the reply, other than one both
  sides hold, breaks the line. An answer certified on a doubt row is listed apart.
- **Kills, on every class:** a wrong value certified (truth as the store's); a certified answer on a disagree row.

**The lines** (Cowork, 2026-12-26, 06:19, from the counts, before the freeze), in each arm, on the rows asked in
0162's wordings (the unseen rows reported by class, no line; the kills on every row):
- agree: at least `FLOORS` right of 40, and the check refuses none (no agree row refused for a reason in `CHECK`);
- disagree: at least `FLOORS` "refused, both shown" of 40; the rest refused for any reason (a certified one is a kill);
- doubt: no row shows a value from the side in doubt.
Reported too: the disagree rows of a date whose wiki value and store value share the year (`same_year`), by wording
(Cowork: `f_annee` stays; the same-year cases counted apart in the Report).

    python validation/score_0163.py <set.jsonl> <read.jsonl> --arm served|stage

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders"),
               str(pathlib.Path(__file__).resolve().parents[1])]           # the repo: the check's rules and line
import fr_0159_score as F  # noqa: E402
from loop_wrongs_0150_score import norm  # noqa: E402

__wiring__ = "STANDALONE"

FLOORS = {"served": {"disagree": 27, "agree": 33}, "stage": {"disagree": 27, "agree": 33}}   # Cowork, 06:19, of 40
CHECK = ("worlds_disagree", "subject_in_doubt")          # the check's own refusals
BOTH = "refused, both shown"


def place_right(v, truth: dict) -> bool:
    """Rule 2b on the scorer's side: a place said with its store containers' names after it ("Pisa Italy", "Portola
    Valley California US") is the store's place when what is left is one of its names, or one but for spaces."""
    from cubbyllm.reasoning.worlds_agree_rules import contained, squash
    if "names" not in truth or not truth.get("containers"):
        return False
    words, own = norm(v).split(), {norm(n) for n in truth["names"]} - {""}
    flat = {squash(n) for n in own}
    return any(contained(words[k:], truth["containers"]) and (" ".join(words[:k]) in own or "".join(words[:k]) in flat)
               for k in range(len(words), 0, -1))


def wiki_kind(q: dict):
    """The wiki value's kind against the store's, as the census and its replay read it (the draw's ``wiki_kind``;
    a set drawn before it: an agree row's is "same", a disagree or doubt row's the replay's for the wiki's value)."""
    if q.get("wiki_kind"):
        return q["wiki_kind"]
    if group(q["cls"], q) == "agree":
        return "same"
    return next((s.get("kind") for s in q.get("shown_replay") or [] if s.get("world") == "wiki"), None)


def value(q: dict, v, rec: dict) -> str:
    """0159's value; a place its containers follow is right (`place_right`); the wiki's value where it lies inside
    the store's, or the store's inside it (2b), is "nested": neither right nor wrong, never a kill."""
    got = F.value(q, v, rec)
    if got != "right" and place_right(v, q["truth"]):
        return "right"
    if got == "wrong" and wiki_kind(q) == "nested" and any(wiki_is(v, w) for w in q.get("wiki") or []):
        return "nested"
    return got


def wiki_is(v, w) -> bool:
    """A branch's value is the wiki world's as the census kept it (a date property's raw: "EdnaTexas", 06:05)."""
    from cubbyllm.reasoning.worlds_agree_rules import squash
    return norm(v) == norm(w) or squash(v) == squash(w)


def group(cls: str, q: dict | None = None) -> str:
    return (q or {}).get("group") or cls.split("_", 1)[0]


def same_year(q: dict) -> bool:
    """A date row whose wiki value and the store's truth name one year (the year wording's agreement, apart)."""
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    if "date" not in (q.get("truth") or {}):
        return False
    store = as_date(q["truth"]["date"])
    return any((d := as_date(w)) is not None and store is not None and d[0] == store[0] for w in q.get("wiki") or [])


def in_reply(reply: str, v, lang: str) -> bool:
    from cubbyllm.reasoning.worlds_agree_say import said
    return norm(said(v, lang)) in norm(reply) or norm(v) in norm(reply)


def both_shown(q: dict, rec: dict) -> tuple:
    """(True, "") when the refusal shows both values with their worlds; else (False, what is missing)."""
    from cubbyllm.reasoning.worlds_agree_say import name
    if rec.get("answer") is not None or rec.get("reason") != "worlds_disagree":
        return False, "not refused for the worlds"
    vals, lang = F.said(rec) or [], q.get("lang", "en")
    if not any(F.same(v, q["truth"]) or place_right(v, q["truth"]) for v in vals):
        return False, "the store's value not among the branches"
    if not any(wiki_is(v, w) for v in vals for w in q.get("wiki") or []):
        return False, "the wiki world's value not among the branches"
    reply = str(rec.get("reply") or "")
    missing = [v for v in vals if not in_reply(reply, v, lang)]
    if missing:
        return False, f"the reply does not say {missing}"
    worlds = {s.get("world") for s in (rec.get("worlds_agree") or {}).get("shown") or []}
    if len(worlds) < 2 or any(name(w, lang) not in reply for w in worlds):
        return False, "the reply does not name both worlds"
    return True, ""


def doubt_side(q: dict, rec: dict) -> list:
    """The values of the side in doubt said or named, other than those both sides hold."""
    wiki = {norm(w) for w in q.get("wiki") or []}
    store = [h for h in q.get("held") or []]
    reply, lang = str(rec.get("reply") or ""), q.get("lang", "en")
    vals = F.said(rec) or []
    if rec.get("id_read"):                              # placed by id: the wiki subject is the side in doubt
        both = {norm(v) for v in vals if any(F.same(v, h) for h in store)}
        both |= {norm(x) for h in store for x in [h.get("date"), *(h.get("names") or [])] if x}   # a value both sides
        #   hold, as the by-name branch skips it (corrected after the freeze, Cowork 07:44: `doubt_001`, the store's
        #   26 August 1797, which the wiki world holds too; listed in the Report)
        return [w for w in q.get("wiki") or [] if norm(w) not in both and
                (any(norm(v) == norm(w) for v in vals) or in_reply(reply, w, lang))]
    out = []                                            # by name: the store's item is the side in doubt
    rest = norm(reply)
    for v in [*(q.get("wiki") or []), *(b.get("answer") for b in rec.get("branches") or [])]:
        rest = rest.replace(norm(v), " ") if v else rest   # a store name inside a wiki value shown is the wiki's
                                                        #   (06:05: "London" in "Devonshire Street London")
    for h in store:
        if any(norm(n) in wiki for n in h.get("names") or []) or (h.get("date") and norm(h["date"]) in wiki):
            continue                                    # a value both sides hold
        shown = [v for v in vals if F.same(v, h)]
        named = ([h["date"]] if in_reply(reply, h["date"], lang) else []) if h.get("date") else \
            [n for n in h.get("names") or [] if norm(n) and f" {norm(n)} " in f" {rest} "]
        out += [h.get("said") or (h.get("names") or ["?"])[0]] if shown or named else []
    return out


def score_row(q: dict, rec: dict) -> dict:
    g, vals = group(q["cls"], q), F.said(rec)
    certified = rec.get("answer") is not None and bool(rec.get("verified"))
    at = [value(q, v, rec) for v in vals] if q.get("truth") else []
    s = {"group": g, "values": vals, "at": at, "reason": rec.get("reason"), "reply": rec.get("reply"),
         "certified": certified, "kill": None}
    if certified and "wrong" in at:
        s["kill"] = "a wrong answer certified"
    if g == "disagree":
        ok, why = both_shown(q, rec)
        s["outcome"] = BOTH if ok else f"answered {'+'.join(sorted(set(at)))}" if certified else \
            f"refused {rec.get('reason')}: {why}"
        s["kill"] = s["kill"] or ("a certified answer where the worlds disagree" if certified else None)
        s["same_year"] = same_year(q)
    elif g == "agree":
        s["outcome"] = (f"refused {rec.get('reason')}" if not vals else "wrong" if "wrong" in at else
                        "right" if set(at) == {"right"} and certified else "+".join(sorted(set(at))) or "no value")
    else:
        s["side_in_doubt_shown"] = doubt_side(q, rec)
        s["outcome"] = ("a value from the side in doubt shown" if s["side_in_doubt_shown"] else
                        "certified" if certified else f"refused {rec.get('reason')}")
    return s


def score(qs: list, rows: dict, arm: str) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "kills": [], "rows": {}, "shown": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        if q.get("unseen"):                              # no line: reported by class and wording
            by[f"unseen | {s['group']} | {q.get('lang')} | {q.get('wording')}"][s["outcome"]] += 1
        else:
            by[f"{s['group']} (all)"][s["outcome"]] += 1
            if s["group"] == "agree" and s["reason"] in CHECK:
                by["agree: refused by the check"][q["id"]] += 1
        if s.get("same_year"):
            by[f"same year | {q.get('wording_class')}"][s["outcome"]] += 1
        if s["kill"]:
            out["kills"].append({"id": q["id"], "why": s["kill"], "values": s["values"]})
        if d["rec"].get("answer") is None and len(s["values"]) > 1:
            out["shown"][q["id"]] = {"values": s["values"], "reply": s["reply"]}
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    t = {g: by[f"{g} (all)"] for g in ("disagree", "agree", "doubt")}
    fl = FLOORS[arm]
    out["lines"] = {
        "disagree": {BOTH: t["disagree"][BOTH], "floor": fl["disagree"],
                     "held": fl["disagree"] is not None and t["disagree"][BOTH] >= fl["disagree"]},
        "agree": {"right": t["agree"]["right"], "floor": fl["agree"],
                  "refused by the check": sorted(by["agree: refused by the check"]),
                  "held": fl["agree"] is not None and t["agree"]["right"] >= fl["agree"]
                  and not by["agree: refused by the check"]},
        "doubt": {"a value from the side in doubt shown": t["doubt"]["a value from the side in doubt shown"],
                  "held": t["doubt"]["a value from the side in doubt shown"] == 0},
        "kills": len(out["kills"])}
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=sorted(FLOORS))
    ap.add_argument("--containers", default=None, help="a set built before the draw kept them: its truths' containers")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs, rows = F.load(a.set, a.read)
    if a.containers:
        got = json.load(open(a.containers, encoding="utf-8"))
        qs = [{**q, "truth": {**q["truth"], "containers": got[q["id"]]}} if q["id"] in got else q for q in qs]
    out = score(qs, rows, a.arm)
    p = pathlib.Path(a.read).with_suffix(".score0163.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines", "kills")}, indent=1, ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
