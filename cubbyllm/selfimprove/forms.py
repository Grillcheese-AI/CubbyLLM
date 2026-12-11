"""cubbyllm/selfimprove/forms.py -- a refusal with no program keyed by its form (order 0126).

0049's signature reads a program, so every refusal with no program shares one key. Here a set of linear probes, one per
form (Mintaka's nine types), reads the programs seat's state (0123: mean pooling over the question's tokens) and keys the
refusal ``form:<type>`` when the best probe clears its own threshold, else ``form:none``. The probes and thresholds are
fit elsewhere (``validation/exp_0126_form_keys.py``) and handed in; this module only keys, and gives the ledger's shape
so 0049's ``GapFinder`` takes it as it takes the ledger.

Wired: STANDALONE (order 0126).
"""
from __future__ import annotations

from collections import Counter

import numpy as np

__wiring__ = "STANDALONE"


class FormKeys:
    def __init__(self, types: list[str], score, thresholds: dict[str, float]) -> None:
        """``score(X) -> (n, len(types))``: each probe's score; ``thresholds[type]``: the score a turn must clear."""
        self.types, self.score, self.th = list(types), score, dict(thresholds)
        self.keys: Counter = Counter()

    def key_of(self, X: np.ndarray) -> list[str]:
        S = np.asarray(self.score(np.atleast_2d(X)))
        out = []
        for row in S:
            j = int(np.argmax(row))
            t = self.types[j]
            out.append(f"form:{t}" if row[j] > self.th[t] else "form:none")
        return out

    def add(self, X: np.ndarray) -> list[str]:
        """Refused turns with no program -> their keys, counted."""
        ks = self.key_of(X)
        self.keys.update(ks)
        return ks

    def failures(self, min_size: int = 1) -> dict:
        """``{key: turns}``: the ledger's shape for ``GapFinder`` (``form:none`` is not a skill and is left out)."""
        return {k: n for k, n in self.keys.items() if k != "form:none" and n >= min_size}


__all__ = ["FormKeys"]
