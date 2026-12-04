"""stage_times -- where an ask's time goes, on its record (order 0092, step 1; ``CB_STAGE_TIMES=1``). Off, nothing is
wrapped and the record is unchanged; on, the loop's own parts are wrapped once, on its first ask, and each ask
record gets ``times``: per stage, the seconds (``s``), the calls (``n``) and the stage's own counts. Nothing that
decides an answer reads them.

Stages (a stage holds the ones run inside it):
- ``emit``: the programs seat with the host's slot work around it (``emit talk``: the talk seat's, inside a profile);
  ``decode:<role>`` the trunk's decodes per seat (``tokens``): ``decode:programs``, ``decode:talk``;
- ``profile``: the host's profile shape ("who is X?"), its lookups and the talk paraphrase inside it;
  ``paraphrase``: the talk adapter's sentence (``kept`` when the guard kept it);
- ``walk``: the walk with learning -- the source's fetches and the VM's runs inside; ``vm``: each CubeLang run;
- ``wikidata``: the source's transport (``fetched``: calls that went out; the rest came from the cache);
  ``wikidata net``: the network inside it; the difference is the pause after each call and the cache's disk. With
  ``CB_WD_PARALLEL=1`` the calls sent together count as one stretch (``together``: how many), network and all;
- ``web``: the web behind Wikidata; ``web reader``: the local model reading a page;
- ``namesakes``: which item a shared name is, after the walk; ``checks``: the tense, "as of" and hedge checks;
- ``talk text``: the talk seat's prompt and answer text around its decode; ``gc``: the collector's passes (``full``);
  ``first token:<role>``: a decode's prompt read and first step (grilly2's streamer, passed only while a clock runs).
A chat turn (``CubbyBrain.turn``, ``clock(brain, chat=True)``): see ``mount_chat``.
``total``: the whole ask on this clock (the record's ``wall_s`` is taken before the namesake pick and the checks, so
it leaves them out); ``unaccounted``: the total less its top stages (emit, profile, walk, namesakes, checks), each counted once:
a top stage run inside another (the re-walk the "as of" check asks for) is timed under its name, not summed again.

Per thread: an ask on another thread neither reads nor writes this one's clock.

Wired: WIRED (``ask.AskLoop.ask``; ``validation/exp_0092_serving.py`` reads the records).
"""
from __future__ import annotations

import contextlib
import functools
import os
import threading
import time

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

TOP = ("emit", "profile", "walk", "namesakes", "checks", "mood", "route", "candidates", "mediate")
_local = threading.local()


def on() -> bool:
    return os.environ.get("CB_STAGE_TIMES") == "1"


def _cur() -> dict | None:
    return getattr(_local, "times", None)


def add(stage: str, seconds: float, **counts) -> None:
    t = _cur()
    if t is None:
        return
    s = t.setdefault(stage, {"s": 0.0, "n": 0})
    s["s"] += seconds
    s["n"] += 1
    for k, v in counts.items():
        s[k] = s.get(k, 0) + v


def timed(stage, fn, counts=None):
    """`fn` wrapped: each call's seconds go to `stage` (a name, or ``(args, kwargs) -> name``); ``counts(result,
    args, kwargs) -> {name: n}`` adds the stage's own counts. Outside an ask's clock the call is untouched."""
    if getattr(fn, "__stage__", None):
        return fn

    @functools.wraps(fn)
    def wrap(*a, **k):
        if _cur() is None:
            return fn(*a, **k)
        name = stage(a, k) if callable(stage) else stage
        outer = name in TOP and not getattr(_local, "in_top", False)   # a top stage inside another (the re-walk the
        if outer:                                                      # checks run) is timed, not summed twice
            _local.in_top = True
        t, out = time.perf_counter(), None
        try:
            out = fn(*a, **k)
            return out
        finally:
            dt = time.perf_counter() - t
            add(name, dt, **(counts(out, a, k) if counts else {}))
            if outer:
                _local.in_top = False
                _cur()["_top"] = _cur().get("_top", 0.0) + dt
    wrap.__stage__ = stage
    return wrap


