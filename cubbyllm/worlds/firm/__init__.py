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

Not on the serving path: the ask loop does not call this package. Order 0139's read reached its kill (2 wrong of
200, `validation/logs/firm_0139_read_2026-12-16.json`), and the hook (``CB_FIRM_FILES=1``) waits for Cowork's or
Nick's word on what a firm's world may serve. Until then it is reached by the command line only
(``python -m cubbyllm.worlds.firm``), and serving is unchanged.

Wired: WIRED (the command line, ``__main__``).
"""
from __future__ import annotations

__wiring__ = "WIRED"
