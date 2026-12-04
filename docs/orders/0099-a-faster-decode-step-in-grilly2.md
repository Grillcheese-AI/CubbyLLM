# 0099 — A faster decode step in grilly2: where a token's 31 ms go, then the part that is not arithmetic
status: in progress (Code B, 2026-12-04; Part A, the profile, first)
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

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
