"""cubbyllm/sources/warnings/store.py -- each statement's versions and each change its issuer published, kept once
(order 0025).

Under its folder (``CUBBY_WARNINGS_ARCHIVE``):
- ``<YYYY-MM-DD>.jsonl`` (the UTC day it was read), append-only: a ``version`` line when a statement differs from the
  last version held (its own fields; the time we read it is not one), and a ``change`` line for each change: the one
  the issuer declares (Environment Canada), else ``statement.classify`` over the two versions. A version read again
  adds nothing, so a re-poll is never a duplicate.
- ``raw/<issuer>/<YYYY-MM-DD>/<name>``: each file the issuers served, kept once by its SHA-256 (``raw/_kept.tsv``), so
  every change can be counted against the issuers' own records.

Wired: WIRED (``poll``).
"""
from __future__ import annotations

import hashlib
import json
import pathlib

from .statement import classify

__wiring__ = "WIRED"

SKIP = {"change"}                                             # what the issuer says about a version is not the version


def _older(s: dict, held: dict | None) -> bool:
    """A version the issuer published before the one held (read late): kept, never made current."""
    return held is not None and (s.get("version") or "") < (held.get("version") or "")


def _body(s: dict) -> str:
    return json.dumps({k: v for k, v in s.items() if k not in SKIP}, sort_keys=True, ensure_ascii=False)


class Store:
    def __init__(self, root) -> None:
        self.root = pathlib.Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.last: dict[tuple[str, str], dict] = {}
        self.declared: set[tuple[str, str, str]] = set()     # (issuer, sid, version) whose declared change is kept
        self._changes: list[dict] = []
        self.n_versions = 0                                    # version lines written by this instance
        for f in sorted(self.root.glob("????-??-??.jsonl")):
            for line in f.open(encoding="utf-8"):
                if not line.strip():
                    continue
                r = json.loads(line)
                if r["kind"] == "version":
                    if not _older(r["statement"], self.last.get((r["issuer"], r["sid"]))):
                        self.last[(r["issuer"], r["sid"])] = r["statement"]
                else:
                    self._changes.append(r)
                    if r.get("declared"):
                        self.declared.add((r["issuer"], r["sid"], r["published"]))
        self.kept: dict[str, str] = {}
        self.names: set[tuple[str, str]] = set()
        idx = self.root / "raw" / "_kept.tsv"
        if idx.exists():
            for line in idx.open(encoding="utf-8"):
                sha, issuer, rel, name = line.rstrip("\n").split("\t")[:4]
                self.kept[sha] = f"{issuer}/{rel}"
                self.names.add((issuer, name))

    def add(self, statements: list[dict], seen: str) -> list[dict]:
        """Keep what is new in ``statements`` (read at ``seen``); the changes it made, in order."""
        lines, changes = [], []
        for s in statements:
            key = (s["issuer"], s["sid"])
            prev = self.last.get(key)
            late = _older(s, prev)
            if s.get("change"):
                if (s["issuer"], s["sid"], s["version"]) in self.declared:
                    continue
                change = s["change"]
            else:
                change = None if late else classify(prev, s)
            if prev is None or _body(prev) != _body(s):
                body = {k: v for k, v in s.items() if k not in SKIP}
                lines.append({"kind": "version", "issuer": s["issuer"], "sid": s["sid"], "seen": seen, "statement": body})
                if not late:
                    self.last[key] = body
                self.n_versions += 1
            if change:
                c = {"kind": "change", "issuer": s["issuer"], "sid": s["sid"], "change": change,
                     "from": None if prev is None else prev.get("level"), "to": s.get("level"),
                     "published": s["version"], "seen": seen, "declared": bool(s.get("change"))}
                if s.get("change"):
                    self.declared.add((s["issuer"], s["sid"], s["version"]))
                lines.append(c)
                changes.append(c)
        if lines:
            with (self.root / f"{seen[:10]}.jsonl").open("a", encoding="utf-8", newline="\n") as f:
                for r in lines:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        self._changes += changes
        return changes

    def keep_raw(self, issuer: str, name: str, body: bytes, seen: str) -> bool:
        """Keep a served file once (by SHA-256); True when it was new."""
        sha = hashlib.sha256(body).hexdigest()
        if sha in self.kept:
            return False
        d = self.root / "raw" / issuer / seen[:10]
        d.mkdir(parents=True, exist_ok=True)
        path = d / name
        if path.exists():                                     # the same name, other bytes: never overwritten
            path = d / f"{path.stem}.{sha[:12]}{path.suffix}"
        path.write_bytes(body)
        rel = f"{seen[:10]}/{path.name}"
        with (self.root / "raw" / "_kept.tsv").open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"{sha}\t{issuer}\t{rel}\t{name}\n")
        self.kept[sha] = f"{issuer}/{rel}"
        self.names.add((issuer, name))
        return True

    def has_name(self, issuer: str, name: str) -> bool:
        """Whether a file of that name from that issuer is kept (any day): the poll fetches it no more."""
        return (issuer, name) in self.names

    def current(self) -> dict[tuple[str, str], dict]:
        return dict(self.last)

    def changes(self, since: str | None = None) -> list[dict]:
        return [c for c in self._changes if since is None or c["published"] > since]
