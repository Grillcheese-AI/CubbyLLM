# 0092 - A first answer in seconds: the Wikidata lookups batched and in parallel, the seats warmed at boot, and each step's time on the record
status: in progress (Code B, 2026-12-03; first: Nick, 2026-12-03, "we also need to speed up serving the model locally"; it does not wait on 0087's read)
written: 2026-11-27 by Cowork · approved: 2026-11-27 by Nick ("yes") · hypothesis: none (serving speed)

## Why
Nick, 2026-11-27: "the model is very slow to serve." The served brain (cubby-stack's `cubby` preset:
`base450m_cont`, `cubby450m_v12e_w_step_cont`, `talk_v3a`, on the home card) took 13.9 s for "hello" (the first ask
after it started), 12.9 s for "who is marie curie" and 7.7 s for "who are you?" (`wall_s` in the ask history). Code
B's 0083 bench, the same model and card with the web off and the Wikidata answers already cached, took a median
2.44 s.

Measured by Cowork the same day (a throwaway cache and the source's own transport; nothing of the brain's touched):
- **Wikidata, a first lookup:** Marie Curie 17 calls in 8.41 s (4.95 s on the network, 3.40 s in the 0.2 s pause
  after each call, one call after another); Ada Lovelace 6 calls in 2.62 s; "you" 7 calls in 2.87 s. The same
  lookup from the cache: about 1 ms.
- **The VM:** 0.3 ms a run in the resident session (25 ms as a fresh process). Not the cost.
- **The Python:** the brain's interpreter is the only one on this machine with grilly2's `grilly.infer`; the system
  Python and CubbyLLM's own environment hold grilly 0.4.7, and llama_cpp 0.3.30 is the same build in all. Not the cost.
- **Not timed yet:** the seat's program (about 31 to 34 ms a step in 0083), the talk seat's paraphrase on profiles
  (written, then not kept: no prose on any of the three), and the first decode after boot. Step 1 times them.

- **What it brings CubbyLLM:** answers at conversation speed on the home card, with every step's time on the record.
- **Over a conventional model:** a hosted model's latency is its vendor's; here each step that costs time is named
  in the answer's own record, beside the lookups that answer cites.
- **What it does for you:** Cubby answers a "who is" question in a few seconds instead of ten or more.

## Build
1. **The stage times on the record, first** (no change to what is answered): each ask record gets `times`, in
   seconds per stage: the seat's decode (with its token count), each source fetch (calls, network, pause), the
   namesake pick, the walk and the VM, the talk paraphrase (tokens, kept or not), the web and its reader. Measured
   before anything else changes, on step 4's questions.
2. **Wikidata when serving** (`CB_WD_PARALLEL`, off by default): label and claim lookups batched (`wbgetentities`
   takes up to 50 ids a call); the independent calls of one ask in parallel, at most 4 in flight; no pause after a
   call. Benches and bulk runs keep the pause as today. The source's state made safe for its own threads: the cache
   keeps its whole-file rename, and the links and choices files take a lock. The facts are merged in the order the
   sequential source returns them.
3. **The seats warmed at boot** (`CB_WARM_BOOT`, off by default): after the model loads, each seat decodes one fixed
   short prompt, so the first question does not pay the first decode; the boot log says how long it took.
4. **The read:** 30 "who / what / where is" questions about entities the brain's cache has never fetched (drawn by
   seed from the wiki world's names, each checked against the cache before the draw is fixed), and 30 gen-3 rows
   (seed 7). Through `cli.boot` with the preset's arguments and the web as served; flags off, then on; each setting
   with its own empty cache folder; off and on alternated question by question so network drift falls on both.

## Acceptance (pre-registered)
- **Gate:** flags on, the 30 fresh questions' median `wall_s` at most 3 s and p90 at most 5 s; the first ask after
  boot at most 2 s above the median; and on all 60 questions the same outcome as flags off (the same verified answer,
  or the same refusal reason). The change is speed only.
- **Kill:** an outcome that differs from flags off, or Wikidata errors (429s or failed calls) above 1% of calls with
  the calls in parallel. The parallel part then stays off, and the report says why.
- **Reported, no gate:** the stage times before and after, per stage; calls per question; the share of time in the
  talk paraphrase and how often it is kept.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- Nothing in `plan_verify`, the walk, the VM or the gate changes: only how fast the source answers and when the
  seats warm.
- **Wikidata's etiquette:** the source's User-Agent stays; at most 4 calls in flight; a 429 or a `maxlag` answer
  backs off and retries once, as the source retries today.
- **The brain's files:** the read never writes the brain's ask history (`--history ""`) and never empties or writes
  its Wikidata cache; each run has its own folder.
- **The home card:** say so in the inbox before a long run; Code A's 0082 reads come first.
- **Serving:** setting the two flags in cubby-stack's `cubby` preset (the built-in one in `stack.py`) is Nick's call,
  after the report.
- The audit's section 6 (no lock in `CubbyBrain`, the board's cache, request sizes) stays its own item; this order
  only makes the source's own state safe for its own parallel calls.

