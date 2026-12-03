"""Order 0079, when a fact must be right (Nick, 2026-12-03; `CB_FACT_KINDS`, `cubbyllm/speech/fact_kinds.py`): check d
is strict where a fact is needed, lets a claim said as unchecked, a guess, a view or a framed one pass elsewhere,
refuses calling something false or nonexistent without a record saying so; off, it is as before. The ask's record keeps
"no record" apart from "the record says otherwise"."""
from __future__ import annotations

import pytest

from cubbyllm.speech import cubby_record as rec
from cubbyllm.speech import fact_kinds as fk

LIGHTS = "I saw a documentary about weird lights in a Norwegian valley"
HEDGED = "I read somewhere that Hessdalen had lights in 1981, I can't check it though."
FLAT = "Hessdalen had lights in 1981."
FRAMED = ["According to tradition, Rome was founded in 753 BC.", "In the books, Hogwarts has four houses.",
          "Selon la légende, Romulus a fondé Rome."]
DENY = "That's not true, it doesn't exist."
NO_RECORD = "I have no record of that yet, it may be new. Do you want me to look it up and see what I can find?"


def test_off_check_d_is_as_before(monkeypatch):
    monkeypatch.delenv("CB_FACT_KINDS", raising=False)
    assert rec.chat_check(HEDGED, LIGHTS) == (False, "ungrounded: Hessdalen, 1981")
    assert all(not rec.chat_check(r, "tell me something")[0] for r in FRAMED)
    assert rec.chat_check(DENY, "I read about the Zorblax comet") == (True, "ok")
    assert rec.chat_check(HEDGED, LIGHTS, [], needs_fact=False) == rec.chat_check(HEDGED, LIGHTS)


def test_on_a_passing_claim_passes_only_said_as_unchecked(monkeypatch):
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    assert rec.chat_check(HEDGED, LIGHTS) == (True, "ok")
    assert rec.chat_check(FLAT, LIGHTS) == (False, "ungrounded: Hessdalen, 1981")      # stated flat: refused
    assert rec.chat_check("Hessdalen had lights in 1981. Not sure though.", LIGHTS)[0]  # the hedge just after it
    assert rec.chat_check("Maybe it was Bach, if you ask me.", "what music do you put on when it rains?")[0]
    assert not rec.chat_check("In 1850 I sold cheese.", "")[0]                          # a number from nowhere still is


def test_on_a_turn_that_needs_a_fact_is_strict_except_inside_a_frame(monkeypatch):
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    assert not rec.chat_check("I think it was Bell, in 1876.", "who invented the telephone?")[0]
    assert not rec.chat_check(HEDGED, LIGHTS, [], needs_fact=True)[0]                  # the router's fact route
    assert rec.chat_check(FRAMED[0], "when was Rome founded?")[0]
    assert all(rec.chat_check(r, "tell me something", [], needs_fact=True)[0] for r in FRAMED)


def test_on_nothing_is_called_false_without_a_record_saying_so(monkeypatch):
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    ok, why = rec.chat_check(DENY, "I read about the Zorblax comet found last week")
    assert not ok and why.startswith("calls it false or nonexistent")
    assert rec.chat_check("Ça n'existe pas, je crois.", "tu connais le festival de Brumevent ?")[0] is False
    assert rec.chat_check(NO_RECORD, "I read about the Zorblax comet found last week") == (True, "ok")
    said = "That's not quite right: my record has 1879."
    assert rec.chat_check(said, "Einstein was born in 1900 right?", [f"{fk.OTHERWISE}: another time", "Einstein: 1879"])[0]
    assert rec.chat_check("There's no such thing as a silly question!", "sorry, silly question")[0]   # an idiom
    assert fk.denies("A repair that looks like it never happened, lovely.") is None                 # a simile (00195)


@pytest.mark.parametrize("q,want", [
    ("who invented the telephone?", True), ("do you know who wrote Dune?", True), ("how many moons does Mars have?", True),
    ("Did Einstein win a Nobel?", True), ("Quand est né Victor Hugo ?", True), ("c'est quoi un trou noir ?", True),
    ("Was it fun?", False), ("What's up?", False), ("what's your favourite movie?", False), ("how do I bake bread?", False),
    ("who's the greatest composer ever?", False), ("I went hiking today", False)])
def test_a_question_asking_for_a_fact(q, want):
    assert fk.asks_fact(q) is want


def test_the_ask_record_keeps_no_record_apart_from_otherwise():
    assert fk.record_kind({"verified": True}) == "verified"
    assert fk.record_kind({"reason": "no_plan"}) == "none" and fk.record_kind({"reason": "plan_does_not_cover_question"}) == "none"
    assert fk.record_kind({"reason": "time_mismatch"}) == "otherwise" and fk.record_kind({"reason": "contested"}) == "contested"
    assert fk.record_kind({"clarify": True, "reason": "ambiguous_relation"}) == "clarify"


def test_the_kept_record_says_which(monkeypatch, tmp_path):
    from cubbyllm.reasoning.ask_memory import AskMemory
    keep = AskMemory.__dict__["_keep"]
    loop = type("L", (), {"guard": None, "history": [], "history_path": None, "_graph": None})()
    for flag, want in (("1", "none"), (None, None)):
        if flag:
            monkeypatch.setenv("CB_FACT_KINDS", flag)
        else:
            monkeypatch.delenv("CB_FACT_KINDS", raising=False)
        r = {"question": "who is Zorblax?", "answer": None, "verified": False, "reason": "no_plan"}
        try:
            keep(loop, r)
        except Exception:                                   # the rest of the keep needs a real loop; the field is set first
            pass
        assert r.get("record") == want
