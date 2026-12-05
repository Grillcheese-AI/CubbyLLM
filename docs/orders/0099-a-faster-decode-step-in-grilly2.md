# 0099 — A faster decode step in grilly2: where a token's 31 ms go, then the part that is not arithmetic
status: done (Cowork, 2026-12-04: between the gate and the kill line, as registered; the grilly2 branch, the flag in the served preset and 2 drafts are Nick's calls)
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: 2026-12-04 by Nick ("speed work") · hypothesis: none (an engineering order)

## Why
0092 measured the 450M's decode on the home card, with a seat's adapter (its Report, on agent-b until merged):
- **A step by rows** (Code B's read of 2026-12-04, `exp_0092_talksteps_2026-12-04.json`): 32.4 ms with 1 row, 33.7
  with 2, 45.5 with 3, 45.1 with 4. A second row is nearly free and the cost jumps between 2 and 3. 0071 read 22 ms
  a token at batch 1 on the same card on 2026-11-12; nobody has said what changed.
- **Step 7's profile** (47 steps, each part wrapped on the live model): the MinGRU layers 14.9 ms (21 calls, 0.71 ms
  each), the read-back of the drawn id 8.8 ms, the attention layers 6.5 ms (11 calls), everything else under 0.5 ms.
  The 128,000-wide projection and the sampling return in 0.01 ms each: their work is queued and lands on the
  read-back, which waits for it.
- **What rests on the step:**
  - talk: a turn's time is the cap's 64 steps times the step, 2.9 s at the median. Addendum 2's 1.5 s is missed for
    this reason alone (its review, `a7d48ef`);
  - the programs seat: 15 decodes of 85 tokens at 32 to 33 ms a token. With 0092's flags on, the seats' decode is 57%
    of an ask's time, its largest part.
- **The question nobody has answered:** whether the 0.71 ms a MinGRU call costs at batch 1 is the card's arithmetic or
  the cost of sending the work to the card, and what the read-back's 8.8 ms holds.

- **What it brings:** every reply and every program arrives sooner; four drafts of a 30-word reply in about 1.5 s
  where they take 2.9 s today.
- **Over a conventional model:** a hosted model's speed is its provider's. Here the step is ours to measure and to
  fix, on a consumer AMD card through Vulkan, with no CUDA.
- **In plain words:** Cubby answers in about half the time on the same graphics card.

## Build
**A. The profile first; nothing changes in what is decoded.** In grilly2, on a new branch from `main`, a decode-step
profiler any model can use. For each dispatch of a step it gives the host's time to record and submit, the host's
wait, and the card's own time for the work (Vulkan's timestamp queries, on a queue whose `timestampValidBits` is not
zero; where the driver gives none, the Report says so and the split is by the host's waits alone). At batch 1 and
batch 4, with the talk adapter, it answers:
1. for a MinGRU call and an attention call: how many dispatches, and how much of the 0.71 ms and the 0.59 ms is the
   card's work;
2. what the read-back's 8.8 ms holds: the projection, the sampling, the copy, the wait;
3. what the step gains from batch 1 to batch 4 (30.7 to 45 ms), part by part;
4. what changed since 0071's 22 ms a token;
5. what happens between 2 and 3 rows, where the step jumps from 33.7 to 45.5 ms.
The profile is reported before any change. Cowork reads it; the candidates below are then kept, dropped or replaced
by what it shows.

**B. The changes the profile names, and only those.** Each is a grilly2 option, off by default, measured alone and
then together. The candidates are questions for the profile, not instructions:
- a step's dispatches recorded together and submitted once, if a call's time is mostly submitting and waiting;
- a decode step recorded once and replayed, if recording is what costs (the shapes do not change from step to step);
- a layer's dispatches fused, if their count is what costs;
- the drawn id read back alone and once a step, if the read-back copies more than ids or waits more than once.

**C. CubbyLLM:** `cubbyllm/ops/grilly_seats` turns the options on behind `CB_FAST_DECODE` (off by default).
`cubbyllm/ops/` stays the only grilly importer.

## Acceptance (pre-registered)
- **Unchanged when off:** with every option off, `generate` gives the same tokens bit for bit as the branch's base on
  grilly2's test models: greedy and seeded sampling, batch 1 and a padded batch of 4 (pinned).
- **The same tokens when on:** greedy decoding with the options on gives the same tokens as off, on grilly2's test
  models and on the 450M's seats over a fixed set (the talk turns of 0092's 10 held conversations and 30 prompts of
  the programs seat). A step that differs is reported with both scores. More than 1 differing step in 1,000: that
  option is not turned on.
