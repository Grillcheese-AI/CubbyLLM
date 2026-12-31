"""cubbyllm/sources/news/gdelt_range.py -- GDELT's gap caught up by a range, by hand between the hourly polls (0185).

The hourly poll (`Gdelt.poll`) takes the sets after the newest one taken, at most `MAX_BACK`, so a gap older than that
is never reached once a poll has moved past it. A range run takes the 15-minute sets of `[from, to]` not yet in
`_taken.txt`, oldest first, at most `limit` a run (400: 10 to 15 minutes), through the reader's own `Gdelt.take`:
- it never goes past the newest stamp taken (`to` is cut there), so the next hourly poll takes only the new sets;
- a set already taken, by a poll or a range, is never retaken;
- it waits for the first hourly poll (nothing taken: no range);
- `stop()` is read before each set (the pause file, the disk line), so a stopped run leaves the rest for the next.
`run` holds the archive's lock, fetches no feed, and runs neither the change scan (it reads the last two days against
today) nor the cascade hook; each run's row goes to `gdelt/_ranges.jsonl`, never to `_polls.jsonl`.

Wired: WIRED (`cubby_serve.sources.news.run_range`, the command line's `--gdelt-range`).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from . import gdelt as g

__wiring__ = "WIRED"

LIMIT = 400
FMT = "%Y%m%d%H%M%S"


def stamps(frm: str, to: str) -> list[str]:
    """The 15-minute stamps from `frm` (rounded up to a quarter hour) to `to`, both included."""
    t, end = dt.datetime.strptime(frm, FMT), dt.datetime.strptime(to, FMT)
    off = (t.minute % 15) * 60 + t.second
    if off:
        t += dt.timedelta(seconds=900 - off)
    out = []
    while t <= end:
        out.append(g.stamp(t))
        t += g.STEP
    return out


def taken(gd: g.Gdelt) -> set[str]:
    if not gd.taken.exists():
        return set()
    return {l.split()[0] for l in gd.taken.read_text(encoding="utf-8").splitlines() if l.strip()}


def poll_range(gd: g.Gdelt, frm: str, to: str, limit: int = LIMIT, streams=("en", "translation"), stop=None) -> dict:
    row = {"feed": "gdelt-range", "from": frm, "to": to, "files": 0, "events": 0, "new": 0, "mentions": 0,
           "missing": [], "left": 0, "stopped": False}
    last = gd.last()
    if last is None:
        return {**row, "error": "nothing taken yet: a range waits for the first hourly poll"}
    to = min(to, last)
    have = taken(gd)
    todo = [s for s in stamps(frm, to) if s not in have]
    done = []
    for st in todo[:limit]:
        if stop is not None and stop():
            row["stopped"] = True
            break
        done.append(gd.take(st, streams))
    return {**row, "to": to, "files": len(done), "events": sum(d["events"] for d in done),
            "new": sum(d["kept"] for d in done), "mentions": sum(d["mentions"] for d in done),
            "missing": [m for d in done for m in d["missing"]], "left": len(todo) - len(done)}


def run(archive, frm: str, to: str, manifest, limit: int = LIMIT, stop=None) -> dict:
    """One range run under the archive's lock (`Archive._lock`: no hourly poll writes meanwhile)."""
    cfg = json.loads(pathlib.Path(manifest).read_text(encoding="utf-8")).get("gdelt") or {}
    if cfg.get("status") != "active":
        return {"feed": "gdelt-range", "files": 0, "error": "gdelt is not active in the manifest"}
    from ...local_paths import value
    with archive._lock():
        gd = g.Gdelt(archive.root / "gdelt", archive.fetch, g.hdc_known(value("CUBBY_HDC_WORLD")))
        row = poll_range(gd, frm, to, limit, tuple(cfg.get("streams", ["en"])), stop)
        at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with (gd.root / "_ranges.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"at": at, **row}, ensure_ascii=False) + "\n")
    return row
