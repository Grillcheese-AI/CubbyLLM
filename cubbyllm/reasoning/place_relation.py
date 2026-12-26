"""place_relation -- the host places the asked relation from the question's own words (order 0154, ``CB_PLACE_RELATION=1``;
off: nothing here runs and the ask loop, ``split_tail`` and ``covers`` are unchanged).

0153 placed the subject; the relation was still the seat's words, and in French the seat writes it in French with
the joint ("lieu de naissance de"), in English ("date of birth", which the coverage check then refuses against the
French words) or as "birth" (two relations). Here the relation is read off the question against the property table
(Wikidata's labels and aliases, English and French, as data: ``wikidata_aliases.PROPERTY_TABLE``), with Cowork's
rulings on the proposal (the order's "Rulings" block):

1. **The frame comes from the placement.** The run is the longest run of the question's words that the table names
   and that ENDS AT THE JOINT right before the placed subject (0153's ``place_subject.OF``). A question that puts no
   joint before its subject ("Where was X born?") places nothing.
2. **One property, the label first.** A run that is a property's label (either language) is that property, whatever
   it is also an alias of; a run that is no label and one property's alias is that property; else nothing is placed.
   **The store confirms, never chooses:** the placed item must carry the property, or nothing is placed.
3. **A word left over stops it:** a digit, or a word of some label or alias of the table, outside the subject, the
   joint, the run and the residual check's frame (``plan_verify._FRAME_AND_JOINT``) -- "pays de naissance de X"
   never places date of birth. And the word right before the run is an article, a question word or the copula (that
   frame set less 0153's joints), or the run starts the question: "chef DU gouvernement", "the FORMER capital".
4. **The seat and the placement name different properties: refused** (``relation_conflict``), never overridden.
   Order 0156 made it narrower: the seat's wording names a property, for a conflict, only when it is a property's
   label, or one's alias that the question itself holds. An alias the question lacks names nothing (0154's French
   "lieu de décès", where the seat wrote "mort", P8032's alias), and the placed property is used. A label against a
   label stays a refusal: the tripwire for a wrong placement ("nom de naissance", P1477's label, against P19).
5. **Several, none, another form: the placement abstains** and the seat's plan runs as today.

Placed, the plan's hop-0 relation is the property's English label (the store's key); the tail "<label> of <seed>" is
pinned so no later split re-cuts it (``plan_verify.PLACED``: Jon Kolb's "date" | "birth of jon kolb"); ``covers()``
is given the run as the relation's wording; and the source reads the placed item by its id (``store_decided``, order
0066's hook) instead of searching its name (item 3). One-hop plans only. Nothing here touches the network: the store
is handed in (``STORE``, set by ``cubby_serve.build`` from ``store_client.relation_store()``).

Wired: WIRED (``AskLoop._ask``, after the seat's plan; ``plan_verify.split_tail`` and ``covers`` read ``PLACED``).
"""
from __future__ import annotations

import json
import os
import threading
import time

from ..core.protocols import Wiring
from .id_read import fold
from .place_subject import OF
from .plan_verify import _FRAME_AND_JOINT, PLACED
from .planner import normalize

__wiring__ = Wiring.WIRED

STORE = None                                   # .items(text) -> {qid}; .carries(qid, pid) -> bool (cubby_serve.build)
LAST: dict = {}
TOTAL = {"placements": 0, "ms": 0.0}
_TABLE: dict | None = None
_LOCK = threading.Lock()
_ITEM = threading.local()                      # this ask's placed item, for the source's store_decided hook (item 3)
BEFORE = _FRAME_AND_JOINT - OF                 # what may stand right before the run: an article, a question word, the copula


def on() -> bool:
    return os.environ.get("CB_PLACE_RELATION") == "1"


def load(d: dict | None = None) -> dict:
    """The table: {by_label, by_alias: normalized wording -> {pid}, label: pid -> English label, vocab}. The property
    table is read once and kept; a table handed in (`d`, a test's) is built and returned, never kept."""
    global _TABLE
    if d is None and _TABLE is not None:
        return _TABLE
    keep = d is None
    if d is None:
        from ..sources.wikidata_aliases import PROPERTY_TABLE
        d = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8")) if PROPERTY_TABLE.exists() else {"properties": {}}
    t = {"by_label": {}, "by_alias": {}, "label": {}, "vocab": set()}
    for pid, p in d["properties"].items():
        if p["label"].get("en"):
            t["label"][pid] = normalize(p["label"]["en"])
        for lang in ("en", "fr"):
            if p["label"].get(lang):
                t["by_label"].setdefault(normalize(p["label"][lang]), set()).add(pid)
            for a in p.get("aliases", {}).get(lang, []):
                t["by_alias"].setdefault(normalize(a), set()).add(pid)
        for text in [*p["label"].values(), *(a for v in p.get("aliases", {}).values() for a in v)]:
            t["vocab"].update(normalize(text).split())
    t["wordings"] = {}                                    # pid -> the wordings that name it by ruling 2 (label first)
    for key in {*t["by_label"], *t["by_alias"]}:
        pid = one(key, t)
        if pid is not None:
            t["wordings"].setdefault(pid, set()).add(key)
    if keep:
        with _LOCK:
            _TABLE = t
    return t


