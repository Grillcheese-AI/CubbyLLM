"""Order 0079, the five fixes after the 20-conversation API test (Cowork, 2026-12-03): a fact question after a greeting
reaches the lookup; a chat message with a question mark does not; a repeated stock phrase holds its row and never cuts,
and Cubby's prompt names the phrases already said; the persona check is off for the driver's rows; h passes honest
limits and d a quoted sentence's first word and a day's name. Each with its flag off as before."""
from __future__ import annotations

import json

import pytest

from cubbyllm.brain_route import BrainRoute
from cubbyllm.reasoning import ask_commands as A
from cubbyllm.speech import cubby_record as rec
from cubbyllm.speech.chat_checks import abilities
from validation.sft import chat_conv_0079 as C
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_rows_0079 as R

CALM = dict.fromkeys(("joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"), 0)
GREETED = ["Hey Cubby, quick one for trivia night prep: when was Jacques Barzun born?",
           "hi cubby! quick question, when was Ichirou Mizuki born?",
           "Bonjour ! Petite question qui me trotte dans la tête : quand est mort Jack Kevorkian ?"]
CHAT = ["maybe vent a little first? i've got the vocab apps down, i can match words all day",
        "Ha, bragging rights alone would do it with this crew, but I'm thinking a trophy made from scrap?",
        "i've got a guess lol, probably old gas or a gunked up carb?", "Do you know Homer had 188 jobs?"]


def test_a_fact_question_after_a_greeting_reaches_the_lookup(monkeypatch):
    monkeypatch.delenv("CB_ASK_COMMANDS", raising=False)
    assert [BrainRoute().needs_facts(q)[1] for q in GREETED[:2]] == ["about Cubby himself"] * 2   # off: as in the test
    monkeypatch.setenv("CB_ASK_COMMANDS", "1")
    assert all(BrainRoute().needs_facts(q) == (True, "a question after a greeting") for q in GREETED)
    assert A.restate(GREETED[0]) == "When was Jacques Barzun born?"
    assert A.restate(GREETED[2]) == "Quand est mort Jack Kevorkian ?"
    assert BrainRoute().needs_facts("hi cubby! quick question, how are you doing today?")[0] is False


def test_a_chat_message_with_a_question_mark_stays_chat(monkeypatch):
    monkeypatch.delenv("CB_FACT_KINDS", raising=False)
    assert all(BrainRoute().needs_facts(q) == (True, "a question about the world") for q in CHAT[:3])
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    assert all(not BrainRoute().needs_facts(q)[0] for q in CHAT)
    assert BrainRoute().needs_facts("how many moons does Mars have?")[0]


@pytest.fixture
def work(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00700", "lang": "en", "length": 6, "kind_turn": 9, "second_turn": 9, "kind": "about_self",
            "source": "persona life", "run": "api", "persona": {"uuid": "u", "occupation": "beekeeper",
                                                                 "hobby": "woodworking", "line": "keeps hives", "places": []}}
    (tmp_path / "plans.json").write_text(json.dumps([plan]), encoding="utf-8")
    (tmp_path / "persona_background_lang.json").write_text(json.dumps({"en": {}, "fr": {}}), encoding="utf-8")
    monkeypatch.setattr(C, "WORK", tmp_path)
    monkeypatch.setattr(C, "_WORDS", None)
    monkeypatch.setattr(R, "MIN_TURNS", 1)
    return tmp_path


def say(cid, user, cubby):
    c = C.load(cid)
    c["pending"] = {"user": user, "seems": "joy", "strength": "medium", "mood": CALM, "named": [], "shade": [],
                    "facts": [], "route": "casual chat", "ask": None, "kind": None, "model": "m", "session": "api",
                    "batch": "api"}
    C._write(C.conv_path(cid), c)
    return C.cmd_reply(cid, cubby)


def test_a_repeated_phrase_holds_its_row_and_never_cuts(work):
    cid = "c0079f:00700"
    assert say(cid, "I finished the shelf today", "That sounds great, well done.").startswith("OK")
    c = C.load(cid)
    c["pending"] = {**c["turns"][0], "user": "and I sanded it twice"}
    for k in ("cubby", "gate", "checks", "rejected"):
        c["pending"].pop(k)
    C._write(C.conv_path(cid), c)
    assert '"sounds like"' in Q.cubby_prompt(C.load(cid), [])
    for n in range(2):
        assert C.cmd_reply(cid, "That sounds lovely, twice is careful.").startswith("REFUSED")
    assert C.cmd_reply(cid, "That sounds lovely, twice is careful.").startswith("HELD")
    c = C.load(cid)
    assert not c["cut"] and not c["pending"] and c["turns"][1]["gate"].startswith("repeated phrase")
    got = [why for _, why in R.rows(work)]
    assert got == [None, "held after its tries: repeated phrase"]
    C.cmd_regate()                                                          # regate holds it too: no rewrite, no cut
    c = C.load(cid)
    assert len(c["turns"]) == 2 and not c["pending"] and not c["cut"]


def test_the_persona_check_is_off_for_the_drivers_rows(work):
    plan = C.plans()["c0079f:00700"]
    t = {"user": "long day today", "cubby": "Long days are easier with your woodworking waiting at home.", "facts": [],
         "mood": CALM, "route": "casual chat"}
    background = {"en": {}, "fr": {}}
    C._WORDS = ((__import__("collections").Counter(), 1), background)
    assert C.check(t, [], plan)[0] is None
    assert C.check(t, [], {**plan, "run": None})[0].startswith("knows the persona")


def test_h_passes_honest_limits_and_d_quoted_openers(monkeypatch):
    for s in ["I can only ask the questions, not check them for you.", "Not that I can remember, it's all new to me.",
              "I can only go by what you've told me here today.", "I can only chase it through what we've said here.",
              "I can not go off and chase one down for hours.", "I don't have his birth date in what I can see right now.",
              "I can almost hear that soft beat."]:
        assert abilities(s) == [], s
    assert abilities("I can write your essay tonight.") and abilities("what I can do is write you an email")
    reply = "Première question : « Qu'est-ce qui vous donne envie de ce poste ? » Tu peux dire « Vas-y » aussi."
    monkeypatch.delenv("CB_FACT_KINDS", raising=False)
    assert not rec.chat_check(reply, "on essaie ?")[0]
    assert not rec.chat_check("Every Sunday is a lovely detail.", "I braid her hair every Sunday")[0]
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    assert rec.chat_check(reply, "on essaie ?") == (True, "ok")
    assert rec.chat_check("Every Sunday is a lovely detail.", "I braid her hair every Sunday") == (True, "ok")
    assert not rec.chat_check("Paris is a big city.", "tell me something")[0]          # a name still needs a fact
