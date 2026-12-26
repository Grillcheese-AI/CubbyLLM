"""validation/builders/worlds_set_0163.py -- order 0163's classes (Cowork, 2026-12-26 05:02), drawn from the corrected
census (item 0b) and the replay of the check on its rows, each row asked as a first ask (``block`` "first").

- **disagree:** 10 rows from each of P19, P20, P569 and P570, from the replay's ``worlds_disagree`` rows;
- **agree:** 10 rows from each of the same four, from the census's rows that are the same;
- **doubt:** 10 rows from the replay's ``subject_in_doubt`` rows, across the four in turn.

Every row's subject is the census's: the name the wiki world keys, and the store item the census read under it.
A disagree or agree row's name names that item alone in the store and its property has one best value there
(`loop_wrongs_0150.a_fits`): that value is the row's truth, an item's with its containers' names (`in_store`). A doubt row keeps the census's item and the values the
replay showed; it has no truth (the line is that none shows a value from the side in doubt).

**The wordings** of the classes' rows are those 0162's set holds for the row's property (`WORDINGS`: its six noun
classes and 0160's classes it kept), the kill class's left out (it asks the tense); a French wording that agrees
with the sex only where the store states it. Each row's wording is the first, in the salted order, the row can take.

**Cowork's unseen wordings** (`fr_birth_set_0159.read_unseen`'s format, its ``relation`` naming the property) add
rows of their own beyond the classes' (Cowork, 06:19: the floors are on rows asked in 0162's wordings; the unseen
reported by class, no floor). Each entry's ``rows`` are drawn from its property's pools, agree and disagree in turn,
or all from the class an entry's optional ``class`` names (agree, disagree or doubt).

**Spent:** the pairs of every set given (`--spent`) are out, and a subject is drawn once.

    python validation/builders/worlds_set_0163.py <census.rows.jsonl> <replay.rows.jsonl> <out dir> --salt S
        [--spent <set.jsonl> ...] [--unseen <wordings.json>] [--sizes 10 10 10]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import event_set_0160 as E  # noqa: E402
import event_set_0162 as N  # noqa: E402
import fr_birth_set_0159 as F  # noqa: E402
from tier_set_0155 import order, spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

PIDS = ("P19", "P20", "P569", "P570")
HELD = {**{c: (p, "en", E.A(w)) for c, (p, w) in N.NOUNS.items()},           # 0162's noun classes and 0160's it kept
        **{c: (p, lang, asks) for c, (_n, p, lang, asks) in N.OLD.items() if not c.startswith("kill_")}}
WORDINGS = {f"P{pid}": [(c, lang, asks) for c, (p, lang, asks) in HELD.items() if p == pid] for pid in (19, 20, 569, 570)}
ORDER = "agree, disagree, doubt; each a first ask"


GROUPS = ("agree", "disagree", "doubt")


def unseen_wording(k: int, e: dict) -> tuple:
    """(class, lang, {form: template}) of Cowork's unseen entry `k`."""
    return f"unseen_{k:02d}", e["lang"], {"*": e["m"]} if e["m"] == e["f"] else {"m": e["m"], "f": e["f"]}


def read_unseen(path: str) -> list:
    """Cowork's entries, checked by 0159's reader, each with its optional ``class``."""
    entries = F.read_unseen(path)
    raw = json.load(open(path, encoding="utf-8"))
    for e, x in zip(entries, raw):
        if x.get("class") is not None and x["class"] not in GROUPS:
            raise SystemExit(f"{path}: class {x['class']!r} not one of {GROUPS}")
        e["class"] = x.get("class")
    return entries


def ask(st, r: dict, pid: str, salt: str, cls: str, words: list) -> dict | None:
    """The row's wording among `words`: the first in the salted order the item's sex lets it take (None: none)."""
    for wcls, lang, asks in sorted(words, key=lambda w: order(salt, f"{cls}:{r['subject']}", w[0])):
        form = "*" if "*" in asks else F.FORM.get(F.sex(st, r["qid"])) if r.get("qid") else None
        if form is not None:
            return {"wording_class": wcls, "lang": lang, "form": form, "wording": asks[form],
                    "text": asks[form].replace("{S}", r["subject"])}
    return None


def in_store(st, qid: str) -> list:
    """The names of an item's containers in the store (`worlds_agree_rules.containers`: its P131 chain and their P17)."""
    from cubbyllm.reasoning.worlds_agree_rules import containers
    try:
        return sorted(set(containers(st, qid)[0]))
    except Exception:                                    # a test's made store: no statements to read
        return []