- **The speed** (the home card, nothing else on it, the talk adapter, 64 new tokens, the median of 20 decodes): the
  step at batch 1 and at batch 4, before and after, each option alone and all together.
  - **Gate:** 23 ms a step or less at batch 4 (64 steps in 1.5 s).
  - **Kill line:** with every change the profile names, the step at batch 4 is still above 36 ms (less than a fifth
    saved). The options stay off and the Report says what bounds the step; the way to 1.5 s is then fewer drafts or a
    shorter cap, which is Nick's call.
  - **Between the two:** reported; an option that keeps the tokens may be turned on.
- **0092's talk gate, read again** with `CB_TALK_CAP` and `CB_FAST_DECODE` on the same 10 held conversations, with 4
  drafts and with 2 (the passes through the sheet's checks beside the time: 2 drafts are a lever of their own).
  **Line:** at most 1.5 s at the median and 3 s at the 90th percentile.
- **Memory and the suites:** the card's memory in use does not grow over 500 decodes; grilly2's suite and CubbyLLM's
  seat tests pass.
- **Reported:** the profile's table; the programs seat's time a token before and after; the first token's time.

## Constraints
- grilly2, never grilly v1. A new branch from grilly2's `main`, pushed for Nick's review; `main` is not touched;
  grilly2's own `CLAUDE.md` holds there.
- Generic: no Cubby-specific code in grilly2. The options are grilly2's and are documented there.
- The model's numbers do not change: no quantising, no smaller projection, no other precision.
- The card is shared: a timing runs when nothing else is on it, and the inbox says so before and after.
- Rules in `CLAUDE.md` hold on the CubbyLLM side (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
  The served preset is Nick's call.

## Out of scope
- Quantising or shrinking the model, a shortlist in front of the 128,000-wide projection, drafting ahead with a
  smaller model, another backend: notes for Nick, not here.
- Training speed.
- The lookups' own time: 0092.

## Part A, read: the three changes stand, in this order (Cowork, 2026-12-04)
Code B's profile (`6864fb8`, the Report's Part A): a step is the host's recording and then the card's work, one after
the other. At 1 row, 32.0 ms is 11.4 of host and 20.6 of waiting on the card; at 4 rows, 44.9 is 10.3 and 34.6. Each
of the order's five questions has its answer there.
- **1. The linears' kernel up to 4 rows: first.** From 3 rows grilly2 leaves `g2-gemv` for the tiled kernel, about
  twice as slow at these shapes: that is the whole jump between 2 and 3 rows (+12 ms of card). An option that picks
  the kernel by rows and shape, its default today's 2 rows, with the table that justifies it. Estimate: about 33 ms
  at 4 rows. Measured alone first: on its own it takes a capped reply's four drafts from 2.9 s to about 2.1 s.
- **2. The host's recording off the card's path: second.** The card idles while the host records 1,810 commands
  (about 11 ms), and the host waits while the card works. Either way the profile names (a submit that does not
  wait, or a step recorded once and replayed): take the simpler one that hides the host's time, and say why.
- **3. The adapter's dispatches: third, as a fused low-rank path.** The talk LoRA adds 724 dispatches a step (+4.7
  ms of card, +4.9 ms of host). In scope: the base product and the low-rank product in one kernel or one batched
  dispatch, a generic grilly2 option for any LoRA layer. The summation order may change; the order's token test
  decides (the same greedy tokens on the fixed set; more than 1 differing step in 1,000 and it stays off).
  **Out of scope: merging the adapter into the weights.** Two seats share one base in the card's memory, and a
  merged copy a seat (about 2.3 GB each) is a serving design of its own: a note for Nick.
- **Not built:** anything on the read-back (0.15 ms).
- **Each alone, then together,** as Acceptance asks. The gate stays 23 ms at 4 rows and the kill 36 ms; Code B's
  estimate with all three is about 20 ms.
- **0071's 22 ms is answered:** it was the base without an adapter, 22.2 ms today. Nothing in grilly2 got slower.
- **For grilly2's `docs/profile.md`:** the `TOP_OF_PIPE` finding is read on this card and driver only; say so.

