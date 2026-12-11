# 0132 — Cubby's inner voice: practice in its downtime, and thinking out loud in a turn
status: approved (Nick, 2026-12-10: "cubby should have an internal dialogue and learn in its downtimes"; "Both" for the inner voice; "Memory, facts and skills, plus the card" for what it may learn); three steps; taker: steps 1 and 2 Code A after 0130's step 1, step 3 Code B after 0120, unless Nick moves them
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
