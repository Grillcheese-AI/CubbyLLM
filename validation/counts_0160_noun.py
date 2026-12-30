"""validation/counts_0160_noun.py -- order 0160, Cowork's 13:09 fix and 13:10 count, offline: the noun rule as built
(`020e5144`, read from git) against the fix (the table's names split into nouns and verbs; a verb after "'s" asks the
present), with `CB_EVENT_WORDINGS=1`, on every question of:

- the 2,040 noun questions of item 1b (`counts_0160_2026-12-25.json`), each with its relation ("nothing should move");
- 0159's 320 and 0155's 206, the regression's two flag-on reads ("if any question differs, read those two again");
- the 150 development rows; and the nine sets with the probe (the 2,816 and the 40).

The last four with each of the event relations of `FORMS`, since the fact the check reads is not known offline. A
question differs when `noun()` answers otherwise, or when `contracted()` (new) holds.

    python validation/counts_0160_noun.py --out validation/logs/counts_0160_noun_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import subprocess
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape_counts_0159 as S  # noqa: E402

__wiring__ = "STANDALONE"

BUILT = "020e5144"
LOGS = pathlib.Path(__file__).resolve().parent / "logs"
SETS = {"the 320": "fr_0159/acceptance/set.jsonl", "the 206": "tier_0155/acceptance/set.jsonl",
        "the 150": "event_0160/dev/set.jsonl"}


def built():
    """`event_wordings` as built at `BUILT`, as a module of the package (its relative imports resolve)."""
    src = subprocess.run(["git", "show", f"{BUILT}:cubbyllm/reasoning/event_wordings.py"], capture_output=True,
                         check=True, cwd=pathlib.Path(__file__).resolve().parents[1]).stdout.decode("utf-8")
    mod = types.ModuleType("cubbyllm.reasoning._event_wordings_built")
    mod.__package__ = "cubbyllm.reasoning"
    exec(compile(src, f"{BUILT}:event_wordings.py", "exec"), mod.__dict__)
    return mod


def questions() -> dict:
    """group -> [(id, text, [relations])]."""
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning.question_forms import FORMS
    events = sorted(r for r, (kind, _f) in FORMS.items() if kind == "event")
    b = json.load(open(LOGS / "counts_0160_2026-12-25.json", encoding="utf-8"))["b. the shapes"]["rows"]
    out = {"the 2,040 (1b)": [(f"{r['set']}:{r['id']}", r["text"], [r["rel"]]) for r in b]}
    bench = expand("$CUBBY_DATASETS/benches")
    for g, path in SETS.items():
        out[g] = [(q["id"], q["text"], events) for q in map(json.loads, open(os.path.join(bench, path), encoding="utf-8"))]
    out["the nine sets and the probe"] = [(f"{s}:{q['id']}", q["text"], events) for s in S.READS
                                          for q in S.rows(os.path.join(bench, s))]
    out["the nine sets and the probe"] += [(f"probe:{q['id']}", q["text"], events) for q in
                                           S.rows(os.path.join(bench, "fr_0159/probe_noun/set.jsonl"))]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.reasoning import event_wordings as new
    old = built()
    out = {}
    with S.flags({}):
        os.environ["CB_EVENT_WORDINGS"] = "1"
        for g, qs in questions().items():
            n, diff = collections.Counter(), []
            for i, text, rels in qs:
                n["questions"] += 1
                for rel in rels:
                    was, now, con = old.noun(text, rel), new.noun(text, rel), new.contracted(text, rel)
                    n["noun before"] += was
                    n["noun after"] += now
                    if was != now or con:
                        diff.append({"id": i, "text": text, "rel": rel, "noun before": was, "noun after": now,
                                     "contracted": con})
            out[g] = {**dict(n), "questions that differ": len({d["id"] for d in diff}), "rows": diff}
            print(f"{g}: {dict(n)}, differ {out[g]['questions that differ']}")
        os.environ.pop("CB_EVENT_WORDINGS")
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
