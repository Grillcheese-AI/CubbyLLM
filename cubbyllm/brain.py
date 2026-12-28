"""cubbyllm/brain.py -- the brain, wired end to end (moved from standin/serve.py in order 0031; the server builds it
in cubby_serve/build.py).

Wired: WIRED (the server builds it: cubby_serve.build.build_serve).

The turn is a brain pipeline (owner's shape, 2026-08-31):

    input ──► sense (appraisal → the cubemind neurochemistry ODE; hormones
              modulate ROUTING CAUTION via modulate_threshold, never facts)
          ──► fast route (the SNN slot: today a lexical + retrieval read —
              the interface is shaped for the spikeybrain SNN port, and this
              implementation does NOT claim to be one)
          ──► cortex router ──► the right cortex:
                MemoryCortex     "remember that …" / a bare template fact —
                                 gate (parse, contradiction, dedup) → world
                                 .add() → the trained Evt write through the
                                 VM → it is retrievable NEXT turn (live
                                 learning, host-store durable)
                ReasoningCortex  plan+walk the routed world (measured CoT
                                 pipeline, tau_vm=0.2202/tau_ret=0.5959) →
                                 Facts block → v3 emitter (CotChain opening
                                 prefilled) → VM → ground check + consistency
                                 gate (a verified walk that disagrees vetoes)
                plugin cortices  mounted MindForge-style (cubbyverse mounts
                                 its world models / game here; it imports us,
                                 never the reverse)
                TalkCortex       CubbyChat — the DEFAULT, and the only EXIT:
    every spoken reply, from ANY cortex, leaves through CubbyTalk's ASK
    (`CubbyChat.mediate`) — the VM rejects a reply it was not offered, and
    the voice rules + the verbatim don't-know line hold whatever is mounted.
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
import time

# split out in order 0031 (tools/split_module.py); re-exported so importers do not change
from .brain_reasoning import PROGRAM_PREFIX, ReasoningCortex, _THINK_RE, _clean, tail_matches  # noqa: F401
from .brain_memory import MemoryCortex, _LEARN_EN, _LEARN_FR, _WH_OPEN  # noqa: F401
from .brain_route import BrainRoute

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

__wiring__ = "WIRED"

from cubbyllm.emit.format import answer_fn, shim_isolver, wrap_role_prompt  # noqa: E402
from .speech.chat import CubbyChat  # noqa: E402
from cubbyllm.emit.talk import ContextualEmitter  # noqa: E402
from cubbyllm.speech.identity import (EMITTER_SYSTEM, T, guess_lang, is_identity_question,  # noqa: E402
                                      load_facts, voice_ok)
from .worlds.base import FactStore, route_world  # noqa: E402

from cubbyllm.reasoning import answer as pipeline_answer  # noqa: E402
from cubbyllm.reasoning.planner import normalize, parse_fact, parse_question, relation_matches  # noqa: E402


# ── the brain: sense → fast route → cortex router → cortex → CubbyTalk ─────
class CubbyBrain(BrainRoute):
    """One Cubby: one hormonal state, mounted worlds and cortices, and one
    speech exit (CubbyTalk's ASK). `CubbyServe` is the back-compat alias."""

    def __init__(self, emitter, retriever, store_texts: list[str] | None = None,
                 facts: dict | None = None, exe: str | None = None,
                 route_tau: float = 0.30, k_facts: int = 3,
                 tau_vm: float = ReasoningCortex.TAU_VM,
                 tau_ret: float = ReasoningCortex.TAU_RET, appraiser=None, talk_emitter=None) -> None:
        # ONE trunk interface, theta = f(c) shaped (2026-09-03): every cortex calls `self.emitter.emit(...,
        # context=<role>)` — "programs" for the VM path (reasoning, memory writes, forge, the game),
        # "talk" for the words (chat, the perception reads, the thought verbalizer). A `ContextualEmitter`
        # resolves the role to an adapter (v8: two fine-tunes on one base — one model for both was measured
        # to interfere: identity fell in v5, forge decision in v6, arithmetic 0.825 -> 0.75 -> 0.675 as the
        # chat volume grew); a single model ignores the context; the 2B trunk will condition on it. Callers
        # never pick weights (guardrail 2: the trunk drops in behind the same interface).
        if hasattr(emitter, "resolve") and hasattr(emitter, "adapters"):   # already contextual (duck-typed: `emitter` vs `standin.emitter` import paths)
            self.emitter = emitter
        elif talk_emitter is not None and talk_emitter is not emitter:
            self.emitter = ContextualEmitter({"programs": emitter, "talk": talk_emitter}, default="programs")
        else:
            self.emitter = emitter                        # one model, both roles (pre-v8 behaviour)
        self.facts = facts or load_facts()
        self.exe = exe
        self.route_tau = float(route_tau)
        self.worlds: dict[str, object] = {"facts": retriever}   # FactStore or bare callable
        self.oracle = None                               # the worlds layer's gate (`mount_oracle`); None = MoWM v0 routing, no possibility check
        self.store_texts = store_texts if store_texts is not None else getattr(retriever, "texts", [])
        self.chat = CubbyChat(self.emitter, self.facts, exe=exe, appraiser=appraiser)   # TalkCortex + the speech exit
        self.mediate_chat = False                        # no-facts turns skip the VM (task/learn/help answers still go through the ASK)
        self.reason = ReasoningCortex(self.emitter, exe=exe, k_facts=k_facts,
                                      tau_vm=tau_vm, tau_ret=tau_ret)
        self.memory = MemoryCortex(self.emitter, self.facts, exe=exe)
        self.cortices: dict[str, object] = {}                   # plugin cortices: match/handle
        self._observers: list = []
        self.events: collections.deque = collections.deque(maxlen=500)   # the console feed
        self._event_i = 0

    def trace(self, kind: str, **data) -> None:
        """One console-visible event. Bounded; `serve_api` streams these so a
        demo window can SHOW the reasoning and actions as they happen."""
        self._event_i += 1
        self.events.append({"i": self._event_i, "t": round(time.time(), 3),
                            "kind": kind, **data})

    # ── plugin mount (MindForge style: plugins sit on top, never inside) ────
    def mount(self, plugin) -> None:
        if hasattr(plugin, "bind"):                      # hand the plugin the brain it sits on
            plugin.bind(self)
        for name, world in plugin.worlds().items():
            if name in self.worlds:
                raise ValueError(f"world name already mounted: {name}")
            self.worlds[name] = world
        for name, cortex in (plugin.cortices() if hasattr(plugin, "cortices") else {}).items():
            if name in self.cortices:
                raise ValueError(f"cortex name already mounted: {name}")
            self.cortices[name] = cortex
        if hasattr(plugin, "on_turn"):
            self._observers.append(plugin)

    def mount_oracle(self, oracle) -> None:
        """The world model behind the worlds (`cubbyllm.bridges.possibility.PossibilityOracle`): MoWM's
        adapter, or `StorePossibility(self.worlds)` when MoWM is not installed. From then on `route` asks
        it first, and every store that has an `oracle` slot judges its adds through it (impossible ->
        refused and ledgered, uncovered -> latent). One oracle per brain; mounting again replaces it."""
        from cubbyllm.bridges.possibility import PossibilityOracle
        if not isinstance(oracle, PossibilityOracle):
            raise TypeError(f"{oracle!r} is not a PossibilityOracle: it needs possible(), route(), worlds()")
        self.oracle = oracle
        for w in self.worlds.values():
            if hasattr(w, "oracle"):
                w.oracle = oracle
        self.trace("oracle", worlds=list(oracle.worlds())[:16], kind=type(oracle).__name__)


    # ── one turn ────────────────────────────────────────────────────────────
    def sense(self, user_text: str) -> None:
        """The turn's first step: appraisal -> the hormone ODE. The harness calls it before it routes and
        frames the turn (the row records the state at turn start); a plain `turn` calls it itself."""
        self.trace("user", text=user_text)
        self.chat.nudge(user_text)                       # sense: appraisal -> ODE
        self.trace("sense", signals=getattr(self.chat, "signals", None),
                   state=dict(self.chat.state), emotion=self.chat.emotion)

    def turn(self, user_text: str, feedback: str | None = None, route: dict | None = None,
             sensed: bool = False) -> dict:
        from .reasoning import stage_times               # order 0092 (CB_STAGE_TIMES=1): the turn's stages on its
        with stage_times.clock(self, chat=True) as times:    # record; off: None, nothing wrapped
            rec = self._turn(user_text, feedback, route, sensed)
            if times is not None:
                rec["times"] = stage_times.rounded(times)
        return rec

    def _turn(self, user_text: str, feedback: str | None, route: dict | None, sensed: bool) -> dict:
        if not sensed:
            self.sense(user_text)
        from .speech import turn_lang                    # order 0173 (CB_TALK_ROUTE=1): read by its characters; off,
        lang = turn_lang.of(user_text)                   # guess_lang
        dont_know = T(self.facts, "dont_know_line", lang)
        route = route or self.route(user_text)           # the harness senses and routes once, outside the frame, then hands the route in
        self.trace("route", **route)
        cortex = route["cortex"]
        from .reasoning import math_turn                 # order 0119 (CB_MATH_HELPER=1): explicit mathematics, found by
        maths = math_turn.answer(user_text) if math_turn.on() else None    # the grammar, goes to the helper, then the VM
        from .worlds import request_world                # order 0145 (CB_REQUEST_KIND=1): imagine, make (the reality
        kind, made = request_world.at_turn(self, user_text, feedback, maths)    # world's laws checked) or ask
        from .reasoning import premise                   # order 0135 (CB_PREMISE_CHECK=1): a stated premise the store
        held = made or (premise.turn(self, user_text, route, feedback) if premise.on() and maths is None   # does not
                        and kind != "imagine" else None)    # confirm; never an imagined world's premise (0145)
        from .reasoning import claim_turn                # order 0017 (CB_CLAIM_CHECK=1): a claim asked to be agreed with
        held = held or (claim_turn.turn(self, user_text, route, feedback, dont_know)
                        if claim_turn.on() and maths is None else None)   # gets the ask loop's verdict on it
        agreed = held if held is not None and held.get("handoff") else None     # order 0137 (CB_PREMISE_HANDOFF=1): it
        if agreed is not None:                                                   # does: the turn reads only its question
            held, user_text = None, agreed["question"]
            route = self.route(user_text)
            self.trace("route", **route)
            cortex = route["cortex"]
            maths = math_turn.answer(user_text) if math_turn.on() else None

        if maths is not None:
            said = math_turn.line(maths)
            rec = self.chat.mediate(user_text, [said, dont_know] if said else [dont_know], rejected=[], feedback=feedback)
            rec.update({"kind": "math", "math": maths,
                        "task": {"speak_ok": said is not None, "vm_answer": said, "verdict": maths.get("how")}})
        elif held is not None:                           # refused, saying what the store holds (or the name asked back)
            rec = held
        elif cortex == "talk":                             # no facts at stake: the model speaks, hormones only
            self._opinion_facts(user_text)               # 0079 (CB_OPINION_FACTS=1): "do you like the Hobbit?"
            rec = self.chat.turn(user_text, feedback, mediate=self.mediate_chat)
            self.chat.turn_facts = None
            rec["kind"] = "chat"
        elif cortex == "own":                            # order 0173: about the person, never the world store; no
            rec = self.chat.mediate(user_text, [dont_know], rejected=[], feedback=feedback)   # facts of their own
            rec["kind"] = "own"                          # are kept apart from the world's: refused, in their language
        elif cortex == "help":
            line = self.help_line("fr" if re.search(r"\b(aide|que sais)", user_text, re.I) else lang)
            rec = self.chat.mediate(user_text, [line, dont_know] if voice_ok(line, self.facts) else [dont_know],
                                    rejected=[], feedback=feedback)
            rec["kind"] = "help"
        elif cortex == "memory":
            world = self.learn_world(route.get("world", "facts"))
            learn = self.memory.learn(user_text, route["fact"], world)
            self.trace("learn", fact=learn["fact"], accepted=learn["accepted"],
                       reason=learn["reason"], vm_written=learn["vm_written"])
            offered = ([learn["line"], dont_know] if learn["line"] and voice_ok(learn["line"], self.facts)
                       else [dont_know])
            rec = self.chat.mediate(user_text, offered, rejected=[], feedback=feedback)
            rec.update({"kind": "learn", "learn": learn})
        elif cortex == "reasoning" and route.get("plan"):  # order 0120 (CB_THINK=1): `plans`, the step loop under
            from .reasoning import plan_turn             # 0078's vote; only a proposed route carries "plan"
            task = plan_turn.answer(self, user_text)
            offered = ([task["vm_answer"], dont_know] if task["speak_ok"] else [dont_know])
            rec = self.chat.mediate(user_text, offered, rejected=[], feedback=feedback)
            rec.update({"kind": "task", "task": task})
        elif cortex == "reasoning":
            task = self.reason.task_answer(route.get("ask") or user_text, self.worlds[route["world"]], trace=self.trace,
                                           allow_flat=(route.get("score", 0.0) >= route.get("tau_eff", 1.0)))
            offered = ([task["vm_answer"], dont_know] if task["speak_ok"] else [dont_know])
            rec = self.chat.mediate(user_text, offered, rejected=[], feedback=feedback)
            rec.update({"kind": "task", "task": task})
            self._keep_facts(task, rec)
        else:                                            # a mounted plugin cortex
            res = self.cortices[cortex].handle(user_text) or {}
            raw = [c for c in res.get("offered", []) if c and voice_ok(c, self.facts)]
            rec = self.chat.mediate(user_text, raw + [dont_know], rejected=[], feedback=feedback)
            rec.update({"kind": f"plugin:{cortex}", "plugin": res.get("meta")})

        rec["route"] = route
        rec.update({"request_kind": kind} if kind else {})    # order 0145: imagine, make or ask
        if agreed is not None:
            rec["premise"] = agreed["premise"]
        from .affect import stress_axis                  # order 0130 (CB_HPA=1): a program the VM caught, or a turn out of
        stress_axis.after_turn(getattr(getattr(self, "chat", None), "chem", None), rec)   # its wall time, raises the axes
        from .reasoning import ask_commands              # order 0079 (CB_ASK_COMMANDS=1): the router keeps the reply's
        if ask_commands.on():                            # offer to look it up, or its request for details after one
            self.lookup_offer = ask_commands.pending(rec.get("reply") or "", user_text,
                                             looked_none="ask" in route and not (rec.get("task") or {}).get("speak_ok"))
        # the brain's own "I don't know" marker, on every cortex: the harness counts a turn as SPOKEN unless this is
        # set (preflight 2026-09-29 counted the dont-know line as speech and refused to serve on 5 correct refusals)
        rec["dont_know"] = bool(rec.get("reply") == dont_know or rec.get("spoke_safe"))
        rec["signals"] = getattr(self.chat, "signals", None)
        rec["emotion"] = self.chat.emotion
        from .speech.audience import LeakGuard                   # sources are internal (order 0016): the last check at the mouth
        loop = getattr(self, "ask_loop", None)
        guard = getattr(loop, "guard", None) or LeakGuard()
        said, hits = guard.check(rec.get("reply"), {"answer": (rec.get("task") or {}).get("vm_answer"), "learned": []})
        if hits:                                         # cut where it only named a source; refused (I don't know) otherwise
            rec.update(guard=hits, reply=said if said is not None else dont_know, dont_know=said is None or rec["dont_know"])
        from .affect import outcomes                    # order 0127 (CB_MOOD_OUTCOMES=1): the verdict moves the hormones
        if outcomes.on():
            outcomes.after_turn(self, user_text, rec)
        from .snn import homeostasis as balance          # order 0130 step 3 (CB_UNIT_SURVIVAL=1): a certified turn
        if balance.survival_on():                        # feeds the text neurons that fired on it
            balance.after_turn(self, rec)
        self.trace("speak", turn_kind=rec["kind"], reply=rec["reply"],
                   offered=len(rec.get("offered", [])), register=rec.get("register"))
        for obs in self._observers:
            try:
                obs.on_turn(dict(rec))
            except Exception as e:                       # a plugin must not kill the turn
                rec.setdefault("plugin_errors", []).append(f"{getattr(obs, 'name', obs)}: {e}")
        return rec

    def _opinion_facts(self, user_text: str) -> None:
        """Order 0079 (``CB_OPINION_FACTS=1``, with ``CB_TALK_FORMAT=2``, whose prompt has Facts lines; Nick,
        2026-12-03): an opinion asked about a named subject also asks the brain's ask loop about the subject, never the
        web (its fallbacks are set aside for the call), and the talk turn gets what it walked as its Facts lines
        (`ask_opinion`; `ChatState.talk_context`, `CubbyChat._guard`). Off, or no loop: none, as before."""
        from .emit import talk_format
        from .reasoning import ask_opinion
        self.chat.turn_facts = None
        loop = getattr(self, "ask_loop", None)
        subj = ask_opinion.subject(user_text) if ask_opinion.on() and talk_format.on() and loop is not None else None
        if not subj:
            return
        saved, loop.fallbacks = getattr(loop, "fallbacks", []), []
        try:
            got = loop.ask(ask_opinion.question(subj, ask_opinion.lang_of(user_text)))
        finally:
            loop.fallbacks = saved
        self.chat.turn_facts = ask_opinion.facts(got) or None
        self.trace("opinion facts", subject=subj, facts=len(self.chat.turn_facts or []))

    def _keep_facts(self, task: dict, rec: dict) -> None:
        """Under the talk seat's second shape (``CB_TALK_FORMAT=2``, order 0079, test40's 00530), the facts a spoken
        answer stood on stay for the conversation: the talk context renders them as ``Facts so far``, so a turn that
        doubts one still sees it. Off: nothing is kept."""
        from .emit import talk_format
        if not (talk_format.on() and task.get("speak_ok")) or rec.get("reply") != task.get("vm_answer"):
            return
        from .reasoning.planner import normalize, parse_fact
        kept = self.chat.__dict__.setdefault("facts_kept", [])
        for f in task.get("facts") or ():
            t = parse_fact(f)
            if t is not None and normalize(t.obj) == normalize(task["vm_answer"]) and f not in kept:
                kept.append(f)

    # back-compat for the selftest and tests
    def task_answer(self, question: str) -> dict:
        return self.reason.task_answer(question, self.worlds["facts"])


CubbyServe = CubbyBrain
