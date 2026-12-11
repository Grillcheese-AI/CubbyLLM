"""Order 0118: the server's `/turn` in the conversation's talk mode. Unset: the turn's record as before (the same object,
every switch phrase ignored). Set: a phrase alone is confirmed in one line and the next turn follows it; chatty says
the kept paraphrase (in ``reply``, which the board speaks) and the answer otherwise; the certified part of a record is
the same in every mode; an API session keeps its own mode; clearing the board's chat starts in the default mode."""
from __future__ import annotations

import types

import pytest

from cubby_serve import post, talk_turn
from cubby_serve.api_sessions import Session, swapped
from cubbyllm.speech import talk_mode

CERTIFIED = ("verified", "reason", "answer", "profile", "trace")


@pytest.fixture
def mode(monkeypatch):
    def set_(v=None):
        if v is None:
            monkeypatch.delenv("CB_TALK_MODE", raising=False)
        else:
            monkeypatch.setenv("CB_TALK_MODE", v)
    set_()
    return set_


class Loop:
    """The ask loop's shape on a profile turn: the paraphrase computed unless the turn is direct."""
    def __init__(self, prose="Paris is the capital of France."):
        self.prose, self.calls = prose, []

    def ask(self, text, item=None, asker=None, choose=None):
        self.calls.append(talk_mode.now())
        return {"question": text, "answer": "Paris — capital of: France", "verified": False, "reason": "profile",
                "profile": [{"relation": "capital of", "value": "France"}], "trace": ["paris is the capital of france"],
                "prose": self.prose if talk_mode.paraphrase_wanted() else None}


class Store:
    def __init__(self):
        self.turns = []

    def append(self, q, rec):
        self.turns.append((q, rec))

    def clear(self, chat=None):
        self.turns.clear()


def _brain(loop=None):
    return types.SimpleNamespace(chat=types.SimpleNamespace(history=[], _seen_vocab=set(), last_choice={},
                                                            last_rejection=None),
                                 route=lambda t: {"cortex": "reasoning"}, ask_loop=loop or Loop(), board_chat=Store())


def _turn(brain, text):
    return post._board_turn(None, brain, text, {"use_ask": True})


def test_unset_the_turn_is_as_before_and_no_phrase_switches(mode):
    brain, seen = _brain(), []
    rec = {"answer": "x"}
    assert talk_turn.run(brain, "just the answer", lambda t: (seen.append(t), rec)[1]) is rec
    assert seen == ["just the answer"] and not hasattr(brain.chat, "talk_mode")
    out = _turn(brain, "Who is Paris?")
    assert "reply" not in out and "talk_mode" not in out and out["prose"] == "Paris is the capital of France."
    assert brain.ask_loop.calls == [None] and brain.board_chat.turns[-1][1] is out


def test_a_phrase_alone_is_confirmed_and_the_next_turn_follows_it(mode):
    mode("chatty")
    brain = _brain()
    conf = _turn(brain, "just the answer, please")
    assert conf == {"kind": "talk_mode", "question": "just the answer, please",
                    "reply": "Okay, just the answer from now on.", "talk_mode": "direct", "verified": False}
    assert brain.chat.talk_mode == "direct" and brain.ask_loop.calls == []      # nothing else was answered
    assert brain.board_chat.turns[-1][1] is conf                                 # kept in the board's chat
    rec = _turn(brain, "Who is Paris?")
    assert brain.ask_loop.calls == ["direct"] and rec["prose"] is None and "reply" not in rec
    assert rec["talk_mode"] == "direct"
    fr = _turn(brain, "explique")
    assert fr["reply"] == "D'accord, j'en dirai plus désormais." and brain.chat.talk_mode == "chatty"


def test_a_phrase_inside_a_question_switches_and_the_question_is_answered(mode):
    mode("direct")
    brain = _brain()
    rec = _turn(brain, "Can you explain who Paris is?")
    assert brain.chat.talk_mode == "chatty" and brain.ask_loop.calls == ["chatty"]
    assert rec["reply"] == "Paris is the capital of France."


def test_chatty_says_the_kept_paraphrase_and_the_answer_otherwise(mode):
    mode("chatty")
    kept = _turn(_brain(), "Who is Paris?")
    assert kept["reply"] == kept["prose"] == "Paris is the capital of France."
    refused = _turn(_brain(Loop(prose=None)), "Who is Paris?")              # the guard refused it: the answer is said
    assert "reply" not in refused and refused["answer"] == "Paris — capital of: France"
    own = talk_turn.said({"reply": "Mine.", "prose": "Other."}, "chatty")    # a record that already has its reply
    assert own["reply"] == "Mine."
    walk = talk_turn.said({"answer": "Ottawa", "verified": True, "prose": None}, "chatty")
    assert "reply" not in walk                                               # a walk has no paraphrase: as today


def test_the_certified_part_is_the_same_in_every_mode(mode):
    recs = []
    for m in (None, "direct", "chatty"):
        mode(m)
        recs.append(_turn(_brain(), "Who is Paris?"))
    assert len({tuple(repr(r.get(k)) for k in CERTIFIED) for r in recs}) == 1


def test_an_api_session_keeps_its_own_mode(mode):
    mode("chatty")
    brain, moods = _brain(), {}
    s1, s2 = Session("a", None), Session("b", None)
    with swapped(brain.chat, "s1", s1, moods):
        talk_turn.run(brain, "be brief", lambda t: {})
    with swapped(brain.chat, "s2", s2, moods):
        got2 = talk_turn.run(brain, "Who is Paris?", lambda t: {"mode": talk_mode.now()})
    with swapped(brain.chat, "s1", s1, moods):
        got1 = talk_turn.run(brain, "Who is Paris?", lambda t: {"mode": talk_mode.now()})
    assert got1["mode"] == "direct" and got2["mode"] == "chatty"
    assert getattr(brain.chat, "talk_mode", None) is None                    # the board's own chat is untouched


def test_clearing_the_board_chat_starts_in_the_default_mode(mode):
    mode("chatty")
    brain = _brain()
    brain.board = True
    _turn(brain, "be brief")
    assert talk_mode.of(brain.chat) == "direct"
    sent = []
    h = types.SimpleNamespace(path="/board/chat/clear", _send=lambda code, body: sent.append((code, body)))
    post.handle_post(h, brain)
    assert sent[0][0] == 200 and talk_mode.of(brain.chat) == "chatty"
