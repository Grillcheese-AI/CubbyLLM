"""Order 0092, addendum 2: the chat drafts' cap follows the sheet (CB_TALK_CAP: 64 tokens, 160 for an explanation; a
draft at its cap cut back to its last full sentence or dropped; none left, one more draw at the larger cap), and the
batch stops when two drafts that ended pass (CB_TALK_EARLY, read with the cap; the cut rows are not candidates). Off:
the drafts are drawn as before, at the chat's own cap, with nothing else passed."""
from __future__ import annotations

import types

import pytest

from cubbyllm.speech import chat_draws, talk_cap


@pytest.fixture
def flags(monkeypatch):
    def set_(cap=None, early=None):
        for k, v in (("CB_TALK_CAP", cap), ("CB_TALK_EARLY", early)):
            if v is None:
                monkeypatch.delenv(k, raising=False)
            else:
                monkeypatch.setenv(k, v)
    set_()
    return set_


def test_the_cap_follows_the_users_turn_and_a_full_sentence_is_kept(flags):
    assert not talk_cap.on() and not talk_cap.early()
    assert talk_cap.cap_for("Nice weather today.") == 64
    for more in ("Can you explain photosynthesis?", "Tell me more about it", "Why is the sky blue?",
                 "how does it work?", "Explique-moi ça", "Pourquoi le ciel est bleu ?"):
        assert talk_cap.cap_for(more) == 160, more
    assert talk_cap.cut_back("It is warm. The sun is out and the") == "It is warm."
    assert talk_cap.cut_back('She said "go!" and then we') == 'She said "go!"'
    assert talk_cap.cut_back("Version 3.5 is out, and it has") is None
    assert talk_cap.cut_back("No end at all") is None and talk_cap.cut_back("") is None
    assert talk_cap.larger(64, 200) == 160 and talk_cap.larger(160, 200) == 200
    flags(early="1")
    assert not talk_cap.early()                          # step 11 is read with step 10
    flags(cap="1", early="1")
    assert talk_cap.on() and talk_cap.early()


class _Emitter:
    def __init__(self, batches):
        self.batches, self.calls, self.last = list(batches), [], {}

    def emit_samples(self, prompt, n, max_new_tokens, system=None, temperature=0.7, seed=None, context=None, **kw):
        self.calls.append({"cap": max_new_tokens, **kw})
        raws, hits = self.batches.pop(0)
        self.last = {"hits": hits, "hit_limit": any(hits)}
        return raws


def _chat(batches):
    return types.SimpleNamespace(emitter=_Emitter(batches), max_new_tokens=200, _turns=0)


def test_off_the_drafts_are_drawn_as_before(flags):
    c = _chat([(["Hi there.", "Hello and"], [False, True])])
    got = chat_draws.draw(c, "p", 2, None, {}, 0.7, False, "Hi", passes=lambda r: True)
    assert got == [("Hi there.", False), ("Hello and", True)] and c.emitter.calls == [{"cap": 200}]
    assert not hasattr(c, "last_draws")


def test_the_cap_cuts_back_drops_and_draws_once_more_at_the_larger_cap(flags):
    flags(cap="1")
    c = _chat([(["It rains. And then the", "no sentence here", "Fine."], [True, True, False])])
    assert chat_draws.draw(c, "p", 3, None, {}, 0.7, False, "Hi") == [("It rains.", False), ("Fine.", False)]
    assert c.emitter.calls == [{"cap": 64}] and c.last_draws == {"cap": 64, "larger": None}
    c = _chat([(["one two three", "four five"], [True, True]), (["A whole reply."], [False])])
    assert chat_draws.draw(c, "p", 2, None, {}, 0.7, False, "Why is that?") == [("A whole reply.", False)]
    assert [x["cap"] for x in c.emitter.calls] == [160, 200] and c.last_draws == {"cap": 160, "larger": 200}