## Report
<!-- Claude Code fills this in, then sets status: review -->
### Part A: the profile (2026-12-04, Code B; B and C wait for Cowork's read)
Log: `validation/logs/exp_0099_profile_2026-12-04.json` (`validation/exp_0099_profile.py`). The talk seat alone
(`base450m_cont` + `talk_v3a`), the warm prompt, sampled as served, `</s>` suppressed, 64 new tokens. Times are the
timed arms (5 decodes each, no profiler); splits are from one profiled decode each (the profiler adds host time: a
profiled step spans about 9 ms more). The home card, with nothing else announced on it.

**The profiler** (grilly2 `agent-b/0099-step-profile`, `5e98530` and `4d1c883`, not pushed): `grilly.profiler`
(`profile`, `record_function`, `record_modules`), from per-command Vulkan timestamps in the shim. The card gives
timestamps. **A first version timed wrong:** the opening timestamp at `BOTTOM_OF_PIPE` was held by the driver until
the command had run, so a gemv reading 8 MB was timed at 1.8 us against a 31 us wait. At `TOP_OF_PIPE` the timed
share is 98-99% of the wait, and a test pins it.

**A step, per row count** (ms; "card" is the timed card time; "host" is the timed step minus the wait):

| rows | step | card | wait | host | dispatches | submits | read-back |
|---|---|---|---|---|---|---|---|
| 1 | 32.0 | 20.0 | 20.6 | 11.4 | 1,810 | 2 | 0.15 |
| 2 | 32.8 | 21.4 | 21.9 | 10.9 | 1,810 | 2 | 0.14 |
| 3 | 44.3 | 33.7 | 34.3 | 10.0 | 1,810 | 2 | 0.15 |
| 4 | 44.9 | 34.0 | 34.6 | 10.3 | 1,810 | 2 | 0.14 |
| bare base, 1 | 22.2 | 15.3 | 15.7 | 6.5 | 1,086 | 2 | 0.12 |

**The step is the host and the card one after the other.** The card is busy through the wait (its gaps total 0.5
ms). The host records the step's 1,810 commands while the card idles: a submit waits for its batch before
recording goes on (2 submits a step, at the 1,024-launch cap and at the read-back). So step = host (about 11 ms,
about 6 us a dispatch) + card (20 ms at 1 row).

1. **A MinGRU call and an attention call:** a MinGRU call is 23 dispatches (483 a step over 21 calls), 0.22 ms of the
   card's work. An attention call is 53 dispatches (583 over 11), 0.35 ms of the card's. The rest of 0092's 0.71 ms
   and 0.59 ms is the host recording (about 0.14 ms and 0.3 ms), plus whichever batch's wait happened to land inside
   the call.
2. **The read-back's 8.8 ms** is the wait for the step's second batch: the layers after the 1,024th launch, the
   128,000-wide head (1.33 ms of card at 1 row), and the sampling (0.46 ms). The copy itself is 0.15 ms. There is one
   read-back a step, of the drawn ids and a flag; nothing to gain there.
3. **1 row to 4, by part (card ms):** MinGRU 4.7 to 7.0, attention 3.9 to 6.7, MLP 9.0 to 16.2, head 1.33 to 2.95.
   Host and everything else are unchanged. All the growth is the linears: 15.1 ms to 28.8 ms.
4. **0071's 22 ms was the base without an adapter.** That setup measures 22.24 ms here (22.27 on a 32-token prompt),
   matching 0071's 22.35. Nothing in grilly2 got slower. The talk adapter's LoRA adds 724 dispatches a step: the A
   and B gemvs and the add, on every projection. MLP goes 192 to 576, MinGRU 231 to 483, attention 495 to 583. That
   is +4.7 ms of card and +4.9 ms of host, so 32.0 ms against 22.2.
5. **Between 2 and 3 rows the linears change kernel.** Up to 2 rows grilly2 uses `g2-gemv` (`GEMV_MAX_ROWS = 2`,
   `crates/grilly-torch/src/kernels.rs`); from 3 rows it uses the tiled `g2-linear`, which is about twice as slow at
   these shapes. Alone on the card: (2048, 1024) 35 us to 63 us; the head 1.63 ms to 2.90 ms. The constant's own
   table says gemv still wins at 4 rows for wide outputs ((4096,1024): 1.21x). It was set for "decode is M=1
   everywhere", which batched drafts no longer are.

