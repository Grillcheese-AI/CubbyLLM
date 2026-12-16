"""Order 0139: a firm's own files, a world of their own (``firm:<name>``).

Point Cubby at a folder: each night ``nightly.run`` reads its text files into the firm's world (``index.FirmIndex``,
SQLite FTS5, outside the folder). Staff are then answered from it, in this order:

1. **The facts:** a table's cell, a ``label: value`` line. One file gives the answer with its place; two that agree
   give both; two that differ are both shown, each with its place.
2. **The passages:** one short quote, with the file and the page.
3. **Neither:** "I don't know: your files don't say", with the closest files.

The trunk never fills a gap. This world is never mixed into the public worlds, and the public worlds are not consulted
for a firm's question. A reply here names the file and the page: for the firm's own files, the 2026-10-22 rule
(sources are internal) gives way to the order (0139). Public sources keep the rule.

Off by default: ``CB_FIRM_FILES=1`` mounts it on the ask loop (``serve.before``), with the world's store in
``CUBBY_FIRM_STORE`` (a ``.sqlite`` file, written by the nightly run). Off, nothing here is imported on the serving
path and replies are unchanged.

Wired: WIRED (``cubbyllm.reasoning.ask`` calls ``serve.before`` when the flag is on).
"""
from __future__ import annotations

import os

__wiring__ = "WIRED"


def on() -> bool:
    """CB_FIRM_FILES=1: the ask loop answers from the firm's world only (read where the loop asks)."""
    return os.environ.get("CB_FIRM_FILES") == "1"