def test_the_early_stop_goes_to_the_seat_only_with_both_flags(flags):
    ok = lambda r: True                                  # noqa: E731
    flags(cap="1")
    c = _chat([(["Yes."], [False])])
    chat_draws.draw(c, "p", 4, None, {}, 0.7, False, "Hi", passes=ok)
    assert c.emitter.calls == [{"cap": 64}]
    flags(cap="1", early="1")
    c = _chat([(["Yes."], [False])])
    chat_draws.draw(c, "p", 4, None, {}, 0.7, False, "Hi", passes=ok)
    assert c.emitter.calls == [{"cap": 64, "until": ok}]


def test_the_processor_ends_the_batch_once_two_ended_rows_pass():
    torch = pytest.importorskip("torch")
    from cubbyllm.ops.grilly_seats import early_stop_processor
    EOS, START = 0, 2
    seen = []
    stop = early_stop_processor(START, EOS, lambda ids: seen.append(ids) or ids != [7], need=2, g=torch)
    scores = torch.zeros(4, 10)
    ids = torch.tensor([[1, 1, 5, 6], [1, 1, 7, 0], [1, 1, 5, 5], [1, 1, 8, 0]])      # rows 1 and 3 have ended
    assert torch.equal(stop(ids, scores), scores) and stop.ended == [1, 3] and stop.passed == [3]
    assert seen == [[7], [8]]                            # each row read once, its end cut
    ids = torch.tensor([[1, 1, 5, 6, 0], [1, 1, 7, 0, 0], [1, 1, 5, 5, 9], [1, 1, 8, 0, 0]])
    out = stop(ids, scores)                              # row 0 ends and passes: two, so every row's next token is </s>
    assert stop.forced and stop.ended == [1, 3, 0] and len(seen) == 3
    assert (out.argmax(1) == EOS).all() and torch.isinf(out[:, 1:]).all()


def test_the_seat_keeps_only_the_rows_that_ended_on_their_own(monkeypatch):
    torch = pytest.importorskip("torch")
    from cubbyllm.emit import talk as T
    from cubbyllm.ops import grilly_seats as ops
    monkeypatch.setattr(ops, "grilly", lambda: torch)
    script = {0: [5, 6, 7, 8], 1: [9, 0], 2: [4, 0], 3: [3, 3, 3, 3]}    # rows 1 and 2 end after two tokens

    class _Tk:
        def encode(self, text):
            return types.SimpleNamespace(ids=[1, 1])

        def decode(self, ids):
            return " ".join(f"w{i}." for i in ids)

    class _Trunk:
        eos, tokenizer, max_ctx = 0, _Tk(), 2048

        def generate(self, role, rows, max_new_tokens, temperature=0.0, seed=None, logits_processor=()):
            out = [list(r) for r in rows]
            for step in range(max_new_tokens):
                ids = torch.tensor(out)
                forced = any(getattr(p, "forced", False) for p in logits_processor) or bool(
                    [p(ids, torch.zeros(len(out), 10)) for p in logits_processor] and logits_processor[0].forced)
                for r, row in enumerate(out):
                    done = 0 in row[2:]
                    row.append(0 if done or forced else (script[r] + [0] * 9)[step])
                if all(0 in row[2:] for row in out):
                    break
            return [r[2:] for r in out]

    seat = T.Cubby450mTalk.__new__(T.Cubby450mTalk)
    seat.trunk, seat.role, seat.max_ctx, seat.last = _Trunk(), "talk", 2048, {}
    monkeypatch.setattr(T, "talk_prompt", lambda p, c: p)
    monkeypatch.setattr(T, "talk_answer", lambda raw, user: raw)
    got = seat.emit_samples("p", 4, max_new_tokens=8, until=lambda reply: True)
    assert got == ["w9.", "w4."] and seat.last["hits"] == [False, False]
    all4 = seat.emit_samples("p", 4, max_new_tokens=8)                   # no until: every row, as before
    assert len(all4) == 4