**What the profile names for Part B** (estimates, for Cowork's read):
- **gemv up to 4 rows** (or a shape condition): at 4 rows the linears would cost about what they cost at 2 (about
  +1.4 ms over 1 row instead of +13.7). That puts the step at about 33 ms at 4 rows. It is one constant and its test.
- **The host's recording off the card's path:** submit the 1,024-launch batch without waiting (the card runs it
  while the host records the rest), or record a step once and replay it (the shapes do not change). This takes up to
  about 11 ms out of a step.
- **Fewer dispatches for the adapter:** A and B fused into the base gemv, or one batched gemv for every projection's
  A. The adapter's +724 dispatches cost about 9.6 ms. Merging the adapter into the weights would change the numbers
  (another rounding), so it stays out of scope unless Nick says otherwise.
- **Not named:** the read-back.
- **Against the gate:** all three together would put batch 4 near 20 ms (card about 16 + host hidden), under the
  23 ms gate. gemv alone gives about 33 ms, under the 36 ms kill line but not the gate.

- **Commits:** grilly2-b `5e98530` (the shim's profiler), `4d1c883` (`grilly.profiler`, `docs/profile.md`, tests);
  CubbyLLM: this Report, `validation/exp_0099_profile.py` and its log.
- **Tests:** grilly2's Python suite 1,203 passed, 13 skipped (the profiler's 7 among them); grilly-core's Rust tests
  pass. Nothing changed in CubbyLLM's code.
- **Not verified here:** a profile on another driver (the `TOP_OF_PIPE` fix is read on this card only); the shortlist
  head (route 5) arm: `base450m_cont/grilly` has no route index. One greedy arm of the main run read 38.8 ms against
  30.9 and 30.7 in the other runs; it is in the log as an outlier, likely a shared card.
- **Found on the way:** the profiler's first timing bug, above. The 2-draft arm waits for 0099's last read, as
  ordered.
- **Questions:** which of the three Part B candidates to build. Whether the LoRA fusion is in scope: it changes no
  number in principle, but the summation order would change.

### Parts B and C: the three options and `CB_FAST_DECODE` (2026-12-04, Code B)

All on grilly2's branch `agent-b/0099-step-profile` (grilly2-b), each off by default, generic, documented in its
`docs/decode.md`; CubbyLLM's `CB_FAST_DECODE` turns the three on.

1. **The linears' kernel by rows and shape** (`95e97b0`, `grilly._C.gemv_by_shape`). The rule follows the step,
   not a benchmark. In isolation gemv beats the tiled kernel at 4 rows on every shape of the model, even with the
   weights out of the card's cache. Inside the step the same launches ran 2-3x slower and lost, and gemv up to 4
   rows everywhere made the step slower (34.9 to 38.4 ms of card time). The cause is not known.
   - The rule: never gemv below 512 inputs (a LoRA's B); up to 8 rows below 512 outputs (a LoRA's A); up to 4 rows
     from 65,536 outputs (the head); 2 rows otherwise.
   - My estimate of 33 ms at 4 rows for this option alone was wrong: it gives 40.1 (below).
2. **The host's recording off the card's path: replay** (`ce96d22`, `generate(..., graph_steps=True)`). The
   one-token step is recorded on its second call and replayed after. **Why replay, the simpler of the two:** it
   already existed in grilly2 (`grilly.graphed`) and is bit-exact, and it cuts the host's own cost (about 2 us a
   command against 6). A submit that does not wait would need several batches in flight in the shim, each with its
   own pools, staging and deferred releases.
   - For it, the Cubby step keeps its position on the card as well (the ring slot, the rotary row and the context
     mean come from it), so no host value is frozen into the recording: the logits are bit-identical step by step.
   - Refused: memory layers (their aging is decided on the host) and padded batches. The shortlist's greedy one-row
     path has its own loop and does not replay.
