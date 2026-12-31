"""cubby_serve/session_places.py -- order 0172, item 0: where everything a turn writes lives, so that each API session
(``CB_API_ROLES=1``, `api_sessions`) is its own. Nothing here acts: it is the inventory, and
`tests/serve/test_session_places_0172.py` fails on any write the code makes that it does not place, or on a place
that no longer matches the code.

The places:
- ``conversation``: each session's own (`api_sessions.CONVERSATION`, swapped in for its turn).
- ``mood``: its company's or user's (`api_sessions.MOOD`, Nick, 2026-11-13).
- ``turn``: written fresh in every turn before anything reads it; nothing carries to the next turn.
- ``boot``: set at boot, by a mount, or by the owner's own tools; an API turn never writes it.
- ``shared``: one for every session, on purpose (the reason says why).
- ``mistaken``: shared by mistake. Order 0172 moved each one it found to its place; a write placed here fails
  the inventory's test until it is fixed.
- ``learned``: what Cubby learns from people (a taught fact, an episode, the striatum's values). Each store is in the
  scope its setting names (`learned_scope.SCOPE`): by default the owner's own, the user signed in, else the session
  (Cowork, 2026-12-27 20:28), swapped in for the owner's turns. One with no scope yet (the inlet's balance) is
  refused at boot with sessions (`learned_scope.refuse_unscoped`, Cowork, 21:04).

Wired: STANDALONE (the inventory; its test reads it).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"

PLACES = ("conversation", "mood", "turn", "boot", "shared", "mistaken", "learned")
_STAGES = "CB_STAGE_TIMES wraps the method once (stage_times.mount_chat)"
_BOOT = "set when the chat is built or the server boots"

# what is written on the chat (`CubbyChat`, `ChatState`), by any module
CHAT = {
    "history": ("conversation", "the exchange the seat sees and the replies are ranked against"),
    "_seen_vocab": ("conversation", "the words this user has used (the appraisal's novelty)"),
    "last_choice": ("conversation", "how the last reply was chosen"),
    "last_rejection": ("conversation", "what the last turn's filter refused"),
    "talk_mode": ("conversation", "the mode this user set (order 0118)"),
    "_novelty_seen": ("conversation", "the novelty this conversation brings (0079; order 0171 found it shared)"),
    "lookup_offer": ("conversation", "the offer to look something up (0079); order 0172 moved it here from the brain"),
    "chem": ("mood", "the hormone ODE"),
    "afferent": ("mood", "the user's state as read"),
    "state": ("mood", "the hormones the turn reads"),
    "signals": ("mood", "the last appraisal"),
    "rules": ("turn", "rule_api sets the session's rule stack for its turn and restores the old one after"),
    "turn_rules": ("turn", "built by every candidates call, read in the same chat turn"),
    "_said_back": ("turn", "set with turn_rules and read only beside it"),
    "_said_lang": ("turn", "set by every candidates call"),
    "_seed_draw": ("turn", "talk_seed.new_turn starts it at every turn (CB_TALK_SEED)"),
    "talk_dropped": ("turn", "talk_whole.new_turn starts it at every turn (CB_TALK_WHOLE)"),
    "talk_echo": ("turn", "talk_echo.new_turn starts it at every turn (CB_TALK_NO_ECHO)"),
    "_echo_seed": ("turn", "chat_draws.draw clears it at every turn and its first draw sets it (CB_TALK_NO_ECHO)"),
    "last_draws": ("turn", "rewritten by every draw; the record reads it after the turn"),
    "turn_facts": ("turn", "the brain sets it before a talk turn and clears it after"),
    "_rule_vm": ("shared", "the VM session that checks rules, opened once; it keeps no turn's words"),
    "_turns": ("conversation", "the talk draws that seed the next with CB_TALK_SEED off (order 0172: one user's "
                               "traffic moved another's reply)"),
    "_care_high": ("conversation", "CB_CHAT_CARE: a high-distress turn earlier in it; not in the mood, so it never "
                                   "reaches a colleague through the company's mood (order 0172)"),
    "facts_kept": ("conversation", "CB_TALK_FORMAT=2: the facts its spoken answers stood on (order 0172)"),
    "watch": ("conversation", "CB_EYE: the video watched, the owner's own chat's; a session has none (order 0172)"),
    "watch_lines": ("conversation", "CB_EYE: the video's lines, the owner's own chat's; a session has none (0172)"),
    **{k: ("boot", _BOOT) for k in ("emitter", "facts", "grounded", "exe", "appraiser", "max_new_tokens",
                                    "n_candidates", "casual_fallback", "history_turns")},
    **{k: ("boot", _STAGES) for k in ("candidates", "mediate", "_guard", "with_history", "talk_context")},
}

# what is written on the brain (`CubbyBrain`, `BrainRoute`, its cortices), by any module
BRAIN = {
    "events": ("shared", "the event feed; GET /events is audit-only (audience.AUDIT_PATHS)"),
    "_event_i": ("shared", "the event feed's counter"),
    "_rule_store": ("shared", "the store of sessions and rule books; each session's own is inside it"),
    "lookup_offer": ("conversation", "a property since order 0172, kept on the chat in its conversation (one "
                                     "session's offer was taken by another's 'yes')"),
    "worlds": ("learned", "mounted at boot; a session's turn reads its owner's, with their own fork of the world "
                          "they teach into (learned_scope 'facts')"),
    "outcome_striatum": ("learned", "CB_MOOD_OUTCOMES: a session's turn moves its owner's own (learned_scope "
                                    "'outcomes')"),
    "_own_world": ("turn", "learned_scope hands it in for a session's turn and takes it off after (order 0172)"),
    "_snn_inlet": ("learned", "CB_SNN_INPUT: its neurons. Their balance (CB_UNIT_SURVIVAL, CB_SNN_HOMEOSTASIS) "
                              "moves with every turn, so it is refused at boot with sessions (learned_scope)"),
    "watches": ("boot", "the owner's watch jobs (CB_EYE)"),
    **{k: ("boot", _BOOT) for k in (
        "emitter", "facts", "exe", "route_tau", "oracle", "store_texts", "chat", "mediate_chat",
        "reason", "memory", "cortices", "_observers", "k_facts", "tau_vm", "tau_ret", "ask_loop", "board", "auth",
        "news_archive", "board_chat", "pac_live", "warm", "boot_steps", "harness", "_harness_wired", "laws",
        "ledger", "plugins", "napper", "practice", "route_seat")},
    **{k: ("boot", _STAGES) for k in ("_stage_times_chat", "sense", "route")},
}

# what the objects a served brain holds write on themselves outside __init__ (the ask loop, the harness, the seats,
_SURVIVAL = ("balance", "events", "good_run", "latent", "sat_run", "seen", "silent_run", "state")
_INLET = ("the inlet's balance, moved by every turn: refused at boot with sessions (learned_scope.refuse_unscoped) "
          "until Nick rules on sharing what is learned")
# the stores, the learners), as "Class.attr"; `HELD_CLASSES` are the classes the test scans
_CNT = "a counter"
_STORE = ("the shared world: what the sources gave outside sessions; with sessions a turn writes its owner's overlay "
          "(owner_world) and its owner's fork of the worlds they teach into (learned_scope 'facts')")
_FETCHED = "relations the sources name (never the asker's words: tests/serve/test_store_text_0172.py), for every asker"
_OVERLAY = ("with sessions, the owner's overlay of the loop's world (owner_world): what their turns fetch, a fact's "
            "subject spelled as they spelled it, is theirs; the shared world behind changes only outside sessions")
_LEARNS = "the ask loop's (0083) and the outcomes' (0127) learning: under sessions, the owner's own (learned_scope)"
_CALL = "a per-call record, rewritten by every call and read after it in the same request (the turn lock, 0172)"
_CACHE_OF = "a cache of what a public service said (a label, robots.txt, a claim's dissent): the same for every asker"
_WEB = ("facts fetched from sites, kept across days: public knowledge, like AskDated.known; with sessions each owner's "
        "own over these (0175, the overlay rule), so these change only outside sessions")
_MOOD_OWN = "the mood's own object: api_sessions.new_mood builds one for each company or user"
HELD = {
    "AskLoop._graph": ("turn", "set and cleared within one ask"),
    "AskLoop.calls": ("shared", _CNT),
    **{f"{c}.known": ("shared", _FETCHED) for c in ("AskDated", "AskRelation")},
    **{f"{c}.world": ("learned", _OVERLAY) for c in ("AskDated", "AskRelation", "AskLoop")},
    "OverlayIndex._reused": ("learned", _OVERLAY),
    "OverlayFacts.own": ("learned", _OVERLAY),
    "_Union.own": ("learned", _OVERLAY),
    "AskMemory._forms": ("shared", "a cache of word forms"),
    **{f"AskMemory.{a}": ("boot", "loaded at boot (load_held, load_learned)") for a in ("contested", "known", "world")},
    "AskMemory.history": ("shared", "every record (the sleep cycle's input); one kept in an API session's turn "
                                    "carries it, and feedback finds it only from that session (order 0172)"),
    "AskLoop.turn_session": ("turn", "rule_api sets the session for its turn and clears it after (order 0172)"),
    "AskLoop.fallbacks": ("turn", "set aside for an opinion's ask and put back (CubbyBrain._opinion_facts)"),
    **{f"AskLoop.{a}": ("learned", "mounted at boot (ask_recall.mount); a session's turn gets its owner's own fork "
                                   "(learned_scope 'episodes', 'ask_striatum')") for a in ("hippocampus", "striatum")},
    **{f"AskLoop.{a}": ("boot", "mounted at boot (stage_times.mount)") for a in (
        "_stage_times", "profile", "paraphrase", "_run_fn", "_checked", "_walk_setup")},
    **{f"FactStore.{a}": ("shared", _STORE) for a in ("_M", "_post", "_rows", "_seen", "index", "texts")},
    **{f"CapsuleStore.{a}": ("shared", _STORE) for a in ("_book", "_codes", "_gbook", "last_refusal", "ledger", "meta",
                                                         "provenance")},
    **{f"ContextualEmitter.{a}": ("boot", "the owner's adapter tools (register, promote, reject)")
       for a in ("adapters", "candidates", "history")},
    "ContextualEmitter.calls": ("shared", _CNT),
    "ContextualEmitter.fallbacks": ("shared", _CNT),
    "ContextualEmitter.last": ("turn", "rewritten by every emit"),
    **{f"Cubby450mTrunk.{a}": ("boot", "loaded on first use, or an adapter mounted") for a in (
        "_eos", "_grilly", "_model", "_tk", "_weights", "_wrapped", "route", "adapter_dirs")},
    "Cubby450mTrunk._role": ("turn", "the adapter in use for this emit"),
    "Cubby450mTrunk.swaps": ("shared", _CNT),
    "Cubby450mTrunk.steps": ("shared", _CNT),
    "FastAppraiser.last": ("turn", "rewritten by every read"),
    "BoardChatStore._turns": ("boot", "the board's (the owner's) chat log"),
    "Harness._n": ("shared", _CNT),
    "Harness.turns": ("shared", "each turn's row, read by its own turn id"),
    "Harness._spoken": ("shared", "the turn ids spoken, each once"),
    **{f"Harness.{a}": ("boot", "the harness's boot and recovery") for a in ("generation", "stores", "serving",
                                                                             "interrupted")},
    **{f"HarnessNight.{a}": ("boot", "the night's") for a in ("generation", "stores")},
    **{f"Ledger.{a}": ("shared", "the record") for a in ("entries", "seen")},
    **{f"Napper.{a}": ("shared", "the server's idle clock and nap log") for a in (
        "_night_since", "_stop", "_thread", "last", "log", "napping", "nights", "turns")},
    **{f"RuleStore.{a}": ("shared", "the store of sessions and rule books") for a in ("books", "sessions")},
    "RuleBook.rules": ("shared", "one book a holder, never one for all: the store keys them by level and place "
                       "(RuleStore.books; a user's by its session), and a session's conversation book is its own "
                       "(Session.conversation). A company's and the operator's rules hold for their sessions by design "
                       "(the levels, Nick 2026-11-12)"),
    "ToolRegistry._n_proposals": ("shared", _CNT),
    "ToolRegistry.quarantine": ("shared", "a tool that failed is held for every session (the harness's safety)"),
    **{f"ToolRegistry.{a}": ("boot", "declared at boot") for a in ("tools", "vm_modules")},
    "Hippocampus.episodes": ("learned", "CB_ASK_MEMORY_WRITE: a chain certified for an asker; under sessions, in "
                                        "their owner's own fork (learned_scope)"),
    "Striatum._rng": ("boot", "seeded once"),
    **{f"Striatum.{a}": ("learned", _LEARNS) for a in ("expected", "n", "recent", "trace")},
    "Inlet.fired": ("turn", "the neurons that fired on this turn"),
    "Neurons.offset": ("boot", "calibrated offline (snn.timeline); the served inlet loads it from its readout"),
    "TextT.W": ("boot", "a seeded projection, made at the first input: the same whoever's it is"),
    **{f"{c}.{a}": ("learned", _INLET) for c, a in (("Neurons", "homeo"), ("Homeostasis", "brakes"), ("Brake", "a"),
                                                    ("Brake", "b"), *(("Survival", x) for x in _SURVIVAL))},
    # order 0172, reopened: the classes the booted brain's object graph holds (validation/graph_0172.py) and every
    # source class; the per-call records are written and read inside one request, under the turn lock with sessions
    **{f"{c}.{a}": ("turn", _CALL) for c, a in (
        ("WikidataSource", "last"), ("WikidataSource", "miss"), ("WikidataSource", "times"), ("WikiResolve", "last"),
        ("WebSource", "last"), ("WebSource", "times"), ("NewsSource", "last"), ("NewsSource", "times"),
        ("NewsSource", "provenance"), ("NewsSource", "licence"), ("Cubby450mTalk", "last"), ("SlotEmitter", "last"))},
    **{f"{c}.{a}": ("turn", "an object made for one page, link or connection") for c, attrs in (
        ("_Page", ("_buf", "_ld", "_skip", "jsonld", "lang", "text")), ("_Visible", ("_hidden", "_open")),
        ("_PinnedHTTP", ("sock",)), ("_PinnedHTTPS", ("sock",)),
        ("_Story", ("credits", "in_label", "in_source", "in_user", "label", "out", "skip", "source", "user")))
       for a in attrs},
    **{f"{c}.{a}": ("shared", _CNT) for c, a in (
        ("WikidataSource", "calls"), ("WebSource", "calls"), ("WebCache", "calls"), ("WebWikidata", "calls"),
        ("NewsSource", "calls"), ("NewsSource", "errors"), ("CubelangSession", "n_requests"))},
    **{f"{c}.{a}": ("shared", _CACHE_OF) for c, a in (
        ("WikidataSource", "_labels"), ("WebCache", "_robots"), ("NewsPolicy", "_robots"), ("WebWikidata", "_up"),
        ("WebWikidata", "_dissent"), ("FastWordEncoder", "_sig_cache"), ("Lexicon", "_memo"))},
    **{f"WebSource.{a}": ("shared", _WEB) for a in ("tally", "held", "provenance")},
    **{f"{c}.{a}": ("shared", "a label's items in the claims the source served (_links.json); 0175 rules on a "
                              "taught fact's text in it; read at boot by WikiLedger._load_tables, its keys "
                              "hashed under CB_CACHE_KEYED") for c in ("WikiLedger",) for a in ("links", "_links_dirty")},
    **{f"{c}.choices": ("learned", "the askers' clarify picks, which bind a name for everyone: refused at boot "
                                   "with sessions (learned_scope.refuse_choices) until Nick rules on sharing")
       for c in ("WikiResolve", "WikiLedger")},
    **{f"Pin.{a}": ("shared", "a pinned read's verdicts on the cache files it opened, and their counts (0175 "
                             "item 3): file names and hashes, no asker's words; bench reads only")
       for a in ("verdicts", "counts")},
    "Pin.row": ("shared", "a pinned read's live fetches for the row being read, as a request's keyed id and a body's "
                          "hash (0175, Cowork's rule on live misses): no asker's words; bench reads only"),
    "Keyed.memory": ("learned", "with sessions, the owner's own searches, in memory (learned_scope.scoped, 0175)"),
    **{f"{c}.{a}": ("learned", "with sessions, the owner's own name links, web tally, provenance and held set, in "
                               "memory over the shared ones (learned_scope.scoped, 0175)")
       for c, a in (("OwnTable", "own"), ("OwnSet", "added"), ("OwnSet", "released"))},
    "BraveBackend._next": ("shared", "the search API's rate clock, one for the server on purpose"),
    **{f"Archive.{a}": ("shared", "the news archive's poller (the owner's): its crawl clock, robots, keys and file "
                                  "lock, and the bot checks' hold count (0185); no asker's words") for a in (
        "_last", "_robots", "keys", "fd", "p", "challenge_hold")},
    "Gdelt.ids": ("shared", "the events the archive holds, by id (the poller's)"),
    **{f"Store.{a}": ("shared", "the official warnings' store (0025), written by the archive's poller (the owner's): "
                                "each statement's versions, its issuer's changes, the files kept; no asker's words")
       for a in ("_changes", "declared", "kept", "last", "n_versions", "names")},
    **{f"{c}.{a}": ("boot", "made on first use: the same whoever asks") for c, a in (
        ("WikiNamesakes", "_ns_state"), ("WebSource", "_aliases"), ("Cubby450mTalk", "_vocab"))},
    **{f"Library.{a}": ("boot", "the skills library: the night practice and the host's discount change it (the "
                                "owner's), never a turn") for a in (
        "discounted", "helpers", "inverses", "retired", "retired_helpers", "retired_inverses", "rules")},
    **{f"StoreRelations.{a}": ("shared", _FETCHED) for a in ("_declared", "_n", "_rels")},
    **{f"TripleIndex.{a}": ("shared", _STORE) for a in ("_rel_n", "_reused", "_seen", "n_facts", "n_parsed")},
    **{f"Afferent.{a}": ("mood", _MOOD_OWN) for a in ("arousal", "source", "timing_consent", "turns", "valence",
                                                      "warmth")},
    **{f"NeuroUpdate.{a}": ("mood", _MOOD_OWN) for a in (
        "_da_sensitivity", "_da_tolerance", "_ne_sensitivity", "_since_reward", "affect_arousal", "cortisol",
        "curiosity", "dominant_emotion", "dopamine", "noradrenaline", "oxytocin", "pain", "rewards_taken", "serotonin",
        "stress", "valence")},
}
HELD_CLASSES = sorted({k.split(".")[0] for k in HELD} | {"Brake", "Survival", "TextW", "AskProfile", "AskRecall", "ReasoningCortex", "MemoryCortex",
                                                         "Cubby450mEmitter", "Proposer"})

# module-level state a function writes (a `global` rebound, or a module-level container changed), as "path:name"
_TABLE = "a table loaded once"
_CACHE = "a cache: the same input gives the same output"
MODULE = {
    **{f"cubby_serve/board/api.py:{n}": ("shared", "the board's caches") for n in ("_cache", "_rx", "_refreshing")},
    "cubby_serve/board/store_client.py:_client": ("boot", "the board's store client"),
    "cubby_serve/client_mode.py:STATE": ("boot", "the brain, kept at boot"),
    "cubby_serve/egress.py:S": ("shared", "the egress guard's counts and its ledger"),
    "cubby_serve/egress.py:_orig": ("boot", "the guard's install"),
    "cubby_serve/events.py:_LOOP_RING": ("shared", "the loop's event ring; /loop/stream is audit-only"),
    "cubby_serve/events.py:_LOOP_WIRED": ("boot", "wired once"),
    "cubby_serve/lab.py:_BODY": ("boot", "the lab page's series (the owner's)"),
    "cubbyllm/affect/stress_budget.py:_chem": ("turn", "a session's chemistry from its turn's start, none after it "
                                                       "(api_sessions.swapped, order 0172); without sessions, set at "
                                                       "sense, as before"),
    "cubbyllm/local_paths.py:_cache": ("boot", "the local paths, read once"),
    "cubbyllm/sources/cache_pin.py:_PIN": ("boot", "a pinned read's manifest (0175 item 3), from the environment; "
                                                   "bench reads only"),
    "cubbyllm/model/vocab/fused_ce.py:_FN": ("boot", "training only"),
    "cubbyllm/ops/grilly_gif.py:_WARNED": ("shared", "a warning said once"),
    "cubbyllm/reasoning/events.py:_sinks": ("boot", "the event sinks, added at boot"),
    "cubbyllm/reasoning/math_render.py:_AT": ("turn", "cleared at each use"),
    "cubbyllm/reasoning/math_turn.py:_LOCAL": ("shared", "the maths helper's VM session, opened once"),
    "cubbyllm/sources/wikidata_parallel.py:_pool": ("boot", "the fetch workers"),
    "cubbyllm/speech/vault.py:KEY_FILE": ("boot", "the vault's key file"),
    **{f"cubbyllm/reasoning/{f}:{n}": ("shared", _CNT) for f, n in (("place_relation.py", "TOTAL"),
                                                                     ("place_subject.py", "TOTAL"))},
    **{f"cubbyllm/reasoning/{f}:LAST": ("turn", "cleared at each call") for f in ("place_relation.py",
                                                                                   "place_subject.py")},
    **{k: ("shared", _TABLE) for k in (
        "cubbyllm/affect/choosing.py:_NEUTRAL", "cubbyllm/affect/feeling.py:_PLUTCHIK",
        "cubbyllm/reasoning/event_wordings.py:_VOCAB", "cubbyllm/reasoning/fact_route.py:_PROPS",
        "cubbyllm/reasoning/place_relation.py:_TABLE", "cubbyllm/reasoning/place_subject.py:_REL",
        "cubbyllm/reasoning/statement_time.py:_FR_WORDS", "cubbyllm/speech/reply_lang.py:_facts",
        "cubbyllm/worlds/firm/words.py:_OFFICE", "cubbyllm/worlds/wiki_dates.py:_PROPS",
        "cubbyllm/worlds/book_source.py:_FORMS_ONE", "cubbyllm/reasoning/date_ask_wordings.py:_FORMS")},
    **{k: ("shared", _CACHE) for k in (
        "cubbyllm/cascades/hooks.py:_gaz", "cubbyllm/emit/plan_trie.py:_CACHE",
        "cubbyllm/reasoning/learn.py:_TAKES_RELATIONS", "cubbyllm/reasoning/plan_verify.py:_WORD_CACHE",
        "cubbyllm/reasoning/worlds_agree.py:_SINGLE", "cubbyllm/speech/view_grammar.py:_RX")},
}


def place(table: dict, key: str) -> str | None:
    """The place of `key` in `table` (one of `PLACES`), or None when it is not placed."""
    got = table.get(key)
    return got[0] if got else None


__all__ = ["BRAIN", "CHAT", "HELD", "HELD_CLASSES", "MODULE", "PLACES", "place"]
