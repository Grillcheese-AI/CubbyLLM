"""Order 0172 (reopened, item 5): with sessions (``CB_API_ROLES=1``) every turn that can reach a shared object runs
under the one turn lock, so a per-call record on it (a source's ``last``) is written and read in one turn and never
reaches another session's record. Three requests at once, on one source whose ``facts`` writes its ``last`` and waits
before the caller reads it back: two API sessions' turns and an ``/ask``. Each record must carry its own."""
from __future__ import annotations

import io
import json
import threading
import time

from cubby_serve import post, rule_api


class Source:
    """A shared source: `facts` rewrites `last`, as `WikidataSource.facts` does; the caller reads it after."""

    def __init__(self):
        self.last: dict = {}

    def facts(self, entity):
        self.last = {"how": entity}
        time.sleep(0.05)
        return []


def _fetch(src, text):
    src.facts(text)
    time.sleep(0.05)                       # the caller reads `last` after the call, as learn.py's fetch step does
    return (src.last or {}).get("how")


class Loop:
    def __init__(self, src):
        self.src = src

    def ask(self, text, **kw):
        return {"question": text, "answer": None, "verified": False, "reason": "x", "how": _fetch(self.src, text)}


class Brain:
    def __init__(self):
        self.src = Source()
        self.ask_loop, self.chat, self.napper = Loop(self.src), None, None

    def turn(self, text, feedback=None, **kw):
        return {"reply": "ok", "kind": "chat", "how": _fetch(self.src, text)}


class Handler:
    def __init__(self, path, body):
        raw = json.dumps(body).encode("utf-8")
        self.path, self.headers, self.rfile, self.sent = path, {"Content-Length": str(len(raw))}, io.BytesIO(raw), []
        self.cubby = None

    def _send(self, code, out):
        self.sent.append((code, out))

    def _who(self):
        return "audit"                     # the whole record back, `how` included


def test_one_turns_last_never_reaches_another_turns_record(monkeypatch):
    monkeypatch.setenv("CB_API_ROLES", "1")
    brain = Brain()
    reqs = [("/turn", {"messages": [{"role": "user", "content": f"alpha {i}"}]}) for i in range(3)] + \
           [("/turn", {"messages": [{"role": "user", "content": f"bravo {i}"}]}) for i in range(3)] + \
           [("/ask", {"text": f"charlie {i}"}) for i in range(3)]
    hs = [Handler(p, b) for p, b in reqs]
    ts = [threading.Thread(target=post.handle_post, args=(h, brain)) for h in hs]
    for t in ts:
        t.start()
    for t in ts:
        t.join(10)
    got = []
    for (path, body), h in zip(reqs, hs):
        code, rec = h.sent[-1]
        asked = body.get("text") or body["messages"][0]["content"]
        got.append((asked, code, rec.get("how")))
    assert all(code == 200 for _a, code, _h in got), got
    assert [a for a, _c, how in got if how != a] == [], got


def test_without_sessions_nothing_is_locked(monkeypatch):
    monkeypatch.delenv("CB_API_ROLES", raising=False)
    brain = Brain()
    h = Handler("/ask", {"text": "delta"})
    post.handle_post(h, brain)
    assert h.sent[-1][1]["how"] == "delta" and getattr(brain, "_rule_store", None) is None


def test_the_turn_lock_is_reentrant():
    st = rule_api.RuleStore()
    with st.turn_lock:
        got = st.turn_lock.acquire(timeout=1)    # a door inside the API's turn takes it again on the same thread
        if got:
            st.turn_lock.release()
    assert got


def _source(tmp_path):
    from cubbyllm.sources.wikidata import WikidataSource
    (tmp_path / "_choices.json").write_text(json.dumps({"k": {"a": {"item": "Q1", "t": 1}}}), encoding="utf-8")
    return WikidataSource(cache_dir=tmp_path, offline=True, use_choices=True)


