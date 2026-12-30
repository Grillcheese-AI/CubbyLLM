"""validation/count_0181.py -- order 0181's item 0: the seven date wordings in 0168's and 0169's reads, from the logs
only (no read, no card).

For each row of the seven wordings (`WORDINGS`), in every read of the two orders: the outcome (answered, or the
refusal's reason), and where the wording was lost, read off the row's own record (`where`):
- **the table:** no everyday form reads it, so the question goes to the seat (`known`: every date form, by flag);
- **the plan:** the seat wrote no plan (``no_plan``), or a program that wants a number the question lacks;
- **the parse:** the seat read the question's "you" as a relation and the date as its subject;
- **the relation:** the seat's plan names the property, and the coverage check refuses it against the question's
  French words (``plan_does_not_cover_question``), with the relation's placement (``CB_PLACE_RELATION``) case beside;
- **the walk:** the plan covered and the walk found no fact, or two values.

0169's reads are read from the commit that holds them (``SOURCES``), with ``git show``; each source's sha256 is in the
log. Nothing here asks the network or the card.

    python validation/count_0181.py --out validation/logs/count_0181_<date>.json

Wired: TOOL (a measurement; nothing in cubbyllm/ imports it).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib
import json
import os
import pathlib
import re
import subprocess
import sys

__wiring__ = "TOOL"

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORDINGS = [                                          # the order's table: id, the wording's pattern, what it asks
    ("fr_dob_etait", r"^Quelle était la date de naissance d", "birth"),
    ("fr_dob_est", r"^Quelle est la date de naissance d", "birth"),
    ("fr_dod_etait", r"^Quelle était la date de décès d", "death"),
    ("fr_dod_est", r"^Quelle est la date de décès d", "death"),
    ("fr_quand_decede", r"^Quand est décédée? ", "death"),
    ("fr_dob_donnes", r"donnes-tu pour ", "birth"),
    ("en_dob_know", r"^Do you know .+'s date of birth", "birth"),
]
PROBE = ("plain", "served", "stage", "served_time", "served_subject", "served_relation", "plain_place")
SOURCES = [("0168", c, None, f"validation/logs/probe0168_2026-12-26_{c}.jsonl") for c in PROBE] + [
    (s, a, "21f78751", f"validation/logs/{s}_{a}_2026-12-27.jsonl")          # code-a/0169-precision's last commit
    for s in ("counts0169", "acc0169") for a in ("served", "served_off", "stage_agree", "stage_agree_off", "plain",
                                                 "plain_off")]
DATE_RELS = ("date of birth", "date of death")
FLAG_SETS = [{}, {"CB_EVENT_WORDINGS": "1"}, {"CB_STATEMENT_TIME": "1"}]


def wording(text: str) -> str | None:
    return next((k for k, rx, _a in WORDINGS if re.search(rx, text or "")), None)


def source(commit: str | None, path: str) -> str | None:
    """A log's text at `commit` (``git show``), or this tree's; None when it is not there."""
    if commit is None:
        p = ROOT / path
        return p.read_text(encoding="utf-8") if p.exists() else None
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def outcome(rec: dict) -> str:
    return "answered" if rec.get("verified") and rec.get("answer") is not None else rec.get("reason") or "none"


def where(rec: dict) -> str:
    """Where the row's wording was lost, read off its record (the module docstring's five places)."""
    why, ref = rec.get("reason"), rec.get("refused") if isinstance(rec.get("refused"), dict) else {}
    if outcome(rec) == "answered":
        return "answered"
    if why in ("no_plan", "plan_wants_a_number_not_in_the_question", "placement_stopped"):
        return "plan"
    if why == "plan_does_not_cover_question":
        unknown = [u.lower() for u in ref.get("unknown_relations") or []]
        return "parse" if unknown and set(unknown) <= {"you", "your"} else "relation" if not unknown else "plan"
    if why in ("retrieval_exhausted", "ambiguous_hop", "worlds_disagree"):
        return "walk"
    return "other"


def known() -> dict:
    """Every date-of-birth / date-of-death form of the everyday table, as the ask loop reads it, by flag: the table
    with every flag off, then what each flag adds or takes out; and whether each of the seven parses under it."""
    from cubbyllm.reasoning import everyday
    samples = {"fr_dob_etait": "Quelle était la date de naissance de Jessica Tandy ?",
               "fr_dob_est": "Quelle est la date de naissance de Jessica Tandy ?",
               "fr_dod_etait": "Quelle était la date de décès de Walter Burkert ?",
               "fr_dod_est": "Quelle est la date de décès de Walter Burkert ?",
               "fr_quand_decede": "Quand est décédé Ernesto Cardenal ?",
               "fr_quand_decedee": "Quand est décédée Mary Watson Whitney ?",
               "fr_dob_donnes": "Quelle date de naissance donnes-tu pour Greta Gerwig ?",
               "en_dob_know": "Do you know Blanche Sweet's date of birth?"}
    saved = {f: os.environ.pop(f, None) for s in FLAG_SETS for f in s}
    out, base = {}, None
    try:
        for env in FLAG_SETS:
            for f in saved:
                os.environ.pop(f, None)
            os.environ.update(env)
            importlib.reload(everyday)
            forms = everyday.everyday_forms()
            got = {r: {t: list(fs) for t, fs in forms.get(r, ("", {}))[1].items() if fs} for r in DATE_RELS}
            ev = everyday.EverydayForms(forms)
            parsed = {k: ev.parse(q) for k, q in samples.items()}
            key = "+".join(env) or "every flag off"
            if base is None:
                base, out[key] = got, {"forms": got, "the seven parse": parsed}
            else:
                diff = {r: {t: [f for f in fs if f not in base[r].get(t, [])] for t, fs in got[r].items()} for r in DATE_RELS}
                gone = {r: {t: [f for f in fs if f not in got[r].get(t, [])] for t, fs in base[r].items()} for r in DATE_RELS}
                out[key] = {"adds": _trim(diff), "takes out": _trim(gone), "the seven parse": parsed}
    finally:
        for f, v in saved.items():
            os.environ.pop(f, None)
            if v is not None:
                os.environ[f] = v
        importlib.reload(everyday)
    return out


def _trim(d: dict) -> dict:
    return {r: {t: fs for t, fs in by.items() if fs} for r, by in d.items() if any(by.values())}


def count() -> dict:
    tab: dict = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    lost: dict = collections.defaultdict(collections.Counter)
    rows, seen = [], []
    for read, arm, commit, path in SOURCES:
        text = source(commit, path)
        if text is None:
            continue
        seen.append({"read": read, "arm": arm, "commit": commit or "this tree", "path": path,
                     "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
        for line in text.splitlines():
            r = json.loads(line)
            k = wording(r.get("text", ""))
            if k is None:
                continue
            rec = r.get("rec") or {}
            o, w = outcome(rec), where(rec)
            tab[k][f"{read} {arm}"][o] += 1
            lost[k][w] += 1
            rows.append({"wording": k, "read": read, "arm": arm, "id": r.get("id"), "outcome": o, "where": w,
                         "plan": rec.get("plan"), "seed": rec.get("seed"),
                         "placed_relation": (rec.get("placed_relation") or {}).get("case"),
                         "unknown_relations": ((rec.get("refused") or {}) if isinstance(rec.get("refused"), dict)
                                               else {}).get("unknown_relations")})
    never = [k for k, _rx, _a in WORDINGS if k not in tab]
    return {"order": "0181", "item": 0, "sources": seen, "wordings": [list(w) for w in WORDINGS],
            "by wording and arm": {k: {a: dict(c) for a, c in v.items()} for k, v in tab.items()},
            "where lost, by wording": {k: dict(v) for k, v in lost.items()},
            "wordings in no read": never, "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    got = count()
    got["known date forms"] = known()
    pathlib.Path(a.out).write_text(json.dumps(got, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k, v in got["by wording and arm"].items():
        print(k, json.dumps(got["where lost, by wording"][k]))
    print("in no read:", got["wordings in no read"], "| rows:", len(got["rows"]), "| sources:", len(got["sources"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
