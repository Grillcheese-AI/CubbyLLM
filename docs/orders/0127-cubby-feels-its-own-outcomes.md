# 0127 — Cubby feels its own outcomes: the VM's verdicts move its hormones, and its mood ranks the gaps
status: approved (Nick: "Both", 2026-12-10, after "we forgot the model internal state for emotions / mood"); taker: Code B, while its memory-heavy runs (0110's hour, 0117's Fisher read) wait, unless Nick names Code A
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: none (an engineering order); for H-A15 and H-A16

## Why
Cubby's hormones and mood (`affect/neurochem*.py`; `speech/chat_state.py` steps them each turn with
`Neurochemistry.step_message`) move only with the user's words: novelty, threat, focus, valence, social and surge.
Cubby's own outcomes never reach them. Certified, refused and wrong feed only the striatum
(`reasoning/striatum.py`), whose prediction error orders the proposers (rewards +1, 0, -5). So the gap work
(0122 to 0124) had no mood in it. Nick wants the hormones in the self-learning loop (2026-11-05: the SNN and the hormones, as in CubeMind, should take part in the self-learning loop), and a surprise to be noticed (2026-11-04).
- **What it brings:** a question Cubby expected to answer and couldn't surprises it, and the surprise makes that
  kind of question rise in what it practises next.
- **Over a conventional model:** an LLM's errors leave no trace in it between conversations. Cubby's chemistry
  carries the surprise, under the striatum's honest reward: a "don't know" is never punished.
- **In plain words:** Cubby gets a little "huh, I thought I knew that" when it fails, and works first on what
  surprised it most.

## Build
1. **`CB_MOOD_OUTCOMES=1`** (off: today, byte for byte). After each turn's verdict, the host sends the chemistry one
   outcome frame, built from the striatum's prediction error for that turn (δ = the reward minus what it expected).
   It uses only the inputs `Neurochemistry.update` already has, with no new hormone:
   - certified: `reward` of max(0, δ), so a surprise success is the bigger hit and tolerance builds as the ODE
     builds it;
   - refused: no pain and no threat, ever (the striatum's rule: a "don't know" costs nothing); a negative δ (it
     expected to certify) enters as novelty, the surprise;
   - wrong (an audited answer): pain, as the ODE handles it.
2. **The record:** each turn's record carries the eight Plutchik scales after the outcome frame (`mood.scales`, -10
   to +10). A refused turn's ledger entry (0049, `selfimprove/ledger.py`) gains an optional `mood` field with them.
3. **The ranking:** `GapFinder.candidates` orders its keys by salience: the sum, over a key's refusals in the
   window, of the surprise each one caused (|δ| where δ < 0). Today it orders them by name. The order matters when
   each probe costs Colab time. With the flag off, the order stays by name.
4. **What Cubby says is unchanged.** A line where Cubby names how it feels about failing belongs to Cubby's
   character and is Nick's call.
5. Tests pin the invariants below.

## Acceptance (pre-registered)
- **Off:** every served reply and record on 0104's development turns is byte-identical to today's.
- **Invariants, on every turn of the replay below:**
  - a refusal never raises pain or threat;
  - from the same state, valence after a wrong answer is lower than after a refusal, and valence after a refusal is
    at most the valence after a certified answer.
- **Kill:** any invariant broken.
- **The replay, reported:** 0054's arm-C records in their order (four benches, the striatum as served), on and off:
  - the eight scales' mean and spread;
  - the share of turns whose dominant emotion changes;
  - the ten keys with the highest salience against the ten with the most refusals (with 0126's keys if it has
    landed, else 0049's signature).

## Constraints
- Rules in `CLAUDE.md` hold. The mood never changes what is certified or refused, only the chemistry, the record
  and the probing order.
- Cubby's character lines and the served preset's flags are Nick's calls.

## Out of scope
- Spoken lines about Cubby's feelings, the SNN fast learner's three-factor rule (0053, H-A16), and 0049's probe
  runs.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