def _trunks(emitter) -> list:
    """The trunks a loop's emitter decodes on (a split emitter's seats share one)."""
    out, todo, seen = [], [emitter], set()
    while todo:
        x = todo.pop()
        if x is None or id(x) in seen:
            continue
        seen.add(id(x))
        if hasattr(x, "generate") and hasattr(x, "adapter_dirs"):
            out.append(x)
            continue
        todo += list((getattr(x, "adapters", None) or {}).values()) + [getattr(x, "inner", None), getattr(x, "trunk", None)]
    return out


def _wikidata_class() -> None:
    from ..sources.wikidata import WikidataSource
    if getattr(WikidataSource._get, "__stage__", None):
        return
    get = WikidataSource._get

    def _get(self, params):
        if _cur() is not None and self.fetch is not None and not getattr(self.fetch, "__stage__", None):
            self.fetch = timed("wikidata net", self.fetch)
        before = self.calls
        t = time.perf_counter()
        try:
            return get(self, params)
        finally:
            if _cur() is not None:
                add("wikidata", time.perf_counter() - t, fetched=self.calls - before)
    _get.__stage__ = "wikidata"
    WikidataSource._get = _get
    from ..sources import wikidata_parallel as par       # CB_WD_PARALLEL: calls in flight on other threads, timed here
    ga = par.get_all                                     # as one stretch of the ask (the workers carry no clock)

    def get_all(src, params):
        if _cur() is None or not par.on() or len(params) < 2:
            return ga(src, params)
        before, t = src.calls, time.perf_counter()
        try:
            return ga(src, params)
        finally:
            add("wikidata", time.perf_counter() - t, fetched=src.calls - before, together=len(params))
    get_all.__stage__ = "wikidata"
    par.get_all = get_all


def mount(loop) -> None:
    """Wrap the loop's parts once (instance attributes; the Wikidata source's transport for its class)."""
    if getattr(loop, "_stage_times", False):
        return
    loop._stage_times = True
    _decodes(loop.emitter)
    loop.emitter.emit = timed(lambda a, k: "emit talk" if (k.get("context") or {}) and isinstance(k.get("context"), dict)
                              and k["context"].get("role") == "talk" else "emit", loop.emitter.emit)
    loop.profile = timed("profile", loop.profile)
    loop.paraphrase = timed("paraphrase", loop.paraphrase, lambda out, a, k: {"kept": int(bool(out))})
    loop._run_fn = timed("vm", loop._run_fn)
    loop._checked = timed("checks", loop._checked)
    setup = loop._walk_setup

    def _walk_setup(*a, **k):
        plan, source, learn, one_item = setup(*a, **k)
        return plan, source, timed("walk", learn), one_item
    loop._walk_setup = _walk_setup
    from . import ask as ask_mod                         # the namesakes' two steps are the ask module's functions
    ask_mod.after_walk = timed("namesakes", ask_mod.after_walk)
    ask_mod.also = timed("namesakes", ask_mod.also)
    web = getattr(loop, "web", None)
    if web is not None:
        web.facts = timed("web", web.facts)
        if getattr(web, "reader", None) is not None and hasattr(web.reader, "read"):
            web.reader.read = timed("web reader", web.reader.read)
    from ..emit import talk                              # the talk seat's text work around its decode: step 1 found
    talk.talk_prompt = timed("talk text", talk.talk_prompt)   # 10.7 s outside the decode at its first use
    talk.talk_answer = timed("talk text", talk.talk_answer)
    _wikidata_class()
    _gc()


class _First:
    """grilly2's streamer, reading only when the first new token comes: the prompt is its first ``put``."""

    def __init__(self) -> None:
        self.t0, self.puts, self.first = time.perf_counter(), 0, None

    def put(self, _ids) -> None:
        self.puts += 1
        if self.puts == 2:
            self.first = time.perf_counter() - self.t0

    def end(self) -> None:
        pass


