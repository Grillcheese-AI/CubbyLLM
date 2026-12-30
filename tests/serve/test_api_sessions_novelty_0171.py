"""Order 0171, found by its determinism line: the novelty baseline (order 0079, ``CB_MOOD_REGULATION=1``) is the
conversation's, so a new session starts without one and one session's turns never move another's."""
import pytest

from cubby_serve import api_sessions as A

Q = "Could you give me Chelbi Belkahia's place of birth?"
O = "Could you give me Lynn Thijssen's place of birth?"


class _Emitter:
    def generate(self, prompt, **kw):
        return "x"


def _chat():
    from cubbyllm.speech import chat
    from cubbyllm.speech import identity as idn
    return chat.CubbyChat(_Emitter(), idn.load_facts())


@pytest.fixture(autouse=True)
def _regulated(monkeypatch):
    monkeypatch.setenv("CB_MOOD_REGULATION", "1")


def _first_turn(c, sid, s, moods, text):
    with A.swapped(c, sid, s, moods):
        c.nudge(text)
        return c.chem.modulate_threshold(0.30), getattr(c, "_novelty_seen", "absent")


def test_a_new_session_starts_without_a_novelty_baseline():
    assert A.fresh()["_novelty_seen"] is None and "_novelty_seen" in A.CONVERSATION


def test_one_sessions_turns_do_not_move_anothers_first_turn():
    c, moods = _chat(), {}
    alone = _first_turn(c, "a", A.Session(None, None), moods, Q)          # a first turn, nothing before it
    c2, moods2 = _chat(), {}
    for t in (O, O, O):
        _first_turn(c2, "b", A.Session(None, None), moods2, t)           # three other sessions' turns ...
    after = _first_turn(c2, "c", A.Session(None, None), moods2, Q)       # ... then a new session's first turn
    assert after == alone                                                # 0.29964 both (before: 0.30539)


def test_a_session_keeps_its_own_baseline_and_the_chat_keeps_its_own():
    c, moods, s = _chat(), {}, A.Session(None, None)
    c._novelty_seen = 0.9                                                # the chat's own (a turn without a session)
    _first_turn(c, "a", s, moods, Q)
    assert c._novelty_seen == 0.9                                        # restored after the session's turn
    assert s.chat["_novelty_seen"] is not None                           # the session kept its own
