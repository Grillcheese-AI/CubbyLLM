"""exp_state_race -- the pod runner's state writes against other processes reading the remote's copy in a loop.

Cowork, 2026-12-25 11:34: ``test_pod_runner``'s resume test failed once under the full suite's load. Its poller reads
``pod_state.json`` from the folder remote while the runner writes it. This races ``write_state`` on a
``FolderRemote`` against ``--readers`` processes reading the file in a tight loop, and counts:
- the writer's errors (a rename refused while a reader holds the file);
- what the readers saw: a whole file, none, half a file (``ValueError``), or a refusal.

  python validation/pod/exp_state_race.py <scratch folder> <writes> [--readers 2] [--every 0] [--no-retry] [--out <json>]

``--every`` is a reader's pause between reads (the test's poller: 0.25 s); ``--no-retry`` is the rename as it was
before the retry, a plain ``os.replace``.

Wired: STANDALONE (an experiment; ``validation/logs/pod_state_race_2026-12-25.json``).
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time

__wiring__ = "STANDALONE"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def reader(path: str, stop, out, every: float = 0.0) -> None:
    seen = {"ok": 0, "missing": 0, "ValueError": 0, "PermissionError": 0, "other": 0}
    p = pathlib.Path(path)
    while not stop.is_set():
        try:
            if p.exists():
                json.loads(p.read_text(encoding="utf-8"))
                seen["ok"] += 1
            else:
                seen["missing"] += 1
        except ValueError:
            seen["ValueError"] += 1
        except PermissionError:
            seen["PermissionError"] += 1
        except Exception:                            # noqa: BLE001 -- counted, not raised
            seen["other"] += 1
        if every:
            time.sleep(every)
    out.put(seen)


def main(argv=None) -> int:
    from pod_remote import STATE, FolderRemote, write_state
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("writes", type=int)
    ap.add_argument("--readers", type=int, default=2)
    ap.add_argument("--every", type=float, default=0.0)
    ap.add_argument("--no-retry", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.no_retry:
        import pod_remote
        pod_remote._replace = lambda src, dst, tries=0: os.replace(src, dst)
    base = pathlib.Path(a.folder)
    remote, work = FolderRemote(str(base / "remote")), str(base / "work")
    stop, out = mp.Event(), mp.Queue()
    rs = [mp.Process(target=reader, args=(str(base / "remote" / STATE), stop, out, a.every)) for _ in range(a.readers)]
    for r in rs:
        r.start()
    time.sleep(1)
    errs: dict = {}
    state = {"phase": "control", "done": [], "last_step_uploaded": {"control": {"step": 0}}, "pad": "x" * 4000}
    t = time.time()
    for i in range(a.writes):
        state["last_step_uploaded"]["control"]["step"] = i
        try:
            write_state(remote, work, state)
        except Exception as e:                       # noqa: BLE001 -- counted
            errs[type(e).__name__] = errs.get(type(e).__name__, 0) + 1
    took = round(time.time() - t, 1)
    stop.set()
    got = [out.get() for _ in rs]
    for r in rs:
        r.join()
    last = json.loads((base / "remote" / STATE).read_text(encoding="utf-8"))["last_step_uploaded"]["control"]["step"]
    rec = {"writes": a.writes, "readers": a.readers, "every": a.every, "retry": not a.no_retry, "seconds": took,
           "writer_errors": errs, "seen": got,
           "last_step_on_the_remote": last, "os": os.name}
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
