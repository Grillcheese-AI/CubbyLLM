"""A walked fact handed over as a Facts line reads with one "of" where the store's wording doubles it ("year is the
instance of of 2026"; 0079's drafted rows, 33 turns): the display only, the trace keeps the stored key."""
from __future__ import annotations

from cubbyllm.reasoning import ask_opinion
from cubbyllm.reasoning.ask_words import fact_said


def test_the_doubled_of_reads_once():
    assert fact_said("year is the instance of of 2026") == "year is the instance of 2026"
    assert fact_said("2020s is the part of of 2026") == "2020s is the part of 2026"
    assert fact_said("Russell Group is the member of of University of Cambridge") == \
        "Russell Group is the member of University of Cambridge"
    assert fact_said("mammal is the subclass of of cat") == "mammal is the subclass of cat"


def test_other_facts_are_unchanged():
    for f in ("Paris is the capital of France", "Ottawa is the capital of Canada",
              "Bob is the father of Alice",
              "Beyoncé appeared in the video.", "", "Bank of of England is the owner of X"):
        assert fact_said(f) == f
    assert fact_said(None) == "None"


def test_the_opinion_lookup_hands_over_the_said_lines_and_leaves_the_trace(monkeypatch):
    from cubbyllm.speech import fact_kinds
    monkeypatch.setattr(fact_kinds, "record_kind", lambda rec: "verified")
    rec = {"verified": True, "trace": ["year is the instance of of 2026", "Paris is the capital of France"]}
    assert ask_opinion.facts(rec) == ["year is the instance of 2026", "Paris is the capital of France"]
    assert rec["trace"][0] == "year is the instance of of 2026"
