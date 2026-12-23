"""[stand-in] the certification ledger — every VM decision hashed, signed and stored in a database.

Wired: STANDALONE (the forge and the game's program library write to it; nothing in cubbyllm/ imports it).

Owner (2026-09-04): "are VM certifications signed?" — they were not: a certified program was a boolean verdict in
a JSON file the library trusted on load. "We should store the decision hash in a database" — this is that database.

A decision is one VM run judged against an expectation: the program text, the function run, the input, the
expectation, what the VM returned, the verdict, and the VM build that produced it. Its **hash** is the SHA-256 of the
canonical JSON of those fields; its **signature** is HMAC-SHA256 over the hash with the host key (a local secret,
`CB_LEDGER_KEY` or a key file generated once beside the database). Both go into a SQLite table with the fields
themselves. A program library entry keeps only the hash; on load the entry's program text must hash to a row that is
signed, certified and made by the current VM build — otherwise the entry loads RETIRED (never deleted) with the reason,
and re-enters only through a fresh certification. A new VM build therefore retires every certificate at once, and the
stored vectors are what re-certification replays.

Chained (order 0140; on in client mode, ``CB_CLIENT_MODE=1``, or ``chain=True``): every ``record`` also appends a link,
an HMAC with the host key over the previous link, the row's hash, its verdict, its program's hash and the time, in one
transaction. ``verify_chain`` walks the links: a row whose fields, verdict or program text was edited, a row or a link
taken out, or one put in without the key, breaks the chain at that row. Off: no chain table, ``record`` as before.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import secrets
import sqlite3
import threading
import time

from cubbyllm.local_paths import data_dir

__wiring__ = "STANDALONE"

HERE = pathlib.Path(__file__).resolve().parents[1] / "standin"
DEFAULT_DB = data_dir("ledger.sqlite")
KEY_ENV = "CB_LEDGER_KEY"
FIELDS = ("program_sha256", "name", "kind", "fn", "input", "expected", "got", "ok", "vm_build")


def program_sha256(program: str) -> str:
    return hashlib.sha256(" ".join(str(program or "").split()).encode("utf-8")).hexdigest()


def vm_build_id(exe: str | os.PathLike | None = None) -> str:
    """The identity of the VM that certifies: the SHA-256 of cubelang.exe (the first 16 hex), 'no-vm' without one."""
    try:
        from cubbyllm.bridges import cubelang_client as cc
        path = pathlib.Path(exe) if exe else cc.find_cubelang_exe()
    except Exception:
        return "no-vm"
    try:
        return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]
    except OSError:
        return "no-vm"


def decision_hash(rec: dict) -> str:
    """SHA-256 of the canonical JSON of the decision's fields (sorted keys, no whitespace)."""
    body = {k: rec.get(k) for k in FIELDS}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


