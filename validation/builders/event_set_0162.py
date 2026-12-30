"""Order 0162: the set (Cowork, 2026-12-25 21:46 and 22:37), from the store only, built once after the freeze with
Cowork's salt and the 8 unseen wordings Cowork writes then; and `--dev`, the counts set on spent people (22:37).

- **People under the one-item rule**, as 0160's (`fr_birth_set_0159.draw`); a person is asked once; every spent pair
  is left out (`--spent`).
- **The row order is the read order, and part of the pinned set:**

  | block | classes | rows |
  |---|---|---|
  | first ask (`block` "first": the bench undoes the store to its boot mark before each row) | the six noun classes | 10 each |
  | 0160's classes, in 0160's order | "What is the birthplace of X?", "What is X's birthplace?"; the seven `f_*` forms; the kill class; the two controls | 20 each; 15 each; 10 forms x 3; 20 each |
  | later ask (`block` "later", no undo: the store holds the properties by then) | the six noun classes | 20 each |
  | unseen | Cowork's wordings (`--unseen`) | 10 each |

  The six noun classes: "What is X's birthday?", "When is X's birthday?", "What is X's date of birth?" (P569),
  "What is X's place of birth?" (P19), "What is X's date of death?" (P570), "What is X's place of death?" (P20).
- **`--dev <set.jsonl>`:** the counts set, on that set's people only, nothing left out as spent: first ask (6 x 10),
  the kill class (30), then later ask (6 x 20). Its people are spent from then on: it goes into the set's `--spent`.
- Beside the set, `set.meta.json`: the salt, the wordings' hash, the spent sets by name, the classes, the row order,
  what the undo keeps (`KEPT`).

    python -I validation/builders/event_set_0162.py <entities_all.jsonl> <out dir> --salt <salt> --spent <sets>
        [--unseen <wordings.json>] [--dev <set.jsonl>]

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
import fr_birth_set_0159 as F  # noqa: E402

__wiring__ = "STANDALONE"

KEPT = ("Mark.undo() puts back what the brain holds in memory, to its state at the mark (after boot, before the first "
        "row); it leaves what is on disk: the source's disk response cache stays across rows, so a first ask's "
        "source answers may come from it; the history file; the source's links and choices, which a boot reads "
        "from disk again. The row order is part of the pinned set.")
NOUNS = {   # the six noun classes: (pid, wording)
    "birthday_what": (569, "What is {S}'s birthday?"),
    "birthday_when": (569, "When is {S}'s birthday?"),
    "dob_poss": (569, "What is {S}'s date of birth?"),
    "pob_poss": (19, "What is {S}'s place of birth?"),
    "dod_poss": (570, "What is {S}'s date of death?"),
    "pod_poss": (20, "What is {S}'s place of death?"),
}
FIRST = {f"first_{c}": (10, pid, "en", E.A(w)) for c, (pid, w) in NOUNS.items()}
LATER = {f"later_{c}": (20, pid, "en", E.A(w)) for c, (pid, w) in NOUNS.items()}
OLD = {c: v for c, v in E.CLASSES.items() if c.startswith(("birthplace_", "f_", "kill_", "ctl_"))}   # ruling 3, 23:13
KILL = {c: v for c, v in OLD.items() if c.startswith("kill_")}
ORDER = "first ask, 0160's classes in 0160's order, later ask, unseen"
DEV_ORDER = "first ask, the kill class, later ask"


def block(classes: dict, st, people: dict, salt: str, spent: set, used: set, name: str | None) -> list:
    rows = []
    for cls, (n, pid, lang, asks) in classes.items():
        draw = E.draw_kill if cls.startswith("kill_") else F.draw
        got = draw(st, people[lang], cls, n, pid, lang, asks, salt, spent, used)
        for r in got:
            if name:
                r["block"] = name
        rows += got
    return rows


def build(st, people: dict, salt: str, spent: set, patterns: list) -> list:
    used: set = set()
    rows = block(FIRST, st, people, salt, spent, used, "first")
    rows += block(OLD, st, people, salt, spent, used, None)
    rows += block(LATER, st, people, salt, spent, used, "later")
    return rows + F.unseen(st, people, patterns, salt, spent, used)


def build_dev(st, pool: list, salt: str) -> list:
    """The counts set: `pool` ([(qid, English label)]) the spent people; nothing left out as spent."""
    used: set = set()
    people = {"en": pool}
    return block(FIRST, st, people, salt, set(), used, "first") + block(KILL, st, people, salt, set(), used, None) + \
        block(LATER, st, people, salt, set(), used, "later")


def dev_pool(st, path: str) -> list:
    qids = sorted({json.loads(x)["qid"] for x in open(path, encoding="utf-8") if x.strip()})
    return [(q, st.label(q, "en")) for q in qids]


def name_of(path: str) -> str:
    """A set by its last three parts (`event_0160/acceptance/set.jsonl`): no drive in the meta."""
    return "/".join(pathlib.Path(path).parts[-3:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", default=[], help="the spent sets: their pairs are out")
    ap.add_argument("--unseen", default=None, help="Cowork's unseen wordings (fr_birth_set_0159.read_unseen)")
    ap.add_argument("--dev", default=None, help="the counts set, on this set's people only")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    from tier_set_0155 import humans, spent_pairs
    import loop_wrongs_0150 as L
    st = L.Store()
    if a.dev:
        rows, spent = build_dev(st, dev_pool(st, a.dev), a.salt), set()
    else:
        if not a.spent:
            raise SystemExit("the set needs --spent")
        patterns = F.read_unseen(a.unseen) if a.unseen else []
        spent, people = spent_pairs(a.spent), humans(a.src_all)
        print({k: len(v) for k, v in people.items()}, "people;", len(spent), "spent pairs", flush=True)
        rows = build(st, people, a.salt, spent, patterns)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"order": "0162", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "set_sha256": sha,
            "unseen_sha256": hashlib.sha256(pathlib.Path(a.unseen).read_bytes()).hexdigest() if a.unseen else None,
            "dev": name_of(a.dev) if a.dev else None, "spent": [name_of(x) for x in a.spent],
            "spent_pairs": len(spent), "classes": dict(collections.Counter(r["cls"] for r in rows)),
            "row_order": DEV_ORDER if a.dev else ORDER, "undo": "validation/reset_0162.py Mark (bench_0162.FirstAsk)",
            "kept": KEPT}
    (pathlib.Path(a.out) / "set.meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "questions", meta["classes"], p, "sha256", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
