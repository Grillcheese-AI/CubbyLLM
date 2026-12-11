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
- **Commits:** on `agent-b`:
  - `7cec3e2`: the first build; a surprise entered as novelty.
  - This one (`[0127] ...`): the surprise as curiosity, on Nick's word, 2026-12-11. In his words: "a surprise should
    not be anger but excitement", then "surprise should push the model dopamine and make it want to fulfill the
    curiosity".
  - Master is merged.
- **Files:**
  - `cubbyllm/affect/outcomes.py` (new, WIRED): `on()` reads `CB_MOOD_OUTCOMES`.
    - `frame` and `feel`: the outcome frame and the record it leaves (outcome, delta, surprise, curiosity, the
      eight scales).
    - `verdict`: from a turn's record. Certified when the VM's answer was spoken; refused when a `task` or `math` turn
      was not; no verdict on any other turn.
    - `after_turn`: the host's hook.
    - `audit`: "wrong" comes only from an audit.
    - The turn's expectation is the host's own `Striatum`, keyed by the proposer that answered (the turn's kind when
      the task names none) and the question's shape. It is kept apart from the ask loop's striatum (0083), so no try
      is rewarded twice.
  - `cubbyllm/affect/neurochem_update.py` and `neurochem.py`: the ODE's one new input, `curiosity`, which is not a
    new hormone.
    - It lingers as pain does (`CURIOSITY_DECAY` 0.05 a frame).
    - It drives dopamine (`CURIOSITY_DA` 0.8), serotonin (`CURIOSITY_5HT` 0.6) and a little noradrenaline
      (`CURIOSITY_NE` 0.15). Lövheim's interest/excitement corner is all three high.
    - A reward meets it: `curiosity *= 1 - reward`.
    - Every other caller passes 0. On 60 random trajectories of 300 frames, against the code before it, every
      state matched bit for bit, and the quiescent state is unchanged.
  - `cubbyllm/brain.py`: `_turn` calls `outcomes.after_turn` when the flag is on. The call sits after the leak guard,
    so the verdict reads the final reply. 3 lines; the file is 272.
  - `cubbyllm/selfimprove/ledger.py`: `Entry` gains optional `mood` and `surprise` fields, and `Ledger.add` takes
    them. `Ledger.salience()` sums each signature's refusal surprise.
  - `cubbyllm/selfimprove/gaps.py`: `GapFinder.candidates` orders by salience, then by name, when the flag is on;
    off, by name.
  - `validation/exp_0127_replay.py`: the replay below.
  - `tests/affect/test_outcomes_0127.py`: 12 tests.
- **Tests:** `tests/affect/test_outcomes_0127.py`, 12 passed. It pins:
  - the frames;
  - the invariants from 40 driven states at 6 expectations;
  - a surprise is excitement: on the pain-free driven states it raises dopamine, serotonin and anticipation and
    never raises anger, against the same frames empty;
  - the want lingers and fades, and a full reward meets it;
  - the record;
  - `after_turn`: a chat turn gets no frame, the second certified answer is a smaller hit, a refusal after
    certifying is surprising, and an audit hurts;
  - the ledger's salience and the gap order, off and on;
  - a real `CubbyBrain` chat turn, off (no `mood` key) and on (the same record plus `mood.scales`).
  - With them, `tests/affect`, `snn`, `eye`, `speech`, `brain`, the selfimprove tests and the guards: 716 passed,
    10 skipped.