def test_with_sessions_the_choice_ledger_neither_learns_nor_binds(tmp_path, monkeypatch):
    """Order 0172 (reopened, item 3): `WikiResolve.choices` is refused at boot with sessions, as the inlet was."""
    from types import SimpleNamespace
    from cubby_serve.learned_scope import refuse_choices
    src = _source(tmp_path)
    before = (tmp_path / "_choices.json").read_bytes()
    assert src.choices                                  # without sessions it is read, as serving reads it today
    monkeypatch.setenv("CB_API_ROLES", "1")
    refuse_choices(SimpleNamespace(source=src))
    assert src.use_choices is False and src.choices == {}
    for asker in ("a", "b", "c", "d"):
        src.choose("Paris", "Q90", among=["Q90", "Q830149"], asker=asker)
    assert src.preferred("Paris", ["Q90", "Q830149"], asker="e") is None and src.choices == {}
    assert (tmp_path / "_choices.json").read_bytes() == before     # the file is not written


def test_without_sessions_the_choice_ledger_is_as_before(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cubby_serve.learned_scope import refuse_choices
    monkeypatch.delenv("CB_API_ROLES", raising=False)
    src = _source(tmp_path)
    refuse_choices(SimpleNamespace(source=src))
    assert src.use_choices is True and src.choices == {"k": {"a": {"item": "Q1", "t": 1}}}


def _napping(brain, lock_file, guard):
    """A nap on the shared source, as practice's steps run: each step fetches and reads `last` back after."""
    from cubbyllm.reasoning import naps
    read, started = [], threading.Event()

    def step(i):
        started.set()                      # a step is in flight
        read.append((f"nap {i}", _fetch(brain.src, f"nap {i}")))
    steps = [lambda i=i: step(i) for i in range(6)]
    brain.napper = naps.Napper(work=lambda: iter(steps), idle=0.0, lock=lock_file, guard=guard)
    return brain.napper, read, started


def test_a_nap_step_in_flight_never_reaches_a_sessions_record(monkeypatch, tmp_path):
    """Order 0172 (reopened, Cowork 00:22): the nap takes the turn lock with sessions, around each step."""
    monkeypatch.setenv("CB_API_ROLES", "1")
    brain = Brain()
    nap, read, started = _napping(brain, tmp_path / "card.lock", lambda: rule_api.store_of(brain).turn_lock)
    t_nap = threading.Thread(target=nap.nap)
    t_nap.start()
    assert started.wait(10)                # a step is in flight when the turns come
    reqs = [("/turn", {"messages": [{"role": "user", "content": f"alpha {i}"}]}) for i in range(3)] + \
           [("/ask", {"text": f"charlie {i}"}) for i in range(2)]
    hs = [Handler(p, b) for p, b in reqs]
    ts = [threading.Thread(target=post.handle_post, args=(h, brain)) for h in hs]
    for t in ts:
        t.start()
    for t in ts + [t_nap]:
        t.join(10)
    got = [((b.get("text") or b["messages"][0]["content"]), h.sent[-1][1].get("how")) for (_p, b), h in zip(reqs, hs)]
    assert read and [a for a, how in read if how != a] == [], read
    assert [a for a, how in got if how != a] == [], got
    assert nap.log[-1]["ended"] == "stopped by a turn" and nap.log[-1]["steps"] < 6


def test_the_mount_hands_the_nap_the_turn_lock_only_with_sessions(monkeypatch, tmp_path):
    import contextlib
    from types import SimpleNamespace
    from cubby_serve import naps_mount
    from cubbyllm.reasoning import naps, practice
    monkeypatch.setenv("CB_NAPS", "1")
    monkeypatch.setattr(naps.Napper, "start", lambda self: self)
    monkeypatch.setattr(practice, "Practice", lambda *a, **k: SimpleNamespace(done=set(), work=lambda r: iter(())))
    args = SimpleNamespace(history=str(tmp_path / "h.jsonl"), learned=None)
    for roles, want in (("1", "turn"), ("0", "none")):
        monkeypatch.setenv("CB_API_ROLES", roles)
        brain = Brain()
        brain.emitter = brain.ask_loop.emitter = None
        n = naps_mount.mount(brain, args, log=lambda *_: None)
        held = n.guard()
        got = "turn" if held is rule_api.store_of(brain).turn_lock else "none" if isinstance(
            held, contextlib.nullcontext) else repr(held)
        assert got == want