def one(wording: str, t: dict) -> str | None:
    """The one property a wording names by ruling 2 (its label first, else its only alias), or None."""
    key = normalize(wording)
    lab, ali = t["by_label"].get(key, set()), t["by_alias"].get(key, set())
    if len(lab) == 1:
        return next(iter(lab))
    if not lab and len(ali) == 1:
        return next(iter(ali))
    return None


def named(wording: str, t: dict) -> set:
    """Every property a wording names, label or alias (the seat's wording read against the placement)."""
    key = normalize(wording)
    return t["by_label"].get(key, set()) | t["by_alias"].get(key, set())


def seat_names(wording: str, question: str, t: dict) -> set:
    """The properties the seat's wording names for a conflict (rule 4 as order 0156 narrowed it): its labels; else,
    when the question holds the wording, its aliases; else none."""
    key = normalize(wording)
    lab = t["by_label"].get(key, set())
    if lab:
        return set(lab)
    return set(t["by_alias"].get(key, set())) if f" {key} " in f" {normalize(question)} " else set()


def place(question: str, seed: str, store=None, table: dict | None = None) -> dict:
    """{"case": placed / form / none / several / stopped / no_item / not_carried, ...} for one question and its placed
    subject. Placed: {"pid", "label" (English, normalized), "run", "qid"}. Nothing here asks the network."""
    t = table if table is not None else load()
    w, sw = normalize(question).split(), fold(seed).split()    # the seed as placed, its article kept (order 0157)
    at = next((i for i in range(1, len(w) - len(sw) + 1) if sw and w[i:i + len(sw)] == sw), None)
    if at is None or w[at - 1] not in OF:
        return {"case": "form"}
    j = at - 1                                            # the joint; the run ends right before it
    for n in range(min(6, j), 0, -1):
        run = " ".join(w[j - n:j])
        if not named(run, t):
            continue
        pid = one(run, t)
        if pid is None or pid not in t["label"]:
            return {"case": "several", "run": run}
        prev = w[j - n - 1] if j - n > 0 else None
        rest = w[:j - n] + w[at + len(sw):]
        left = [x for x in rest if x not in _FRAME_AND_JOINT and (x.isdigit() or x in t["vocab"])]
        if (prev is not None and prev not in BEFORE) or left:
            return {"case": "stopped", "run": run, "pid": pid, "before": prev, "left": left}
        s = store if store is not None else STORE
        items = s.items(seed) if s is not None else set()
        if len(items) != 1:
            return {"case": "no_item", "run": run, "pid": pid, "items": len(items)}
        qid = next(iter(items))
        if not s.carries(qid, pid):
            return {"case": "not_carried", "run": run, "pid": pid, "qid": qid}
        return {"case": "placed", "run": run, "pid": pid, "label": t["label"][pid], "qid": qid}
    return {"case": "none"}


def apply(loop, question: str, rels: list, seed: str, rec: dict) -> list | None:
    """The ask loop's hook, after the seat's plan: the relations to walk (the placed label for hop 0, or the seat's as
    they were), or None when the seat and the placement disagree (the record is the refusal). Sets this ask's pins."""
    t0 = time.perf_counter()
    PLACED.set(None)
    _ITEM.pin = None
    got = place(question, seed) if len(rels) == 1 and rels[0] else {"case": "hops" if rels else "no_plan"}
    from . import first_ask
    first_ask.pin(got, seed)                              # order 0162 (CB_FIRST_ASK=1): the placed property, item or not
    if got["case"] == "placed":
        seat = seat_names(rels[0], question, load())
        if seat and got["pid"] not in seat:
            got["case"], got["seat_named"] = "conflict", sorted(seat)
        else:
            got["seat_wording"] = rels[0]
            rels = [got["label"]]
            words = frozenset(load()["wordings"].get(got["pid"], ())) | {rels[0]}
            PLACED.set((fold(seed), rels[0], got["run"], words))     # the tail's entity as placed (order 0157)
            _ITEM.pin = (normalize(seed), got["qid"])
            _hook(loop.source)
    ms = round(1000 * (time.perf_counter() - t0), 1)
    LAST.clear(); LAST.update(got, ms=ms)
    TOTAL["placements"] += 1; TOTAL["ms"] += ms
    rec["placed_relation"] = dict(LAST)
    if got["case"] == "conflict":
        rec.update(answer=None, verified=False, reason="relation_conflict", plan=rels, seed=seed)
        return None
    return rels


def _hook(source) -> None:
    """Item 3: the source reads the placed item by its id (order 0066's ``store_decided``); a hook already there
    answers every other name as before."""
    if source is None or not hasattr(source, "resolve") or getattr(source, "_placed_hook", False):
        return
    prev = getattr(source, "store_decided", None)

    def decided(name: str):
        pin = getattr(_ITEM, "pin", None)
        if pin is not None and normalize(name) == pin[0]:
            return pin[1]
        return prev(name) if prev is not None else None
    source.store_decided = decided
    source._placed_hook = True