def _decodes(emitter) -> None:
    """Each trunk's decodes: ``decode:<role>`` (``tokens``, ``rows``) and ``first token:<role>`` (the prompt read and
    the first step, through grilly2's streamer, handed in only while a clock runs)."""
    for trunk in _trunks(emitter):
        gen = trunk.generate
        if getattr(gen, "__stage__", None):
            continue

        def generate(role, rows, *a, _gen=gen, **k):
            if _cur() is None or "streamer" in k:
                return _gen(role, rows, *a, **k)
            first, t, out = _First(), time.perf_counter(), None
            try:
                out = _gen(role, rows, *a, streamer=first, **k)
                return out
            finally:
                add(f"decode:{role}", time.perf_counter() - t, tokens=sum(len(r) for r in out or []), rows=len(rows),
                    steps=max((len(r) for r in out or []), default=0))   # a batch's rows all run every step
                if first.first is not None:
                    add(f"first token:{role}", first.first)
        generate.__stage__ = "decode"
        trunk.generate = generate


def mount_chat(brain) -> None:
    """A chat turn's parts (``CubbyBrain.turn``): ``mood`` (the appraisal and the hormones), ``route``, ``candidates``
    (the prompt, the draws and their guards), ``mediate`` (the VM's say and the choice); inside them ``prompt`` (the
    system, the history, the talk context), ``talk text``, ``decode:talk`` and ``first token:talk``, ``guards``."""
    if getattr(brain, "_stage_times_chat", False):
        return
    brain._stage_times_chat = True
    chat = brain.chat
    brain.sense = timed("mood", brain.sense)
    brain.route = timed("route", brain.route)
    chat.candidates = timed("candidates", chat.candidates)
    chat.mediate = timed("mediate", chat.mediate)
    chat._guard = timed("guards", chat._guard)
    chat.with_history = timed("prompt", chat.with_history)
    chat.talk_context = timed("prompt", chat.talk_context)
    from ..speech import chat as chat_mod
    chat_mod.identity_system = timed("prompt", chat_mod.identity_system)
    from ..emit import talk
    talk.talk_prompt = timed("talk text", talk.talk_prompt)
    talk.talk_answer = timed("talk text", talk.talk_answer)
    _decodes(getattr(chat, "emitter", None))
    _gc()


def _gc() -> None:
    """The garbage collector's passes inside an ask, as the stage ``gc`` (``full``: the generation-2 ones)."""
    import gc
    if any(getattr(cb, "__stage__", None) for cb in gc.callbacks):
        return
    started = {}

    def cb(phase, info):
        if _cur() is None:
            return
        if phase == "start":
            started[threading.get_ident()] = time.perf_counter()
        elif threading.get_ident() in started:
            add("gc", time.perf_counter() - started.pop(threading.get_ident()), full=int(info.get("generation") == 2))
    cb.__stage__ = "gc"
    gc.callbacks.append(cb)


@contextlib.contextmanager
def clock(loop, chat: bool = False):
    """One ask's clock on this thread: yields the times dict to fill (None when the flag is off: nothing wrapped).
    `loop` None: the clock alone, nothing mounted (a bench timing its own parts); `chat`: `loop` is a brain, and its
    chat turn is what is timed."""
    if not on():
        yield None
        return
    if loop is not None:
        mount_chat(loop) if chat else mount(loop)
    old = _cur(), getattr(_local, "in_top", False)
    _local.times, _local.in_top = {"_t0": time.perf_counter()}, False
    try:
        yield _local.times
    finally:
        _local.times, _local.in_top = old


def rounded(times: dict) -> dict:
    """The record's ``times``: seconds to the millisecond; ``total``, the ask as this clock saw it (the record's
    ``wall_s`` stops before the namesake pick and the checks); ``unaccounted``, the total less the top stages."""
    total = time.perf_counter() - times["_t0"]
    out = {k: {kk: round(vv, 3) if isinstance(vv, float) else vv for kk, vv in v.items()}
           for k, v in sorted(times.items()) if not k.startswith("_")}
    out["total"] = {"s": round(total, 3)}
    out["unaccounted"] = {"s": round(total - times.get("_top", 0.0), 3)}
    return out
