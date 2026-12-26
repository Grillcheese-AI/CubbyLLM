"""dev_facts_fill_0144 -- what fills order 0144's development facts' two gaps (Cowork, 2026-12-25 23:49).

- **The default article** (ruling 4 amended: "a wrong value, never; a grammar slip only where its rate is measured
  on covered subjects and is under 1%, counted and reported"). ``rates(by, arts)`` measures, for each subject class
  (``frames_articles_0144.subject_class``: a person, a taxon named in Latin) and language, the share of the covered
  subjects that take no article. ``with_defaults`` turns the default on for a class and language only where that
  share is at least 99% over at least 30 covered subjects; the table then carries the pairs under ``"_bare"``.
  ``added`` counts the facts the default made sayable, so the report gives rate x facts added.
- **The held-out tail.** The trainer holds out each shard's last min(2M, 5%) tokens and never trains them, so a tier
  fact's document there would count as shown while seen 0 times. The shard therefore ends with documents of the
  facts file's entities past the first 21,500: never asked, never in a tier. ``tail_per`` gives their lines (training
  frames; a fact is left out if any sentence of it is a tier line, a question or a never-shown fact's, or shares a
  held set's n-gram), ``tail_units`` cycles their documents, and ``enough`` says when the tail covers the held-out
  for any order of staging: min(``VAL_TOKENS``, 5% of the shard with its world lines), counted without them.

Wired: STANDALONE (``dev_facts_0144.build`` and ``dev_facts_write_0144.run`` call it).
"""
from __future__ import annotations

import collections
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames_0144 as F  # noqa: E402
import frames_articles_0144 as A  # noqa: E402

__wiring__ = "STANDALONE"

RATE, MIN_COVERED = 0.99, 30
VAL_TOKENS = 2_000_000                               # train_base's CB_VAL_TOKENS and make_base_cache's --val-tokens
TAIL_E = 10 ** 9                                     # a tail fact is in every tail document of its entity


def subject_of(f: dict, lang: str) -> str | None:
    return f["subject_fr"] if lang == "fr" and f.get("subject_fr") else f.get("subject_en")


def rates(by: dict, arts: dict) -> dict:
    """(class, language) -> (covered subjects, the share taking no article), one subject an entity."""
    c: dict = collections.defaultdict(collections.Counter)
    for fs in by.values():
        for lang in ("en", "fr"):
            s = subject_of(fs[0], lang)
            cls = A.subject_class(fs[0]["kind"], s) if s else None
            r = A.form(s, lang, arts) if cls else None
            if r is not None:
                c[(cls, lang)][r[0] == "none"] += 1
    return {k: (sum(v.values()), v[True] / sum(v.values())) for k, v in c.items()}


def with_defaults(by: dict, arts: dict | None) -> tuple[dict | None, dict]:
    if arts is None:
        return None, {}
    got = rates(by, arts)
    bare = frozenset(k for k, (n, r) in got.items() if n >= MIN_COVERED and r >= RATE)
    rep = {f"{c}/{lang}": {"covered": n, "no_article": round(r, 4), "applied": (c, lang) in bare}
           for (c, lang), (n, r) in sorted(got.items())}
    return {**arts, "_bare": bare}, rep


def bare_subject(f: dict, lang: str, arts: dict | None) -> bool:
    return arts is not None and (A.subject_class(f["kind"], subject_of(f, lang)), lang) in arts.get("_bare", ())


def added(per: dict, by: dict, arts: dict | None, rep: dict) -> None:
    """Into ``rep``: each applied class's facts said only through the default, and the slips expected of them."""
    if arts is None:
        return
    n: collections.Counter = collections.Counter()
    for (q, lang), fs in per.items():
        f = by[q][0]
        if bare_subject(f, lang, arts) and A.form(subject_of(f, lang), lang, arts) is None:
            n[f"{A.subject_class(f['kind'], subject_of(f, lang))}/{lang}"] += len(fs)
    for k, v in rep.items():
        if v["applied"]:
            v["facts_added"] = n[k]
            v["expected_slips"] = round((1 - v["no_article"]) * n[k], 1)


def tail_per(by: dict, qs: list, arts, said, avoid: set, banned=None) -> tuple[dict, collections.Counter]:
    """(q, lang) -> [(fact key, TAIL_E, its training sentences)] for the tail's entities ``qs``, both languages."""
    per, n = {}, collections.Counter()
    for q in qs:
        for k, f in enumerate(by[q]):
            got = {lang: [s[0] for t in F.train(f["pid"], lang) for s in [said(f, t, lang, arts)] if s]
                   for lang in ("en", "fr")}
            every = [s for ss in got.values() for s in ss]
            if not every:
                continue
            if any(s in avoid for s in every) or (banned is not None and any(banned(s) for s in every)):
                n["tail_fact_left_out"] += 1
                continue
            for lang, ss in got.items():
                if ss:
                    per.setdefault((q, lang), []).append((f"{q}:{k}", TAIL_E, ss))
    n["tail_entities"] = len({q for q, _lang in per})
    n["tail_facts"] = len({key for fs in per.values() for key, _e, _ss in fs})
    return per, n


def tail_units(per: dict, seed: int):
    """The tail's documents, round after round: every (entity, language) once a round, in a seeded order."""
    keys = sorted(per)
    random.Random(f"{seed}:tail").shuffle(keys)
    j = 0
    while keys:
        for q, lang in keys:
            yield q, lang, j
        j += 1


def enough(tail_tokens: int, all_tokens: int, all_docs: int, n_line: int, val: int = VAL_TOKENS) -> bool:
    """The tail (without its world lines) covers the trainer's held-out, whether that is sized with or without them."""
    return tail_tokens >= min(int(val), int(0.05 * (all_tokens + n_line * all_docs)))


__all__ = ["RATE", "VAL_TOKENS", "added", "bare_subject", "enough", "rates", "tail_per", "tail_units",
           "with_defaults"]
