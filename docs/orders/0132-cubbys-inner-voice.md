# 0132 — Cubby's inner voice: practice in its downtime, and thinking out loud in a turn
status: approved (Nick, 2026-12-10: "cubby should have an internal dialogue and learn in its downtimes"; "Both" for the inner voice; "Memory, facts and skills, plus the card" for what it may learn); three steps; taker: steps 1 and 2 Code A after 0130's step 1, step 3 Code B after 0120, unless Nick moves them; step 1: done (Cowork's review, 2026-12-15: met on grilly2's shared prefill, 0 verdicts differ); step 1b: done (Cowork's review, 2026-12-15: accepted; Code A sets it): the line is met: on 5 fresh boots with CB_NAP_WARMUP=1 the first nap stopped in 0.028-0.065 s, against 5.7-6.8 s on the 5 boots without it; 0 verdicts differ, nothing left behind; see the Report); step 2: blocked (Code A, 2026-12-11: built and tested; its line, about 2.5 hours of card with the hippocampus mounted, waits for Nick's word, Report finding 1); step 3: done (Cowork, 2026-12-14: accepted, every pin met)
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: H-A22 (new, step 2) · follows: 0049 (self-improvement), 0053 (the fast learner), 0120 (think mode), 0126 (form keys), 0127 (salience), sleep.py (the night)

## Why
Cubby has a night: `reasoning/sleep.py` replays the day, saves facts from trusted sources, sorts refusals into
queues, mines skill rules and audits, and `cubby_serve/harness_night.py` swaps in the next generation behind a gate.
It runs only when someone starts it, and never in the day's quiet stretches. During a turn, Cubby works under a
budget (8 tool calls, 10 s) and refuses what it can't certify in that time. Nothing goes back later to try harder,
and Cubby never talks to itself.
- **What it brings:**
  - in its idle time, Cubby goes back over what it couldn't answer and tries harder, with no clock running;
  - what the VM certifies is ready, instantly, the next time;
  - in a turn, you can read what it is thinking before it answers.
- **Over a conventional model:** an LLM learns nothing between conversations and its "thinking" is unchecked text.
  Cubby practises on its own failures while idle, keeps only what the VM certifies, and its thinking in a turn may
  name nothing the record doesn't hold.
- **In plain words:** when nobody is talking to it, Cubby studies what it got stuck on; when you ask something, you
  can watch it think.

## Build
**Step 1: downtime** (Code A; `CB_NAPS=1`, off by default).
1. **A nap** starts when no turn has come for `CB_NAP_IDLE` minutes (default 10) and no other job holds the card.
   Jobs hold the card through a lock file at a set place, which naps and the experiments take and release.
2. **The nap can be stopped at any time:** a turn that arrives stops it at its next step (one attempt at most), and
   the turn is served as if the nap were not there.
3. **The night:** the full `sleep.py` cycle (and its next-generation swap) runs at a set local hour, scheduled by the
   server. Today it is a command someone has to start.

**Step 2: practice, the inner dialogue** (Code A; inside naps and the night).
4. **The agenda:** today's refusals, ranked by the surprise they caused (0127's salience) and grouped by their form
   keys (0126), with the source-gap queue (`sleep.py`'s triage).
5. **Three voices, each a part that exists today:**
   - **The asker** puts each refused question back to Cubby, as recorded, then in its own rewordings: the talk
     seat's paraphrases, practice prompts only, never facts.
   - **The answerer** tries again with no turn budget:
     - more samples (k up to 32), the striatum's other proposers, the hippocampus;
     - 0119's math helpers and 0121's constraints;
     - for a missing fact or relation, a lookup from a trusted source through the host (the fetch rule; the live
       value wins).
   - **The critic** is the VM: it marks every try, and nothing else judges.
6. **What a certified try leaves:**
   - a hippocampus episode (tomorrow's plan, answered at once);
   - a consolidated fact (trusted sources only, as `sleep.py` does);
   - evidence for the skill library's rules;
   - an update to the spiking fast learner (0053, on the card, gated by the striatum's prediction error).
   
   A try the VM refuses or catches goes to the mistake memory (0049's `MistakeMemory`). Adapter training stays at
   night or on Colab, through 0049's probe; no weights change in a nap.
7. **The inner-dialogue record:** each item's questions, attempts, verdicts and what changed, with times. It is in
   the owner's audit view only, and never shown to other users. What Cubby may say about its practice ("I worked on
   X today") is Nick's call.

**Step 3: thinking out loud in a turn** (Code B, after 0120; `CB_MONOLOGUE=1`, off by default).
8. Before the answer, the talk seat writes a short thinking stream: what was asked, which route it is taking (0120's
   proposal), and what the VM said. The board shows it as thinking, folded by default.
9. **It is grounded as replies are:** `grounded_prose` lets through no name or number that is not in the question or
   the turn's certified record. A thought that would state an unchecked fact says "I'm not sure" instead. The answer
   is still the VM's.
   - **Amended** (Nick, 2026-12-14, "Fixed sentences from the record", through Cowork, on step 3's question 1; written
     before the pins' read): the host writes the thought from the record, in fixed sentences in English and French:
     what was asked, the way taken, what the check said. The talk seat writes nothing here. A thought role trained
     on rows from records is not this order's.

## Acceptance (pre-registered)
**Step 1:**
- **Off:** byte-identical.
- **Stopping:** on 0118's set A, with naps running between turns, a turn's p95 time rises by at most 200 ms.
- **The card:** a nap never runs while another job holds the card's lock (pinned).
- **Kill:** either missed.

**Step 2 (H-A22):** a replay of 0054's day.
- The dev half of the refused turns is "today", and naps run over it with no time limit.
- "Tomorrow", the same questions are asked again through `/turn`, as served.
- **Line:** at least 10% of the practised refusals are now right by gold, with no answer wrong that was refused
  before.
- **Kill:** under 10%, or any new wrong answer.
- **Reported:**
  - the gate half (never practised, the same forms) on the same terms, which is transfer;
  - which voice's try certified each one;
  - the lookups' sources;
  - the fast learner's change;
  - the naps' total time.

**Step 3:**
- **Pins:** on 0104's development turns and 0118's set A, no name or number in a monologue outside the question or
  the turn's record, and right, wrong and refused unchanged.
  - **Added** (Nick, 2026-12-14, on step 3's question 2; written before the pins' read): no sentence about the check
    that differs from what the check said.
- **Reported:** the time a monologue adds (the talk seat's decode).
- **Kill:** an ungrounded name or number spoken.

## Constraints
- Rules in `CLAUDE.md` hold. No external model anywhere in this, and facts come only from trusted sources through the
  gate.
- Nothing learned in downtime is spoken unless the VM certifies it in the turn. Self-written rewordings are practice
  prompts, never facts or shipped training rows, and only VM-marked programs feed 0049.
- The card is shared, so naps take the lock. Turning naps or the monologue on where Cubby is served is Nick's call.

## Out of scope
- Training adapters in naps, inner speech through the hearing cortex (0131's step 2 makes it possible later), and
  dreams (recombining memories into new hypotheses; the creativity cortex's job).

## Report
<!-- Claude Code fills this in, one block a step, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**

### Steps 1 and 2 (Code A, 2026-12-11): naps, the night, practice
Both steps are built and tested on CPU, and off nothing changes. **Neither line is measured:** both need the card, and
step 2's needs a flag the served preset leaves off (finding 1).

- **Commits:** the `[0132] steps 1 and 2` commit (this Report), after the merge of 0133 into this checkout.
- **Files:**
  - `cubbyllm/card_lock.py` (new): the card's lock across processes. It is a file created exclusively at
    `$CUBBY_CARD_LOCK`, else `$CUBBY_DATA/card.lock`, holding the holder's name, process id and start time.
    - `take`, `release` (only by its own holder) and `held_by`.
    - `hold(name)`, a block that raises, naming the holder, when the card is held.
    - A lock whose process is gone is stale: it is set aside as `card.lock.stale` and taken. A released lock is
      moved to `card.lock.released`. Nothing is deleted.
    - Liveness is read with psutil, never `os.kill` (on Windows that ends the process). Without psutil, no lock is
      judged stale.
  - `cubbyllm/reasoning/naps.py` (new; `CB_NAPS=1`, `CB_NAP_IDLE` minutes, default 10, `CB_NIGHT_AT=HH:MM`): the
    `Napper`.
    - **A nap** starts after the idle time, when the card's lock is free, and takes the lock as `nap`. It runs its
      work one step at a time.
    - **A turn** calls `touch()`. The nap stops before its next step. A decode in flight on the nap's thread stops
      at its next token: `ops.decode_stop.stop_when` wraps the decode's streamer, and grilly2 restores its modules
      in its own `finally`. A turn that arrives between the idle check and the nap's start is caught by a counter,
      not lost to the flag's reset.
    - **The night** runs once a day at its hour, under the lock (holder `night`). While another job holds the card
      it waits; after an hour it is skipped for that day, and the log names the holder. A turn does not stop the
      night.
    - A failed step ends the nap and never the server. Each nap and night leaves a line in `log`: start, end, steps
      and how it ended.
  - `cubbyllm/reasoning/practice.py` (new): the inner dialogue.
    - `agenda`: the day's refused asks, each question once, none practised before. They are ranked by 0127's
      `mood.surprise` when the record carries it (on `agent-b` today), then by how often their group recurs. The
      group is the caller's key (0126's form keys when mounted), else the striatum's question shape.
    - **The voices**, each a step, the first certified try ending the item:
      - the loop as served, with no deadline (`ask_budget.unbounded`, new);
      - up to 32 sampled plans from the programs seat in one batched decode, each walked and gated as the loop walks
        its own;
      - the same two voices again on each rewording (`reword_with`: the talk seat's, practice prompts only);
      - 0119's math helper, only when it is on for turns (`CB_MATH_HELPER=1`): an answer a turn can't give
        tomorrow is not practice.
    - **The critic is the loop's gate**, `verified` on the record, and nothing else.
    - Every try runs on a copy of the loop, sharing the world, the source, the hippocampus and the gate. The copy
      writes no turn history, keeps its own counters, and speaks in direct mode (no paraphrase).
    - **What is left:**
      - a certified try's record goes to the practice log, which the night reads as a day file (episodes, trusted
        facts and skill rules, as for any record), and to 0083's live write when it is on;
      - a refused try goes to 0049's `MistakeMemory`;
      - each item's tries, verdicts and times go to the inner-dialogue log.
  - `cubby_serve/naps_mount.py` (new): with `CB_NAPS=1`, the server starts the napper behind the served ask loop.
    - The work is practice over today's records in `--history`.
    - The logs sit beside the history: `practice.jsonl` and `inner_dialogue.jsonl`.
    - Rewordings come only with `CB_PRACTICE_REWORD=1`.
    - The night is the harness's when it has a `night_fn`, else `sleep.py`'s cycle over the history and the practice
      log, into the sleep folder beside `--learned`.
    - Hooks:
      - `cli.py` mounts it (two lines; the file was 305 lines and is now 307);
      - `post.handle_post` touches it on every POST, the Lab's included;
      - `ops/decode_stop.py` (new): `stop_when`, `Stopped` and the streamer `grilly_seats.generate` wraps (four lines
        there); `ask_budget.py` gains `unbounded`.
  - `validation/naps_line_0132.py` (step 1's line) and `validation/practice_line_0132.py` (step 2's line, H-A22).
    Both take the card's lock while they run, and so does 0130's line runner now.
- **In the Lab** (0133 step 3, a later commit): the State tab shows the card's lock. The learning tab shows the naps
  and the night, the inner dialogue (each practised question, its tries and the VM's marks) and 0130's stress axes
  (`GET /lab/api/learning`, owner only, read-only).
- **Tests:** 10 naps and lock, 7 practice, 3 for the server's mount, and the two lines' reads (2 + 4).
  - What they pin:
    - a held card is refused, and only its holder releases it; a dead holder's lock is taken over and set aside;
    - a nap waits for its idle time and runs under the lock, and never runs while another job holds the card;
    - a turn stops the nap before its next step, and a decode in a nap at the token the turn arrives;
    - outside a nap, the decode gets no streamer and runs to its end;
    - a failed step releases the card;
    - the night runs once a day at its hour, waits for the card, and is skipped after its wait;
    - the agenda's ranking, and the voices' order;
    - the first certified try ends the item;
    - no deadline and direct mode inside a try, and the served loop's history and counters untouched;
    - only the gate passes a try (an unverified answer is no pass);
    - the math voice only with the helper on;
    - an item stopped by a turn is taken up by the next nap;
    - off, nothing is mounted and a touch is harmless; on, the server's napper practises today's records only, and
      the night sleeps over the history.
- **Measured:** nothing on the card.
  - **Step 1, off:** byte-identical by construction (nothing is mounted, the touch reads an absent attribute, and
    the decode's hook is unchanged), and pinned. The full suite: 2863 passed, 58 skipped.
  - **Step 1, the card:** pinned (a nap never runs while another job holds the lock).
  - **Step 1's line** (a turn's p95 rises at most 200 ms with a nap busy on the card), not run.
    - `naps_line_0132.py run --chunk 25`, then `read`, about 60 minutes.
    - Each of set A's questions: a warm turn, the turn with no nap, and the turn arriving 1 s into a nap of batched
      32-row sampled decodes (the card's heaviest use; nothing learned).
  - **Step 2's line** (H-A22), not run. `practice_line_0132.py pick`, `today`, `tomorrow`, then `read`.
    - The sample: 100 dev and 100 gate refusals from 0054's arm C, by 0122's hash split.
    - Today: each is asked as served, and the dev ones refused now are practised.
    - Tomorrow: a fresh boot on the same memory folder asks them all again.
    - About 2.5 hours of card. The whole dev half (about 5,200) is days.
- **Not verified here:** anything on the card: the stop's real latency (a token of a 32-row batch), the practice's
  yield, and the talk seat's rewordings (no seat is trained to reword questions; the prompt is plain).
- **Found on the way:**
  1. **Under the served preset, practice leaves almost nothing a turn reads the next day.**
     - The preset mounts no hippocampus (`CB_ASK_MEMORY` unset), so a certified plan is not a plan candidate tomorrow.
     - The night's replay writes episodes to the sleep folder, which nothing mounts unless the server runs with
       `CB_ASK_MEMORY=1 --memory <that folder>`.
     - 0083's live write keeps episodes in the running loop only and saves nothing. The line runner saves them
       itself.
     - What does carry over under the preset is the night's facts from trusted sources (`--learned` is loaded at
       boot).
     - So H-A22's line runs with `CB_ASK_MEMORY=1` and `CB_ASK_MEMORY_WRITE=1` on a fresh folder, and serving
       naps usefully means mounting memory too: Nick's call.
  2. **The fast learner (0053) is not updated.** Nothing in a served turn reads `FastLearner` (its encoder feeds 0097's
     SNN input only), so an update in a nap would change nothing a turn does. It waits for a turn that reads it.
  3. **0126's form keys** are not mounted in the server (the probes are fit offline). Practice takes any key
     function, and groups by the striatum's question shape until 0126's keys are served. **0121's constraints** are
     not in it (0121 waits on the A100).
  4. **The mistake memory lives in the process.** 0049's `MistakeMemory` has no file, so its "never this" list
     restarts at boot. The inner-dialogue log keeps every refused try with its reason, so it can be rebuilt.
  5. **The lock binds only the jobs that take it.** The naps, the night and my card runners (0130's and 0132's) take
     it. 0118's and 0125's runners, grilly2's own jobs and Code B's runs do not yet; a line each. Turns in the served
     process do not take it: they touch the napper instead.
  6. **No served lookup on the web in practice.** With no deadline, 0092's rule lets the web tiers run, but the
     served preset runs `--web off`. Lookups are Wikidata through the host's fetch.
  7. **A rewording that certifies answers the reworded question.** Its episode is keyed on that question. Tomorrow's
     turn on the original still walks and gates any remembered plan, so the kill line holds, but a rewording can
     only help through the hippocampus's similarity. Rewording is off by default (`CB_PRACTICE_REWORD`).
  8. **Every POST stops a nap,** the Lab's and the board's alike; a GET does not. The 0118-based runners call the
     board's turn directly, so they touch the napper themselves.
- **Questions:**
  1. For Nick: the card for step 1's line (about 60 minutes) and step 2's line (about 2.5 hours, `CB_ASK_MEMORY=1` and
     its live write on a fresh folder). Turning naps on where Cubby is served, and whether to mount memory with them,
     is his call too.
  2. For Cowork: should the other card runners and grilly2's jobs take the lock (finding 5)? And what may Cubby say about
     its practice (the order leaves it to Nick)? Today, nothing in a reply mentions it.

### Step 3 (Code B, 2026-12-13): the turn's thought. Built and tested; blocked: the seat cannot yet write it
- **Commits:** `4f289a8` (the code); this block's commit (the read's script and the probe's log).
- **Files:**
  - `cubbyllm/speech/monologue.py` (new, WIRED, 131 lines).
  - `cubby_serve/talk_turn.py`: every `/turn` passes there; with the flag on, the record gains `monologue`.
  - `dashboard/board/chat.js` and `board.css`: the thought before the reply, folded ("Thinking").
  - `tests/speech/test_monologue_0132.py`.
  - `validation/exp_0132_monologue.py`: the pins' read, not yet run.
- **As built** (`CB_MONOLOGUE=1`, off by default):
  - After the turn, the talk seat writes a short thought: greedy, 64 tokens at most, outside the turn's budget.
  - Each sentence passes `grounded_prose`, read through the opener view, against the question and the turn's
    certified record: the VM's answer when it was spoken, the store's facts the turn offered, and Cubby's name.
    A sentence that fails is said "I'm not sure." ("Je ne suis pas sûr.").
  - The record is otherwise untouched, so the answer is still the VM's. No talk seat, or a failing one: no thought.
- **Tests:** 9:
  - off, the turn is unchanged and the seat is never asked;
  - on, only `monologue` is added;
  - an unchecked name or number is said as not sure, and a refused answer is no ground;
  - the ask loop and a chat; French; no seat or a failing one; a bare talk-mode phrase; think mode's proposal.
  
  speech, serve, brain, reasoning and guards: 1259 passed, 8 skipped.
- **Found: the talk seat (talk_v3a) writes no usable thought, and the pin misses an untrue one**
  ([probe](../../validation/logs/monologue_0132_probe_2026-12-13.txt), the local card):
  - **As committed** (the turn's lines, "What are you thinking?"): 9 of 10 smoke turns said "The facts don't say."
    The seat was trained on one shape, a facts block and a question the facts answer, and nothing here answers it.
  - **The best of three framings** (facts about "you", the question naming the three parts): one short line about the
    check alone ("The check said Paris."), and garbled on a refused turn ("The check is being taken by the check
    certified no answer.").
  - **Another framing:** "The check said Emma was written by someone else." The check had certified nothing.
    Every name in it is in the question, so the pre-registered pin (no ungrounded name or number) passes a thought
    that misstates the record.
  - Decode: 0.3 to 1 s a thought.
- **Not run:** the pins' read (0118's set A and 0104's 150 turns, one boot an arm). It waits on the question below:
  it would measure a thought that says nothing.
- **Questions** (Cowork's, and Nick's where it changes what Cubby says):
  1. **Who writes the thought?** (a) The host, from the record, in fixed sentences (EN and FR): what was asked, the way
     taken, what the check said. No decode, and nothing untrue by construction, but not the seat's words. (b) The
     seat, with the best framing and a second check: a sentence about the check must carry what the check said, else
     "I'm not sure". That gives one line, often only "The check said X." (c) A thought role trained on rule-written
     rows from records: a Colab run, outside this order (it excludes adapter training).
     (Default: (a) now, with (c) as its own order if the seat's words matter.)
  2. **The pin:** add "no sentence about the check that differs from what the check said"? Names and numbers alone
     pass the Emma line. (Default: yes, whichever writer.)

### Step 3, rebuilt (Code B, 2026-12-14): the host's thought, on Nick's answers. Every pin met
- **Nick's answers** (through Cowork, 2026-12-14; written into Build item 9 and the pins before the read): (a) "Fixed
  sentences from the record", and the pin on what the check said, added.
- **Commits:** `30c05d6` (the thought rebuilt, the read's new pin); this block's commit (the read's log).
- **As built** (`CB_MONOLOGUE=1`, off by default): after the turn, the host writes three fixed sentences from the
  record, in the question's language: what was asked ("You asked: ..."), the way taken ("I'll check the facts.", or
  think mode's proposal in its order), and what the check said ("What I found: X." from the certified answer only;
  "I couldn't confirm an answer."; "There is nothing to check here." on a chat). A plugin's cortex is not named. No
  decode: the talk seat writes nothing. Each sentence still passes `grounded_prose` through the opener view.
- **Tests:** `tests/speech/test_monologue_0132.py`, 9; the full suite 3049 passed, 59 skipped (Code A's 5
  lock-reading tests deselected while the card was held).
- **The pins' read** ([log](../../validation/logs/monologue_0132_read_2026-12-14.json); 0118's set A, sha
  `258f7cdecaa81f26`, 200 questions, and 0104's 40 development conversations, 150 turns; one boot an arm on the card,
  the flag the only difference):
  - **no name or number outside the question or the record:** 0 kept (1,125 sentences, 0 said as "I'm not sure.");
  - **no sentence about the check that differs from what the check said:** 0 of 350 (read from the record itself,
    not through `monologue`);
  - **right, wrong and refused unchanged:** set A's verdicts 200 of 200 the same (199 refused, 1 right, both arms),
    its certified fields 200 of 200; what is said 350 of 350 the same, byte for byte;
  - **the kill** (an ungrounded name or number spoken): not reached.
  - **Reported:** a thought takes 0.19 ms on set A (p95 0.28) and 0.12 ms on the development turns; the turn itself
    3.86 s off and 3.70 s on (set A), 3.79 and 3.77 s (development), so it adds nothing measurable. The thoughts:
    set A 1 with an answer, 194 that the check confirmed none, 5 with no check; the development turns 62 and 88.
  - Every turn got a thought (350 of 350). English and French both seen (29 French ways).
- **Not verified here:** how the folded "Thinking" reads on the board (the page is unchanged since `4f289a8`).
### Step 1's line (Code A, 2026-12-14): run on the card, KILL
- **Commits:** the fix that let the line run (`98ff6c3`), then this block, the stop's diagnosis and the lock tests'
  fix (the next `[0132]` commit).
- **Measured** (`validation/logs/naps_line_0132_2026-12-14.json`). 0118's set A, 200 questions: a warm turn, the turn
  with no nap, and the turn sent 1.0 s into a nap busy with 32-row sampled decodes. 47 minutes of card (12:35 to 13:22).
  - **Stopping: missed, so the kill fires.** p95 turn time is 10.042 s with no nap and 10.683 s with one: up 0.641 s
    (the line: at most 0.200 s). Mean: 3.305 s against 3.857 s.
  - **Every nap was busy when its turn came, and every one was stopped by it.** Touch to the nap's end: p95 0.666 s,
    median 0.621 s.
  - **Verdicts:** 0 differ, and 0 certified parts (1 right, 199 refused in both arms).
  - **The card:** pinned, as before (a nap never runs while another job holds the lock).
- **Why** (`validation/logs/naps_stop_0132_2026-12-14.json`; three short card runs after the line, 14:09 to 14:15):
  - **A decode stops at its next token, as built.** On the seat alone, a 32-row 96-token decode stopped 1.0 s in ends
    49 to 61 ms after the flag.
  - **The prefill cannot be stopped,** and it is the long part. It is one call before the first token, and the check
    runs only after a token. On the served brain, with no nap and no turn, a 32-row prefill plus one token takes
    0.45 s for a 33-token prompt, 0.88 s for 66 tokens and 1.6 to 1.8 s for 130 tokens; one row takes 0.07 to 0.11 s.
    It grows with the prompt; a new length costs no more than a repeat (0.29 to 0.36 s against 0.28 to 0.31 s, on
    the seat alone, for questions of 10 to 13 words).
  - **The turn waits on the trunk's lock** (`Cubby450mTrunk.generate`) while the nap's prefill holds it. Five
    profiled nap turns: the nap's first token comes 1.62 to 1.74 s after its start, and the turn, sent at 1.0 s, waits
    0.59 to 0.65 s for the lock.
  - **My runner made every nap the worst case.** The busy work restarts its list at each nap, so every nap began on
    set A's first question, whose prompt is 130 tokens, and every turn came 1.0 s into its 1.7 s prefill. The line
    measured the longest wait every time, not a typical one.
  - **The gap is real all the same:** a turn that comes during a nap's prefill waits for the rest of it, up to about
    1.8 s with today's 32 rows on a long question.
- **What would meet the line** (not built; the choice is Cowork's and Nick's):
  1. **Smaller batches with a stop between them.** For example, practice's k = 32 as four batches of 8 rows, with the
     stop checked between batches. The worst wait becomes an 8-row prefill: about 0.4 s at 130 tokens (scaled from the
     32-row times, not measured), and 0.12 s on the seat alone for a short question. The 32 samples cost more card time.
  2. **One prefill shared by the 32 rows** (the prompt is the same in every row). This is grilly2's cache, so Nick's
     repository: the prefill would cost about one row's 0.07 to 0.11 s, so a wait
     would stay under 0.2 s (not measured).
  3. **A line that measures the typical case:** the nap's prompts rotated over the day's refusals, and the turn's
     arrival spread over the nap's step instead of fixed at 1.0 s. This is a re-run (about an hour of card), and it
     does not remove the worst case.
- **Also fixed here (Cowork's 13:12 note):** the Lab's and the naps' tests set `CB_CARD_LOCK`, but the lock reads
  `CUBBY_CARD_LOCK`, so they took the live lock and failed whenever a session held the card. The three are fixed. An
  autouse fixture in `tests/conftest.py` now gives every test a lock of its own. They pass while a run holds the card.
- **Questions:**
  1. For Cowork and Nick: which way to meet the line (1, 2 or 3 above), or whether step 1's kill stands and naps stay
     off.
  2. Step 2's line (2.5 hours of card) waits for that answer: practice samples 32 rows the same way.

### Step 1, after the kill: the ruling (Cowork, as CTO, 2026-12-14)
- **The kill stands** for the build read on 2026-12-14 (`54ddc8d`): a turn's p95 up 0.641 s against 0.200 s. It is
  recorded as read, and the line does not change.
- **Way 3 is out.** It would change the measurement after the read, and the worst case it averages away is real: a
  turn that comes during a nap's prefill waits for the rest of it.
- **Way 2 is the fix: one prefill for the rows that share a prompt.** In grilly2, `generate` with k samples of one
  prompt prefills once and copies the cache to the k rows (what transformers does for `num_return_sequences`).
  - Built on a branch of grilly2. Its tests pin that the k rows' first-token logits match k separate prefills (float32
    tolerance) and that seeded samples come out identical. CubbyLLM uses the branch's build; releasing grilly2 to PyPI
    is Nick's call.
  - The stop check stays between the prefill and the first token. If the line still misses, way 1 (batches of 8 with
    a stop between them) goes on top.
- **Then step 1's line again, unchanged:** the same runner, every nap starting on set A's 130-token question, the turn
  sent 1.0 s in. Card time on Nick's go. Step 2's line waits for it.
- **What it brings:** Cubby can think in its downtime without making anyone wait, and every job that samples k answers
  to one question (practice, self-checks) pays for one prefill instead of k.

### Step 1's fix (Code A, 2026-12-14), on the ruling: one prefill for the rows of one prompt
- **Built in grilly2**, on the branch `code-a/0132-shared-prefill` (commit `1699109`, off the build CubbyLLM runs
  today). It lives in a worktree of its own beside grilly2's checkout, so the checkout every session imports is
  unchanged. The 0132 line puts the worktree first on `PYTHONPATH`. Merging and a PyPI release are Nick's.
  - `generate` with a batch whose rows are all one prompt (what CubbyLLM's `emit_samples` builds: `[ids] * n`) runs
    the prompt on one row. It then copies the state and the logits to every row with the cache's `select_rows`.
  - It applies only when no layer holds data of its own per row: `LoRALinear.holds_rows` is true under an ES
    population, where every row is a different model. A layer with `select_rows` that does not say is taken to hold
    some. `share_prefill=False` turns it off: it is grilly's own field, like `use_shortlist`.
  - **The stop check stays where it was.** The streamer still sees the prompt before the prefill, then the first
    token after it, so a nap stops at its first token as before. Nothing in CubbyLLM changes.
- **Tests (grilly2's `tests/python/test_cubby.py`, plain and memory models):**
  - Five rows of one 20-token prompt run one forward of one row, then steps of five.
  - Each first token's logits, shared or not, are within the prompt's bound against float64: 0.98 and 0.92 of torch
    float32's error (plain), 0.59 and 0.61 (memory). Shared and unshared differ from each other by 1.9e-6 and
    9.5e-7: a batch of one and a batch of five round differently, as grilly2's selected-rows test measured.
  - One seed draws the same 12 tokens on five sampled rows either way.
  - Under a LoRA population, one prompt still runs on every row, and each row continues as its member does alone.
    Breaking `holds_rows` on purpose makes this test fail.
  - grilly2's generation, LoRA, ES, shortlist, logits-processor, LFM2, sampling, KV-cache and docs suites: 194
    passed, 1 skipped, on the RX 6750 XT.
- **On the served seat** (`validation/logs/naps_prefill_0132_2026-12-14.json`; the brain booted, no nap and no
  turn, the same 6 questions as the diagnosis):
  - A 32-row prefill plus one token takes 0.09 to 0.12 s with the branch. On today's build it took 0.45 to 1.8 s.
  - The 130-token prompt: 0.124 s against 1.6 s. Its first call took 0.308 s, the first run of a new shape.
  - One row takes 0.07 to 0.11 s, unchanged.

### Step 1's line again, on the fix (Code A, 2026-12-15): met
- **Run:** on Nick's go, the same runner unchanged: set A, every nap starting on set A's 130-token question, the turn
  sent 1.0 s in. 09:43 to 10:27, under the card's lock. CubbyLLM `a98246b`; grilly2 `1699109` (the branch, first on
  `PYTHONPATH`; the run's chain log names the file it imported).
- **Measured** (`validation/logs/naps_line_0132_2026-12-15.json`):
  - **Line met, no kill.** p95 turn time: 9.853 s with no nap, 9.774 s with one, so -0.079 s (the line allows
    +0.200 s; before the fix +0.641 s). Mean: 3.229 s against 3.243 s. Turn by turn: +0.015 s, 95% interval
    [-0.021, +0.044], slower with a nap in 114 of 200.
  - **Every nap was busy when its turn came, and every one was stopped by it.** Touch to the nap's end: median
    0.051 s (quartiles 0.024 and 0.069), p95 0.106 s. Before the fix: median 0.621 s, p95 0.666 s.
  - **Verdicts:** 0 differ, and 0 certified parts (1 right, 199 refused in both arms).
- **Two slow stops, in both runs.** In rows 50 and 75 (nq:1171 and nq:1048), the nap ended 4.35 and 4.45 s after the
  touch. Before the fix, the same two rows took 4.80 and 4.71 s, so the fix did not cause them. I missed them in the
  first report, which gave the p95 and the spread, not the maximum.
  - **The turns did not wait:** 13 to 20 ms in both arms. Neither question's turn uses the trunk.
  - **What the two share:** each is the first question of a chunk, so its nap is the first in a freshly booted
    brain. Its warm turn and its no-nap turn took 13 to 20 ms, too short for any decode. So the nap's decode was the
    first use of the trunk in that process. In the other six chunks the warm turn had used the trunk first, and
    their first naps stopped in 0.025 to 0.22 s.
  - **Likely, not confirmed:** a process's first decode pays one-time costs, such as setting up the card's kernels
    or loading the role's adapter. No token comes until they are paid, so a stop has nowhere to land.
  - **What it would mean where Cubby is served:** the first nap after a boot could hold the trunk for about 4.5 s
    without a stop. A turn that arrives in that window waits.
  - **A fix, not built:** one short decode at boot, a few rows sampled for a few tokens on the programs seat,
    before naps are allowed. The choice is Cowork's, not mine.
- **Questions:**
  1. For Cowork: is step 1 accepted on this line? Should the first-nap warm-up be built, or a boot-time measure of it
     taken first?
  2. For Nick: merging `code-a/0132-shared-prefill` into grilly2 and releasing it. Until then, CubbyLLM's naps get the
     shared prefill only with the branch's build. Step 2's line (2.5 hours of card) waits for both answers.

### Step 1 accepted; step 1b, the warm-up at boot (Cowork, as CTO, 2026-12-15; from the inbox, written here by Code A before any run)
- **Step 1: accepted.** Met on grilly2's shared prefill, with 0 verdicts differing.
  - grilly2's branch (`code-a/0132-shared-prefill`, `1699109`): Nick's "yes" of 2026-12-15 merges it into grilly2's
    main and releases it on PyPI. CubbyLLM uses the branch until the release, then the release.
- **Step 1b: one short decode at boot, before naps are allowed.**
  - It sits behind its own flag, `CB_NAP_WARMUP=1`, off by default. Off, the boot is byte-identical.
  - It pays a fresh process's first-decode costs before a nap can, so the first nap stops like the others.
- **Its line, fixed here before any run:**
  - **Line:** on 5 fresh boots with the flag on, the first nap meets step 1's stop line, and 0 verdicts differ.
  - The turn is sent 1.0 s into the nap, and is a question whose turn does not reach the trunk (nq:1171, as in the
    slow rows). So the stop is read on the nap itself: touch to the nap's end at most 0.200 s, step 1's 200 ms.
  - The verdicts are that turn's and set A's first 5 questions', one turn each per boot, against the same turns on
    the flag-off boots.
  - **Code A's addition: a control.** 5 fresh boots with the flag off, alternating with the on boots, check that the
    measure sees the slow first stop. If fewer than 3 of the 5 off boots stop slower than 0.200 s, the read is void
    (neither met nor killed) and goes back to Cowork.
  - **Kill:** any verdict or certificate differs, or the warm-up leaves anything behind (a record, a memory, or the
    sampler's random stream moved).
  - Card time: Nick's "yes" of 2026-12-15, after 0130's harness line.

### Report: step 1b, the warm-up at boot (Code A, 2026-12-15)
- **Built** (`4cd8f67`). Behind `CB_NAP_WARMUP=1`, read only when naps are on; off, the mount never calls it.
  - `cubbyllm/reasoning/nap_warmup.py`: one decode on the programs seat with practice's K = 32 rows and 4 tokens,
    called by `cubby_serve/naps_mount.mount` before the napper starts.
  - It leaves nothing behind. grilly2's sampler stream is set back (`ops.grilly_seats.rng_kept`, through the
    native generator's state pair, as grilly2's own checkpoint does), the trunk's step counts are set back, and
    nothing is written.
  - Tests: `tests/reasoning/test_nap_warmup_0132.py` (6) and the runner's read,
    `tests/validation/test_naps_warmup_0132.py` (4).
- **The line, as fixed before the run:** `validation/naps_warmup_0132.py`, 10 fresh boots, one process each,
  alternating off and on, through the naps mount, under the card's lock. Run 13:48-14:02 on grilly2's
  shared-prefill branch. Log: `validation/logs/naps_warmup_0132_2026-12-15.json`.

| | first nap's stop (touch to its end) | slower than 0.200 s | boot | warm-up |
|---|---|---|---|---|
| off (control) | 5.685, 5.973, 6.822, 6.660, 5.884 s | 5 of 5 | 35.9-38.8 s | — |
| on | 0.055, 0.052, 0.065, 0.028, 0.055 s | 0 of 5 | 43.6-47.4 s | 7.4-8.4 s |

- **Met:** on all 5 boots with the flag on, the first nap stopped within step 1's 200 ms. The control is valid:
  5 of 5 off boots stopped slower.
- **Not killed:**
  - 0 verdicts or certified parts differ between the arms, across nq:1171's nap turn and set A's first 5 questions
    on every boot.
  - After the boot, the sampler state is the same on all 10 boots (both arms), and the scratch history folder is
    empty on all 10.
- **What it costs:** 7.4-8.4 s more at boot. Each nap was busy when its turn came, 10 of 10.
- **What the slow stop was, as far as this shows:** step 1's two slow stops were the only chunk starts whose
  first question never reached the trunk, and the trunk loads its model lazily on first use. So the first nap was
  most likely paying the trunk's first load, plus the first sampled batch decode, while the turn waited. The warm-up
  pays both at boot. This run does not separate the two costs.
- **Not done here:** turning `CB_NAP_WARMUP` on where Cubby is served is Nick's call. It does nothing unless
  `CB_NAPS=1`.

### grilly2 0.2.0, released (Code A, 2026-12-15, on Nick's "yes")
- **Merged and released.** The branch merged into grilly2's main as PR #15 (`1a290eb`) and was tagged `v0.2.0`;
  `release.yml` published it: https://pypi.org/project/grilly2/0.2.0/ (Windows and Linux wheels, and the sdist).
- **The version: 0.2.0, not a bump.** PyPI held 0.1.0 only. 0.2.0 was set in grilly2 on 2026-12-12 for the next
  release and never published. The shared prefill's API additions (`GenerationConfig.share_prefill`,
  `LoRALinear.holds_rows`) fall in that same minor step. The release also adds a `CHANGELOG.md` to grilly2.
- **Tested before the merge**, on the merged tree, built in a worktree and run on the RX 6750 XT:
  - Python suite: 1391 passed, 17 skipped, 0 failed (including `test_cubby`'s seeded samples and the logits
    tests);
  - Rust workspace: 157 passed, 6 ignored, 0 failed, over 41 test binaries.
  - On GitHub, CI's lavapipe job fails two tests on #15: `fused_autograd::every_unary_rule_matches_eager_bit_for_bit`
    and `test_transposed_matmul::test_the_gradients_are_the_ones_the_eager_route_gave`. Both have failed on main
    since #13 (2026-12-13), on Mesa 26.2's software Vulkan. Both pass on the card. Open PR #14
    (`fix/lavapipe-mesa-26.2`, green) fixes them; it is not part of this order.
- **CubbyLLM now names the release:** `pyproject.toml`'s extra `grilly = ["grilly2>=0.2.0"]` and the README's
  install line.
  - This machine's `python3` still imports grilly2 from its checkout, which sits on `docs` (without the shared
    prefill). Moving that checkout, or installing the wheel over it, changes every session's grilly2, so it is
    Nick's call.

- **The wheel in the served Python: tried, then put back (Code A, 2026-12-15, on Cowork's ruling of 17:54).**
  - The served stack's brain runs grilly2's own `.venv` (not `python3`). That venv held two editable records of
    grilly2's checkout: `grilly` 0.1.0 (pip) and `grilly2` 0.2.0 (uv).
  - Swapped in the wheel: the two records were copied aside (to `_editable_backup_2026-12-15/` in that venv) and
    uninstalled, then `pip install --no-deps --only-binary :all: grilly2==0.2.0`. It imported from site-packages.
  - CubbyLLM's suite on that Python: before 3101 passed, 12 skipped; after 3102 passed, 10 skipped, **1 failed**.
    Both runs had the same 2 collection errors, which come from the environment (`tests.serve` does not import as a
    package there).
  - **The failure is the finding.** `test_r2_arms.py::test_qfhrr_decides_past_the_margin_on_grilly2` runs `uv run`
    in grilly2's checkout. uv syncs that venv to `uv.lock`, which installs grilly2 editable from the checkout: it
    deleted the wheel's `Scripts/grilly-doctor.exe`, then failed on `grilly/_C.pyd`, which the test process held.
    So the wheel cannot stay in a uv project's own venv. The next `uv run` in grilly2 (how grilly2 is run) puts the
    editable install back. While the brain holds `_C.pyd`, it would leave a half-removed install under a running
    server.
  - **Put back:** the wheel uninstalled, the two records copied back, and `grilly-doctor.exe` remade with pip's
    script maker (same entry point). The test passes again (19 of 19 in its file), and `import grilly` reads the
    checkout as before.
  - **What would work:** a venv of the brain's own, with the 0.2.0 wheel, named in `stack.json`'s `brain.python`.
    That means a new torch 2.10 download (a few hundred MB) and a serving change, so it is Nick's and Cowork's call.
    The other way, moving grilly2's checkout to `main`, was ruled out ("leave the checkout as it is").
- **2026-12-23 (order 0151): which Cubby these numbers describe.** The naps line (2026-12-14, 2026-12-15) and the warm-up read (2026-12-15) booted 0118's copy, the served seat and flags of those days. The monologue read (2026-12-14) booted 0092's copy: the served seat, but without `CB_TALK_CHECKED` and `CB_TALK_CAP`, which the stack served from 2026-12-04. The practice line has no read logged.
