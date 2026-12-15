"""cubbyllm/cascades/hooks.py -- where events come in while Cubby runs (order 0134, step 1; ``CB_CASCADE=1``).

- ``archive_poll(gdelt_root)``: after 0024's hourly GDELT poll, the rows of today's and yesterday's files (UTC) go to
  the store (idempotent: a row kept is kept once).
- ``web_read(read)``: after 0093's read of the web in a turn, its kept claims that have a kind go to the store
  (``read_web``), their places resolved against the store's own places. Nothing of the question is kept.

Off (the default), neither is called and nothing changes. A failure here never touches the poll or the reply: it is
counted and dropped.

Wired: WIRED (``cubbyllm/sources/news/archive.py`` ``Archive.poll_all`` and
``cubbyllm/reasoning/web_report_answer.py`` ``record``, both only when ``CB_CASCADE=1``).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import time

from . import enabled

__wiring__ = "WIRED"

GAZ_EVERY_S = 3600
_gaz: dict = {}


def store():
    from .store import EventStore
    return EventStore()


def gazetteer(s):
    key = str(s.path)
    got = _gaz.get(key)
    if got is None or time.time() - got[0] > GAZ_EVERY_S:
        got = _gaz[key] = (time.time(), s.gazetteer())
    return got[1]


def archive_poll(gdelt_root, today: dt.date | None = None, into=None) -> dict:
    if not enabled():
        return {"feed": "cascades", "new": 0, "off": True}
    from .read_gdelt import from_archive
    today = today or dt.datetime.now(dt.timezone.utc).date()
    s = into or store()
    evs = []
    for d in (today - dt.timedelta(days=1), today):
        f = pathlib.Path(gdelt_root) / f"{d.isoformat()}.events.jsonl"
        if f.exists():
            evs += [e for e in (from_archive(json.loads(l)) for l in f.open(encoding="utf-8") if l.strip()) if e]
    return {"feed": "cascades", "new": s.add(evs)}


def web_read(read: dict, now: dt.datetime | None = None, into=None) -> int:
    if not enabled():
        return 0
    from .read_web import events_of
    try:
        s = into or store()
        t = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
        return s.add(events_of(read, gazetteer(s), t.isoformat(timespec="seconds")))
    except Exception:                                         # noqa: BLE001 -- never the reply's problem
        return 0
