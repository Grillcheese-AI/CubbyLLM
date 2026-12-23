"""cubby_serve/audit.py -- the log a firm reads (order 0140, step 4).

    python -m cubby_serve.audit --since 2026-12-16 [--ledger <ledger.sqlite>] [--json]

Reads the ledger (default: the harness's, ``$CUBBY_DATA/ledger.sqlite``), walks its chain (``Ledger.verify_chain``), and
prints counts since the date, one per event: the chain's links (a row is one decision, content-addressed, so the same
refusal in a later boot is the same row with a second link; a ledger with no chain counts its rows):
  - the chain: verified (its links), or broken at a link and why: an edited line breaks it, and the summary says so;
  - turns, by door (the board, POST /ask, POST /turn, ...), and by what answered: the firm's files (a world named in
    ``CB_CLIENT_WORLDS``), public knowledge, conversation (a chat reply: no fact asked), "I don't know" (refused or
    out of budget), asked back;
  - lookups made, by name, with their hosts, and lookups refused (off, or the firm's own text);
  - connections refused, by host: "this many questions; 0 connections out".
Counts and hosts only: no question, answer or payload is printed.

Wired: STANDALONE (a command the firm or its auditor runs; reads the ledger the served brain wrote).
"""
from __future__ import annotations

import argparse
import collections
import json
import sqlite3
import sys
import urllib.parse

__wiring__ = "STANDALONE"


def _what(ledger, h: str) -> dict:
    d = ledger.get(h) or {}
    try:
        got = json.loads(d.get("input") or "{}")
    except ValueError:
        got = {}
    return got if isinstance(got, dict) else {}


def summary(ledger, since: str = "", firm=()) -> dict:
    """The counts since ``since`` (an ISO date or time; "" = all)."""
    firm = set(firm)
    with ledger._lock:                                   # a row is one decision (content-addressed: the same refusal
        chained = ledger.db.execute(                     # in a later boot is the same row); the chain has one link per
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chain'").fetchone()   # event: count links
        rows = ledger.db.execute(
            ("SELECT c.hash, c.kind, c.fn, c.verdict, c.program FROM chain AS l JOIN certifications AS c ON c.hash = l.hash "
             "WHERE l.created_utc >= ? AND c.kind IN ('turn', 'lookup', 'egress') ORDER BY l.seq") if chained else
            ("SELECT hash, kind, fn, verdict, program FROM certifications WHERE created_utc >= ? "
             "AND kind IN ('turn', 'lookup', 'egress') ORDER BY created_utc, rowid"), (since or "",)).fetchall()
    doors, worlds = collections.Counter(), collections.Counter()
    looked, hosts, refused_lookups = collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
    refused = collections.Counter()
    n_turns = 0
    for h, kind, fn, verdict, program in rows:
        if kind == "turn":
            try:
                row = json.loads(program)
            except ValueError:
                continue
            n_turns += 1
            doors[row.get("door") or "turn"] += 1
            status = row.get("status")
            if status == "answered":
                worlds["the firm's files" if row.get("world") in firm else       # a chat reply asks no
                       "conversation" if row.get("kind") == "chat" else "public knowledge"] += 1   # store: not a fact
            elif status == "asked":
                worlds["asked back"] += 1
            else:
                worlds["I don't know"] += 1
        elif kind == "lookup":
            if verdict == "sent":
                looked[fn] += 1
                host = urllib.parse.urlsplit(str(_what(ledger, h).get("url") or "")).hostname or "?"
                hosts[fn][host] += 1
            else:
                refused_lookups[f"{fn}: {str(verdict).removeprefix('refused: ')}"] += 1
        elif kind == "egress":
            refused[str(_what(ledger, h).get("host") or "?")] += 1
    return {"since": since or None, "chain": ledger.verify_chain(), "counted": "links" if chained else "rows",
            "turns": n_turns, "by_door": dict(doors),
            "by_world": dict(worlds), "lookups": dict(looked), "lookup_hosts": {k: dict(v) for k, v in hosts.items()},
            "lookups_refused": dict(refused_lookups), "connections_refused": sum(refused.values()),
            "refused_hosts": dict(refused)}


def text(s: dict) -> str:
    c = s["chain"]
    out = [f"since {s['since'] or 'the start'}",
           (f"the chain: verified, {c['links']} links" if c["ok"] else
            f"the chain: BROKEN at link {c['broken_at']} ({c['why']}); the counts below may not be what happened")]
    out.append(f"turns: {s['turns']}" + "".join(f"\n  {k}: {v}" for k, v in sorted(s["by_door"].items())))
    out.append("answered from:" + "".join(f"\n  {k}: {v}" for k, v in sorted(s["by_world"].items())))
    out.append(f"lookups made: {sum(s['lookups'].values())}" + "".join(
        f"\n  {k}: {v} ({', '.join(f'{h} {n}' for h, n in sorted(s['lookup_hosts'].get(k, {}).items()))})"
        for k, v in sorted(s["lookups"].items())))
    if s["lookups_refused"]:
        out.append("lookups refused:" + "".join(f"\n  {k}: {v}" for k, v in sorted(s["lookups_refused"].items())))
    out.append(f"connections refused: {s['connections_refused']}" + "".join(
        f"\n  {k}: {v}" for k, v in sorted(s["refused_hosts"].items())))
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cubby_serve.audit", description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default="", help="an ISO date (2026-12-16) or time; default: the ledger's start")
    ap.add_argument("--ledger", default=None, help="the ledger's file (default: the harness's)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    from cubby_serve import client_mode
    from cubby_serve.ledger import Ledger
    try:
        led = Ledger(a.ledger, chain=False)
    except sqlite3.Error as e:
        print(f"the ledger does not open: {e}", file=sys.stderr)
        return 2
    s = summary(led, a.since, client_mode.firm_worlds())
    print(json.dumps(s, indent=1, sort_keys=True) if a.json else text(s))
    return 0 if s["chain"]["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
