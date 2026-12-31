"""cubbyllm/sources/news/challenge.py -- a bot check in front of a feed (order 0185; Cowork 2026-12-31 08:17).

A feed that answers 200 with an HTML page ("Just a moment... Verifying you are human") has put a check for people in
front of its feed. That is a refusal of automated readers, whatever the status code says, and it is never worked
around (no other route, no browser, no other name). So the poll row says ``challenged``, not a parse error, and after
``CUBBY_NEWS_CHALLENGE_HOLD`` challenges in a row (2 on Cowork's ruling) the feed is held until a person looks: it is
not fetched again while its entry in ``<root>/_challenged.json`` says ``held``. Lifting it is a person's act: take the
feed's entry out of that file (or hold the feed in the manifest). A clean read resets the count.

Off (the key absent, or 0): nothing here runs, and a bot check stays the parse error it always was.

Local reads and writes only: no network. Wired: WIRED (`archive.Archive.poll` and `poll_all`, `health.health`).
"""
from __future__ import annotations

import json
import pathlib

__wiring__ = "WIRED"

STATE = "_challenged.json"
WHY = "html where a feed was expected"


def is_html(body: bytes) -> bool:
    """The body is an HTML page, not RSS, Atom or JSON Feed: its first tag (past a BOM, blanks, an XML declaration and
    comments) is a doctype html or an <html> element."""
    s = body[:2048].lstrip(b"\xef\xbb\xbf").lstrip().lower()
    while True:
        if s.startswith(b"<?xml"):
            end = s.find(b"?>")
        elif s.startswith(b"<!--"):
            end = s.find(b"-->")
        else:
            break
        if end < 0:
            return False
        s = s[end + 3 if s.startswith(b"<!--") else end + 2:].lstrip()
    return s.startswith(b"<!doctype html") or s.startswith(b"<html")


def _load(root) -> dict:
    p = pathlib.Path(root) / STATE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def held(root) -> list[str]:
    """The feeds held by the rule, until a person takes their entry out."""
    return sorted(k for k, v in _load(root).items() if v.get("held"))


def record(root, rows: list[dict], hold_after: int) -> None:
    """Count each feed's challenges in a row from this run's rows; a clean read (a row with items) resets it."""
    s = _load(root)
    changed = False
    for r in rows:
        feed = r.get("feed")
        if "challenged" in r:
            e = s.setdefault(feed, {"count": 0, "first": r.get("at")})
            e.update(count=e["count"] + 1, last=r.get("at"))
            if e["count"] >= hold_after:
                e["held"] = True
            changed = True
        elif "items" in r and feed in s and not s[feed].get("held"):
            s.pop(feed)
            changed = True
    if changed:
        p = pathlib.Path(root) / STATE
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
