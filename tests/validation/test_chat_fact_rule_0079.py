"""Order 0079, when a fact must be right (Nick, 2026-12-03), in the final run's tools: the step tool hands Cubby's side
the turn's need for a fact and why a lookup came back empty ("no record" apart from "the record says otherwise"); the
router keeps Cubby's offer to look it up and a yes goes to the lookup with its subject; the gate is strict only where a
fact is needed and refuses "that doesn't exist" without a record saying so; the driver's prompts carry the rule, and
one conversation in four brings up something Cubby may not know."""
from __future__ import annotations

import io
import json
import urllib.request

import pytest

from cubbyllm.speech import fact_kinds as fk
from validation.sft import chat_conv_0079 as C
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_step_0079 as S

CALM = dict.fromkeys(("joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"), 0)
USER = "I just read about the Hessdalen lights, some kind of glow in a valley"
OFFER = "I have no record of that yet, it may be new. Do you want me to look up the Hessdalen lights and see what I can find?"
META = {"model": "m", "session": "s", "batch": "api"}


@pytest.fixture
def work(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00600", "lang": "en", "length": 8, "kind_turn": 6, "second_turn": 5, "kind": "about_self",
            "source": "persona life", "run": "api", "persona": {"uuid": "u", "occupation": "baker", "hobby": "chess",
                                                                 "line": "a baker", "places": []}}
    (tmp_path / "plans.json").write_text(json.dumps([plan]), encoding="utf-8")
    (tmp_path / "persona_background_lang.json").write_text(json.dumps({"en": {}, "fr": {}}), encoding="utf-8")
    monkeypatch.setattr(C, "WORK", tmp_path)
    monkeypatch.setattr(C, "_WORDS", None)
    return tmp_path


def host(monkeypatch, rec, asked):
    def answer(req, timeout=0):
        asked.append(json.loads(req.data.decode("utf-8"))["text"])
        return io.BytesIO(json.dumps(rec).encode("utf-8"))
    monkeypatch.setattr(urllib.request, "urlopen", answer)


def test_an_offer_a_yes_and_a_lookup_that_finds_nothing(work, monkeypatch):
    cid = "c0079f:00600"
    assert S.pend(cid, "curiosity", "medium", USER, None, META)["route"] == "casual chat"     # no lookup ran
    assert C.cmd_reply(cid, OFFER).startswith("OK")
    asked = []
    host(monkeypatch, {"verified": False, "reason": "no_plan", "id": "r1"}, asked)
    got = S.pend(cid, "joy", "medium", "yes please!", "http://127.0.0.1:1", META)
    assert asked == ["What is the Hessdalen lights?"] and got["route"] == "a yes to the offer to look it up"
    assert got["needs_facts"] is True and got["ask"]["record"] == "none"
    assert "Facts: none for this turn (the lookup found no record of it)" in S.lines(got)
    said = "I looked and couldn't find anything I can trust about it. Do you know the full name, or when it happened?"
    assert C.cmd_reply(cid, said).startswith("OK")
    asked.clear()
    got = S.pend(cid, "neutral", "medium", "I think it's called the Hessdalen Phenomenon", "http://127.0.0.1:1", META)
    assert asked == ["What is Hessdalen Phenomenon?"] and got["route"] == "details for the lookup"


def test_a_record_that_says_otherwise_lets_cubby_disagree(work, monkeypatch):
    rec = {"verified": False, "reason": "time_mismatch", "refused": {"answer": "Jane Roe", "why": "that term ended in 2019"},
           "trace": ["Northvale — mayor: Jane Roe (2011-2019)"], "id": "r2"}
    host(monkeypatch, rec, [])
    got = S.pend("c0079f:00600", "curiosity", "medium", "Who is the mayor of Northvale?", "http://127.0.0.1:1", META)
    assert got["facts"] == [f"{fk.OTHERWISE}: that term ended in 2019", "Northvale — mayor: Jane Roe (2011-2019)"]
    t = {**got, "cubby": "That's not true anymore: my record has Jane Roe as mayor until 2019."}
    assert C.check(t, [], C.plans()["c0079f:00600"])[0] is None
    assert C.check({**t, "cubby": "That's not true anymore.", "facts": []}, [], C.plans()["c0079f:00600"])[0] \
        .startswith("d: calls it false")


def test_the_gate_is_strict_only_where_a_fact_is_needed(work):
    plan = C.plans()["c0079f:00600"]
    hedged = "I read somewhere it was first filmed in 1984, I can't check it though."
    turn = {"user": "I saw a doc about weird lights in a valley", "facts": [], "mood": CALM, "route": "casual chat"}
    assert C.check({**turn, "cubby": hedged}, [], plan)[0] is None
    assert C.check({**turn, "cubby": "It was first filmed in 1984."}, [], plan)[0].startswith("d: ungrounded")
    assert C.check({**turn, "cubby": hedged, "route": "a question about the world"}, [], plan)[0].startswith("d: ")
    assert C.check({**turn, "cubby": hedged, "needs_facts": True}, [], plan)[0].startswith("d: ")
    assert C.needs_fact({"user": "when were the lights first filmed?", "route": "small talk"})


def test_the_prompts_carry_the_rule_and_one_in_four_brings_something_new():
    assert "never \"not true\" or \"doesn't exist\"" in Q.CUBBY_RULES and "look up <it>" in Q.CUBBY_RULES
    assert "Never ask for a link" in Q.CUBBY_RULES and "most often yes" in Q.USER_SYSTEM
    plans = [{"id": f"c0079f:{i:05d}", "length": 12, "kind_turn": 3, "second_turn": 6} for i in range(500, 900)]
    turns = [Q.new_turn(p) for p in plans]
    assert 70 < sum(t is not None for t in turns) < 130
    assert all(t not in (3, 6) and 1 <= t <= 9 for t in turns if t is not None)
    p = {**plans[next(i for i, t in enumerate(turns) if t)], "lang": "en", "source": "persona life",
         "persona": {"occupation": "baker"}}
    c = {"plan": p, "turns": [{"user": "hi", "cubby": "Hi!"}] * Q.new_turn(p)}
    assert "may have no record of" in Q.user_prompt(c)
