"""cubbyllm/sources/cache_pin.py -- order 0175, item 3 (Cowork 04:50: "a manifest plus a scratch folder, not a 10 GB
copy for each read"): a read on a pinned snapshot of the caches. Off by default (``CB_CACHE_PIN`` unset): nothing here
runs. It works under ``CB_CACHE_KEYED=1`` (``cache_keyed.Keyed`` is where every keyed cache reads and writes).

- **The manifest** (``write_manifest``, written by ``validation/cache_manifest_0175.py``) lists every file of the cache
  folders, ``<folder>/<name>`` -> its SHA-256, and the keyed folders' keys. Its own hash goes in the read's meta.
- **A read sees the caches through it** (``CB_CACHE_PIN=<manifest>``, a path under the data root, ``data_dir()``,
  unless absolute, so a read's meta names no local path): a cache file counts only when the manifest lists
  it with the hash it has now. One it doesn't list, or lists otherwise, is logged (``<scratch>/_pin_log.jsonl``) and
  not used: a miss.
- **Its fetches go to its own scratch** (``CB_CACHE_SCRATCH=<folder>``, required; relative to where the read runs):
  what the read writes (bodies, the
  name table, the ledger, the tally, the search archive) goes there, one subfolder per cache, and the read reads it
  back first. The shared folders are never written.
- **A snapshot by construction** (Cowork 05:44: close the limit): the files a run rewrites in place while they stay
  usable -- the tables (``_links.json``, ``_choices.json``, ``tally.json``, the ``.jsonl`` archives) and the web cache's
  bodies (rewritten when their TTL runs out) -- are copied beside the manifest (``<manifest>.files/``, a few MB) when
  it is made, and a pinned read reads the copies. A Wikidata body is rewritten only when it is torn or an error body,
  which a read takes as a miss whether or not it changed, so its hash is enough. A pinned read's time is frozen: a
  web body's TTL does not run out (``web_cache``).
- **Its live fetches, listed** (Cowork 06:09, the rule on live misses): each body the read fetched live (a miss) is
  listed as ``[request id, body hash]``, the id a keyed hash of the request under the manifest's own hash, so two reads
  of one snapshot share it (``fetched``, ``take``); the bench puts each row's list on the row (``pin_fetched``).

Wired: WIRED (``cache_keyed.Keyed``; the bench reads' meta, ``validation/bench_loop_wrongs_0150.py``).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import time

__wiring__ = "WIRED"

FLAG, SCRATCH = "CB_CACHE_PIN", "CB_CACHE_SCRATCH"
FOLDERS = ("wikidata_cache", "web_cache")             # the caches, and each one's keyed folder beside it
LOG = "_pin_log.jsonl"
_PIN: "Pin | None" = None


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def manifest_name(p: pathlib.Path) -> str:
    return f"{p.parent.name}/{p.name}"


def copied(name: str) -> bool:
    """A file a run rewrites in place while it stays usable: a table, an archive, a web cache body."""
    folder, _, file = name.partition("/")
    return folder.startswith("web_cache") or file.startswith("_") or file.endswith(".jsonl") or file == "tally.json"


def write_manifest(root: pathlib.Path, dest: pathlib.Path) -> dict:
    """The manifest of every file of the cache folders under `root` (the old ones and the keyed ones), with its hash,
    and the keys; the files `copied` names, copied to ``<dest>.files/``. Nothing under `root` is written."""
    root, dest = pathlib.Path(root), pathlib.Path(dest)
    files, keys, kept, home = {}, {}, [], dest.with_suffix(".files")
    for name in FOLDERS:
        for folder in (root / name, root / f"{name}_keyed"):
            if folder.is_dir():
                for p in sorted(folder.iterdir()):
                    if p.is_file():
                        raw = p.read_bytes()
                        files[manifest_name(p)] = sha256(raw)
                        if copied(manifest_name(p)):
                            (home / folder.name).mkdir(parents=True, exist_ok=True)
                            (home / manifest_name(p)).write_bytes(raw)
                            kept.append(manifest_name(p))
        k = root / f"{name}_keyed.key"
        if k.is_file():
            keys[k.name] = sha256(k.read_bytes())
    m = {"made": time.strftime("%Y-%m-%d %H:%M:%S"), "files": files, "keys": keys, "copied": kept}
    dest.write_text(json.dumps(m), encoding="utf-8")
    return m


def current() -> "Pin | None":
    """The read's pin, from the environment; None when ``CB_CACHE_PIN`` is unset."""
    global _PIN
    path = os.environ.get(FLAG)
    if not path:
        return None
    if not pathlib.Path(path).is_absolute():
        from ..local_paths import data_dir
        path = str(data_dir(path))
    if _PIN is None or _PIN.path != pathlib.Path(path) or str(_PIN.scratch) != os.environ.get(SCRATCH):
        _PIN = Pin(pathlib.Path(path), os.environ.get(SCRATCH))
    return _PIN


def reset() -> None:
    global _PIN
    _PIN = None


class Pin:
    def __init__(self, path: pathlib.Path, scratch: str | None) -> None:
        if not scratch:
            raise RuntimeError(f"{FLAG} needs {SCRATCH}: a pinned read's fetches go to its own scratch folder")
        raw = path.read_bytes()
        self.path, self.sha = path, sha256(raw)
        m = json.loads(raw)
        self.files, self.keys, self.copied = m["files"], m.get("keys", {}), set(m.get("copied", ()))
        self.home = path.with_suffix(".files")
        self.scratch = pathlib.Path(scratch)
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.verdicts: dict[pathlib.Path, bool] = {}
        self.counts = {"unlisted": 0, "changed": 0}
        self.row: list[list[str]] = []                   # this row's live fetches: [request id, body hash]

    def scratch_for(self, folder: str) -> pathlib.Path:
        out = self.scratch / folder
        out.mkdir(parents=True, exist_ok=True)
        return out

    def source(self, p: pathlib.Path) -> pathlib.Path | None:
        """Where the read reads cache file `p`: its copy beside the manifest (a file rewritten in place), else `p`
        itself when the manifest lists it with the hash it has now; None otherwise (absent: nothing logged)."""
        name = manifest_name(p)
        q = self.home / name if name in self.copied else p
        if q not in self.verdicts:
            if not q.is_file():
                return None
            want = self.files.get(name)
            self.verdicts[q] = want is not None and sha256(q.read_bytes()) == want
            if not self.verdicts[q]:
                self._log("unlisted" if want is None else "changed", name)
        return q if self.verdicts[q] else None

    def seen(self, p: pathlib.Path) -> bool:
        return self.source(p) is not None

    def key_ok(self, p: pathlib.Path) -> bool:
        ok = self.keys.get(p.name) == sha256(p.read_bytes())
        if not ok:
            self._log("unlisted" if p.name not in self.keys else "changed", p.name)
        return ok

    def fetched(self, request: str, body) -> None:
        """A live fetch: the request (its text, keyed under the manifest's hash) and the body's hash."""
        rid = hmac.new(self.sha.encode(), request.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        self.row.append([rid, sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:16]])

    def take(self) -> list[list[str]]:
        """The live fetches since the last take (a row's), and a fresh list."""
        out, self.row = self.row, []
        return out

    def _log(self, what: str, name: str) -> None:
        self.counts[what] += 1
        with open(self.scratch / LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"what": what, "file": name, "t": round(time.time(), 1)}) + "\n")

    def summary(self) -> dict:
        return {"manifest": self.path.name, "manifest_sha256": self.sha, "files": len(self.files), **self.counts}
