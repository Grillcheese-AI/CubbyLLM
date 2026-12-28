"""cubbyllm/sources/wikidata_ledger.py -- the host-side files beside the source's cache, and the choice ledger's key and
thresholds (moved out of ``wikidata.py`` unchanged, to keep it under 300 lines; no behaviour change).

Wired: WIRED (a base of ``wikidata.WikidataSource``; read by ``wikidata_resolve.WikiResolve``).
"""
from __future__ import annotations

import json

from cubbyllm.reasoning.planner import normalize as _normalize

__wiring__ = "WIRED"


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
        if keyed is not None:
            self.links = {k: list(v) for k, v in keyed.table("_links.json", keyed.h).items()}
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
