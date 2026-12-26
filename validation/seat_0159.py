"""validation/seat_0159.py -- order 0159's item 1c: what the seat writes for "Où X est-il né(e) ?" (0158's `verb_after`
class), which the reads keep no trace of: each read records `no_plan`, not the seat's text.

The served brain is booted under the card's lock with the stage's flags, and its seat is asked each question exactly as
the loop asks it (`AskLoop._ask`: the question without its year phrase, the plan trie handed the store's relations
first when it is on). No turn runs: nothing is walked, fetched, stored or scored. The English rows of the class are
asked too, beside them. Each text is read with `emitted.emitted_plan`, as the loop reads it.

    <brain python> validation/seat_0159.py --set $CUBBY_DATASETS/benches/relation_0158/acceptance/set.jsonl \
        --out validation/logs/seat_0159_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
os.environ.update({"CB_STATEMENT_TIME": "1", "CB_PLACE_SUBJECT": "1", "CB_PLACE_RELATION": "1"})   # the stage

from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [q for q in map(json.loads, open(expand(a.set), encoding="utf-8")) if q["cls"] == "verb_after"]
    import served_preset
    from cubbyllm.card_lock import hold
    from cubbyllm.emit import plan_trie
    from cubbyllm.reasoning.ask_words import strip_as_of
    from cubbyllm.reasoning.emitted import emitted_plan
    from cubbyllm.reasoning.planner import normalize
    out = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "flags": {k: v for k, v in sorted(os.environ.items())
                                                                     if k.startswith("CB_")}, "rows": []}
    with hold("code-c: 0159 item 1c, the seat's text on 20 questions (no turn)"):
        t0 = time.perf_counter()
        brain, out["preset"] = served_preset.boot()
        loop = brain.ask_loop
        out["boot_s"] = round(time.perf_counter() - t0, 1)
        for q in rows:
            asked = strip_as_of(q["text"])[0]
            if plan_trie.mode() != "off":
                plan_trie.hand(loop.emitter, loop.known)
            raw = loop.emitter.emit(asked, max_new_tokens=loop.max_new)
            ep = emitted_plan(raw, normalize)
            out["rows"].append({"id": q["id"], "lang": q["lang"], "text": q["text"], "asked": asked, "raw": raw,
                                "plan": ep, "truth_name": q["subj"]})
            print(q["id"], q["lang"], repr(q["text"]), "->", ep, flush=True)
    out["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