class Ledger:
    """SQLite-backed, append-only; `record` returns the decision hash, `verify` checks a hash against the row."""

    def __init__(self, path: str | os.PathLike | None = None, key: bytes | None = None, vm_build: str | None = None,
                 chain: bool | None = None) -> None:
        self.path = pathlib.Path(path) if path else DEFAULT_DB
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.key = key or self._load_key()
        self.vm_build = vm_build or vm_build_id()
        # serve_api is a ThreadingHTTPServer: the game's steps (and their certifications) run on request threads, while
        # the ledger is opened at startup on the main thread — one connection, same-thread check off, every access
        # under one lock (live_error "SQLite objects created in a thread can only be used in that same thread", 2026-09-04)
        self.db = sqlite3.connect(str(self.path), check_same_thread=False)
        self._lock = threading.RLock()
        self.db.execute("""CREATE TABLE IF NOT EXISTS certifications (
            hash TEXT PRIMARY KEY, program_sha256 TEXT NOT NULL, name TEXT, kind TEXT, fn TEXT,
            input TEXT, expected TEXT, got TEXT, ok INTEGER NOT NULL, vm_build TEXT NOT NULL,
            verdict TEXT, program TEXT NOT NULL, created_utc TEXT NOT NULL, signature TEXT NOT NULL)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS ix_cert_program ON certifications(program_sha256)")
        if chain is None:
            from cubby_serve import client_mode
            chain = client_mode.on()
        self.chained = bool(chain)
        if self.chained:
            self.db.execute("CREATE TABLE IF NOT EXISTS chain (seq INTEGER PRIMARY KEY AUTOINCREMENT, hash TEXT NOT NULL, "
                            "link TEXT NOT NULL, created_utc TEXT NOT NULL)")
        self.db.commit()

    # ── the key ──────────────────────────────────────────────────────────────
    def _load_key(self) -> bytes:
        env = os.environ.get(KEY_ENV)
        if env:
            return env.encode("utf-8")
        from cubbyllm.speech import vault                                     # one host key protects the vault and signs the ledger, via derived subkeys
        from cubby_serve.keys import use_host_key
        use_host_key()
        return vault.subkey("ledger")

    def sign(self, h: str) -> str:
        return hmac.new(self.key, h.encode("ascii"), hashlib.sha256).hexdigest()

    # ── decisions ────────────────────────────────────────────────────────────
    def record(self, program: str, name: str, kind: str, fn: str | None, input: str | None, expected, got, ok: bool,
               verdict: str = "") -> str:
        """Hash, sign and store one decision; returns the decision hash (idempotent on the same decision)."""
        rec = {"program_sha256": program_sha256(program), "name": name, "kind": kind, "fn": fn, "input": input,
               "expected": None if expected is None else str(expected), "got": None if got is None else str(got),
               "ok": bool(ok), "vm_build": self.vm_build}
        h = decision_hash(rec)
        from cubbyllm.speech import vault                                     # the input may be a user's turn (a factory request): never in the clear
        from cubby_serve.keys import use_host_key
        use_host_key()
        with self._lock:
            if self.chained and not self.db.in_transaction:
                self.db.execute("BEGIN IMMEDIATE")               # the last link read and the next written as one
            self.db.execute("INSERT OR IGNORE INTO certifications VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (h, rec["program_sha256"], name, kind, fn, None if input is None else vault.encrypt_str(str(input)),
                             rec["expected"], rec["got"], int(rec["ok"]), rec["vm_build"],
                             verdict, program, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), self.sign(h)))
            if self.chained:
                self._append_link(h)
            self.db.commit()
        return h

    # ── the chain (order 0140) ───────────────────────────────────────────────
    def _link(self, prev: str, h: str, verdict, psha: str, created: str) -> str:
        return hmac.new(self.key, f"{prev}|{h}|{verdict or ''}|{psha}|{created}".encode("utf-8"), hashlib.sha256).hexdigest()

    def _append_link(self, h: str) -> None:
        verdict, psha = self.db.execute("SELECT verdict, program_sha256 FROM certifications WHERE hash = ?", (h,)).fetchone()
        last = self.db.execute("SELECT link FROM chain ORDER BY seq DESC LIMIT 1").fetchone()
        created = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.db.execute("INSERT INTO chain (hash, link, created_utc) VALUES (?,?,?)",
                        (h, self._link(last[0] if last else "", h, verdict, psha, created), created))

    def verify_chain(self) -> dict:
        """Walk the chain: {"ok", "links", "broken_at" (the first bad link's seq, or None), "why"}."""
        with self._lock:
            try:
                links = self.db.execute("SELECT seq, hash, link, created_utc FROM chain ORDER BY seq").fetchall()
            except sqlite3.OperationalError:
                return {"ok": False, "links": 0, "broken_at": None, "why": "no chain: this ledger was not kept in client mode"}
        prev, n = "", 0
        for seq, h, link, created in links:
            n += 1
            d = self.get(h)
            why = None
            if d is None:
                why = "a row taken out"
            elif not hmac.compare_digest(d["signature"], self.sign(h)):
                why = "a row's signature"
            elif decision_hash(d) != h:
                why = "a row's fields were edited"
            elif program_sha256(d["program"]) != d["program_sha256"]:
                why = "a row's program text was edited"
            elif not hmac.compare_digest(link, self._link(prev, h, d["verdict"], d["program_sha256"], created)):
                why = "a link does not follow from the one before (an edit, a removal or an insertion)"
            if why:
                return {"ok": False, "links": n, "broken_at": seq, "why": why}
            prev = link
        return {"ok": True, "links": n, "broken_at": None, "why": None}

    def get(self, h: str) -> dict | None:
        with self._lock:
            row = self.db.execute("SELECT hash, program_sha256, name, kind, fn, input, expected, got, ok, vm_build, verdict, program, created_utc, signature "
                                  "FROM certifications WHERE hash = ?", (h,)).fetchone()
        if row is None:
            return None
        keys = ("hash", "program_sha256", "name", "kind", "fn", "input", "expected", "got", "ok", "vm_build", "verdict", "program", "created_utc", "signature")
        d = dict(zip(keys, row))
        d["ok"] = bool(d["ok"])
        if d.get("input"):
            from cubbyllm.speech import vault
            from cubby_serve.keys import use_host_key
            use_host_key()
            try:
                d["input"] = vault.decrypt_str(d["input"])
            except (ValueError, TypeError):
                pass                                     # a pre-vault row
        return d

    def verify(self, h: str, program: str | None = None, require_current_vm: bool = True) -> tuple[bool, str]:
        """Is `h` a signed, certified decision — for THIS program text, by the current VM build? -> (ok, reason)."""
        d = self.get(h)
        if d is None:
            return False, "no such decision"
        if not hmac.compare_digest(d["signature"], self.sign(h)):
            return False, "bad signature"
        if decision_hash(d) != h:
            return False, "row does not hash to its key"
        if program is not None and program_sha256(program) != d["program_sha256"]:
            return False, "program text changed"
        if not d["ok"]:
            return False, "decision was a rejection"
        if require_current_vm and d["vm_build"] != self.vm_build:
            return False, f"certified by another VM build ({d['vm_build']} != {self.vm_build})"
        return True, "certified"

    def for_program(self, program: str) -> list[dict]:
        with self._lock:
            rows = self.db.execute("SELECT hash FROM certifications WHERE program_sha256 = ? ORDER BY created_utc", (program_sha256(program),)).fetchall()
        return [self.get(r[0]) for r in rows]

    def rows(self, kind: str, fn: str | None = None, name: str | None = None) -> list[dict]:
        """The decisions of one kind (and fn, name), oldest first, without their vaulted input -- the harness
        reads its own intent / spoken rows back at boot (ledger-first speaking, H-E14 v0.1)."""
        q, args = "SELECT hash, name, kind, fn, expected, got, ok, verdict, created_utc FROM certifications WHERE kind = ?", [kind]
        if fn is not None:
            q, args = q + " AND fn = ?", args + [fn]
        if name is not None:
            q, args = q + " AND name = ?", args + [name]
        with self._lock:
            out = self.db.execute(q + " ORDER BY created_utc, rowid", args).fetchall()
        keys = ("hash", "name", "kind", "fn", "expected", "got", "ok", "verdict", "created_utc")
        return [dict(zip(keys, r), ok=bool(r[6])) for r in out]

    def count(self, ok: bool | None = None) -> int:
        with self._lock:
            if ok is None:
                return self.db.execute("SELECT COUNT(*) FROM certifications").fetchone()[0]
            return self.db.execute("SELECT COUNT(*) FROM certifications WHERE ok = ?", (int(ok),)).fetchone()[0]

    def close(self) -> None:
        with self._lock:
            self.db.close()