3. **The adapter's dispatches, fused** (`cdc8cf3`, `grilly.infer.lora.fused_lora`; the op `linear_lora`). The
   base product and the low-rank term are one launch: the kernel `linear` would take, with B's dot, the scale and
   the add in its epilogue. With A, a LoRA layer is 2 launches instead of 5.
   - **The summation order:** the epilogue rounds as the unfused layer does (B's dot serially from zero, then the
     scale, then the add, with no fused multiply-add). So it is bit-identical to the unfused layer under option
     1's rule, and within a dot product's error otherwise. The token test decides, below.
   - Merging the adapter into the weights stays out (a note for Nick, as ordered).
4. **Found and fixed on the way:** the replay held the card's memory (grilly2-b `3f3dbdc`). `grilly.graphed`'s
   wrapper counted on its own attributes, so its closure named itself. Every finished decode's wrapper, its
   recordings and its cache lived until Python's cycle collector ran: 3.6 to 6.7 GB over 500 decodes. It is now a
   callable object; the tests check that it is freed with the collector off.
5. **Part C** (`e569892`): `CB_FAST_DECODE=1` sets the three around each `grilly_seats.generate` and puts them back
   after, also when it raises (they are grilly-wide switches). A grilly without them is refused by name. Off: the
   call is the one before, word for word. Not in the served preset: Nick's call.

**The acceptance, read:**

- **Unchanged when off:** every option is a branch taken only when asked; the off path's code is unchanged.
  grilly2's suite (its generate tests at batch 1, padded batch 4, greedy and seeded) passes: 1,253 passed, 13
  skipped. CubbyLLM's off test pins the call word for word (`tests/ops/test_grilly_seats_fast.py`).
- **The same tokens when on:** 18,070 greedy steps compared, **0 differing**, at 1 and 4 rows, flag off against on
  (`validation/logs/exp_0099_tokens_2026-12-04.json`).
  - Talk: the 13 talk prompts of 0092's 10 held conversations.
  - Programs: 30 prompts. The conversations give 17 distinct ones; the other 13 are the first distinct programs
    prompts from asking 0083's gen-3 held questions (`exp_0083_repeat.gen3_rows`, seed 7, in that order) on the
    same boot. That took 33 questions.
  - grilly2's test models: bit-identical logits and tokens (`test_cubby_graph.py`, `test_lora_fused.py`).
  - The memory fix came after this run. It changes when objects are freed, not one number.
- **The speed** (the talk adapter, 64 new tokens, the median of 20 decodes alternating arm by arm, Code A paused, the
  card alone; `validation/logs/exp_0099_options_2026-12-04.json`), a step in ms:

  | | off | kernel (1) | replay (2) | fused (3) | all (`CB_FAST_DECODE`) |
  |---|---|---|---|---|---|
  | 1 row | 31.1 | 29.7 | 21.2 | 25.2 | **18.4** |
  | 4 rows | 45.1 | 40.1 | 35.1 | 40.4 | **28.6** |

  - **Gate (23 ms at 4 rows): not met. Kill line (36 ms): cleared.** Between the two: the options keep the tokens
    and may be turned on.
  - What bounds the step now: the card's own time at 4 rows (about 30 ms profiled with option 1, before 3), which
    replay does not shorten. The rest of the way is the linears at 4 rows inside the step (option 1's unknown) or
    fewer rows.
- **0092's talk gate again** (`CB_TALK_CHECKED`, `CB_TALK_CAP`; the same 10 held conversations, 13 talk turns;
  `validation/logs/exp_0099_gate_2026-12-04.json`; 2 drafts set in the script, the served code unchanged):

  | | talk median | talk p90 | first token | step | pass all checks |
  |---|---|---|---|---|---|
  | 4 drafts, off | 2.99 s | 3.14 s | 97 ms | 47.0 ms | 9 of 13 |
  | 4 drafts, `CB_FAST_DECODE` | 1.91 s | 2.03 s | 86 ms | 30.0 ms | 9 of 13 |
  | 2 drafts, `CB_FAST_DECODE` | **1.33 s** | **1.42 s** | 78 ms | 21.4 ms | 6 of 13 (too long 4 to 7) |

  - **Line (1.5 s median, 3 s p90):** 4 drafts with the flag meet the p90 and not the median; 2 drafts meet both,
    at 3 fewer passes through the checks. Which is Nick's call, as the order says.
  - **The programs seat:** the turns that went to the loop (17) took 2.79 s at the median off and 1.63 s on. Its
    time a token on its own was not measured apart from this.
