"""cubbyllm/cascades -- anticipation's first half (order 0134, H-P9): dated events and the links between them.

Step 1 (``CB_CASCADE=1``; off by default, and off nothing here runs):

- ``event``: an event's record -- what (its kind), who (its actors), where (a place with its precision, or unknown),
  when (the time it happened, with its precision, kept apart from the time it was reported), from whom (its sources);
- ``places``, ``kinds``: distances on the sphere, the place's precision, the store's own gazetteer; CAMEO's kinds;
- ``read_gdelt``, ``read_web``, ``read_ucdp``: the readers (GDELT's raw rows and 0024's archive, 0093's kept claims,
  UCDP's GED rows);
- ``store``: the events in the fact store, each in its year's world, with its provenance;
- ``codes``: block codes for kind, actor, place and time, so a new event finds its links by similarity before the
  match is checked symbolically;
- ``link``, ``seed_rules``, ``mine``, ``record``: the links (Nick's seed rules and learned ones) and their record on
  2024 and 2025, month by month, with no look-ahead;
- ``fresh``: step 1b's record and gate (links learned before 2026, read once on 2026): the 24-month window, the
  burst baseline as a second base rate, one gate per B root with a bootstrap interval.

Step 4 (``CB_CASCADE_CAUSES=1``; off by default): ``causes``, the causes a sentence states through a fixed list of cue
phrases (English and French), its sides' kinds by ``kinds.web_kind``, a party's claim kept with its claimant; no model
reads a sentence.

Nothing reacts yet: the router's reactions are step 2 (``CB_ANTICIPATE``). No external model writes or scores a link.

Wired: STANDALONE (the archive's poll writes events here when the flag is on; nothing reads links yet).
"""
from __future__ import annotations

import os

__wiring__ = "STANDALONE"


def enabled() -> bool:
    """``CB_CASCADE=1``: events are kept and links scored. Off, nothing in this package runs."""
    return os.environ.get("CB_CASCADE") == "1"
