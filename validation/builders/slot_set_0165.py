"""validation/builders/slot_set_0165.py -- order 0165's set (Cowork, 2026-12-26 16:18): the store's one-item,
one-best-value subjects, asked in each of the failing wordings, 5 subjects a wording, each a first ask.

**The wordings** (`WORDINGS`) are the 14 templates of the 69 slot rows of item 0, read off their bench rows: the
order's item 0 lists them. A French template that agrees with the sex has its feminine form, and a row takes it only
where the store states the item's sex (`worlds_set_0163.ask`).

**The pool** is 0163's corrected census (`census_0163b`): its rows whose worlds are the same (``outcome`` "same"),
on the wording's property. In the salted order (`tier_set_0155.order`, keyed by the wording), the first subjects
that fit are taken (`worlds_set_0163.draw`): an unspent pair, a name that names that item alone in the store with one
best value there (`loop_wrongs_0150.a_fits`; the row's truth, a place's with its containers' names), and a form the
item's sex lets it take.

**Spent:** the pairs of every set given (`--spent`; by default every ``set.jsonl`` under
``$CUBBY_DATASETS/benches``) are out, and so is every subject they name (Cowork: "leaving out every subject of a spent
set"). A subject is drawn once.

    python validation/builders/slot_set_0165.py <census.rows.jsonl> <out dir> --salt S [--per 5] [--spent <set.jsonl> ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import pathlib
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import event_set_0162 as N  # noqa: E402
import worlds_set_0163 as W  # noqa: E402
from tier_set_0155 import spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

WORDINGS = {   # class -> (property, language, {form: template}); item 0's 14, in its order
    "en_dod_is": ("P570", "en", {"*": "What is {S}'s date of death?"}),
    "en_dod_was": ("P570", "en", {"*": "What was {S}'s date of death?"}),
    "en_pass_away": ("P20", "en", {"*": "Where did {S} pass away?"}),
    "en_dob_know": ("P569", "en", {"*": "Do you know {S}'s date of birth?"}),
    "fr_dob_etait": ("P569", "fr", {"*": "Quelle était la date de naissance de {S} ?"}),
    "fr_dod_etait": ("P570", "fr", {"*": "Quelle était la date de décès de {S} ?"}),
    "fr_pob_etait": ("P19", "fr", {"*": "Quel était le lieu de naissance de {S} ?"}),
    "fr_pod_etait": ("P20", "fr", {"*": "Quel était le lieu de décès de {S} ?"}),
    "fr_quand_decede": ("P570", "fr", {"m": "Quand est décédé {S} ?", "f": "Quand est décédée {S} ?"}),
    "fr_dod_est": ("P570", "fr", {"*": "Quelle est la date de décès de {S} ?"}),
    "fr_dob_donnes": ("P569", "fr", {"*": "Quelle date de naissance donnes-tu pour {S} ?"}),
    "fr_ville": ("P19", "fr", {"m": "Dans quelle ville est né {S} ?", "f": "Dans quelle ville est née {S} ?"}),
    "fr_estceque": ("P19", "fr", {"m": "Où est-ce que {S} est né ?", "f": "Où est-ce que {S} est née ?"}),
    "fr_inv": ("P19", "fr", {"m": "Où {S} est-il né ?", "f": "Où {S} est-elle née ?"}),
}
ORDER = "the wordings in item 0's order, 5 rows each; each a first ask"


def build(st, census: list, salt: str, spent: set, used: set, per: int = 5) -> list:
    """`per` rows a wording, from the census's same rows on its property; `used` (the spent sets' subjects) grows."""
    same = collections.defaultdict(list)
    for r in census:
        if r.get("outcome") == "same":
            same[r["pid"]].append(r)
    rows = []
    for cls, (pid, lang, asks) in WORDINGS.items():
        rows += W.draw(st, same[pid], cls, per, salt, spent, used, lambda p, w=(cls, lang, asks): [w], True)
    return rows


def spent_sets(paths: list) -> list:
    if paths:
        return paths
    from cubbyllm.local_paths import value
    root = value("CUBBY_DATASETS")
    return sorted(glob.glob(os.path.join(root, "benches", "**", "set.jsonl"), recursive=True)) if root else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("census")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--per", type=int, default=5)
    ap.add_argument("--spent", nargs="*", default=[], help="default: every set.jsonl under $CUBBY_DATASETS/benches")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    spent_paths = spent_sets(a.spent)
    if not spent_paths:
        raise SystemExit("no spent sets found: give --spent, or set CUBBY_DATASETS")
    census = [json.loads(x) for x in open(a.census, encoding="utf-8")]
    spent = spent_pairs(spent_paths)
    used = {q.get("subj") for p in spent_paths for q in map(json.loads, open(p, encoding="utf-8")) if q.get("subj")}
    n_used = len(used)
    st = W.F.L.Store()
    rows = build(st, census, a.salt, spent, used, a.per)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"order": "0165", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "set_sha256": sha,
            "census_sha256": hashlib.sha256(pathlib.Path(a.census).read_bytes()).hexdigest(),
            "spent": [N.name_of(x) for x in spent_paths], "spent_pairs": len(spent), "spent_subjects": n_used,
            "per": a.per, "classes": dict(collections.Counter(r["cls"] for r in rows)), "row_order": ORDER}
    (pathlib.Path(a.out) / "set.meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "questions", meta["classes"], p, "sha256", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
