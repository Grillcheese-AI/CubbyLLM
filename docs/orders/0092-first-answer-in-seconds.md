# 0092 - A first answer in seconds: the Wikidata lookups batched and in parallel, the seats warmed at boot, and each step's time on the record
status: open (Code B, first: Nick, 2026-12-03, "we also need to speed up serving the model locally"; it does not wait on 0087's read)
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
- **Nick, 2026-12-04:** yes to `CB_TALK_CAP` in the served preset (Code B sets it, with a test); yes to the grilly2
  order for the decode step: 0099, proposed.
- 0092 stays in review until that read; the talk gate's line is read again in 0099.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
