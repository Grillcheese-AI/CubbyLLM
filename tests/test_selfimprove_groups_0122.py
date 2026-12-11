"""Order 0122: refused turns grouped by their words -- the grouping rule, the lapse, the hand-off to 0049's GapFinder."""
from __future__ import annotations

import collections

import numpy as np

from cubbyllm.selfimprove.gaps import GapFinder, Rule as GapRule
from cubbyllm.selfimprove.groups import Grouper, Rule, describe, unit


def _near(base, rng, eps=0.05):
    return unit(base + eps * rng.standard_normal(base.shape))


def test_close_turns_join_one_group_and_far_ones_start_their_own():
    rng = np.random.default_rng(0)
    a, b = unit(rng.standard_normal(64)), unit(rng.standard_normal(64))
    g = Grouper(Rule(threshold=0.5, min_size=3))
    ga = {g.add(f"a{i}", _near(a, rng), "no_plan") for i in range(5)}
    gb = {g.add(f"b{i}", _near(b, rng), "no_plan") for i in range(5)}
    assert len(ga) == 1 and len(gb) == 1 and ga != gb
    assert sorted(len(x["members"]) for x in g.groups()) == [5, 5]


def test_codes_are_grouped_apart():
    rng = np.random.default_rng(1)
    a = unit(rng.standard_normal(64))
    g = Grouper(Rule(threshold=0.5, min_size=1))
    assert g.add("x", _near(a, rng), "no_plan") != g.add("y", _near(a, rng), "relation_missing")


def test_the_margin_sends_an_ambiguous_turn_to_a_new_group():
    e1, e2 = np.eye(8)[0], np.eye(8)[1]
    g = Grouper(Rule(threshold=0.5, margin=0.1, min_size=1))
    g1, g2 = g.add("p", e1), g.add("q", e2)
    mid = g.add("m", unit(e1 + e2))                     # equally close to both: the margin is not met
    assert mid not in (g1, g2)


def test_a_small_group_lapses_after_its_window():
    rng = np.random.default_rng(2)
    a = unit(rng.standard_normal(64))
    g = Grouper(Rule(threshold=0.5, min_size=3, window=5))
    g.add("lone", a)
    for i in range(10):
        g.add(f"n{i}", unit(rng.standard_normal(64)))  # unrelated turns age the lone group past its window
    assert all("lone" not in x["members"] for x in g.groups(min_size=1))
    assert g.lapsed >= 1


def test_candidates_reach_0049s_gap_finder_through_the_ledger_shape():
    rng = np.random.default_rng(3)
    a = unit(rng.standard_normal(64))
    g = Grouper(Rule(threshold=0.5, min_size=20))
    for i in range(25):
        g.add(f"t{i}", _near(a, rng), "no_plan")
    keys = g.candidates()
    assert len(keys) == 1 and keys[0].startswith("group:no_plan:")
    assert g.failures() == {keys[0]: 25}
    finder = GapFinder(GapRule(min_failures=20))
    assert finder.candidates(g) == keys
    flagged = finder.night(g, 1, lambda key, n_train, n_held: 0.2)   # the probe says learnable
    assert flagged == keys


def test_describe_picks_the_groups_distinctive_words():
    texts = {"a": "which river is longer", "b": "which mountain is taller", "c": "who wrote the book"}
    split = lambda t: t.split()                          # noqa: E731
    df = collections.Counter()
    for t in texts.values():
        df.update(set(split(t)))
    top = describe(["a", "b"], texts, split, df, len(texts), top=4)
    group_words = set(split(texts["a"])) | set(split(texts["b"]))
    assert len(top) == 4 and set(top) <= group_words
    assert not set(top) & {"who", "wrote", "the", "book"}