- **Memory:** flat at 2,821 MB over 500 decodes with the flag on, the same as off
  (`validation/logs/exp_0099_memory_2026-12-04.json`, after `3f3dbdc`).
- **The suites:** grilly2: 1,253 passed, 13 skipped. CubbyLLM: 2,450 passed, 52 skipped, 1 failed that is not this
  order (`test_chat_driver_0079` needs the `anthropic` package, which this venv does not have).

- **Commits:**
  - grilly2-b: `95e97b0`, `6897132`, `ce96d22`, `cdc8cf3`, `3f3dbdc` (branch `agent-b/0099-step-profile`).
  - CubbyLLM: `e569892` (Part C and the scripts), `bb514ab` and `ab916fb` (the token test), `15db538` (memory, the
    gate script), `459e6e9` (the timing and the gate).
- **Files:**
  - grilly2: `crates/grilly-torch/src/{kernels,lora,lib}.rs`, `crates/grilly-core/shaders/g2-{gemv,linear}-lora.glsl`,
    `crates/grilly-py/src/{lib,ops}.rs`, `python/grilly/{_graph.py,infer/generation.py,infer/lora.py,infer/models/cubby.py}`,
    `docs/decode.md`, and their tests.
  - CubbyLLM: `cubbyllm/ops/grilly_seats.py`, `tests/ops/test_grilly_seats_fast.py`,
    `validation/exp_0099_{options,tokens,memory,gate}.py`.
- **Not verified here:**
  - Another card or driver.
  - The shortlist's one-row path with a route index (`base450m_cont/grilly` has none).
  - Why a 4-row gemv runs 2-3x slower inside the step than alone.
  - The gate's rows file names its arm `talkcap` (0092's loop writes it); the rows are this order's.
- **For Nick:**
  - Whether `CB_FAST_DECODE` goes in the served preset. It needs grilly2's branch merged first: the shared grilly2
    checkout has none of the options, and the flag refuses it by name.
  - Whether to serve 2 drafts.
  - The grilly2 branch, for review.


## Review (Cowork, 2026-12-04): between the gate and the kill line, and the order closes
- **Checked against the logs.** The speed (`exp_0099_options`, the median of 20 decodes, 64 new tokens): a step at 1
  row 31.10 ms off, 18.38 ms with all three; at 4 rows 45.12 and 28.64 ms; each option alone as the Report's table.
  The tokens (`exp_0099_tokens`): 18,070 greedy steps, 0 differing (talk 857 at 1 row and 3,428 at 4; programs 2,757
  and 11,028). Memory (`exp_0099_memory`): 2,821.3 MB from the 10th decode to the 500th. 0092's gate
  (`exp_0099_gate`): as the Report's table. The flag's code in `grilly_seats.py` is off unless asked, and puts the
  three switches back when `generate` raises.
- **The verdict, as registered:** the gate (23 ms a step at 4 rows) is not met, the kill line (36 ms) is cleared.
  Between the two, "an option that keeps the tokens may be turned on": all three keep them.
- **What it gives where a person talks to Cubby:** the same four drafts in 1.91 s in place of 2.99 s at the median
  (p90 2.03 s, under the 3 s line); the first token 97 to 86 ms; a turn sent to the loop 2.79 to 1.63 s. The 1.5 s
  median is missed by 0.41 s with four drafts.
- **Two drafts** meet both lines (1.33 s, p90 1.42 s), and 6 of 13 talk turns pass every check in place of 9 (too long
  4 to 7). Order 0104 measures what the drafts are worth in chat (the share of failed turns with a good draft among
  the four, and eight against four). Cowork's advice: keep four until 0104 reads.
- **Not settled here:** why a 4-row gemv runs 2 to 3 times slower inside the step than alone, which is most of the
  way left to 23 ms; another card or driver; the programs seat's time a token apart from the loop's turns.
- **For Nick, in this order:** (1) review grilly2's branch `agent-b/0099-step-profile` and merge it (its `main` is
  untouched; the flag refuses a grilly without the options); (2) then `CB_FAST_DECODE=1` in the served preset,
  Cowork's advice yes (the same tokens, about a second less a talk turn); (3) two drafts, after 0104.
- **Found on the way, not this order's:** the one failing test, `tests/validation/test_chat_driver_0079.py`, imports
  0079's drafting client, which needs the `anthropic` package; it should skip where the package is missing.
