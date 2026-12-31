"""retry_0161 -- order 0161's ruling 8 (Nick, 2026-12-31, to Cowork's question of 02:48): ruling 6's one g7e box,
tried every 15 minutes through the night. A round: ``sweep --dry`` at 0, then ``up`` in each zone in turn, stopping
at the first that starts; then the wait. It ends, whichever comes first:

- a box starts (the kit does the rest);
- the end time (08:00 on the machine's clock, Eastern);
- a file named ``PAUSE-AWS`` at master's root, read before each round and each try;
- any answer but EC2's insufficient capacity: said as it came, not retried.

It never calls ``up`` while ``sweep --dry`` finds anything tagged. ``up`` is the launcher's own, run as it was proved
(without ``--watch``: the loop ends as soon as a box starts). A line a try goes to the log.

    python validation/pod/retry_0161.py --commit bed4b2c1f664 --pause <master's root>/PAUSE-AWS --log <file>
        [--block rate] [--until rate] [--zones us-east-1b,us-east-1c,us-east-1d] [--every-min 15] [--gap-s 60]
        [--end 08:00]

Exit 0 when a box started, 1 for any other end (said in the last line).

Wired: STANDALONE (run by hand, in the background; it runs launch_0161.py and changes nothing of it).
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import time

__wiring__ = "STANDALONE"

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAR = re.compile(r"^sweep: 0 tagged box\(es\); 0 thing\(s\)", re.M)
STARTED = re.compile(r"^up: i-[0-9a-f]+ ", re.M)
REFUSED = "up: EC2 refused, nothing is started:"
CAPACITY = "(InsufficientInstanceCapacity)"


def verdict(rc: int, out: str) -> str:
    """One ``up``: "started", "capacity" (EC2 has none in the zone), or "other" (any other answer, ours included)."""
    if rc == 0 and STARTED.search(out):
        return "started"
    if rc == 3 and REFUSED in out and CAPACITY in out:
        return "capacity"
    return "other"


def loop(zones, sweep_dry, up, paused, now, sleep, end_at: float, every_s: float, gap_s: float, say) -> tuple[str, str]:
    """(how it ended, the words that ended it): "started", "end time", "paused", "tagged" or "answer"."""
    n = 0
    while True:
        start = now()
        n += 1
        for i, z in enumerate(zones):
            if now() >= end_at:
                return "end time", time.strftime("%H:%M:%S", time.localtime(now()))
            if paused():
                return "paused", "PAUSE-AWS is there"
            pre = sweep_dry()
            if not CLEAR.search(pre):
                return "tagged", pre.strip()
            rc, out = up(z)
            v = verdict(rc, out)
            last = [x for x in out.strip().splitlines() if x.startswith("up:")] or out.strip().splitlines()[-1:] or [""]
            say(f"[{time.strftime('%H:%M:%S', time.localtime(now()))}] round {n}, {z}: {v} (exit {rc}): {last[-1][:400]}")
            if v == "started":
                return "started", out.strip()
            if v == "other":
                return "answer", out.strip()
            if i < len(zones) - 1:
                sleep(gap_s)
        wait = start + every_s - now()
        if wait > 0:
            sleep(min(wait, max(end_at - now(), 0)))


def _end_at(hhmm: str, now: float) -> float:
    h, m = (int(x) for x in hhmm.split(":"))
    t = datetime.datetime.fromtimestamp(now).replace(hour=h, minute=m, second=0, microsecond=0).timestamp()
    if t <= now:
        raise SystemExit(f"the end time {hhmm} has passed on this clock: nothing is tried")
    return t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--commit", required=True)
    ap.add_argument("--pause", required=True, help="the PAUSE-AWS file's path, at master's root")
    ap.add_argument("--log", required=True)
    ap.add_argument("--block", default="rate")
    ap.add_argument("--until", default="rate")
    ap.add_argument("--zones", default="us-east-1b,us-east-1c,us-east-1d")
    ap.add_argument("--every-min", type=float, default=15)
    ap.add_argument("--gap-s", type=float, default=60)
    ap.add_argument("--end", default="08:00")
    a = ap.parse_args(argv)
    end_at = _end_at(a.end, time.time())
    launcher = [sys.executable, os.path.join(HERE, "launch_0161.py")]

    def run(*args) -> tuple[int, str]:
        p = subprocess.run(launcher + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=900, cwd=os.path.dirname(os.path.dirname(HERE)))
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def say(line: str) -> None:
        print(line, flush=True)
        with open(a.log, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    say(f"[{time.strftime('%H:%M:%S')}] retry: {a.block} --until {a.until} --commit {a.commit}, zones {a.zones}, "
        f"every {a.every_min:g} min, until {a.end}; stops on {a.pause}")
    how, words = loop(a.zones.split(","), lambda: run("sweep", "--dry")[1],
                      lambda z: run("up", "--block", a.block, "--until", a.until, "--commit", a.commit, "--zone", z),
                      lambda: os.path.exists(a.pause), time.time, time.sleep, end_at, a.every_min * 60, a.gap_s, say)
    say(f"[{time.strftime('%H:%M:%S')}] retry: ended, {how}: {words[:2000]}")
    return 0 if how == "started" else 1


if __name__ == "__main__":
    sys.exit(main())