- **Measured:**
  - **The data:** 0054's arm-C records in their order (`run_0054`'s `c_simpleqa`, `c_nq`, `c_webq` and `c_aa`):
    10,568 turns, 71 certified, 5 wrong and 10,492 refused.
    - Wrong: an unmatched answer the 2026-11-10 read called wrong (2 NQ, 3 WebQuestions).
    - The 4 unmatched answers the read never saw count as certified.
  - **Each turn:** sensed as served (`ChatState.nudge`), then given its outcome frame (a fresh striatum).
  - **Two runs:**
    - the turns sensed as the plain host senses them
      (`validation/logs/mood_outcomes_replay_0127_2026-12-11.json`);
    - with 0079's `CB_MOOD_REGULATION=1`, as `--casual-chat` serves
      (`mood_outcomes_replay_0127_regulated_2026-12-11.json`).
  - **The idle control:** the same two frames with nothing in them, to read the outcomes apart from the time their
    frames take.
  - **Off:** checked here only through the off test. The served replies on 0104's development turns were not
    replayed (below).
  - **Invariants, on every turn, all three outcomes from the same state, both runs:**
    - a refusal raised pain or threat: 0;
    - the ODE's valence after wrong < after refused <= after certified: broken 0 times.
    - **Kill: not reached.**
  - **A surprise is excitement now.** On the refusals that surprised (405 turns; mean surprise 0.10), against the idle
    control:
    - **Plain host:**
      - all 405: dopamine +0.066, serotonin +0.045, noradrenaline +0.018; anticipation +1.14, joy +0.91,
        anger -0.03;
      - the 45 with surprise >= 0.3: dopamine +0.16; anticipation +2.44, joy +1.91, anger +0.04.
    - **Regulated:**
      - all 405: anticipation +0.80, anger -0.19;
      - the 45: anticipation +1.98, anger -0.36, and "interest" is the name on 28 of them (the idle control:
        calm 22, annoyance 19).
    - **The first build (novelty):** on the same turns it gave anger +0.41 and anticipation -0.16. That was
      `7cec3e2`, measured in scratch.
  - **The eight scales, mean (sd), plain host:**

    | | joy | trust | fear | surprise | sadness | disgust | anger | anticipation |
    |---|---|---|---|---|---|---|---|---|
    | off | -3.97 (1.48) | -1.33 (0.90) | 0.00 (0.08) | -3.28 (1.04) | 0.05 (0.29) | -4.94 (1.59) | 3.93 (1.16) | -2.21 (1.01) |
    | idle | -2.49 (1.07) | -0.83 (0.47) | 0.01 (0.11) | -2.26 (0.97) | 0.22 (0.44) | -3.07 (1.21) | 2.46 (0.86) | -1.66 (0.81) |
    | on | -2.26 (1.30) | -0.66 (0.71) | 0.01 (0.14) | -2.21 (1.04) | 0.06 (0.66) | -3.05 (1.27) | 2.40 (0.98) | -1.36 (1.21) |

    The regulated run's numbers are in its log.
  - **Dominant emotion** (the first name `mood.named` gives):
    - plain host: on differs from off on 77.5% of turns and from idle on 9.2%;
    - regulated: 66.5% and 13.7%;
    - turn to turn, plain host: 4.0% off, 15.8% idle, 17.3% on.
    - "interest" is named on 226 turns on, 0 idle (regulated: 448 and 0).
  - **Salience against refusals, top ten** (0049's signature at the fine grain, one key per relation chain; 0126's
    form keys were killed):
    - overlap 3 of 10;
    - salience leads with `located in time zone`, `place of death` and `official language`;
    - refusals lead with the no-plan key (4,032), then `author` (82);
    - by the striatum's question shape: overlap 6 of 10.
    - Salience gathers where something certified before: a refusal is a surprise only where the striatum had come to
      expect an answer.
- **Not verified here:**
  - **Off, byte for byte, on 0104's development turns through the served brain.** That needs the 450M on the card.
    The off path is one `if outcomes.on()` in `_turn`, and with curiosity 0 the ODE matched the code before it bit
    for bit.
  - **0049's loop** (`validation/selfimprove/loop.py`) reads no chemistry, so its entries still carry no mood. The
    ledger and the gap finder take them when a host's turns fill it, as the replay does.
- **Found on the way:**
  - **The order's own frame, novelty, read as anger.** Novelty lifts noradrenaline as much as dopamine. With
    serotonin below its centre, which is where factual turns leave it, that is Lövheim's anger corner.
    - Nick's answer: excitement, and dopamine.
    - Even a pure dopamine push read as anger there. Excitement needs serotonin too, hence curiosity's serotonin
      term.
    - The order said "only the inputs `update` already has". Curiosity is one new input, on Nick's word; it is not
      a new hormone.
  - **After an audited wrong answer a surprise still reads as anger.** Pain pins serotonin at its floor (0.10), and
    there the dopamine push lands on the anger corner. On 200 driven states, anger rose on 122 with pain in the state
    and on 0 of the pain-free ones. Wrong answers are rare (5 in the replay), and the test pins the pain-free claim
    only.
  - **The valence invariant is weak as worded.** The ODE's `valence` is the input valence minus pain, and no frame
    carries a valence input. So refused <= certified holds by construction, and wrong < refused holds through
    pain 1.0. Read on the hormones instead (Hartmann's weight, DA/(DA+C)), refused <= certified breaks on 16 of
    10,568 turns (15 regulated), as it should now: a surprise pushes dopamine past an expected success's small
    reward. Reported, not gated.
- **Questions:**
  - Should a surprise after pain also read as excitement, for instance with curiosity easing pain's hold on
    serotonin? That is Nick's call. Today it reads as anger there.
  - Should the turn's expectation persist across sessions? Today it is fresh in each process, unlike the sleep
    cycle's `striatum.json`.
  - The gains (DA 0.8, 5-HT 0.6, NE 0.15, decay 0.05) were set on the driven states and checked on this replay. It is
    a report, not a held-out gate.