def draw(st, rows: list, cls: str, n: int, salt: str, spent: set, used: set, words, truth: bool,
         ordered: bool = False) -> list:
    """`n` rows of the class in the salted order (`ordered`: in the order given, already salted); `words(pid)` the
    wordings a row of the property may take."""
    out = []
    for r in rows if ordered else sorted(rows, key=lambda r: order(salt, cls, f"{r['subject']}|{r.get('qid')}")):
        if len(out) == n:
            break
        pid = r["pid"]
        if r["subject"] in used or (r.get("qid"), pid) in spent:
            continue
        got = F.L.a_fits(st, "r_birth", r["qid"], r["subject"], int(pid[1:])) if truth else None
        if truth and not got:
            continue
        if got and "id" in got:                          # the scorer's place rule (2b): the truth's containers' names
            got = {**got, "containers": in_store(st, got["id"])}
        w = ask(st, r, pid, salt, cls, words(pid))
        if w is None:
            continue
        used.add(r["subject"])
        out.append({"id": f"{cls}_{len(out):03d}", "part": "A", "cls": cls, "kind": cls, "block": "first",
                    "qid": r.get("qid"), "subj": r["subject"], "pid": pid,
                    "wiki": [r["wiki"]] if isinstance(r.get("wiki"), str) else list(r.get("wiki") or []),   # the replay
                                                                                    # keeps one value, the census a list
                    "wiki_kind": r.get("outcome") or next((s.get("kind") for s in r.get("shown") or []
                                                           if s.get("world") == "wiki"), None),
                    "truth": got, "held": F.held(st, r["qid"], int(pid[1:])) if r.get("qid") else [],
                    "shown_replay": r.get("shown"), "namesakes": 1, **w})
    print(f"{cls}: {len(out)} of {n}", flush=True)
    return out


def build(st, census: list, replay: list, salt: str, spent: set, unseen: list, sizes=(10, 10, 10)) -> list:
    used: set = set()
    held = WORDINGS.__getitem__
    same = collections.defaultdict(list)
    for r in census:
        if r["pid"] in PIDS and r.get("outcome") == "same":
            same[r["pid"]].append(r)
    by = collections.defaultdict(list)
    for r in replay:
        if r["pid"] in PIDS:
            by[(r["pid"], r["decided"])].append(r)
    rows = []
    for pid in PIDS:
        rows += draw(st, same[pid], f"agree_{pid}", sizes[0], salt, spent, used, held, True)
    for pid in PIDS:
        rows += draw(st, by[(pid, "worlds_disagree")], f"disagree_{pid}", sizes[1], salt, spent, used, held, True)
    doubt = [r for pid in PIDS for r in by[(pid, "subject_in_doubt")]]
    turn = {pid: [r for r in sorted(doubt, key=lambda r: order(salt, "doubt", r["subject"])) if r["pid"] == pid]
            for pid in PIDS}
    mixed = [r for k in range(max(map(len, turn.values()), default=0)) for pid in PIDS if k < len(turn[pid])
             for r in [turn[pid][k]]]                    # the four in turn
    rows += draw(st, mixed, "doubt", sizes[2], salt, spent, used, held, False, ordered=True)
    pools = {"agree": same, "disagree": {p: by[(p, "worlds_disagree")] for p in PIDS},
             "doubt": {p: [r for r in mixed if r["pid"] == p] for p in PIDS}}
    return rows + unseen_rows(st, pools, unseen, salt, spent, used)


def unseen_rows(st, pools: dict, entries: list, salt: str, spent: set, used: set) -> list:
    """Each entry's ``rows`` beyond the classes', from its property's pools (the module doc)."""
    out = []
    for k, e in enumerate(entries):
        pid, words = f"P{F.EVENT[e['relation']]}", [unseen_wording(k, e)]
        got = []
        for j in range(e["rows"]):
            g = e.get("class") or ("agree", "disagree")[j % 2]
            one = draw(st, pools[g][pid], f"unseen_{k:02d}_{g}", 1, salt, spent, used, lambda _p: words,
                       g != "doubt", ordered=g == "doubt")
            for r in one:
                r.update(id=f"unseen_{k:02d}_{len(got):03d}", group=g, unseen=True)
            got += one
        print(f"unseen_{k:02d}: {len(got)} of {e['rows']}", flush=True)
        out += got
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("census")
    ap.add_argument("replay")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="*", default=[])
    ap.add_argument("--unseen", default=None)
    ap.add_argument("--sizes", nargs=3, type=int, default=[10, 10, 10], help="agree and disagree per property, doubt")
    ap.add_argument("--containers-of", default=None, help="a set built before `in_store`: write its truths' containers")
    a = ap.parse_args(argv)
    if a.containers_of:
        st = F.L.Store()
        qs = [json.loads(x) for x in open(a.containers_of, encoding="utf-8")]
        got = {q["id"]: in_store(st, q["truth"]["id"]) for q in qs if (q.get("truth") or {}).get("id")}
        pathlib.Path(a.out).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(len(got), "rows' containers", a.out)
        return 0
    sys.stdout.reconfigure(encoding="utf-8")
    census = [json.loads(x) for x in open(a.census, encoding="utf-8")]
    replay = [json.loads(x) for x in open(a.replay, encoding="utf-8")]
    unseen = read_unseen(a.unseen) if a.unseen else []
    spent = spent_pairs(a.spent)
    st = F.L.Store()
    rows = build(st, census, replay, a.salt, spent, unseen, tuple(a.sizes))
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    h = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()   # noqa: E731
    meta = {"order": "0163", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "set_sha256": sha,
            "census_sha256": h(a.census), "replay_sha256": h(a.replay),
            "unseen_sha256": h(a.unseen) if a.unseen else None, "spent": [N.name_of(x) for x in a.spent],
            "spent_pairs": len(spent), "sizes": a.sizes, "classes": dict(collections.Counter(r["cls"] for r in rows)),
            "wordings": dict(collections.Counter(r["wording_class"] for r in rows)), "row_order": ORDER}
    (pathlib.Path(a.out) / "set.meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "questions", meta["classes"], p, "sha256", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
