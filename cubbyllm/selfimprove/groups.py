"""cubbyllm/selfimprove/groups.py -- refused turns grouped by their words (order 0122): a second source of gap
candidates for 0049's ``GapFinder``, beside the skill signature.

Each turn Cubby refused (its Maasdam code) or whose vote did not reach m of k comes as one row: the served word table's
code of its text (``FastWordEncoder.encode``, unit-normed; no model). Within each refusal code, a turn joins the group
whose centroid it matches best when that cosine is at least ``threshold`` and beats the next group's by ``margin`` (the
centroid-and-margin rule of the Semantic Block Codes paper), else it starts a group. A group still under ``min_size``
turns ``window`` turns after it started lapses. A group of ``min_size`` or more is a candidate, keyed
``group:<code>:<id>``; 0049's probe decides whether it is a gap. ``describe`` gives a group's most distinctive words
for the owner's audit view; no model writes it.

Wired: STANDALONE (order 0122: ``validation/exp_0122_gap_groups.py`` and the tests).
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

__wiring__ = "STANDALONE"


def unit(v) -> np.ndarray:
    v = np.asarray(v, np.float32).reshape(-1)
    n = float(np.linalg.norm(v))
    return v / n if n else v


@dataclass(frozen=True)
class Rule:
    threshold: float = 0.5
    margin: float = 0.0
    min_size: int = 20          # 0049's min_failures
    window: int = 2000


@dataclass
class _Code:
    """One refusal code's groups: their sums (rows of ``S``), members, birth and last turn."""
    S: np.ndarray = None
    C: np.ndarray = None        # unit centroids, kept in step with S
    members: list = field(default_factory=list)
    born: list = field(default_factory=list)
    gid: list = field(default_factory=list)


class Grouper:
    def __init__(self, rule: Rule | None = None, dim: int | None = None) -> None:
        self.rule = rule or Rule()
        self.codes: dict[str, _Code] = {}
        self.t, self._next, self.lapsed = 0, 0, 0

    def add(self, tid, vec, code: str = "") -> int:
        """One refused turn -> the id of the group it joined or started."""
        self.t += 1
        x = unit(vec)
        c = self.codes.setdefault(code, _Code())
        self._lapse(c)
        if c.S is not None and len(c.gid):
            s = c.C @ x
            if len(s) > 1:
                j2, j = np.argpartition(s, -2)[-2:]
                if s[j2] > s[j]:
                    j, j2 = j2, j
                second = float(s[j2])
            else:
                j, second = 0, -1.0
            if s[j] >= self.rule.threshold and s[j] - second >= self.rule.margin:
                c.S[j] += x
                c.C[j] = unit(c.S[j])
                c.members[j].append(tid)
                return c.gid[j]
        row = x[None, :].astype(np.float32)
        c.S = row.copy() if c.S is None else np.vstack([c.S, row])
        c.C = row.copy() if c.C is None else np.vstack([c.C, row])
        c.members.append([tid])
        c.born.append(self.t)
        c.gid.append(self._next)
        self._next += 1
        return c.gid[-1]

    def _lapse(self, c: _Code) -> None:
        if c.S is None or not len(c.gid):
            return
        keep = [i for i in range(len(c.gid))
                if len(c.members[i]) >= self.rule.min_size or self.t - c.born[i] <= self.rule.window]
        if len(keep) == len(c.gid):
            return
        self.lapsed += sum(len(c.members[i]) for i in range(len(c.gid)) if i not in set(keep))
        c.S, c.C = c.S[keep], c.C[keep]
        c.members = [c.members[i] for i in keep]
        c.born = [c.born[i] for i in keep]
        c.gid = [c.gid[i] for i in keep]

    def groups(self, min_size: int | None = None) -> list[dict]:
        """The groups of at least ``min_size`` turns (the rule's by default): code, id, key, members."""
        m = self.rule.min_size if min_size is None else min_size
        out = []
        for code, c in self.codes.items():
            for i, g in enumerate(c.gid):
                if len(c.members[i]) >= m:
                    out.append({"code": code, "id": g, "key": f"group:{code}:{g}", "members": list(c.members[i])})
        return sorted(out, key=lambda g: -len(g["members"]))

    def candidates(self) -> list[str]:
        """The keys 0049's ``GapFinder`` probes: the groups of ``min_size`` or more."""
        return [g["key"] for g in self.groups()]

    def failures(self) -> dict:
        """``{key: turns}`` for the groups of ``min_size`` or more: the ledger's shape, so ``GapFinder.candidates`` and
        ``GapFinder.night`` take a ``Grouper`` as they take 0049's ledger (the hand-off)."""
        return {g["key"]: len(g["members"]) for g in self.groups()}


def describe(members, texts: dict, words, all_df: Counter, n_all: int, top: int = 8) -> list[str]:
    """A group's most distinctive words: how often each occurs in the group's turns, weighted by its inverse document
    frequency over all refused turns (``all_df``, ``n_all``)."""
    tf = Counter()
    for tid in members:
        tf.update(set(words(texts.get(tid, ""))))
    score = {w: (n / len(members)) * math.log((1 + n_all) / (1 + all_df[w])) for w, n in tf.items()}
    return [w for w, _ in sorted(score.items(), key=lambda kv: -kv[1])[:top]]


__all__ = ["Grouper", "Rule", "describe", "unit"]
