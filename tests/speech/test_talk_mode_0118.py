"""Order 0118: talk modes. Unset, nothing changes (the paraphrase computed, the drafts as before); direct computes no
paraphrase on a fact turn (the talk seat is not called) and says the plain answer, which holds every certified value
and no other name or number; direct's chat drafts are at most 32 tokens and cut to one sentence; the switch phrases
(English and French) set the mode, and "explain" / "explique" also raise the reply cap."""
from __future__ import annotations

import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import events as ev  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.reasoning.ask_words import grounded_prose  # noqa: E402
from cubbyllm.speech import chat_draws, talk_cap, talk_mode  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

FACTS = ["physicist is the occupation of marie curie", "warsaw is the place of birth of marie curie",
         "1867 is the date of birth of marie curie"]
DATED = ["the moon landing is the timeline event of 1969", "woodstock is the timeline event of 1969"]


@pytest.fixture
def mode(monkeypatch):
    def set_(v=None):
        if v is None:
            monkeypatch.delenv("CB_TALK_MODE", raising=False)
        else:
            monkeypatch.setenv("CB_TALK_MODE", v)
    set_()
    return set_


class Split(FakeEmitter):
    """A programs seat with a talk seat beside it; counts the talk seat's calls."""
    adapters = {"talk": "talk", "programs": "programs"}
    is_split = True

    def __init__(self, para):
        super().__init__({})
        self.para, self.talk = para, 0

    def emit(self, prompt, max_new_tokens=300, context=None, **kw):
        if isinstance(context, dict) and context.get("role") == "talk":
            self.talk += 1
            return self.para
        return super().emit(prompt, max_new_tokens, **kw)


def _ask(question, store, para, in_mode):
    em = Split(para)
    loop = AskLoop(em, world=LookupStore(store), source=DictSource({}), lexicon=False, run_fn=faithful_vm([]),
                   tau_profile=0.5)
    sink = ev.MemorySink()
    ev.add_sink(sink)
    try:
        with talk_mode.during(in_mode):
            rec = loop.ask(question)
    finally:
        ev.remove_sink(sink)
    return rec, em.talk, [e for e in sink if e.get("kind") == "paraphrase"]


def _certified(rec):
    return (rec["verified"], rec["reason"], rec["answer"], [(l["relation"], l["value"], l["fact"]) for l in rec["profile"]])


def test_unset_reads_no_mode_and_every_phrase_is_ignored(mode):
    assert talk_mode.default() is None and not talk_mode.on()
    assert talk_mode.of(types.SimpleNamespace(talk_mode="direct")) is None
    assert talk_mode.now() is None and talk_mode.paraphrase_wanted()
    mode("bogus")
    assert not talk_mode.on()
    mode("Direct")
    assert talk_mode.default() == "direct" and talk_mode.of(types.SimpleNamespace()) == "direct"
    assert talk_mode.of(types.SimpleNamespace(talk_mode="chatty")) == "chatty"


@pytest.mark.parametrize("text,want,bare,lang", [
    ("just the answer", "direct", True, "en"), ("Be brief.", "direct", True, "en"),
    ("From now on, just the answers please", "direct", True, "en"), ("réponds juste", "direct", True, "fr"),
    ("Sois bref, stp", "direct", True, "fr"), ("juste la réponse", "direct", True, "fr"),
    ("explain", "chatty", True, "en"), ("talk more", "chatty", True, "en"), ("explique", "chatty", True, "fr"),
    ("développe", "chatty", True, "fr"), ("Can you explain why the sky is blue?", "chatty", False, "en"),
    ("Explique-moi la photosynthèse", "chatty", False, "fr"),
    ("no need to explain, just the answer", "direct", True, "en"), ("Be brief: who is Marie Curie?", "direct", False, "en"),
])
def test_the_switch_phrases_are_matched_by_the_host(text, want, bare, lang):
    got = talk_mode.switch(text)
    assert got == (want, bare, lang), text
    assert talk_mode.confirm(want, lang).count(".") == 1         # one short line


def test_plain_turns_switch_nothing():
    for text in ("Who is Marie Curie?", "un pays développé", "the explanation was long", "How are you?",
                 "Quelle est la capitale de la France ?"):
        assert talk_mode.switch(text) is None, text


