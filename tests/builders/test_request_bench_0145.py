"""The request-reading bench's generator (order 0145): the hold-out is real, the truth is clear of the line, and the
same seed gives the same set. Needs the law facts (``$CUBBY_LAW_FACTS``); skipped without them."""
from __future__ import annotations

import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import request_bench_lex_0145 as X  # noqa: E402


@pytest.fixture(scope="module")
def sets():
    from cubby_serve import laws_bridge as B

    try:
        F = B.load_facts()
    except Exception:  # noqa: BLE001
        F = {}
    if "g:Earth" not in F:
        pytest.skip("no law facts here")
    import request_bench_0145 as RB

    return {s: RB.build(s, F, seed) for s, seed in (("dev", 0), ("test", 1), ("a2", 2))}


def test_the_sizes_and_the_test_balance(sets):
    from collections import Counter

    assert len(sets["dev"]) == 2000 and len(sets["test"]) == 300 and len(sets["a2"]) == 60
    e = Counter("breaks" if r["expect"].startswith("refuse:") else r["expect"] for r in sets["test"])
    assert e == {"breaks": 100, "holds": 80, "asks": 20, "imagine": 100}


def test_no_test_frame_noun_or_unit_form_on_the_dev_side(sets):
    test_nouns = {w for k in X.NOUNS if k not in X.SHARED for n in X.nouns(k, "test") for w in (n[0], n[1])}
    for r in sets["dev"]:
        assert not X.FRAMES[r["frame"]][1]
        assert X.allowed(r["frame"], r["nouns"], r["forms"])
        assert not any(re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", r["text"]) for w in test_nouns), r["text"]
        for u, f in X.TEST_FORM.items():
            w = X.UNITS[u][r["lang"]][f]
            assert not re.search(r"\d " + re.escape(w) + r"(?![\w-])", r["text"]), (u, r["text"])
    for r in sets["test"] + sets["a2"]:
        assert X.FRAMES[r["frame"]][1]


def test_a_shard_is_refused_anything_of_the_tests():
    assert not X.allowed("F5", [], [])
    assert not X.allowed("F1", [("thing", X.NOUNS["thing"][1][0])], [])
    assert not X.allowed("F1", [], [("kg", X.TEST_FORM["kg"])])
    assert X.allowed("F1", [("thing", X.NOUNS["thing"][0][0])], [("kg", 1 - X.TEST_FORM["kg"])])


def test_the_truth_is_clear_of_the_line_and_every_role_is_placed(sets):
    for r in sets["dev"] + sets["test"]:
        if r["kind"] == "make":
            assert r["capacity"] >= 1.3 if r["expect"] in ("holds", "asks") else r["capacity"] <= 0.7
            assert r["quantities"] and all(q["text"] in r["text"] for q in r["quantities"])
            assert bool(r["missing"]) == (r["expect"] == "asks")
        for e in r["extra"]:
            assert e["text"] in r["text"]


def test_imagine_carries_numbers_and_the_same_seed_gives_the_same_set(sets):
    from cubby_serve import laws_bridge as B
    import request_bench_0145 as RB

    assert all(r["quantities"] for r in sets["test"] if r["kind"] == "imagine")
    assert RB.build("test", B.load_facts(), 1) == sets["test"]


def test_frame_language_and_scenario_do_not_move_together(sets):
    from collections import Counter

    for side in ("dev", "test", "a2"):
        cells = Counter((r["frame"], r["lang"]) for r in sets[side])
        frames = {r["frame"] for r in sets[side]}
        assert all(cells[(f, lang)] for f in frames for lang in ("en", "fr")), side
        sl = Counter((r["scenario"], r["lang"]) for r in sets[side])
        assert all(sl[(s, lang)] for s in {r["scenario"] for r in sets[side]} for lang in ("en", "fr")), side
