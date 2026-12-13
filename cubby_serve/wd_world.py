"""cubby_serve/wd_world.py -- builds the hot Wikidata store's world for the ask loop (order 0055, step 3), behind
``CB_WD_STORE=1`` (`cubby_serve/cli.py`); off, nothing here runs.

The world (`cubbyllm/worlds/wd_store_world.py`) gets a function, not a process: this module starts its own
`wdstore serve` pipe (`board.store_client.StoreClient`, apart from the board's, so a walk never waits on a board
request) and hands the world that pipe's `ask`. The dump's date and the statement count come from the store's
manifest. Where the store and the binary are: `CUBBY_WD_STORE`, `CUBBY_WDSTORE_EXE` (the environment or
`paths.local.json`; never a committed file). With ``CB_WD_KINDS=1`` the world also reads the store's kinds table
(`<store dir>.kinds.sqlite`, or `CUBBY_WD_KINDS_TABLE`) and its cue table with the fictional classes
(`<store dir>.cues.sqlite`, or `CUBBY_WD_CUES_TABLE`), so order 0037's rule decides its shared names; off until that
rule's audit on the store is read (``validation/audit_wd_kinds.py``).
Before the world is handed out, the cold tier is checked (order 0136, always on: it changes no answer): the folder
the store's own `cold_dir.txt` names exists, and a known cold item reads (`cold_check`). The store reads its cold
chunks from that folder and says nothing when it is missing: a `labels` batch with one cold id then fails whole, and
the walk loses facts without a word (0101: two hours of runs on a thinner store). A validation run stops on it
(``strict``, the default); the boot says so in its log and goes on. The message names no local path.
With one of order 0066's checks on (``CB_QWORD_KIND``, ``CB_ORIGINAL_FIRST``, ``CB_ALIAS_OPEN``), it also reads the
class-roots table (`<store dir>.roots.sqlite`, or `CUBBY_WD_ROOTS_TABLE`; `wd_store_roots`).

Wired: WIRED (`cubby_serve/cli.py`, ``CB_WD_STORE=1``).
"""
from __future__ import annotations

import json
import os
import time

from cubbyllm.local_paths import value

__wiring__ = "WIRED"

COLD_ITEM = "Q53932892"                                  # "The Long Shadow of Constantine": a scholarly article, cold,
                                                         # one of Constantine the Great's values (0101's case)


def cold_check(store: str, ask, cold_statements: int = 1) -> str | None:
    """None when the store's cold tier answers (or the store has none); else what is wrong, with no local path."""
    if not cold_statements:
        return None
    f = os.path.join(store, "cold_dir.txt")
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as fh:
            cold = fh.read().strip()
        if cold and not os.path.isdir(cold):
            return "the store's cold tier is missing: the folder its cold_dir.txt names does not exist"
    got = ask({"op": "brief", "ids": [COLD_ITEM], "lang": "en"}) or {}
    b = got.get(COLD_ITEM)
    if "error" in got or not isinstance(b, dict) or not b.get("cold") or not b.get("label"):
        return f"the store's cold tier does not answer: the cold item {COLD_ITEM} does not read"
    return None


def build(log=print, strict: bool = True):
    """The store's world, or SystemExit when the flag is on and the store cannot be read (never a silent off).
    ``strict`` (a validation run): SystemExit too when the cold tier does not answer; else it is said in ``log``."""
    from cubby_serve.board.store_client import StoreClient
    from cubbyllm.worlds.wd_store_world import WdStoreWorld
    store, exe = value("CUBBY_WD_STORE"), value("CUBBY_WDSTORE_EXE")
    if not store or not exe or not os.path.isdir(store) or not os.path.isfile(exe):
        raise SystemExit("CB_WD_STORE=1 needs CUBBY_WD_STORE (the store's folder) and CUBBY_WDSTORE_EXE (wdstore)")
    with open(os.path.join(store, "manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    c = man.get("counts", {})
    t0 = time.perf_counter()
    on = os.environ.get("CB_WD_KINDS") == "1"
    kinds = (value("CUBBY_WD_KINDS_TABLE") or os.path.normpath(store) + ".kinds.sqlite") if on else None
    cues = (value("CUBBY_WD_CUES_TABLE") or os.path.normpath(store) + ".cues.sqlite") if on else None
    checks = [f for f in ("CB_QWORD_KIND", "CB_ORIGINAL_FIRST", "CB_ALIAS_OPEN") if os.environ.get(f) == "1"]
    roots = (value("CUBBY_WD_ROOTS_TABLE") or os.path.normpath(store) + ".roots.sqlite") if checks else None
    world = WdStoreWorld(StoreClient(exe, store).ask, man.get("dump_date") or "", c.get("statements_hot", 0) + c.get("statements_cold", 0),
                         kinds=kinds, cues=cues, roots=roots)
    if checks and world._roots is None:
        raise SystemExit(f"{', '.join(checks)}: the class-roots table ({roots}) must be built from this store (order 0066)")
    if on and (world._kinds is None or world._cues is None):
        raise SystemExit(f"CB_WD_KINDS=1: the kinds table ({kinds}) and the cue table ({cues}) must both be built from this store")
    cold = cold_check(store, world.ask, c.get("statements_cold", 0))
    if cold and strict:
        raise SystemExit(f"CB_WD_STORE=1: {cold} (fix it before a run: its numbers would come from a thinner store)")
    if cold:
        log(f"  wikidata store: WARNING {cold}; facts whose values are cold items will be missing")
    log(f"  wikidata store: {len(world.relations())} relations, snapshot {str(world.state)[:12]}, dump {man.get('dump_date')}, "
        f"kinds table {'read' if world._kinds is not None else 'off'}, ready in {time.perf_counter() - t0:.1f} s "
        f"(ahead of the Wikidata5M world)")
    return world
