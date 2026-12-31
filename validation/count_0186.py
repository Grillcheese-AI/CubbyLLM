"""validation/count_0186.py -- order 0186, item 0: the count from the committed read logs only (no read, no card).

Over every committed read log of the served, stage and plain arms of orders 0160 to 0189 (`*.jsonl` under
`validation/logs`, the `.booted` copies left out), each row is matched to its set row by its id and its question
(the sets: `$CUBBY_DATA_ROOT/datasets/benches/*/**/set.jsonl` and `validation/sets_0181/*.local.jsonl`), then:

- **the seed against the subject**, both folded (`fold`: NFKD, combining marks dropped, casefold, every run of
  characters that aren't letters or digits made one space, trimmed): `whole` when equal; `cut` when the seed's words
  are a shorter run inside the subject's; `longer` when the subject's words are a run inside the seed's; `other`
  otherwise; `no_seed` when the record has none. `subj_in_text` says whether the folded subject is a run of the
  folded question (a set may ask with another form of the name);
- **certified** when the record says `verified` with an answer;
- **the store's value or not**, from the frozen score file beside the log (`<log>.score*.json`, the row's `outcome`
  and its per-value `at`: "changed" or "wrong" isn't the store's), else by matching the answer, folded, to the set
  row's `held` and `truth` values (a date by its ISO day). The method is written on each row. Nothing is re-scored;
- **for a certified value that isn't the store's, which item it was fetched for:** `id_read.qid` against the row's
  qid where the record has it; else the name the fetched fact gives after its plan's relation ("... is the date of
  death of <name>") against the subject (the same name, folded, with
  one item of that name in the store, is the row's item; another name can't say which item); else what it lacks;
- **the kind of the name** (`kind_of`): a comma, a hyphen, two or more initials, one initial, a plain name of two
  words, or other, first that applies, with the wording and language, for the cuts by kind.

    python validation/count_0186.py --out validation/logs/count0186_item0_<date>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubbyllm.local_paths import value  # noqa: E402

__wiring__ = "STANDALONE"

ARMS = ("plain", "stage", "served")
ORDERS = range(160, 190)


def fold(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def _run_in(short: list, long: list) -> bool:
    n = len(short)
    return 0 < n < len(long) and any(long[i:i + n] == short for i in range(len(long) - n + 1))


def seed_class(seed, subj) -> str:
    if not seed:
        return "no_seed"
    a, b = fold(seed).split(), fold(subj).split()
    return "whole" if a == b else "cut" if _run_in(a, b) else "longer" if _run_in(b, a) else "other"


def kind_of(subj: str) -> str:
    toks = str(subj or "").split()
    initials = sum(len(re.findall(r"[A-Za-z]\.", t)) for t in toks if re.fullmatch(r"(?:[A-Za-z]\.)+", t))
    if "," in subj:
        return "comma"
    if re.search(r"\w-\w", subj):
        return "hyphen"
    if initials >= 2:
        return "initials"
    if initials == 1:
        return "initial"
    if len(toks) == 2 and all(re.fullmatch(r"[^\W\d_]+", t) for t in toks):
        return "plain2"
    return "other"


def logs() -> list[str]:
    out = subprocess.run(["git", "ls-files", "validation/logs"], capture_output=True, text=True, cwd=ROOT).stdout.split()
    return sorted(p for p in out if p.endswith(".jsonl") and ".booted" not in p and any(a in p for a in ARMS)
                  and any(f"0{n}" in pathlib.Path(p).name for n in ORDERS))


def order_of(name: str) -> str:
    m = re.search(r"0(1[6-8]\d)", name)
    return f"0{m.group(1)}" if m else "?"


def arm_of(name: str) -> str:
    stem = re.sub(r"_?\d{4}-\d\d-\d\d", "", name.split(".")[0])     # the arm sits before or after the date
    arm = next(a for a in ARMS if a in stem)
    return ("reg_" if stem.startswith("reg") else "") + arm + ("_off" if "off" in stem else "")


def sets() -> dict:
    """(id, folded question) -> the set rows with it, from every set on disk."""
    files = sorted((pathlib.Path(value("CUBBY_DATA_ROOT")) / "datasets" / "benches").rglob("set.jsonl"))
    files += sorted((ROOT / "validation" / "sets_0181").glob("*.local.jsonl"))
    idx = collections.defaultdict(list)
    for p in files:
        for line in p.open(encoding="utf-8"):
            if line.strip():
                q = json.loads(line)
                if q.get("text"):
                    idx[(q.get("id"), fold(q["text"]))].append(q)
    return idx


def scores(log: str) -> dict:
    p = ROOT / log
    for s in sorted(p.parent.glob(p.stem + ".score*.json")):
        d = json.loads(s.read_text(encoding="utf-8"))
        if isinstance(d.get("rows"), dict):
            return d["rows"]
    return {}


def _values(x) -> set:
    if isinstance(x, dict):
        return set().union(*(_values(v) for v in x.values())) if x else set()
    if isinstance(x, list):
        return set().union(*(_values(v) for v in x)) if x else set()
    return {fold(x)} if x not in (None, "") else set()


def is_store(answer, q: dict) -> bool | None:
    held = _values(q.get("held")) | _values(q.get("truth"))
    if not held:
        return None
    a = fold(answer)
    day = re.match(r"\d{3,4} \d\d \d\d", a)
    return a in held or bool(day and day.group(0) in held)


def not_store(srow: dict | None, answer, q: dict) -> tuple:
    """(not the store's value: True / False / None, the method, the frozen outcome)."""
    if srow:
        out = str(srow.get("outcome", ""))
        at = [str(x) for x in srow.get("at") or []]
        bad = any(w in out for w in ("changed", "wrong")) or any(x in ("changed", "wrong") for x in at)
        return bad, "frozen score", out
    s = is_store(answer, q)
    return (None if s is None else not s), "matched to the set", None


def fetched_for(rec: dict, q: dict) -> tuple:
    """(same / another / can't tell, what in the record tells it)."""
    idr = rec.get("id_read") or {}
    if idr.get("qid"):
        return ("same" if idr["qid"] == q.get("qid") else "another"), "id_read.qid"
    rels = [str(x) for x in rec.get("plan") or [] if x]          # "<value> is the <relation> of <name>"
    names = {fold(str(f[0]).split(f"{rel} of ", 1)[1]) for f in rec.get("fetched") or []
             if isinstance(f, (list, tuple)) and f for rel in rels if f"{rel} of " in str(f[0])}
    if not names:
        return "can't tell", "no id_read, no fetched fact naming an item"
    if names == {fold(q.get("subj"))}:
        return ("same" if q.get("namesakes", 1) == 1 else "can't tell"), "the fetched fact's name (no id_read)"
    return "can't tell", "the fetched fact names another name (no id_read): no item id"


def count() -> dict:
    idx, read = sets(), logs()
    by = collections.defaultdict(collections.Counter)
    kinds = collections.defaultdict(collections.Counter)
    cut_rows, off_store, unmatched = [], [], collections.Counter()
    for log in read:
        name = pathlib.Path(log).name
        o, arm, sc = order_of(name), arm_of(name), scores(log)
        for line in (ROOT / log).open(encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            rec = r.get("rec") or {}
            if "seed" not in rec:
                by[(o, arm)]["not an ask"] += 1
                continue
            qs = idx.get((r.get("id"), fold(r.get("text"))), [])
            subjs = {q.get("subj") for q in qs}
            if len(subjs) != 1 or None in subjs:
                why = "no set row" if not qs else "no subject (a talk or self row)" if subjs == {None} else "rows disagree"
                unmatched[why] += 1
                by[(o, arm)][why] += 1
                continue
            q = qs[0]
            cls = seed_class(rec.get("seed"), q["subj"])
            cert = bool(rec.get("verified")) and rec.get("answer") not in (None, "")
            kind, wording = kind_of(q["subj"]), q.get("wording_class") or q.get("cls") or q.get("kind")
            c = by[(o, arm)]
            c["rows"] += 1
            c[cls] += 1
            c[f"{cls} certified"] += cert
            c["subject written otherwise"] += fold(q["subj"]) not in fold(r.get("text"))
            kinds[(kind, q.get("lang"), wording)]["rows"] += 1
            kinds[(kind, q.get("lang"), wording)][cls] += 1
            bad, method, outcome = not_store(sc.get(r.get("id")), rec.get("answer"), q) if cert else (None, None, None)
            base = {"log": name, "order": o, "arm": arm, "id": r.get("id"), "wording": wording, "lang": q.get("lang"),
                    "kind": kind, "seed": rec.get("seed"), "subj": q["subj"], "class": cls, "certified": cert}
            if cls in ("cut", "longer", "other"):
                cut_rows.append({**base, "answer": rec.get("answer") if cert else None,
                                 "store": sorted(_values(q.get("held")) | _values(q.get("truth")))[:4] if cert else None,
                                 "not_store": bad, "method": method, "outcome": outcome, "reason": rec.get("reason")})
            if cert and bad:
                about, told = fetched_for(rec, q)
                c[f"certified, not the store's: {about}"] += 1
                off_store.append({**base, "answer": rec.get("answer"), "method": method, "outcome": outcome,
                                  "about": about, "told_by": told})
    return {"logs": read, "fold": fold.__doc__ or "see the module's note",
            "by_order_arm": {f"{o} {a}": dict(v) for (o, a), v in sorted(by.items())},
            "kinds": {" | ".join(map(str, k)): dict(v) for k, v in sorted(kinds.items())},
            "seed_not_subject": cut_rows, "certified_not_store": off_store, "unmatched": dict(unmatched)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="the output stem: <out>.json is written")
    a = ap.parse_args(argv)
    res = count()
    pathlib.Path(a.out + ".json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(res["logs"]), "logs;", sum(v.get("rows", 0) for v in res["by_order_arm"].values()), "asks matched;",
          res["unmatched"], "unmatched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
