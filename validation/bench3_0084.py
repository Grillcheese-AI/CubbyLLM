# Order 0084 is closed, killed (2026-12-24): cubbyllm.reasoning.seat_retry (CB_SEAT_RETRY) left the code; 13ccddc1 is the last commit that has it, so run this script there.
"""Order 0084's bench 3 on the home card, overnight (Cowork, 2026-12-16): WebQuestions' test (2,032) through
``system_eval/run_c.py --seat grilly2``, live Wikidata, the store as served in 0054's "after" (``CB_WD_STORE=1``,
``CB_WD_KINDS=1``, ``CB_ANSWER_CLASS=1``) and order 0066's four checks on (``CB_QWORD_KIND``, ``CB_ORIGINAL_FIRST``,
``CB_ALIAS_OPEN``, ``CB_VALUE_DATE``), the three arms of ``CB_SEAT_RETRY`` (off, sample, feedback) each in its own
folder.

The arms turn in chunks (``--chunk`` questions each, in the set's order: off, sample, feedback, then the next chunk), so
a night that ends early leaves the three arms on the same questions. The whole run holds the card's lock; it stops
between questions at ``--until`` (07:30) or when PAUSE-CARD exists, and a rerun of the same line resumes where each arm
stopped (``run_c``'s records are one line a question, and a question already written is skipped).

  python3 validation/bench3_0084.py --out <folder, off the repo> [--chunk 400] [--until 07:30] [--n 2032]

Wired: STANDALONE (order 0084's bench).

Run it from a clean worktree checked out at a commit (Cowork, 2026-12-23): nothing written in master's tree
may reach a run, booted or loaded. Point ``CUBBY_DATA`` at master's data root for the same lock and caches.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"

ARMS = ("off", "sample", "feedback")
SEAT = ("$CUBBY_MODELS/base450m_cont/grilly", "$CUBBY_MODELS/emitter/cubby450m_v12e_w_step_cont")   # the served S0, as
#        benches 1 and 2 ran (the cubby preset's base and programs adapter)
FLAGS = {"CB_WD_STORE": "1", "CB_WD_KINDS": "1", "CB_ANSWER_CLASS": "1",
         "CB_QWORD_KIND": "1", "CB_ORIGINAL_FIRST": "1", "CB_ALIAS_OPEN": "1", "CB_VALUE_DATE": "1"}


def done(folder: pathlib.Path) -> int:
    p = folder / "c_grilly2_webq.jsonl"
    return sum(1 for x in open(p, encoding="utf-8") if x.strip()) if p.exists() else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--chunk", type=int, default=400)
    ap.add_argument("--until", default="07:30")
    ap.add_argument("--n", type=int, default=2032)
    ap.add_argument("--dry", action="store_true", help="print the plan, run nothing")
    a = ap.parse_args(argv)
    from system_eval.run_c import stop_at
    from cubbyllm.card_lock import hold
    from cubbyllm.local_paths import expand
    export, adapter = (expand(x) for x in SEAT)
    out = pathlib.Path(a.out)
    stop = stop_at(a.until)
    env = {**os.environ, **FLAGS, "OMP_NUM_THREADS": "6"}
    log = out / "bench3.log"
    out.mkdir(parents=True, exist_ok=True)

    def say(m: str) -> None:
        line = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {m}"
        print(line, flush=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    with contextlib.nullcontext() if a.dry else hold("code-a: 0084 bench 3 (WebQuestions, three arms, overnight)"):
        say(f"start: {json.dumps({arm: done(out / arm) for arm in ARMS})} done of {a.n}; until {a.until}")
        while True:
            have = {arm: done(out / arm) for arm in ARMS}
            if min(have.values()) >= a.n:
                say("all three arms done")
                return 0
            upto = min(a.n, (min(have.values()) // a.chunk + 1) * a.chunk)
            for arm in ARMS:
                if have[arm] >= upto:
                    continue
                if stop():
                    say(f"stopped ({stop.why}) before {arm}'s chunk to {upto}; rerun the same line to resume")
                    return 0
                cmd = [sys.executable, str(ROOT / "validation" / "system_eval" / "run_c.py"), "--bench", "webq",
                       "--seat", "grilly2", "--export", export, "--adapter", adapter,
                       "--out", str(out / arm), "--n", str(upto), "--until", a.until]
                say(f"{arm}: {have[arm]} -> {upto}" + (" (dry)" if a.dry else ""))
                if a.dry:
                    continue
                r = subprocess.run(cmd, cwd=ROOT, env={**env, "CB_SEAT_RETRY": arm})
                if r.returncode != 0:
                    say(f"{arm}: run_c exited {r.returncode}; stopping")
                    return r.returncode
            if a.dry:
                return 0


if __name__ == "__main__":
    sys.exit(main())