def test_explain_sets_chatty_and_raises_the_cap_one_phrase_doing_both():
    for text in ("explain", "Explain how a lever works", "explique", "Explique-moi ça"):
        assert talk_mode.switch(text).mode == "chatty" and talk_cap.cap_for(text) == talk_cap.CAP_MORE, text


@pytest.mark.parametrize("question,store,para", [
    ("Who is Marie Curie?", FACTS, "Marie Curie was a physicist, born in Warsaw in 1867."),
    ("What happened in 1969?", DATED, "In 1969 came the moon landing and Woodstock."),
])
def test_direct_never_calls_the_talk_seat_on_a_fact_turn_and_certifies_the_same(question, store, para):
    today, n_today, ev_today = _ask(question, store, para, None)
    chatty, n_chatty, _ = _ask(question, store, para, "chatty")
    direct, n_direct, ev_direct = _ask(question, store, para, "direct")
    assert n_today == 1 and n_chatty == 1 and ev_today and today["prose"] == para    # unset: computed, as before
    assert n_direct == 0 and ev_direct == [] and direct["prose"] is None              # direct: not computed
    assert _certified(today) == _certified(chatty) == _certified(direct)


def test_a_direct_fact_answer_holds_every_certified_value_and_nothing_else():
    rec, _n, _e = _ask("Who is Marie Curie?", FACTS, "unused", "direct")
    said = rec["answer"]
    assert all(l["value"].lower() in said.lower() for l in rec["profile"]) and len(rec["profile"]) == 3
    assert grounded_prose(said, [l["fact"] for l in rec["profile"]], "marie curie") == (True, [])


def test_direct_on_a_question_about_cubby_says_the_records_line_with_no_seat_call(monkeypatch):
    from cubbyllm.reasoning import ask_self
    em = Split("I am Cubby.")
    loop = types.SimpleNamespace(emitter=em)
    with talk_mode.during("direct"):
        rec = ask_self.answer(loop, "Who are you?", 0.0)
    assert em.talk == 0 and rec["reply"] == ask_self.record_line("en") and rec["seat_refused"] == "direct"


class _Emitter:
    def __init__(self, raws, hits):
        self.raws, self.hits, self.calls, self.last = raws, hits, [], {}

    def emit_samples(self, prompt, n, max_new_tokens, system=None, temperature=0.7, seed=None, context=None, **kw):
        self.calls.append({"cap": max_new_tokens, **kw})
        self.last = {"hits": self.hits, "hit_limit": any(self.hits)}
        return self.raws


def _chat(raws, hits):
    return types.SimpleNamespace(emitter=_Emitter(raws, hits), max_new_tokens=200, _turns=0)


def test_direct_chat_drafts_are_at_most_32_tokens_and_one_sentence(monkeypatch):
    monkeypatch.setenv("CB_TALK_CAP", "1")
    raws = ["I'm well, thanks! How about you?", "Doing fine today", "It has been a long and", "Great. Busy day."]
    c = _chat(raws, [False, False, True, False])
    with talk_mode.during("direct"):
        got = chat_draws.draw(c, "p", 4, None, {}, 0.7, False, "How are you?", passes=lambda r: True)
    assert c.emitter.calls == [{"cap": 32}]                       # no early stop, no larger draw
    assert got == [("I'm well, thanks!", False), ("Doing fine today", False), ("Great.", False)]
    c2 = _chat(raws, [False, False, True, False])
    with talk_mode.during("chatty"):                              # chatty and unset: the sheet's cap, as before
        chat_draws.draw(c2, "p", 4, None, {}, 0.7, False, "Hi")
    assert c2.emitter.calls == [{"cap": talk_cap.CAP}]


def test_one_sentence_cuts_at_the_first_end():
    assert talk_mode.first_sentence('She said "go!" Then we left.') == 'She said "go!"'
    assert talk_mode.first_sentence("No end") is None and talk_mode.first_sentence("") is None
    assert talk_mode.one_sentence([("<think>x</think>Hi. Bye.", False), ("", False), ("cut and", True)]) == [("Hi.", False)]
