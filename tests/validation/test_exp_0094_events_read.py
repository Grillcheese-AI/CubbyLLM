"""Order 0094's read, its card-free parts: the questions (seeded; the flagged events first; no test's event; an act
asked by its thing), the years a reply states (BC signed), and the judge (a "when" inside the record's range, a
"where" naming a region, a "who" naming an actor)."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0094_events_read as R  # noqa: E402

RECS = [{"id": f"ev_{i}", "title": t, "start": s, "end": e, "range": rg, "approx": ap, "tradition": tr,
         "region": ["Europe"], "actors": ["Someone"], "test": ts}
        for i, (t, s, e, rg, ap, tr, ts) in enumerate([
            ("Founding of Rome", -753, None, None, False, True, []),
            ("Invention of Cuneiform", -3500, -3000, [-3500, -3200], True, False, []),
            ("Battle of Hastings", 1066, 1066, None, False, False, []),
            ("Hundred Years' War", 1337, 1453, None, False, False, []),
            ("Held Event", 1500, None, None, False, False, ["e6"])])]


def test_the_questions_are_seeded_flagged_first_and_never_a_tests_event():
    qs = R.questions(RECS, 1)
    assert qs == R.questions(RECS, 1) and all(q["id"] != "ev_4" for q in qs)
    by = {q["id"]: q["q"] for q in qs if q["kind"] == "when"}
    assert by["ev_0"] == "When was Rome founded?" and by["ev_1"] == "When was Cuneiform invented?"
    assert by["ev_2"] == "When did the Battle of Hastings happen?" and by["ev_3"] == "When did the Hundred Years' War begin?"


def test_the_judge_reads_the_record():
    assert R.years_in("According to tradition, 753 BC.") == {-753}
    assert R.judge("when", RECS[0], "According to tradition, 753 BC.") == "correct"
    assert R.judge("when", RECS[0], "753") == "WRONG"                     # AD 753: the sign is the claim
    assert R.judge("when", RECS[1], "Around 3300 BC.") == "correct"        # inside the record's range
    assert R.judge("where", RECS[2], "europe") == "correct" and R.judge("who", RECS[2], "Nobody") == "WRONG"


def test_the_facts_an_answer_rests_on_are_read_off_the_trace_as_strings():
    rec = {"trace": ["Rome is the start time of Founding of Rome", {"fact": "x is the y of z"}, None]}
    assert R.trace_facts(rec) == ["Rome is the start time of Founding of Rome", "x is the y of z"]
    assert R.trace_facts({}) == []
