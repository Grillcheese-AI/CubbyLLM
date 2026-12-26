"""Order 0144, item 5 (Cowork, 2026-12-26 01:37): the world-leak set. A name is found as a whole word; the work's text
must name the subject and the value within 300 characters; the pick takes the properties in turn; each fact is asked
with unseen frames only (the dev facts' held ones, or the set's own), the value last."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import frames_0144 as F  # noqa: E402
import world_leak_0144 as L  # noqa: E402


def test_names_are_whole_words_in_the_works_language():
    got = {"names": [["en", 0, "Jane Bennet"], ["en", 1, "Jane"], ["fr", 0, "Jeanne"], ["en", 2, "a character"],
                     ["en", 1, "Jo"]]}
    assert L.names_of(got, "en") == ["Jane Bennet", "Jane"]          # no description, nothing under 3 characters
    assert L.spans("Janet met Jane Bennet; Jane.", ["Jane Bennet", "Jane"]) == [10, 10, 23]


def test_the_window_is_300_characters():
    assert L.near([0], [300]) and not L.near([0], [301]) and L.near([500, 900], [610])
    assert not L.near([], [1]) and not L.near([1], [])


def _fact(i, pid, work):
    return {"id": f"leak:Q{i}:{pid}:Q{i + 1000}", "pid": pid, "work": work, "lang": "en" if i % 2 else "fr",
            "subject": f"Hero{i}", "value": f"Kin{i}", "subject_q": f"Q{i}", "value_q": f"Q{i + 1000}", "tier": "before_1929"}


def test_the_pick_takes_the_properties_in_turn_and_repeats_nothing():
    kept = [_fact(i, pid, w) for i, (pid, w) in enumerate([(26, 1)] * 6 + [(19, 2)] * 2 + [(551, 3)] * 2)]
    got = L.pick(kept, n=7)
    assert len(got) == len({f["id"] for f in got}) == 7
    assert [f["pid"] for f in got[:3]] == sorted({19, 26, 551})       # one of each before a second of any
    assert L.pick(kept, n=7) == got                                     # seeded
    assert len(L.pick(kept, n=50)) == len(kept)


def test_each_question_has_an_unseen_frame_and_ends_on_the_value():
    for pid in (26, 551, 3373):
        for lang in ("en", "fr"):
            f = dict(_fact(1, pid, 1), lang=lang)
            qs = L.questions(f)
            assert qs and all(q["fact"] == f["id"] and q["value"] == "Kin1" and q["lang"] == lang for q in qs)
            seen = set(F.train(pid, lang)) if pid in (26,) else set()
            assert not {q["prompt"] for q in qs} & {t.split("{o}")[0] for t in seen}
            assert all(q["prompt"].endswith(" ") and "{" not in q["prompt"] for q in qs)


def test_the_gap_is_the_fewest_characters_between_two_names():
    assert L.gap([0, 500], [320, 2000]) == 180 and L.gap([10], [3]) == 7 and L.gap([], [4]) is None
    assert L.gap([100], [0, 99, 400]) == 1 and L.near([100], [0, 99, 400]) and not L.near([0], [301])


def test_a_fact_is_drawn_once_however_it_is_written():
    def f(i, s, pid, v, work=1):
        return {"id": f"leak:{s}:{pid}:{v}:{i}", "subject_q": s, "pid": pid, "value_q": v, "work": work}
    rows = [f(0, "Q1", 3373, "Q2"), f(1, "Q2", 3373, "Q1"),              # siblings, either way round
            f(2, "Q3", 22, "Q4"), f(3, "Q4", 40, "Q3", work=2),           # a father, and the same from the child
            f(4, "Q5", 551, "Q6"), f(5, "Q5", 551, "Q6", work=3)]          # one fact in two editions
    assert len({L.fact_key(r) for r in rows}) == 3 and len(L.pick(rows, n=10)) == 3
    assert L.fact_key(f(0, "Q3", 25, "Q7")) != L.fact_key(rows[2])        # a mother is another fact


def test_the_set_draws_only_stated_facts_and_keeps_the_rest_apart():
    def f(i, s, v, stated, work=1):
        return {"id": f"leak:{s}:26:{v}:{i}", "subject_q": s, "pid": 26, "value_q": v, "work": work,
                "stated": stated}
    rows = [f(0, "Q1", "Q2", False), f(1, "Q1", "Q2", True, work=2),     # one edition states it: the set's
            f(2, "Q3", "Q4", False), f(3, "Q4", "Q3", False),             # no edition states it: apart, once
            {k: v for k, v in f(4, "Q5", "Q6", False).items() if k != "stated"}]   # unmarked: stated
    said, apart = L.split_stated(rows)
    assert [r["id"] for r in said] == [rows[1]["id"], rows[4]["id"]]
    assert len(L.pick(apart, 10)) == 1 and {r["subject_q"] for r in apart} == {"Q3", "Q4"}


def test_the_bound_for_none_answered_as_real():
    assert L.none_real_upper(41) == 0.0857 and L.none_real_upper(200) == 0.0188 and L.none_real_upper(0) is None
