"""Order 0141 tests: core-facts reflex, full self-record context, and chooser grounding."""
from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

from cubbyllm.affect import saying
from cubbyllm.brain import CubbyBrain
from cubbyllm.reasoning import core_facts
from cubbyllm.speech import cubby_record
from cubbyllm.speech.chat import CubbyChat
from cubbyllm.speech.identity import load_facts
from cubbyllm.worlds.base import FactStore

_FLAGS = ("CB_CORE_FACTS", "CB_FULL_RECORD_CTX", "CB_NO_QUESTION_BIAS", "CB_CUBBY_RECORD",
          "CB_TALK_FORMAT", "CB_TALK_MOOD", "CB_OPINION_FACTS")


def _clear(monkeypatch):
    for k in _FLAGS:
        monkeypatch.delenv(k, raising=False)


class _DummyEmitter:
    def emit(self, *args, **kwargs):
        return "Hello!"


def test_flags_off_preserve_existing_behaviour(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_CUBBY_RECORD", "1")
    chat = CubbyChat(_DummyEmitter(), facts=load_facts())
    chat.history.append({"user": "Hi", "reply": "Hey! How are you?"})
    ctx = chat.talk_context("who are you?", "en")
    assert set(ctx.keys()) == {"facts", "question"}
    assert ctx["facts"] == cubby_record.block("en")
    assert not cubby_record.is_about_cubby("what's your mood?")
    assert saying.social_reach("Nice one?") == pytest.approx(0.25)

    brain = CubbyBrain(_DummyEmitter(), FactStore(["Marie Curie — field: physics."]))
    assert core_facts.populate(brain, "My daughter reads Marie Curie") is False


def test_full_record_ctx_keeps_history_mood_and_full_record(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_FULL_RECORD_CTX", "1")
    monkeypatch.setenv("CB_CUBBY_RECORD", "1")
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    monkeypatch.setenv("CB_TALK_MOOD", "1")
    chat = CubbyChat(_DummyEmitter(), facts=load_facts())
    chat.history.append({"user": "Tell me about cats.", "reply": "Cats are curious!"})

    from cubbyllm.speech.identity import asks_about_cubby
    for q in ("what's your mood?", "do you have feelings?", "who are your makers?",
              "what are your limits?", "quelles sont tes limites ?"):
        assert asks_about_cubby(q)
        lang = "fr" if "quelles" in q else "en"
        ctx = chat.talk_context(q, lang)
        assert ctx["turns"][0] == ("user", "Tell me about cats.")
        assert ctx["turns"][1] == ("assistant", "Cats are curious!")
        assert ctx["turns"][-1] == ("user", q)
        assert "mood" in ctx and "shade" in ctx and "seems" in ctx
        labels = {r for _, r, _ in ctx["facts"]}
        if lang == "en":
            assert {"feelings", "not yet", "runs on", "architecture"} <= labels
        else:
            assert {"sentiments", "pas encore", "tourne sur", "architecture"} <= labels


def test_core_facts_ask_loop_never_uses_web_fallbacks_and_restores(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_CORE_FACTS", "1")
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    seen_fallbacks = []

    class _StubLoop:
        def __init__(self):
            self.fallbacks = ["web_stub"]

        def ask(self, q):
            seen_fallbacks.append(list(self.fallbacks))
            return {
                "verified": True,
                "trace": ["The Hobbit — author: J. R. R. Tolkien"],
            }

    brain = CubbyBrain(_DummyEmitter(), FactStore([]))
    brain.ask_loop = _StubLoop()
    assert core_facts.populate(brain, "My daughter is reading The Hobbit tonight") is True
    assert seen_fallbacks and all(fb == [] for fb in seen_fallbacks)
    assert brain.ask_loop.fallbacks == ["web_stub"]
    assert brain.chat.turn_facts == ["The Hobbit — author: J. R. R. Tolkien"]

    # Also restores fallbacks if loop.ask raises
    class _BoomLoop:
        def __init__(self):
            self.fallbacks = ["web_stub"]

        def ask(self, q):
            assert self.fallbacks == []
            raise RuntimeError("boom")

    brain.ask_loop = _BoomLoop()
    with pytest.raises(RuntimeError, match="boom"):
        core_facts.populate(brain, "Tell me about The Hobbit")
    assert brain.ask_loop.fallbacks == ["web_stub"]


def test_core_facts_factstore_skips_latent_rows(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_CORE_FACTS", "1")
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    store = FactStore([])
    verified = "physics is the field of Marie Curie"
    latent = "violet is the favorite color of Marie Curie"
    store.add(verified)
    store.add(latent)
    store.provenance[store._key(verified)] = "wikidata"
    store.provenance[store._key(latent)] = "web (latent)"

    brain = CubbyBrain(_DummyEmitter(), store)
    assert core_facts.populate(brain, "We talked about Marie Curie today") is True
    assert brain.chat.turn_facts == [verified]


def test_turn_grounded_backs_user_and_facts_not_inventions(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_CORE_FACTS", "1")
    monkeypatch.setenv("CB_CUBBY_RECORD", "1")
    chat = CubbyChat(_DummyEmitter(), facts=load_facts())
    chat.turn_facts = ["The Hobbit — published: 1937"]
    user_text = "My friend Alice lent me The Hobbit"
    backed = core_facts.turn_grounded(chat, user_text)

    assert saying.claim_surface("Alice lent a classic published in 1937", grounded=backed) == 0.0
    assert saying.claim_surface("Rome was founded in 1650", grounded=backed) > 0.0

    # Also covers about_cubby record lines
    self_backed = core_facts.turn_grounded(chat, "who are you?")
    assert saying.claim_surface("Built by GrillCheese Research Lab", grounded=self_backed) == 0.0


def test_no_question_bias_dampens_only_after_question_reply(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("CB_NO_QUESTION_BIAS", "1")
    mod = {"caution": 0.0, "novelty": 0.0, "effort": 0.0, "social": 1.0, "value": 1.0}
    cands = ["Glad that helped.", "Glad that helped?"]

    after_q, detail_q = saying.rank(cands, mod, history=["How was your day?"])
    social_by_text = {row["text"]: row["social"] for row in detail_q["scored"]}
    assert social_by_text["Glad that helped?"] == social_by_text["Glad that helped."]

    after_dot, detail_dot = saying.rank(cands, mod, history=["Sounds good."])
    social_dot = {row["text"]: row["social"] for row in detail_dot["scored"]}
    assert social_dot["Glad that helped?"] == pytest.approx(social_dot["Glad that helped."] + 0.25)

    empty_hist, detail_empty = saying.rank(cands, mod, history=[])
    social_empty = {row["text"]: row["social"] for row in detail_empty["scored"]}
    assert social_empty["Glad that helped?"] == pytest.approx(social_empty["Glad that helped."] + 0.25)
    assert after_dot[0] == "Glad that helped?"
    assert after_q[0] == "Glad that helped."
    assert empty_hist[0] == "Glad that helped?"
