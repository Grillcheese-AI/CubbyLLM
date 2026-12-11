# 0127 — Cubby feels its own outcomes: the VM's verdicts move its hormones, and its mood ranks the gaps
status: review (Code B, 2026-12-11) · approved (Nick: "Both", 2026-12-10, after "we forgot the model internal state for emotions / mood"); taker: Code B, while its memory-heavy runs (0110's hour, 0117's Fisher read) wait, unless Nick names Code A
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
- **Commits:** on `agent-b`: this one (`[0127] ...`), after `ede0131` and master merged at `a355436`.
- **Files:**
  - `cubbyllm/affect/outcomes.py` (new, WIRED): `on()` reads `CB_MOOD_OUTCOMES`.
    - `frame` and `feel`: the outcome frame and the record it leaves.
    - `verdict`: from a turn's record. Certified when the VM's answer was spoken; refused when a `task` or `math` turn
      was not; no verdict on any other turn.
    - `after_turn`: the host's hook.
    - `audit`: "wrong" comes only from an audit, never from the turn itself.
    - The turn's expectation is the host's own `Striatum`, keyed by the proposer that answered (the turn's kind when
      the task names none) and the question's shape. It is kept apart from the ask loop's striatum (0083), so no try
      is rewarded twice.
  - `cubbyllm/brain.py`: `_turn` calls `outcomes.after_turn` when the flag is on. The call sits after the leak guard,
    so the verdict reads the final reply. `chat.state` follows the hormones after the frame. 3 lines; the file is 272.
  - `cubbyllm/selfimprove/ledger.py`: `Entry` gains optional `mood` and `surprise` fields, and `Ledger.add` takes
    them. `Ledger.salience()` sums each signature's refusal surprise.
  - `cubbyllm/selfimprove/gaps.py`: `GapFinder.candidates` orders by salience, then by name, when the flag is on;
    off, by name.
  - `validation/exp_0127_replay.py`: the replay below.
  - `tests/affect/test_outcomes_0127.py` (11 tests).
- **Tests:** `tests/affect/test_outcomes_0127.py`, 11 passed. It pins:
  - the frames;
  - the invariants from 40 driven states at 6 expectations;
  - the record's scales;
  - `after_turn`: a chat turn gets no frame, the second certified answer is a smaller hit, a refusal after
    certifying is surprising, and an audit hurts;
  - the ledger's salience and the gap order, off and on;
  - a real `CubbyBrain` chat turn, off (no `mood` key) and on (the same record plus `mood.scales`).
  - With them: `tests/affect`, the selfimprove tests, `tests/brain`, `tests/speech` and the guard suite: 665 passed,
    9 skipped. `tests/serve`, `tests/reasoning` and `tests/validation` are in the commit message.
- **Measured** (`validation/logs/mood_outcomes_replay_0127_2026-12-11.json`):
  - **The data:** 0054's arm-C records in their order (`run_0054`'s `c_simpleqa`, `c_nq`, `c_webq` and `c_aa`):
    10,568 turns, 71 certified, 5 wrong and 10,492 refused.
    - Wrong: an unmatched answer the 2026-11-10 read called wrong (2 NQ, 3 WebQuestions).
    - The 4 unmatched answers the read never saw count as certified.
  - **Each turn:** sensed as served (`ChatState.nudge`), then given its outcome frame, with a fresh striatum at its
    served defaults.
  - **Off:** checked here only through the off test: the turn's record carries no `mood` and the hormones are
    unchanged. The served replies on 0104's development turns were not replayed (below).
  - **Invariants, on every turn, all three outcomes from the same state:**
    - a refusal raised pain or threat: 0 of 10,568;
    - the ODE's valence after wrong < after refused <= after certified: broken 0 times.
    - **Kill: not reached.**
  - **The eight scales, mean (sd), off -> on:**
    - joy -3.97 (1.48) -> -2.59 (1.15)
    - trust -1.33 (0.90) -> -0.88 (0.56)
    - fear 0.00 (0.08) -> 0.01 (0.15)
    - surprise -3.28 (1.04) -> -2.39 (1.05)
    - sadness 0.05 (0.29) -> 0.22 (0.57)
    - disgust -4.94 (1.59) -> -3.23 (1.29)
    - anger 3.93 (1.16) -> 2.53 (0.93)
    - anticipation -2.21 (1.01) -> -1.73 (0.88)
  - **The idle control:** most of that shift is the two frames' time, not the outcomes. The control runs the same
    two frames with nothing in them, and its scales are within 0.2 of "on" on every petal.
  - **Dominant emotion** (the first name `mood.named` gives):
    - on differs from off on 73.9% of turns;
    - on differs from the idle control on 6.7% of turns: the outcomes' own effect;
    - turn to turn, it changes on 4.0% of turns off, 15.8% idle and 17.7% on.
    - Off is mostly anger (7,102) and annoyance (3,339). On adds calm (1,366) and pensiveness (315), and has more
      anger than idle (914 against 555).
  - **Salience against refusals, top ten** (0049's signature at the fine grain, one key per relation chain; 0126's
    form keys were killed):
    - overlap 3 of 10;
    - salience leads with `located in time zone`, `place of death` and `official language`;
    - refusals lead with the no-plan key (4,032), then `author` (82);
    - by the striatum's question shape: overlap 6 of 10.
    - Salience gathers where something certified before, as designed: a refusal is a surprise only where the
      striatum had come to expect an answer.
- **Not verified here:**
  - **Off, byte for byte, on 0104's development turns through the served brain.** That needs the 450M on the card,
    which is Code A's queue tonight. The off path is one `if outcomes.on()` in `_turn`, and the off test pins it.
  - **0049's loop** (`validation/selfimprove/loop.py`) reads no chemistry, so its ledger entries still carry no mood.
    The ledger and the gap finder take them when a host's turns fill it; the replay fills it that way.
- **Found on the way:**
  - **In this ODE a surprise refusal reads as anger, not surprise.** Novelty lifts DA and NE, and with serotonin low
    the Lövheim cube puts that near anger. Against the idle control, the surprise petal falls a little (-2.26 ->
    -2.39) while anger rises (2.46 -> 2.53; named on 914 turns against 555). The order's "huh, I thought I knew
    that" shows up as annoyance in the scales.
  - **The valence invariant is weak as worded.** The ODE's `valence` attribute is the input valence minus pain, and
    no outcome frame carries a valence input. So refused <= certified holds by construction (both are minus the
    lingering pain), and wrong < refused holds because wrong carries pain 1.0. Read on the hormones instead
    (Hartmann's weight, DA/(DA+C)), wrong < refused holds on every turn, but refused <= certified breaks on 6 of
    10,568: a refusal's novelty lifts dopamine more than an expected success's small reward. Reported, not gated.
- **Questions:**
  - Is "surprise as novelty" meant to read as annoyance? If the surprise petal should rise, it would need a
    different input (Cowork's and Nick's call; nothing changed here).
  - Should the turn's expectation persist across sessions? Today it is fresh in each process, unlike the sleep
    cycle's `striatum.json`.
