"""cubby_serve/board/store_client.py -- the hot Wikidata store (order 0055's `wdstore`), asked over a pipe.

`StoreClient` starts `wdstore serve <store dir>` once, on first use, and sends it one JSON request a line on its
stdin, reading one JSON answer a line from its stdout (a pipe to a child process: no socket, no network). One
request at a time (a lock). A child that has died is started again once; a second failure is an error answer.

Where things are, never in a committed file: `CUBBY_WD_STORE` (the store's folder) and `CUBBY_WDSTORE_EXE` (the
binary), from the environment or `paths.local.json` (`cubbyllm.local_paths`). With either unset, `from_env()` gives
None and the board's Knowledge section says the store is not configured.

Wired: WIRED (`cubby_serve/board/store.py`, the board's Knowledge section).
"""
from __future__ import annotations

import json
import os
import subprocess
import threading

from cubbyllm.local_paths import value

__wiring__ = "WIRED"


class StoreClient:
    def __init__(self, exe: str, store: str) -> None:
        self.exe, self.store = exe, store
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()

    def _start(self) -> subprocess.Popen:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return subprocess.Popen([self.exe, "serve", self.store], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1, creationflags=flags)

    def _once(self, line: str) -> dict:
        if self._proc is None or self._proc.poll() is not None:
            self._proc = self._start()
        self._proc.stdin.write(line + "\n")
        self._proc.stdin.flush()
        out = self._proc.stdout.readline()
        if not out:
            raise OSError("the store closed its pipe")
        return json.loads(out)

    def ask(self, request: dict) -> dict:
        """One request (`{"op": ...}`, as `wdstore serve` takes them) -> its answer; `{"error": ...}` on a failure."""
        line = json.dumps(request, ensure_ascii=False)
        with self._lock:
            for attempt in (1, 2):
                try:
                    return self._once(line)
                except (OSError, ValueError) as e:
                    self.close()
                    if attempt == 2:
                        return {"error": f"the store did not answer: {e}"}
        return {"error": "unreachable"}

    def close(self) -> None:
        p, self._proc = self._proc, None
        if p is not None:
            try:
                p.stdin.close()
                p.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                p.kill()


_client: StoreClient | None = None
_client_lock = threading.Lock()


def from_env() -> StoreClient | None:
    """The one client for this server, when the store and its binary are named and exist; else None."""
    global _client
    store, exe = value("CUBBY_WD_STORE"), value("CUBBY_WDSTORE_EXE")
    if not store or not exe or not os.path.isdir(store) or not os.path.isfile(exe):
        return None
    with _client_lock:
        if _client is None or (_client.store, _client.exe) != (store, exe):
            _client = StoreClient(exe, store)
        return _client


def labels_fn():
    """Order 0153: ``text -> bool``, the store holds ``text`` exactly as an item's label or alias; a pipe to
    ``wdstore serve`` of its own (a placement never waits on the board's). None when the store is not on disk."""
    store, exe = value("CUBBY_WD_STORE"), value("CUBBY_WDSTORE_EXE")
    if not store or not exe or not os.path.isdir(store) or not os.path.isfile(exe):
        return None
    client = StoreClient(exe, store)

    def labels(text: str) -> bool:
        return any(h.get("how") == "exact" for h in client.ask({"op": "name", "text": text}).get("hits") or [])
    return labels



def relation_store():
    """Order 0154 (CB_PLACE_RELATION=1): the placed subject's item and what it carries, on a pipe of its own.
    ``items(text)`` -> the ids the store names by ``text`` exactly or with its punctuation folded (never a typo);
    ``carries(qid, pid)`` -> the item holds a statement of the property. ``statements(qid, pid)`` (order 0157: the read
    by id when the live source can't be read) -> the item's statements of the property, deprecated ones left out:
    ``{"id", "label"}`` for an item (its English label, else ``mul``, as the live source names one), ``{"time",
    "precision"}`` for a date. None when the store is not on disk."""
    store, exe = value("CUBBY_WD_STORE"), value("CUBBY_WDSTORE_EXE")
    if not store or not exe or not os.path.isdir(store) or not os.path.isfile(exe):
        return None
    client, held, kept = StoreClient(exe, store), {}, {}

    class _Store:
        def items(self, text: str) -> set:
            hits = client.ask({"op": "name", "text": text}).get("hits") or []
            return {h["id"] for h in hits if h.get("how") in ("exact", "folded") and h.get("id")}

        def carries(self, qid: str, pid: str) -> bool:
            if qid not in held:
                got = client.ask({"op": "get", "id": qid})
                held[qid] = {int(s["pid"]) for s in got.get("statements") or [] if s.get("pid") is not None}
            return pid[1:].isdigit() and int(pid[1:]) in held[qid]

        def entity(self, qid: str) -> dict:
            """Order 0163 (CB_WORLDS_AGREE=1): the item's whole record with its value nodes, kept for the next ask (the
            last 4,096 items asked; an error answer is not kept)."""
            got = kept.pop(qid, None)
            if got is None:
                got = client.ask({"op": "get", "id": qid, "nodes": True}) or {}
                if "error" in got:
                    return got
            kept[qid] = got
            while len(kept) > 4096:
                kept.pop(next(iter(kept)))
            return got

        def statements(self, qid: str, pid: str) -> list:
            got, out = client.ask({"op": "get", "id": qid, "nodes": True}) or {}, []
            for st in got.get("statements") or []:
                v = st.get("value") or {}
                if str(st.get("pid")) != pid[1:] or st.get("rank") == 0:
                    continue
                if "entity" in v and (lab := _label(v["entity"])):
                    out.append({"id": v["entity"], "label": lab})
                elif "typed" in v and v["typed"][1:] == ["xsd:dateTime"]:
                    node = (got.get("nodes") or {}).get(st.get("value_node") or "") or {}
                    ts = v["typed"][0] if v["typed"][0][:1] in "+-" else "+" + v["typed"][0]
                    out.append({"time": ts, "precision": int(node.get("wikibase:timePrecision") or 11)})
            return out

    def _label(qid: str) -> str | None:
        names = (client.ask({"op": "get", "id": qid}) or {}).get("names") or []
        return next((t for want in ("en", "mul") for lang, rank, t in names if lang == want and rank == 0), None)
    return _Store()
