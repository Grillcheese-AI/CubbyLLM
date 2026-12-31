"""cubbyllm/sources/news/health.py -- the news archive's health line and its two stops (order 0185).

After each run of the hourly task, `<root>/_health.json` holds one line Cowork reads:
- the run's time, the feeds answered, refused, held for a new AI-agent block and failed (each failure with its reason);
  with `CUBBY_NEWS_CHALLENGE_HOLD` set, the feeds that answered a bot check (`challenged`) and those it holds
  (`challenge_held`, `challenge.py`), each key only when it has a feed;
- the new items of the last hour and of the last 24 (from the day files' `first_seen`), GDELT's new rows and its last
  file taken (`gdelt/_taken.txt`), the folder's size and its drive's free space;
- `paused` and `stopped`, with a note, when the run fetched nothing.
The two stops, both checked before anything is fetched: a file named `PAUSE-NEWS` in the archive's folder (Nick's or
Cowork's hand), and the drive under the task's line (5 GB for the task).

Local reads only: no network (the fetch is `cubby_serve`'s).

Wired: WIRED (`cubby_serve.sources.news.run_once`, the task's `--health` run).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import shutil

from . import challenge

__wiring__ = "WIRED"

PAUSE = "PAUSE-NEWS"
HEALTH = "_health.json"
GB = 1e9


def paused(root) -> bool:
    return (pathlib.Path(root) / PAUSE).exists()


def free_gb(root) -> float:
    """Free space on the archive's drive, in GB (the folder or, before it exists, its nearest parent)."""
    p = pathlib.Path(root).resolve()
    while not p.exists() and p != p.parent:
        p = p.parent
    return round(shutil.disk_usage(p).free / GB, 3)


def _size(root: pathlib.Path) -> int:
    n = 0
    for d, _, files in os.walk(root):
        for f in files:
            try:
                n += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return n


def _new_since(root: pathlib.Path, now: dt.datetime) -> tuple[int, int]:
    """The day files' items first seen in the last hour and the last 24 (today's and yesterday's files, UTC)."""
    h1, h24, n1, n24 = now - dt.timedelta(hours=1), now - dt.timedelta(hours=24), 0, 0
    for day in {now.date(), (now - dt.timedelta(days=1)).date()}:
        p = root / f"{day.isoformat()}.jsonl"
        if not p.exists():
            continue
        for line in p.open(encoding="utf-8"):
            try:
                t = dt.datetime.fromisoformat(json.loads(line)["first_seen"])
            except (ValueError, KeyError, TypeError):
                continue
            n24 += t >= h24
            n1 += t >= h1
    return n1, n24


def _gdelt_last(root: pathlib.Path) -> str | None:
    p = root / "gdelt" / "_taken.txt"
    if not p.exists():
        return None
    stamps = [l.split()[0] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return max(stamps) if stamps else None


def health(root, rows: list[dict], now: dt.datetime | None = None, note: str | None = None,
           is_paused: bool = False, stopped: bool = False) -> dict:
    root, now = pathlib.Path(root), now or dt.datetime.now(dt.timezone.utc)
    feeds = [r for r in rows if "at" in r]                    # the feeds' rows (GDELT's and the scans' carry no time)
    refused = [r["feed"] for r in feeds if r.get("skipped") == "refused"]
    blocked = [r["feed"] for r in feeds if str(r.get("skipped", "")).startswith("new_ai_block")]
    failed = [{"feed": r["feed"], "error": r["error"]} for r in feeds if "error" in r]
    gd = [r for r in rows if r.get("feed") == "gdelt"]
    warn = {r["feed"].split(":", 1)[1]: {k: v for k, v in r.items() if k != "feed"}
            for r in rows if str(r.get("feed", "")).startswith("warnings:")}   # order 0025: absent when off
    challenged = [r["feed"] for r in feeds if "challenged" in r]   # order 0185: absent when none
    ch_held = challenge.held(root) if root.exists() else []
    n1, n24 = _new_since(root, now) if root.exists() else (0, 0)
    return {"at": now.isoformat(timespec="seconds"), "paused": is_paused, "stopped": stopped, "note": note,
            "feeds": {"answered": sum("items" in r for r in feeds), "refused": len(refused),
                      "held_new_block": len(blocked), "failed": len(failed)},
            "refused": refused, "held_new_block": blocked, "failed": failed,
            "new_1h": n1, "new_24h": n24, "gdelt_new": sum(r.get("new", 0) for r in gd),
            "gdelt_errors": [r["error"] for r in gd if "error" in r], "gdelt_last": _gdelt_last(root),
            "bytes": _size(root) if root.exists() else 0, "free_gb": free_gb(root),
            **({"challenged": challenged} if challenged else {}),
            **({"challenge_held": ch_held} if ch_held else {}),
            **({"warnings": warn} if warn else {})}


def write(root, h: dict) -> None:
    """The line, whole: a temporary file moved over the last one (the health file is the task's own)."""
    root = pathlib.Path(root)
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / (HEALTH + ".tmp")
    tmp.write_text(json.dumps(h, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, root / HEALTH)