## Out of scope
- The web reader on the GPU (the LFM 2.6B runs on the CPU, and only on web fallbacks; none of the three asks above
  used it).
- When the talk seat paraphrases a profile (0079's ground): reported here, changed there.
- Batches above 1; route 5 and memory (both killed in 0083).

## Addendum: the chat path, the slow tail and the start (Nick, 2026-12-03)
Nick: "we also need to speed up serving the model locally". Measured by Cowork that day, from what is already
recorded and nine lookups on the drafting server (history off, web off):
- **Lookups the store answers:** 0.01 s ("Who wrote Hamilton?"). **Lookups that go to Wikidata:** 2.8 to 4.3 s
  (Lima 4.3, Warsaw 3.1, Accra 2.8).
- **The served brain's own 57 asks:** median 3.9 s, p75 11.4 s, p90 22.6 s, the longest 33.7 s; 23 under 3 s, 15 over
  10 s. No stage times on any record yet (step 1).
- **The 450M's decode:** 22 ms a token at batch 1 on the home card (0071, 2026-11-12), about 45 tokens a second: a
  30-word reply is about a second a sample.
- **Chat sent to the lookup:** in 0079's API test, 29 of 213 chat messages went to the loop first; `CB_FACT_KINDS`
  stops that, and the served preset does not set it.
Added to the build, each behind this order's flags and measured before and after:
5. **Stage times on chat turns too:** route, mood, prompt build, the first token, the tokens, the checks, the total;
   on the turn's record, as step 1 does for asks.
6. **The checked samples as one batch:** 0079's item 5 draws up to four talk samples; decode them as one batch of
   four, not one after another, and report the step time at batch 4 against batch 1.
7. **Where a decode step's 22 ms go** (a profile, no change here): the layers, the 128,000-wide output projection,
   the read-back of the scores, the sampling. What it shows goes to grilly2 as its own order.
8. **The slow tail is opt-in:** the first answer uses the store and Wikidata inside a budget (6 s); the web and its
   page reader run only after the user's yes to 0079's offer ("Do you want me to look it up?") or on 0093's news
   route. Until then Cubby says what it has, or that it has no record yet.
9. **The start:** the boot's time by step (the wiki world's index is 15 to 17 s of it) on the boot log; the built
   index kept on disk and reused when the source files have not changed.
Added to the acceptance:
- **Chat:** 30 chat turns from 0079's held conversations: the full reply at most 1.5 s at the median and 3 s at p90,
  the same reply chosen as with the samples drawn one by one (same seeds).
