"""cubbyllm/brain_route.py -- the brain's thalamus: does a turn need facts, which cortex takes it, a world looked up,
the help line. Split out of brain.py (order 0031) as a mixin of CubbyBrain, verbatim, with the patterns it reads.

Wired: WIRED (CubbyBrain).
"""
from __future__ import annotations

import re
from cubbyllm.speech.identity import (EMITTER_SYSTEM, T, guess_lang, is_identity_question,  # noqa: E402
                                      load_facts, voice_ok)
from .worlds.base import FactStore, route_world  # noqa: E402
from cubbyllm.reasoning.planner import normalize, parse_fact, parse_question, relation_matches  # noqa: E402
from .brain_memory import MemoryCortex

__wiring__ = "WIRED"


class BrainRoute:
    """CubbyBrain's thalamus and routing (a mixin; order 0031)."""

    @property
    def lookup_offer(self):
        """Order 0079's kept offer to look something up (``CB_ASK_COMMANDS=1``), or None. It is the conversation's, so
        it is kept on the chat, in `api_sessions.CONVERSATION` (order 0172: one session's offer was taken by another
        session's yes). With no sessions, the one chat's, as before."""
        return getattr(getattr(self, "chat", None), "lookup_offer", None)

    @lookup_offer.setter
    def lookup_offer(self, value) -> None:
        self.chat.lookup_offer = value

    def learn_world(self, name: str):
        """The world a taught fact goes into: the routed one. Under an API session whose taught facts are its owner's
        own, the owner's own fork of it, which the session layer hands in for the turn (``_own_world``, order 0172,
        `cubby_serve.learned_scope`)."""
        own = getattr(self, "_own_world", None)
        return own(name) if own is not None else self.worlds[name]

    # ── the thalamus: what needs FACTS, and what does not ───────────────────
    # Owner's shape (2026-09-02): input neurons (sense) -> THALAMUS (this) ->
    # the routed cortex -> CubbyTalk (the LLM speaks) -> routed again -> the
    # VM, or not. A turn that needs facts goes to the VM-verified reasoning
    # path; one that does not ("how are you", a joke, an opinion) is answered
    # by the model itself, modulated by the hormones only — our host guards
    # (voice rules, no base-model guard, no bio) still apply to the words.
    _HELP = re.compile(r"^\s*(help|aide|what can you do|que sais[- ]tu faire|que peux[- ]tu faire|qu'?est[- ]ce que tu (peux|sais) faire|"
                       r"quesse que tu (peux|sais) faire|tu peux faire quoi|c'est quoi que tu (peux|sais) faire)\b", re.I)   # Quebec phrasings (live, 2026-09-04)

    _QUESTION = re.compile(r"\?|^\s*(what|who|where|which|when|how many|how much|is|are|was|were|does|did|"
                           r"quel(le)?s?|qui|o[ùu]|combien|quand|est[- ]ce que)\b|\bwhich\b|\b(is|are|was|were) called\b", re.I)   # real queries: 'perth is the capital of which australian state', 'phase change from gas to solid is called'

    # a wh-FACT opening that does not ask Cubby to produce something wins over the creative words below:
    # 'who sang the theme song to that 70s show' is a fact question, not a request for a song (natural_questions slice, 2026-09-03)
    _WH_FACT = re.compile(r"^\s*(who|whom|whose|what|which|when|where|is|are|was|were|does|did|"   # subject-first yes/no too: 'is draft day the movie based on a true story'
                          r"qui|quel(le)?s?|quand|o[ùu]|est[- ]ce que)\b", re.I)          # not do/can/could/would: those carry the opinion and creative asks

    _ASK_TO_PRODUCE = re.compile(r"\b(write|sing|tell|make|compose|give|invent|create|draw) (me|us)\b|\b(can|could|would|will) you (write|sing|tell|make|compose|invent|create|draw)\b|"
                                 r"\b(what|which) (would|do) you (think|say|prefer|like)\b|"
                                 r"\b([ée]cris|chante|raconte|invente|compose)[- ](moi|nous)\b|\bpeux[- ]tu ([ée]crire|chanter|raconter|inventer)\b", re.I)

    _NO_FACTS = re.compile(r"\b(how are you|how do you feel|how('s| is) it going|what do you think|your opinion|"
                           r"(how |what )?would you (like|want|prefer|say)|do you want|would you|"
                           r"(tu )?(voudrais|aimerais|veux)[- ]?(tu)?|"
                           r"do you (like|love|enjoy|prefer)|favou?rite|tell me a joke|joke|riddle|poem|story|"
                           r"song|rhyme|write|imagine|pretend|sing|advice|should i|what would you|cheer me up|"
                           r"comment (vas[- ]tu|[çc]a va)|que penses[- ]tu|ton avis|tu (aimes|pr[ée]f[èe]res)|"
                           r"raconte|blague|devinette|po[èe]me|histoire|chanson|[ée]cris|imagine|conseil)\b", re.I)

    _CAPABILITY = re.compile(r"\b(do you know how to|can you|could you|are you able to|do you know (how|what|about)|"
                             r"sais[- ]tu|peux[- ]tu|pourrais[- ]tu|es[- ]tu capable)\b", re.I)

    # a procedural ask ("how can we implement svd?", "how do I add this to the training data?") is not a fact lookup:
    # the VM path has nothing to ground it on and answers the don't-know line — 5 of 40 real user turns went there
    # in the v9 talk probe (2026-09-04). Talk answers it under the guards.
    _HOWTO = re.compile(r"^\W*(how|what)('s| is| are)? (the best way to\b|(do|does|can|could|should|would|might) (i|we|you|one|someone|it)\b)|"
                        r"^\W*how to\b|^\W*comment (est[- ]ce qu'on|est[- ]ce que je|on|je|peut[- ]on|faire pour|puis[- ]je|fait[- ]on)\b", re.I)

    # everyday casual questions and first-person small talk that should never be ambushed into the fact VM:
    # checked after parse_question() so real fact-grammar questions still go to reasoning
    _CASUAL_Q = re.compile(
        r"\b(what(?:'s| is) (?:up|new|happening|going on)|how(?:'s| is) (?:your day|life|everything|your week|things)|"
        r"how (?:have you been|did your day go|was your day)|(?:are )?you (?:there|busy|okay|ok|alright|ready|awake)\b|"
        r"(?:wanna|want to|can we|let'?s) (?:chat|talk|hang out)|you know what i mean|"
        r"quoi de neuf|tu fais quoi|tu vas bien|[çc]a va(?: bien)?|on jase|on parle|bonne journ[ée]e|"
        r"t'en penses quoi)\b|"
        r"^\s*(?:right|isn't it|don't you think|you think|really|seriously|non|hein|vrai)\s*\?\s*$", re.I)

    _PERSONAL_STMT = re.compile(
        r"^\s*(?:i(?:'m|’m| am| was| have|'ve|’ve| had| just| feel| felt| love| hate| miss| went| got| tried| watched|"
        r" played| made| ate| drank| slept| worked| had a)\b|my\s+\w+|"
        r"je\s+(?:suis|vais|me sens|pense|trouve|viens|travaille|regarde|joue)\b|"
        r"j['’](?:ai|aime|adore|en ai|suis)\b|m(?:on|a|es)\s+\w+)", re.I)

    def needs_facts(self, text: str, kept: dict | None = None) -> tuple[bool, str]:
        """Does answering need facts about the world? Facts: a question the
        fact grammar parses, or a wh-question that is not about Cubby himself
        or a matter of taste. No facts: identity turns, feelings, opinions,
        creative asks, casual chat, small talk. `kept` (else `self.lookup_offer`): the
        offer to look it up the last reply made, or its request for details."""
        from cubbyllm.reasoning import parse_question
        from .reasoning import ask_commands, ask_self    # order 0079, items 6 and 7 (CB_ASK_SELF, CB_ASK_COMMANDS)
        kept = kept if kept is not None else getattr(self, "lookup_offer", None)
        if ask_commands.on() and ask_commands.answer_to(kept, text):   # a yes to the offer, or the details asked for
            return True, ask_commands.LOOKUP_ROUTES[0 if kept["kind"] == "offer" else 1]
        if ask_commands.on() and ask_commands.is_command(text):   # "look up X", "do you know who X is": a lookup
            return True, "a request to look something up"
        q = ask_commands.question_after(text) if ask_commands.on() else None
        if q and q != text and self.needs_facts(q, kept)[0]:   # "hi cubby! quick question, when was X born?" went "about
            return True, "a question after a greeting"         # Cubby himself" (9 of 9 fact plans, 0079's API test)
        if ask_self.on() and ask_self.about_you(text):   # "where have you traveled?": Cubby's own, never the world's
            return False, "about Cubby himself"
        if is_identity_question(text):
            return False, "about Cubby himself"
        if self._HOWTO.search(text):                     # "how can we implement svd?": procedural, no fact to ground -> talk
            return False, "a how-to, not a fact"       # before the grammar: "what is the best way to learn piano?" parses as a fact shape
        if parse_question(text) is not None:
            return True, "the fact grammar parses it"
        from .reasoning import fact_route                # order 0170 (CB_FACT_ROUTE=1): "could you give me X's P?" and
        names_p = fact_route.on() and fact_route.asks(text) is not None   # "tell me X's P." ask the store; off, as before
        from .reasoning import talk_route                # order 0173 (CB_TALK_ROUTE=1): a framed property of a
        why_p = fact_route.WHY if names_p else talk_route.WHY_FRAMED     # subject, any case, there too
        names_p = names_p or (talk_route.on() and talk_route.framed(text))
        if self._CAPABILITY.search(text):                # "do you know how to write code?" (live misroute 2026-09-03): about Cubby, not the world
            return (True, why_p) if names_p else (False, "about Cubby himself")
        plain = talk_route.unnamed(text) if talk_route.on() else text    # order 0173: a name is not a song
        if self._CASUAL_Q.search(plain):
            return False, "casual chat"
        if self._NO_FACTS.search(plain) and not (self._WH_FACT.search(text) and not self._ASK_TO_PRODUCE.search(text)):
            return False, "a feeling, opinion or creative ask"
        if self._QUESTION.search(text):            # order 0173 (CB_TALK_ROUTE=1): a question that names nothing,
            got = talk_route.question(text) if talk_route.on() else None   # to Cubby or of the person, is not the
            if got is not None:                                            # world's (talk_route's rules 2 and 3)
                return got
            from .speech import fact_kinds               # 0079 (CB_FACT_KINDS): only a question asking for a fact;
            if fact_kinds.on() and not fact_kinds.asks_fact(text):   # 29 chat messages with a "?" went to the lookup
                return False, "chat with a question in it"           # in the API test, all empty
            return True, "a question about the world"
        if self._PERSONAL_STMT.search(text):
            return False, "casual chat"
        return (True, why_p) if names_p else (False, "small talk")

    def route(self, text: str) -> dict:
        """Learn-detect, commands, plugin cortices, then the thalamus:
        needs facts -> reasoning (the VM path; an unknown answer is the
        don't-know line, never improvised); no facts -> talk (the model,
        hormones only). Confident retrieval also engages reasoning. The
        interface (text + state in, cortex out) is the slot the spikeybrain
        SNN port fills: under ``CB_SNN_INPUT`` (order 0097, ``cubbyllm/snn/inlet.py``) the input fires the neurons
        first, the record goes on the route as ``afferent``, and the spikes' readout decides facts or talk (today's
        rule below the readout's line). Off: as before."""
        from .snn import inlet
        if not inlet.on():
            return self._route(text, None)
        s = inlet.sense(self, text)
        return {**self._route(text, s), "afferent": s.record}

    def _route(self, text: str, s) -> dict:
        fact = MemoryCortex.detect(text)
        if fact is not None:
            return {"cortex": "memory", "fact": fact, "score": 1.0, "needs_facts": True}
        if self._HELP.search(text):
            return {"cortex": "help", "score": 1.0, "needs_facts": False}
        if is_identity_question(text):                   # about Cubby himself (his name, his world, a greeting): he answers, no VM, no plugin
            return {"cortex": "talk", "score": 1.0, "needs_facts": False, "why": "about Cubby himself"}
        best_c, best_m = None, 0.0
        for name, cortex in self.cortices.items():
            m = float(cortex.match(text)) if hasattr(cortex, "match") else 0.0
            if m > best_m:
                best_c, best_m = name, m
        # a plugin takes a statement at >= 0.5 but a QUESTION only at 1.0 (its own
        # words): "how would you like a plugin to explore the web?" is a question
        # to Cubby, not a game command (live misroute, 2026-09-02)
        question = bool(self._QUESTION.search(text)) or is_identity_question(text) or bool(self._NO_FACTS.search(text))
        if best_c is not None and (best_m >= 1.0 or (best_m >= 0.5 and not question)):
            return {"cortex": best_c, "score": best_m, "needs_facts": False}
        from .reasoning import ask_commands              # a yes to the offer to look it up asks the offer's question
        if s is None:
            facts, why, spiked = (*self.needs_facts(text), False)
        else:
            from .snn import inlet
            facts, why, spiked = inlet.thalamus(self, text, s)
        asked = ask_commands.answer_to(getattr(self, "lookup_offer", None), text) if why in ask_commands.LOOKUP_ROUTES else None
        q, extra = asked or text, ({"ask": asked} if asked else {})
        world, score = route_world(self.worlds, q, self.oracle)
        tau_eff = self.chat.chem.modulate_threshold(self.route_tau)
        if facts:
            hit = self.lookup_world(q)                   # an exact hop-0 hit in a world's triple index beats any similarity (exp_m4, 2026-09-04)
            if hit is not None:
                return {"cortex": "reasoning", "world": hit, "score": 1.0, "tau_eff": round(tau_eff, 3),
                        "needs_facts": True, "why": "lookup", **extra}
        # confident retrieval engages reasoning only for residual small talk: a definite no-facts read (about Cubby,
        # a feeling, a creative ask) stands whatever the store resembles ('do you know how to write code?' hit an
        # 'audio album ... write you a song' fact at 0.377 > tau 0.319 and was answered 'audio album', 2026-09-03)
        from .reasoning import talk_route                # order 0173 (CB_TALK_ROUTE=1): retrieval needs a name; a
        if why == talk_route.WHY_PERSON:                 # question about the person is the brain's `own`, refused
            return {"cortex": "own", "score": score, "tau_eff": round(tau_eff, 3), "needs_facts": False, "why": why}
        named = not talk_route.on() or talk_route.retrieves(text)
        if facts or (not spiked and score >= tau_eff and why == "small talk" and named):   # the spikes decide both (0097)
            return {"cortex": "reasoning", "world": world, "score": score, "tau_eff": round(tau_eff, 3),
                    "needs_facts": True, "why": why if facts else "retrieval", **extra}
        return {"cortex": "talk", "score": score, "tau_eff": round(tau_eff, 3), "needs_facts": False, "why": why}

    def lookup_world(self, text: str) -> str | None:
        """The first mounted world whose triple index holds a fact serving the question's hop 0 — exact, so it
        wins over retrieval similarity; None when the question does not parse or no world has such a fact."""
        plan = parse_question(text)
        if plan is None:
            return None
        for name, w in self.worlds.items():
            lookup = getattr(w, "lookup", None)
            if lookup is not None and lookup(plan, 0, None):
                return name
        return None

    def help_line(self, lang: str) -> str:
        games = [n for n in self.cortices]
        n = sum(len(getattr(w, "texts", [])) for w in self.worlds.values())   # a count, never a world's name (0016)
        worlds = f"{n} faits" if lang == "fr" else f"{n} facts"
        if lang == "fr":
            return (f"Je peux répondre à des questions sur ce que je sais ({worlds}), retenir un fait "
                    f"(« retiens que X est la capitale de Y »)"
                    + (f", et jouer : dis « explore 30 » ou « status » ({', '.join(games)})." if games else "."))
        return (f"I can answer questions about what I know ({worlds}), remember a fact "
                f"('remember that X is the capital of Y')"
                + (f", and play: say 'explore for 30' or 'status' ({', '.join(games)})." if games else "."))
