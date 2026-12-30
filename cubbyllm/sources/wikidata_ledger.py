"""cubbyllm/sources/wikidata_ledger.py -- the host-side files beside the source's cache, and the choice ledger's key and
thresholds (moved out of ``wikidata.py`` unchanged, to keep it under 300 lines; no behaviour change).

Wired: WIRED (a base of ``wikidata.WikidataSource``; read by ``wikidata_resolve.WikiResolve``).
"""
from __future__ import annotations

import json
import threading

from cubbyllm.reasoning.planner import normalize as _normalize

__wiring__ = "WIRED"

_FILES = threading.Lock()                                 # the links and choices files, written whole (order 0092)


class OwnLinks:
    """Order 0175, item 2 (``CB_CACHE_KEYED=1``): the name table as a run or an owner's turn sees it: the shared
    table's links, then their own (``own``). A link is shared only when its fact's subject is the subject item's own
    label (Cowork 05:31: checked when the link is made, ``_link(..., vouched=True)``); one spelled the asker's way is
    their own, in memory, and never saved: the run's without sessions, the owner's under them
    (``learned_scope.scoped``). ``_save_links`` writes the shared table only."""

    def __init__(self, shared: dict, own: dict) -> None:
        self.shared, self.own = shared, own

    def get(self, key, default=()):
        got = list(self.shared.get(key, ())) + [q for q in self.own.get(key, ()) if q not in self.shared.get(key, ())]
        return got if got else default

    def __getitem__(self, key):
        got = self.get(key, None)
        if got is None:
            raise KeyError(key)
        return got

    def add(self, key: str, qid: str, shared: bool) -> bool:
        """Put `qid` behind `key`, in the shared table when `shared`, else in their own; True when the shared one changed."""
        table = self.shared if shared else self.own
        if qid in table.get(key, ()):
            return False
        table.setdefault(key, []).append(qid)
        return shared


class WikiLedger:
    def _links_path(self):
        keyed = getattr(self, "keyed", None)
        if keyed is not None:                            # 0175: the new folder's table (the old one is only read)
            return keyed.file("_links.json")
        return self.cache / "_links.json" if self.cache else None

    def _load_tables(self) -> None:
        """The choice ledger (serving only) and the name table, read from beside the cache (moved from
        ``WikidataSource.__init__`` unchanged). Under 0175's keyed layout: the old and new files, keys hashed."""
        keyed = getattr(self, "keyed", None)
        self.choices: dict[str, dict[str, int]] = {}
        cp = self._choices_path()
        if self.use_choices and keyed is not None:
            self.choices = keyed.table("_choices.json", keyed.h)
        elif self.use_choices and cp is not None and cp.exists():
            try:
                self.choices = json.loads(cp.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.choices = {}
        # label -> the item(s) it named in claims this source served; persisted beside the cache
        self.links: dict[str, list[str]] = {}
        self._links_dirty = False
        p = self._links_path()
        if keyed is not None:                            # 0175 (a): the new folder's vouched links only, the old not read
            r = keyed.read_file("_links.json")           # (a pinned read: its scratch's, else the snapshot's)
            try:
                shared = {k: list(v) for k, v in json.loads(r.read_text(encoding="utf-8")).items()} if r else {}
            except (OSError, ValueError):
                shared = {}
            self.links = OwnLinks(shared, {})
        elif p is not None and p.exists():
            try:
                self.links = {k: list(v) for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
            except (OSError, ValueError):
                self.links = {}

    def _link_key(self, text: str) -> str:
        """The name table's key for a fact text: the text normalized, or (0175) its keyed hash."""
        k = _normalize(text)
        keyed = getattr(self, "keyed", None)
        return keyed.h(k) if keyed is not None and k else k

    def _choice_key(self, entity: str, among: list[str]) -> str:
        """The ledger's key for an ambiguity (``_key``), or (0175) its keyed hash."""
        k = self._key(entity, among)
        keyed = getattr(self, "keyed", None)
        return keyed.h(k) if keyed is not None else k

    # -- the choice ledger: what ASKERS meant by a name, and the VM none the wiser ------------
    # Nick, 2026-09-14: "an algorithm that allows the vm to still be neutral while scoring most
    # requested answers, this way we will eventually be able to guess the context if none".
    # The discipline: a tally of the items askers PICKED in a clarify turn, kept host-side beside the
    # cache. It never enters a program, a similarity or a verdict -- the VM verifies exactly what it
    # verified before, and a fact reached this way is gated like any other. It only chooses WHICH item
    # to ask the source about, it ranks below every context tier (the hop the question needs, label over
    # alias), and it is on the record (`how`) whenever it decided. Off by default: the benches must stay
    # a function of the code and the data, so only serving (`use_choices=True`) consults or writes it.
    def _choices_path(self):
        keyed = getattr(self, "keyed", None)
        if keyed is not None:
            return keyed.file("_choices.json")
        return self.cache / "_choices.json" if self.cache else None

    @staticmethod
    def _key(entity: str, among: list[str]) -> str:
        """The ambiguity, not the name: (normalized surface form, the candidate set that survived the
        deterministic tiers). A tally keyed on the name alone silently carries onto a DIFFERENT ambiguity
        when the source gains a namesake -- the field's Q5, and the `james young` defect wearing a new
        coat. A changed candidate set is a new key with no history, so the asker is asked again."""
        return _normalize(entity) + "|" + ",".join(sorted(among))


    # a sense's pull halves in a quarter: what a name meant last year is not what it means now.
    HALF_LIFE_S = 90 * 86400
    MIN_ASKERS, MIN_MASS, MIN_MARGIN, MIN_SHARE = 3, 3.0, 2.0, 0.7

    def _link(self, fact: str, qid: str, vouched: bool = False) -> None:
        """Remember which ITEM the object of a served claim IS, keyed by the FACT ('jim haslam is
        the father of bill haslam' -> Q6195484), so the walk's next hop, reached through that
        fact, asks about that item and not about a string several items are labelled with.
        Keyed by the fact, never by the name alone (2026-09-14: a name-keyed link sent 'Marie
        Curie' to a film named after her, the object of one of her own claims). `vouched`: the fact's subject is the
        subject item's own label (0175: only then is the link shared, under ``CB_CACHE_KEYED=1``)."""
        key = self._link_key(fact)
        if isinstance(self.links, OwnLinks):
            if key and self.links.add(key, qid, vouched):
                self._links_dirty = True
            return
        if not key or qid in self.links.get(key, ()):
            return
        self.links.setdefault(key, []).append(qid)  # two items behind one fact text: the link tier stands aside (see resolve)
        self._links_dirty = True

    def _save_links(self) -> None:
        p = self._links_path()
        own = isinstance(self.links, OwnLinks)            # 0175: only the shared table is saved, and only keyed
        if own and getattr(self, "keyed", None) is None:
            return
        if p is not None and self._links_dirty:
            try:
                with _FILES:
                    p.write_text(json.dumps(self.links.shared if own else self.links, ensure_ascii=False), encoding="utf-8")
                self._links_dirty = False
            except OSError:
                pass
