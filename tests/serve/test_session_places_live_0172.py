"""Order 0172, item 0, the live check: session turns on a brain built on the CPU (a fake seat, the real chat, the real
brain, a store a taught fact can join), with the flags that write per-turn state on, change only attributes
`session_places` places, and none it places ``boot``. Each attribute is compared by a fingerprint of its value, three
levels down into containers and objects, so a list filled in place shows as a change; one placed ``boot`` is compared
by identity (an object built at boot, such as a seat, writes on itself in a turn: those writes are
`session_places.HELD`'s, scanned in the code by `test_session_places_0172`)."""
from __future__ import annotations

import collections

from cubby_serve import api_sessions as A
from cubby_serve import session_places as P

FLAGS = {"CB_MOOD_REGULATION": "1", "CB_CHAT_CARE": "1", "CB_ASK_COMMANDS": "1", "CB_STRESS_BUDGET": "1",
         "CB_HPA": "1", "CB_TALK_SEED": "1", "CB_TALK_WHOLE": "1", "CB_TALK_FORMAT": "2", "CB_MOOD_OUTCOMES": "1"}
TURNS = ("hello there", "I am so scared, I can't stop shaking and I feel hopeless",
         "Quuxville is the capital of Fnordovia", "what is the capital of germany?", "tell me something nice")


class Seat:
    name = "fake"

    def __init__(self):
        self.last: dict = {}

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        self.last = {"hit_limit": False}
        return "That sounds lovely."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["That sounds lovely."] * n


def _fp(v, depth=3, seen=None):
    """A comparable picture of `v`: containers and objects' own attributes, `depth` levels down."""
    seen = set() if seen is None else seen
    if v is None or isinstance(v, (bool, int, float, str, bytes)):
        return v
    if id(v) in seen or depth == 0 or callable(v) and not hasattr(v, "__dict__"):
        return type(v).__name__
    seen = seen | {id(v)}
    if isinstance(v, dict):
        return ("dict", tuple(sorted((repr(k), _fp(x, depth - 1, seen)) for k, x in v.items())))
    if isinstance(v, (list, tuple, collections.deque)):
        return (type(v).__name__, tuple(_fp(x, depth - 1, seen) for x in v))
    if isinstance(v, (set, frozenset)):
        return ("set", tuple(sorted(repr(x) for x in v)))
    if hasattr(v, "tobytes") and hasattr(v, "shape"):
        return ("array", v.tobytes())
    d = getattr(v, "__dict__", None)
    if isinstance(d, dict) and not isinstance(v, type):
        return (type(v).__name__, tuple(sorted((k, _fp(x, depth - 1, seen)) for k, x in d.items())))
    return type(v).__name__


def _picture(obj, table: dict) -> dict:
    return {k: (("same", id(v)) if P.place(table, k) == "boot" else _fp(v)) for k, v in vars(obj).items()}


def _changed(before: dict, after: dict) -> set:
    return {k for k in set(before) | set(after) if before.get(k, "<absent>") != after.get(k, "<absent>")}


def build(monkeypatch):
    for k, v in FLAGS.items():
        monkeypatch.setenv(k, v)
    from cubbyllm.brain import CubbyBrain
    from cubbyllm.worlds.base import FactStore
    b = CubbyBrain(Seat(), FactStore(["berlin is the capital of germany"]), route_tau=0.3)
    b.chat.casual_fallback = True
    return b


def test_session_turns_change_only_placed_attributes(monkeypatch):
    brain = build(monkeypatch)
    moods, sessions = {}, {"a": A.Session("ana", None), "b": A.Session("bo", None)}
    changed, kinds, leaked = {"chat": set(), "brain": set()}, set(), set()
    for i, text in enumerate(TURNS * 2):
        sid = "a" if i % 2 == 0 else "b"
        owner0 = _picture(brain.chat, P.CHAT)                                     # the owner's own chat, outside
        with A.swapped(brain.chat, sid, sessions[sid], moods):
            chat0, brain0 = _picture(brain.chat, P.CHAT), _picture(brain, P.BRAIN)   # inside: every write the turn
            kinds.add(brain.turn(text).get("kind"))                                  # makes
            changed["chat"] |= _changed(chat0, _picture(brain.chat, P.CHAT))
            changed["brain"] |= _changed(brain0, _picture(brain, P.BRAIN))
        leaked |= _changed(owner0, _picture(brain.chat, P.CHAT))
    own = sorted(k for k in leaked if P.place(P.CHAT, k) in ("conversation", "mood"))
    assert not own, f"a session's turn left its {own} on the owner's chat"
    for what, table in (("chat", P.CHAT), ("brain", P.BRAIN)):
        unplaced = sorted(k for k in changed[what] if k not in table)
        boot = sorted(k for k in changed[what] if P.place(table, k) == "boot")
        assert not unplaced, f"a turn changed the {what}'s {unplaced}, which session_places does not place"
        assert not boot, f"a turn changed the {what}'s {boot}, which session_places places as boot"
    assert {"chat", "learn", "task"} <= kinds                                    # talk, a taught fact, a question
    assert {"_novelty_seen", "_turns", "talk_dropped", "signals"} <= changed["chat"] and "worlds" in changed["brain"]