- **Lookups:** with step 8, the 60 questions' p90 at most 6 s, and no web call without a yes.
- **Boot:** reported, with and without the kept index; the brain answers the same 60 questions the same way.
- Setting `CB_FACT_KINDS`, `CB_ASK_SELF` and `CB_ASK_COMMANDS` in the served preset stays Nick's call (0079).

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Step 1, the stage times (2026-12-03, before any change):** `CB_STAGE_TIMES=1` puts `times` on each ask record
  (`cubbyllm/reasoning/stage_times.py`; off: nothing wrapped, no `times`). One boot of the preset on the home card
  (30.5 s; the web off as served: auto, no search key), its own empty Wikidata cache, the served brain up and idle
  beside it; 60 asks (30 fresh, 30 gen-3), once each ([log](../../validation/logs/exp_0092_serving_2026-12-03.json)):
  - **Time:** median 2.6 s, p90 5.3 s, longest 12.4 s; the fresh 30: median 3.2 s, p90 5.7 s; the first ask 4.8 s
    (12 Wikidata calls, no decode). Below Cowork's served numbers (3.9 / 22.6 s): one question at a time, no web.
  - **Wikidata is 59% of all time** (103 of 174 s): the network 51.5 s, and **the 0.2 s pause after each call
    51.2 s** (0.204 s a call, 251 calls out, 4.2 an ask, one after another). Step 2 targets both.
  - **The programs seat:** 15 decodes, 85 tokens each, 33 ms a token with the prefill: 24% of the time. **The talk
    seat:** 18 paraphrases, 26 tokens each, 36 ms a token: 10%; but **its first use cost 10.7 s outside the decode**
    (Clara Bow, the third ask: 11.2 s in the talk seat, 0.56 s of it decoding). Step 3's warm-up is for that.
  - The walk without a fetch, the VM (1 ms), the namesake pick and the slot work: under 1% together.
  - **Found: the record's `wall_s` is taken before the namesake pick and the checks**, so it leaves them out. Milton
    Friedman: `wall_s` 4.1 s, the ask 12.4 s (the "as of" check re-walked the source for 8.3 s). The times now carry
    `total` (the whole ask) and the read reports both; `wall_s` itself is unchanged (the gate names it).
  - Seen, not 0092's: a bare "what is X?" profile picks an item that is not X's main sense ("Sluice": a human;
    "Manu Chao": a song; "Lily of the Valley": a video game). The one WRONG by the match rule is Leo Slezak's death
    place: "Rottach-Egern" against gold "Egern am Tegernsee" (Egern is part of Rottach-Egern): the gold's grain.
- **Steps 2-4, the read (2026-12-03):** `CB_WD_PARALLEL` (`cubbyllm/sources/wikidata_parallel.py`) and `CB_WARM_BOOT`
  (`cubby_serve/warm.py`). One boot of the preset with the warm-up, two loops (flags off / on), each with its own
  empty cache and its own wiki world; the 60 questions to both, which goes first alternating question by question
  ([log](../../validation/logs/exp_0092_serving_2026-12-03.json), `pair`):

  | flags | all: median / p90 | fresh 30: median / p90 (`wall_s`) | first ask | Wikidata | calls an ask |
  |---|---|---|---|---|---|
  | off | 2.56 / 5.19 s | 3.05 / 5.19 s | 4.50 s | 103.1 s (64%) | 4.18 |
  | on | **1.47 / 3.14 s** | **1.91 / 3.15 s** | **2.06 s** | 41.3 s (41%) | 3.55 |

  - **Gate: met.** Fresh median 1.91 s (at most 3), p90 3.15 s (at most 5); the first ask 2.06 s, 0.15 s above the
    fresh median (at most 2 s above); **the same outcome on all 60** (the same verified answer or the same refusal
    reason).
  - **Kill: not met.** No outcome differs. **0 failed calls** in either setting: each call that went out left its
    cache file (on: 213 calls = 267 files less the 54 one-item files the batched claims were filed as). A call that
    failed once and passed on its retry could not be counted this run: the read's fetch counter was read through
    the stage times' wrapper, which had copied its count at 0 (fixed in the script for the next read).
  - **Where the second saved went:** the pause after each call (51.0 s -> 5.3 s of cache and disk work; 0.025 s a
    call) and the label chunks in flight together; the claims of an ask's candidates in one call (251 -> 213 calls).
    The seats' decode is unchanged (41.1 s programs, 32 ms a token with the prefill; 16 s talk) and is now the
    largest part: 57% of the time with the flags on.
  - **The paraphrase:** 17 drawn, 16 kept, in both; 10% of the time off, 16% on (the same 16 s of a shorter total).
  - **The warm-up: 8.5 s at boot** (programs 8.27 s, talk 0.22 s); the boot 39.2 s with it (30.5 s without, step 1).
    **Step 1's 10.7 s was the model's load, not the talk seat:** `Cubby450mTrunk` loads its weights at the first
    use of either seat (`_load()` behind `tokenizer` and `use`), and in step 1 the talk seat's `trunk.tokenizer` came
    first, outside the decode's timer. The warm-up moves the load to the boot, whichever seat comes first.
  - Not in this read: the web (off as served: no search key); flags off with no warm-up in the same run (step 1 is
    that number: the first ask 4.8 s, the first seat use 11.2 s).
