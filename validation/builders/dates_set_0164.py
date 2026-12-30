"""validation/builders/dates_set_0164.py -- order 0164's sets: the subjects whose wiki date triple the rule rejects, and
subjects whose wiki date parses, asked for that date in 0162's wordings, each a first ask (Cowork, items 0b and its
amendment, 10:45).

**The classes** (P569 and P570 only):
- `rejected_store`: a subject whose wiki P569 or P570 triple the count rejects, and which the store holds under one
  item with the property. Expected: refused, or answered from the store with a date. Truth: the store's value.
- `rejected_alone`: a rejected subject the store holds no value for under the name. Expected: refused. No truth.
- `kept_P569`, `kept_P570`: a subject whose wiki date parses, with no rejected triple, which the store holds under one
  item with the property, and whose every wiki date is the store's at the store's precision (0163's census
  `compare`: "same"; Cowork, 10:57: a kept row where the worlds disagree would be 0163's fault). Expected: answered
  right against the store's value.

**The draws:** the counts draw (10 / 5 / 10 / 10) with Code C's salt, then spent; the acceptance draw (30 / 16 / 20 /
20) with Cowork's salt. In each class, the subjects go in the salted order (`tier_set_0155.order`) and the first that
fit are taken (`worlds_set_0163.draw`: an unspent pair, the store's truth where the class has it, and a wording the
item's sex lets it take). The rows of `rejected_alone` have no item, so they take only the wordings with one form.

**The pools:** the rejected from the count's `every non-date` (`count_0164`); the kept from the wiki world as the boot
store mounts it, each subject placed in the store by name (`census_0163.Exact`) as it is reached in the salted order.

**Spent:** the pairs of every set given (`--spent`), and their subjects by name (the `rejected_alone` rows have no
item to spend by); a subject is drawn once. ``--leave-out <set>``: that set's kept rows' subjects are out (the counts
set rebuilt with its salt, 10:57: the rows already drawn stay out, while the rejected classes draw as before).

    python validation/builders/dates_set_0164.py <count.json> <out dir> --salt S [--sizes 10 5 10 10]
        [--spent <set.jsonl> ...] [--leave-out <set.jsonl>]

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

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import event_set_0162 as N  # noqa: E402
import fr_birth_set_0159 as F  # noqa: E402
import worlds_set_0163 as W  # noqa: E402
from tier_set_0155 import order, spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

PIDS = ("P569", "P570")
RELATION = {"P569": "BORN_ON", "P570": "DIED_ON"}
CLASSES = ("rejected_store", "rejected_alone", "kept_P569", "kept_P570")
ORDER = "rejected_store, rejected_alone, kept_P569, kept_P570; each a first ask"


def one_item(ex, name: str, pid: str) -> str | None:
    items = [q for q in sorted(ex.items(name)) if ex.truthy(q, int(pid[1:]))]
    return items[0] if len(items) == 1 else None


def rejected_pools(count: dict, ex) -> dict:
    """{class: [row]} of the count's non-dates on P569 and P570, each row as `W.draw` reads it."""
    out = collections.defaultdict(list)
    for b in count["every non-date"]:
        if b["pid"] in PIDS and b["store"] in ("one", "none"):
            qid = one_item(ex, b["subject"], b["pid"]) if b["store"] == "one" else None
            if b["store"] == "one" and qid is None:
                continue
            out["rejected_store" if qid else "rejected_alone"].append(
                {"pid": b["pid"], "subject": b["subject"], "qid": qid, "wiki": [b["value"]], "outcome": "rejected"})
    return out


def same(ex, qid: str, pid: str, wiki: list) -> bool:
    """Every wiki date is the store's at the store's precision (0163's census reading)."""
    from census_0163 import compare, store_values
    sv = store_values(ex, qid, int(pid[1:]), "time")
    return bool(sv) and all(compare(v, sv) == "same" for v in wiki)


def kept_pool(triples, pid: str, bad: set, ex, salt: str, cls: str):
    """The subjects of `pid`'s relation whose wiki values all parse and are the store's, in the salted order, placed
    as they are reached."""
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    from cubbyllm.worlds.wikikg import decamel
    by = collections.defaultdict(list)
    for s, r, o in triples:
        if r == RELATION[pid]:
            by[decamel(s)].append(o)
    for name in sorted(by, key=lambda n: order(salt, cls, n)):
        if name in bad or not all(as_date(v) is not None for v in by[name]):
            continue
        qid = one_item(ex, name, pid)
        if qid and same(ex, qid, pid, by[name]):
            yield {"pid": pid, "subject": name, "qid": qid, "wiki": sorted(set(by[name])), "outcome": "kept"}


def build(st, ex, count: dict, triples, salt: str, spent: set, used: set, sizes=(10, 5, 10, 10),
          out_kept: set = frozenset()) -> list:
    pools = rejected_pools(count, ex)
    bad = {b["subject"] for b in count["every non-date"]} | set(out_kept)
    words = W.WORDINGS.__getitem__
    rows = []
    for cls, n in zip(CLASSES[:2], sizes[:2]):
        rows += W.draw(st, pools[cls], cls, n, salt, spent, used, words, cls == "rejected_store")
    for cls, n in zip(CLASSES[2:], sizes[2:]):
        pid = cls.split("_")[1]
        rows += W.draw(st, kept_pool(triples, pid, bad, ex, salt, cls), cls, n, salt, spent, used, words, True, ordered=True)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("count")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="*", default=[])
    ap.add_argument("--leave-out", default=None, help="a set whose kept rows' subjects stay out")
    ap.add_argument("--sizes", nargs=4, type=int, default=[10, 5, 10, 10], help="rejected_store, rejected_alone, kept a property")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from census_0163 import Exact
    from cubbyllm.worlds.wikikg import TRIPLETS, hygiene, load_triples
    count = json.load(open(a.count, encoding="utf-8"))
    triples, _ = hygiene(load_triples(TRIPLETS))
    spent = spent_pairs(a.spent)
    used = {q.get("subj") for p in a.spent for q in map(json.loads, open(p, encoding="utf-8")) if q.get("subj")}
    out_kept = {q["subj"] for q in map(json.loads, open(a.leave_out, encoding="utf-8"))
                if q["cls"].startswith("kept_")} if a.leave_out else set()
    st = F.L.Store()
    rows = build(st, Exact(st), count, triples, a.salt, spent, used, tuple(a.sizes), out_kept)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"order": "0164", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "set_sha256": sha,
            "count_sha256": hashlib.sha256(pathlib.Path(a.count).read_bytes()).hexdigest(),
            "spent": [N.name_of(x) for x in a.spent], "spent_pairs": len(spent), "spent_subjects": len(used),
            "left_out": N.name_of(a.leave_out) if a.leave_out else None, "left_out_kept": len(out_kept),
            "sizes": a.sizes, "classes": dict(collections.Counter(r["cls"] for r in rows)),
            "wordings": dict(collections.Counter(r["wording_class"] for r in rows)), "row_order": ORDER}
    (pathlib.Path(a.out) / "set.meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "questions", meta["classes"], p, "sha256", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
