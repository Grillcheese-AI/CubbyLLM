# 0092 - A first answer in seconds: the Wikidata lookups batched and in parallel, the seats warmed at boot, and each step's time on the record
status: review (Code B, 2026-12-04; addendum 2 read and the step by rows: 2 drafts cost what 1 does, 3 what 4 do)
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

## Addendum 2: the talk decode follows the sheet's length (Cowork, 2026-12-04, from the Report's question 1)
The chat gate was missed (4.65 s at the median against 1.5): a batch of 3 or 4 drafts runs to its longest row, capped
at 200 tokens, while the chosen reply is about 46. Since 2026-12-03 Cubby's sheet says a reply is usually under 30
words and an explanation at most 90 (0079), so the cap no longer matches what Cubby is allowed to say.
- **What it brings CubbyLLM:** a chat reply in about a second and a half, not four or five.
- **Over a conventional model:** the reply is still chosen among drafts that passed the checks, not the first thing
  sampled; the time comes from not writing words the sheet says Cubby will not say.
- **In plain words:** Cubby stops drafting where its own rule says a reply ends.

10. **The cap follows the sheet** (`CB_TALK_CAP`, off by default): 64 new tokens a row; 160 when the user's turn asks
    for an explanation (the test 0079's length check uses: to explain, to tell more, how or why). A row that reaches
    its cap without ending is cut back to its last full sentence; with no full sentence it is not a candidate. If no
    row is left, one more draw at the larger cap. The two numbers are Cowork's: report the tokens a word on the 30
    turns, and say if 30 words do not fit in 64.
11. **Stop when there is a choice** (`CB_TALK_EARLY`, off by default, read with step 10): the batch stops when two rows
    have ended and pass the guards and the checks; the reply is chosen between those two as it is chosen today. A turn
    that draws one row is unchanged.

**The read:** the 10 held conversations again (30 turns), three arms (today; step 10; steps 10 and 11): the talk
median and p90, the steps a reply, and the chosen reply against today's: the same reply on how many turns, its words,
and how many pass the guards and 0079's checks, the length check among them.
- **Gate (pre-registered):** with steps 10 and 11, talk at most 1.5 s at the median and 3 s at p90 (the addendum's
  line, unchanged); the chosen replies pass the guards and checks on at most 1 turn fewer than today's; no reply ends
  mid-sentence.
- **Kill:** a reply ends mid-sentence, or the chosen replies pass on 3 or more turns fewer than today's.
- **Reported:** the share of turns that took the larger cap; the p90 with one row, for reference.
- **Not here:** the decode step itself (the Report's question 2): its own order, for grilly2. The served preset is
  Nick's call after the read.

## Addendum 2, reviewed: the cap works; its gate was set too low for this decode step (Cowork, 2026-12-04)
Code B's read (`e890a8e` on agent-b; its numbers match `exp_0092_talkcap_2026-12-04.json`): the gate is missed, the
kill is not hit.
- **What step 10 brings:** talk's slow tail goes from 6.88 s to 3.02 s at the 90th percentile and its median from
  3.42 s to 2.86 s; the chosen reply passes every check on 9 of 13 turns against 7; replies over the sheet's length
  go from 6 to 4; none ends mid-sentence.
- **Step 11 adds nothing at this length:** it fired on 2 of 13 turns. It stays off and out of any preset.
- **The gate's 1.5 s was Cowork's mistake:** at 45 ms a step it is 33 steps, about 25 words, under the sheet's own 30.
  No cap that respects the sheet reaches it. The median is the cap's 64 steps times the step.
- **So the rest of the gate moves to the decode step** (the Report's question 2, a grilly2 order; Nick has not said
  yes). At 23 ms a step or less, 64 steps are under 1.5 s.
- **One read asked of Code B first** (minutes on the card): the step's time with 1, 2 and 4 rows in the batch, on the
  same prompt. The log's one-draft arm shows 45 ms a step and 3 rows a decode, where a single row was 31 ms in step
  7's read: say why. If two drafts cost much less than four, the draft count is a second lever, read against the
  passes (one draft passed 2 of 13).
- **Nick, 2026-12-04:** yes to the grilly2 order for the decode step (0099, open). Yes to the cap in the served
  preset, then "yes for both": `CB_TALK_CAP` with `CB_TALK_CHECKED`. Cowork had asked for the cap alone, and the
  read's cap-alone arm (3 unchecked rows, as the preset draws) passed 2 of 13 with a p90 of 6.08 s: the cap pays
  only with the checked drafts (9 of 13, 3.01 s).
- **Done by Cowork, 2026-12-04:** agent-b merged into master (`5949784`; the cap's code was on agent-b only; 626
  tests of `tests/speech`, `tests/emit` and `tests/serve` pass after it), and the two flags added to the `cubby`
  preset's env in cubby-stack's working file, beside its uncommitted changes of 2026-11-27. Nothing committed
  there; the brain takes them at its next start.
- 0092 stays in review until that read; the talk gate's line is read again in 0099.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `4041bbd` (in progress), `39f15bd` (step 1), `74ff363` (steps 2-3), `560f48d` (step 4's read),
  `3d7eb37` (step 5), `e36d4a3` (step 8), `fb48973` (step 9), `bbfa1a8` (the addendum's read), and the Report's.
- **Files:** the flags, each off by default and read where it acts: `CB_STAGE_TIMES`
  (`cubbyllm/reasoning/stage_times.py`: each ask's and each chat turn's stage times on its record),
  `CB_WD_PARALLEL` (`cubbyllm/sources/wikidata_parallel.py`, with `wikidata.py`, `wikidata_resolve.py`,
  `wikidata_namesakes.py`: the claims of an ask's candidates in one call, the label chunks in flight together, at
  most 4, no pause between calls), `CB_WARM_BOOT` (`cubby_serve/warm.py`: both seats loaded and run once at boot),
  `CB_ASK_BUDGET` (`cubbyllm/reasoning/ask_budget.py`: a 6 s deadline on the first answer, the web held until a yes;
  `cubby_serve/post.py` asks the offered question on the yes), `CB_WORLD_CACHE` (`cubbyllm/worlds/world_cache.py`:
  the wiki world's index kept on disk, reused while its source files are unchanged); `cubbyllm/brain.py` (the
  boot's steps), `cubbyllm/emit/seats_450m.py` and `cubbyllm/ops/grilly_seats.py` (a decode's first token and
  steps on its record). The reads: `validation/exp_0092_serving.py`, `exp_0092_rows.py`, `exp_0092_addendum.py`,
  `exp_0092_profile.py`.
- **Tests:** 30 new: `tests/reasoning/test_stage_times.py` (5), `test_stage_times_chat.py` (3),
  `tests/sources/test_wikidata_parallel.py` (5), `tests/serve/test_warm_boot.py` (4),
  `tests/reasoning/test_ask_budget.py` (3), `tests/serve/test_board_yes_ask.py` (1), `tests/test_world_cache.py` (4),
  `tests/validation/test_exp_0092_serving.py` (2), `test_exp_0092_addendum.py` (3). Each flag off: the record and
  the answers as before. The whole suite: 2,312 passed, 47 skipped, 1 failed after merging master (`eb22713`):
  `test_chat_driver_0079` needs the `anthropic` module, not installed in this venv; not this order's.
- **Measured:** each acceptance line below: steps 1-4 met; the addendum's lookups and boot met; **the chat gate
  missed** (4.65 s at the median against 1.5 s), with where its time goes.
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
- **The addendum's read (2026-12-03, 15:15-15:26, after run460; nothing else of mine running):** `exp_0092_addendum.py`
  on the preset on the home card, the served brain up and idle beside it, the web off as served, each arm its own
  empty Wikidata cache ([log](../../validation/logs/exp_0092_addendum_2026-12-03.json)).
  - **Boot (step 9), reported:** without the kept index **40.6 s** (the build 23.9, the ask loop 6.5, the warm-up
    10.2); the boot that builds and keeps it 41.2 s; **with the kept index 26.5 s** (the build 11.4 s: the wiki
    world's index read back instead of built). **The same 60 answers:** the budget arm's boot read the kept index,
    and its 60 outcomes are step 4's (`kept differs from step 4: []`).
  - **Lookups (step 8), gate met:** the 60 questions, budget off and on, alternating: **p90 3.14 s** with the budget
    (at most 6), median 1.53 s, longest 5.3 s; 0 asks past the 6 s deadline, so the budget changed no outcome
    (`differ: []`); 11 verified, **0 wrong**, the rest refused. **No web call without a yes: 0 web calls**, but the
    web was off as served (no search key), so the read cannot show the hold; the tests do
    (`tests/reasoning/test_ask_budget.py`, `tests/serve/test_board_yes_ask.py`).
  - **Chat (step 5), gate missed:** 10 held conversations of 3 turns (30 turns, 13 to the talk seat, 17 to the
    loop), each with the preset's draws (3, `n_candidates`) and with 0079's item 5 (4, `CB_TALK_CHECKED`):

    | | talk: median / p90 | the loop: median | first token | a decode step | steps a reply | the chosen reply |
    |---|---|---|---|---|---|---|
    | preset (3 rows) | **4.65 / 8.28 s** | 2.71 s | 0.10 s | 44.7 ms | 102 (median) | 46 tokens |
    | item 5 (4 rows) | **4.70 / 8.74 s** | 2.74 s | 0.09 s | 44.4 ms | 106 | 40 tokens |

    Against at most 1.5 s at the median and 3 s at p90. **Where it goes:** the decode is 99% of a talk turn (the
    prompt, the guards and the checks together 0.03 s). A batch runs until its longest row ends (the cap is 200
    tokens; 3 of 26 turns reached it), so a turn decodes **2 to 3 times the chosen reply's tokens**, and at 3 or 4
    rows a step costs 45 ms, not 30. The chosen reply alone at batch 1 would take 1.46 s at the median and 3.5 s at
    p90 (preset), 1.28 / 2.3 s (item 5): the median gate is in reach only if the batch stops with its chosen row,
    and the p90 needs a faster step as well. Neither is in this order's build (step 7: "no change here"); both are
    questions below.
  - **Step 6, the checked samples as one batch:** already so (found at step 5: `emit_samples` hands the four rows to
    one `trunk.generate`). Measured: **a step 30.5 ms at batch 1, 43.3 ms at batch 4 (1.42x)**; four samples of the
    median length 0.73 s as one batch against 2.05 s as four decodes. **The same reply chosen:** greedy, each row of
    a batch of four is the row decoded alone (true); sampled, the same seed gives the same four rows (true), and the
    four differ from each other (true). "The same seeds as one by one" cannot hold as worded: a batch draws its four
    rows from one random stream, four decodes from four, so a sampled row of the batch is not the row drawn alone
    with the same seed; the greedy check is what shows the batch changes no number.
  - **Step 7, a decode step's 30.7 ms at batch 1** (47 steps, each part wrapped on the live model): **the MinGRU
    layers 14.9 ms** (21 calls, 0.71 ms each), **the read-back of the drawn id 8.8 ms**, the attention layers 6.5 ms
    (11 calls), the adapter 0.16 ms, the context read 0.12 ms, the 128k output projection and the sampling 0.01 ms
    each, Python 0.19 ms; the parts sum to the step (30.55 of 30.74 ms). A 128k-wide projection does not run in
    0.01 ms: it and the sampling are queued when their calls return, and their work lands on the read-back, which
    waits for it. For grilly2, as its own order: what the 8.8 ms of the read-back holds (the projection, the
    sampling, the copy), and whether the MinGRU layer's 0.7 ms a call at batch 1 is dispatch or arithmetic.
- **Addendum 2, steps 10 and 11** (`580cffa`; the read 2026-12-04,
  [log](../../validation/logs/exp_0092_talkcap_2026-12-04.json)). **The gate is missed. The kill is not hit.**
  - **Built.** `CB_TALK_CAP` (`cubbyllm/speech/talk_cap.py`) caps the drafts at 64 tokens, 160 when the turn asks
    for an explanation (0079's test). A draft at its cap is cut back to its last full sentence, or dropped. With
    none left, one more batch at the larger cap.
  - `CB_TALK_EARLY` puts a logits processor on the talk seat's batch (`grilly_seats.early_stop_processor`). It reads
    each row as it ends, through the chat's guards and checks. Once two have passed, `</s>` becomes every row's next
    token, and the rows it cut are dropped.
  - The draw moved from `chat.py` to `chat_draws.py` unchanged; off, the calls are the same. Tests:
    `tests/speech/test_talk_cap.py` (6), `tests/validation/test_exp_0092_talkcap.py` (2).
  - **The read.** The 10 held conversations (30 turns, 13 of them to the talk seat, the rest to the loop), on one
    boot of the preset on the home card, with nothing else running. Four settings, the order rotating, each
    conversation started afresh with the same draw seeds.

    | setting | talk median / p90 | steps (median) | words (median) | pass all checks | too long | mid-sentence |
    |---|---|---|---|---|---|---|
    | today (`CB_TALK_CHECKED`, 4 drafts, cap 200) | 3.42 / 6.88 s | 74 | 46 | 7 of 13 | 6 | 0 |
    | step 10 | 2.86 / 3.02 s | 64 | 31 | 9 | 4 | 0 |
    | steps 10 and 11 | **2.87 / 3.01 s** | 64 | 31 | **9** | 4 | **0** |
    | one draft, step 10 (reference) | 2.86 / 6.08 s | 64 | 31 | 2 | 6 | 5 |

  - **Against the gate.** Median 2.87 s (gate 1.5 s) and p90 3.01 s (gate 3 s): **missed**. Passes: 9 against
    today's 7, so not fewer. No reply ends mid-sentence. **Kill:** not hit.
  - **Why.** The talk seat's decode is 45 ms a step for a batch of 4, and the first token is 0.09 s. At the cap's 64
    steps that is 2.9 s. The early stop fired on 2 of 13 turns (25 and 43 steps): two of four sampled drafts rarely
    end before 64 tokens. A 1.5 s median needs the batch over by about 32 steps, about 25 words at this tokenizer.
    That is under the sheet's 30.
  - **Other numbers.** Tokens a word: 1.30, so 30 words is 39 tokens (fits in 64) and 90 words is 117 tokens (fits in
    160). The larger cap was drawn on 0 turns. The explanation turn took 160 steps and 7.2 s. Step 10 changed the
    chosen reply on 6 of 13 turns (shorter replies, 4 too long against today's 6).
  - The reference arm's "mid-sentence" 5 are replies with no end mark, and its sheet fails come from
    `CB_TALK_CHECKED` being off there.
- **Not verified here:** the web's hold with the web on (no search key on this machine: the tests show it); the
  served preset with these flags on (setting them is Nick's call); the served brain's own asks under load.
- **The step by rows (Cowork's read after the review; [log](../../validation/logs/exp_0092_talksteps_2026-12-04.json)):**
  the talk seat alone on the card (`exp_0092_talkcap.py --steps`), 64 new tokens, 7 runs a size, the same prompt; the
  served prompt is the talk seat's last after one conversation at the `cap` setting (27 tokens), the warm prompt 19.

  | rows | 1 | 2 | 3 | 4 |
  |---|---|---|---|---|
  | step, served prompt (ms, median) | 32.4 | 33.7 | 45.5 | 45.1 |
  | step, warm prompt | 32.7 | 33.4 | 45.7 | 45.9 |
  | prefill, served (s) | 0.058 | 0.072 | 0.085 | 0.092 |

  - **The cost is a step between 2 and 3 rows**, not a slope: two drafts cost what one does (+4%), three what four do.
    64 steps of 2 drafts are about 2.2 s, of 4 drafts 2.9 s. The draft count is a second lever, worth 0.7 s at the
    cap; it does not reach 1.5 s alone (that is about 44 steps at 2 rows).
  - **Why the read's "one" arm showed 45 ms and 3 rows:** it was not one draft. With `CB_TALK_CHECKED` off the chat
    draws `n_candidates` (3 on the server's boot, `--chat-candidates`), so that arm decoded 3 rows: my arm's name was
    wrong, not the step. Its 2 of 13 passes are 3 drafts' choice without the sheet's checks, not one draft's.
  - **Not read here:** the passes with 2 drafts through the sheet's checks (0079's `DRAWS` is 4). A talkcap arm at
    2 drafts would say what the 0.7 s costs in passes.
- **Questions:**
  1. **The chat gate:** stop a batch when its chosen row can be known? The checks pick among the rows that pass, so
     "the first row that ends and passes" would change which reply is chosen (shorter ones win); a lower cap (200 to
     80 tokens) would cut the long rows (3 of 26 reached 200). Either is a change to 0079's choice, so it is Cowork's
     and Nick's, not this order's. With it, the median is about 1.3 to 1.5 s at today's step; the p90 needs the
     grilly2 order of step 7 as well.
  2. **Step 7's grilly2 order:** the read-back's 8.8 ms and the MinGRU layer's 0.7 ms a call, above.
  3. **Addendum 2's gate:** at 45 ms a step, the cap and the early stop reach 2.9 s, not 1.5 s. A 1.5 s median
     needs about 30 ms a step at 64 steps, or a cap near 32 tokens (25 words, under the sheet's 30). The decode step
     is question 2's grilly2 order. Keep `CB_TALK_CAP` (shorter, more passing replies) for the preset? That is
     Nick's call. `CB_TALK_EARLY` adds nothing at this length.
- **2026-12-23 (order 0151): which Cubby these numbers describe.** `exp_0092_serving` (2026-12-03) booted `base450m_cont`, `v12e` and `talk_v3a` with the five flags the stack then served: the served seat and flags of that day.
