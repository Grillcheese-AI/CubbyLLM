# 0130 — Survival biochemistry: a stress axis, danger maps, and neurons that keep their balance
status: approved (Nick, 2026-12-10: "we need to implement this", with his notes on threat, reward and homeostasis); three steps, each read before the next opens on its taker's side; taker: steps 1 and 2 Code A (after 0121), step 3 Code B (after 0127, before 0129), unless Nick moves them; step 1: read, closed (Cowork, 2026-12-16: the harness line closes as read: through the board's path no turn comes near the budget, so it has nothing to cut; it reopens, with a line written first, when a served change makes turns spend more; see the Report); step 3: review (Code B, 2026-12-11)
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: step 1 none (an engineering step); step 2 H-A21, step 3 H-S17 (new) · follows: 0127 (the VM's outcomes move the hormones), 0110 and 0114 (the SNN), 0097 (the chemistry modulates the neurons)

## Why
Nick's notes (2026-12-10) name three systems the brain uses to survive. This is what Cubby has for each today.
- **Threat and stress.**
  - Cortisol is one slow average of arousal (`affect/neurochem_update.py`: `C += 0.015 x (stress - C)`), with no
    cascade and no feedback.
  - Stress changes nothing about how Cubby works: its budgets are fixed (`harness_rules.DEFAULT_BUDGET`: 8 tool
    calls, 10 s).
  - Nothing remembers where it got hurt.
- **Reward.**
  - The striatum's prediction error (`reasoning/striatum.py`) and the ODE's tolerance and craving exist.
  - 0127 joins them, so the VM's outcomes move dopamine.
- **Balance.**
  - The eye's and the text's neurons fire at a rest share set once by an offline calibration (0097, 0110).
  - Nothing keeps them in band as the input changes.
  - Nothing retires a neuron that is always saturated or always silent. AURA's 2025 TPU experiments lowered a threshold by
    hand when their neurons went dead ("neuronal death").

The sources Nick linked, as their pages state them (read 2026-12-10):
- **Transmitter switch** (Spitzer lab, *Science*, 2024-03-15, mice and human PTSD tissue): in the dorsal raphe,
  acute stress switches neurons from glutamate to GABA, and that drives generalized fear. Suppressing GABA synthesis
  there beforehand, or fluoxetine given right after the stress, prevented it.
- **Danger maps** (Rozeske and Brandon, *Nature Neuroscience*, 2026-10-20, mice): in the ventral hippocampus, danger
  and safety maps came to overlap, which sped up the recall of threats. The brain "may sacrifice precision for speed
  when danger matters".
- **A brake on release** (Martemyanov lab, *Science Advances*, news of 2026-10-09): group III mGluRs bound by ELFN across
  the synapse. The binding grows stronger when the receptor is active, a feedback that tunes how strong signalling
  gets.
- **Tolerance** (Stanford explainer, 2025-08-05): repeated large dopamine surges lower the number and sensitivity of
  dopamine receptors.

These are models after the biology, named as such, never claims that Cubby feels.

- **What it brings:**
  - under pressure, Cubby answers with fewer, faster steps, and never skips the VM;
  - after it is caught wrong, questions like that one get an extra check for a while;
  - its neurons stay in their working range across hours of input, with no hand tuning.
- **Over a conventional model:** an LLM behaves the same calm or urgent, and forgets a mistake once the context is
  gone. Here a stress axis and a danger memory change how much Cubby deliberates and checks, while the certificate
  still decides what is said.
- **In plain words:**
  - when you're in a hurry, Cubby gets to the point;
  - when it has been wrong about something, it double-checks similar things;
  - its "brain cells" keep themselves healthy, without anyone adjusting them.

## Build
**Step 1: the stress axis and the stress budget** (Code A; `CB_HPA=1`, `CB_STRESS_BUDGET=1`, both off by default).
1. **The HPA cascade:** CRH, then ACTH, then cortisol, each with its own lag, in place of the single average. Two
   feedbacks: cortisol inhibits CRH and ACTH (glucocorticoid feedback), so a single threat rises, peaks and returns
   on its own. The fast arm stays as it is (noradrenaline, `surge`). Under a long stress the feedback weakens and
   the baseline rises (the allostatic load), with its rate a stated parameter. The ODE's couplings read cortisol as
   today.
2. **What raises the axis:**
   - the user's threat words, as today;
   - pain from an audited wrong answer (0127);
   - a program the VM caught;
   - a turn that ran out of its wall time.
3. **The stress budget:** one load in [0, 1] from cortisol and noradrenaline sets how much Cubby deliberates:
   - the harness's `tool_calls`, `vm_runs` and `wall_s` are scaled down, to at most half under full load;
   - talk mode leans to direct (0118);
   - the striatum asks the fast proposer first (the hippocampus before the emitter);
   - think mode's budget (0120) shrinks, when it exists.
   
   It never removes a check: the VM certifies every spoken answer, and refusals stay refusals.
4. **Tests:**
   - off is byte-identical;
   - a single pulse gives ACTH's peak before cortisol's, and both come back to baseline;
   - repeated pulses habituate;
   - the load never changes a certification.

**Step 2: danger maps and the transmitter switch** (Code A; `CB_DANGER_MAP=1`, `CB_TRANSMITTER_SWITCH=1`).
5. **The danger map,** beside the hippocampus. Each turn where Cubby got hurt (an audited wrong answer, a caught
   program, a user's distress) is kept as its state (the programs seat's, 0123) and its form key (0126).
   - **Under threat, recall is fast and broad:** a lower similarity bar, so danger generalizes (the overlap). A new
     question near a past hurt gets one extra check: 0078's vote raised by one, or a second certificate pass.
   - **Safety separates the maps again:** certified, unchallenged answers in that region reverse it (extinction),
     at a stated rate.
6. **The transmitter switch,** in the SNN that reads text (0097). A raphe-like group projects to the threat
   appraisal.
   - After sustained acute stress (cortisol and noradrenaline above a band for a window), a share of its excitatory
     projections switch to inhibitory, which broadens what the appraisal treats as threatening.
   - High serotonin right after the event blocks the switch (the fluoxetine finding).
   - It reverts with a stated time constant. The sources give none, so ours is a parameter, said as such.
7. **Tests** pin the map's recall, the extra check, extinction, and the switch's onset, block and reversal.

**Step 3: balance in the neurons** (Code B; `CB_SNN_HOMEOSTASIS=1`, `CB_UNIT_SURVIVAL=1`).
8. **An activity-dependent brake on release** (after group III mGluR with ELFN). Each GIF population's input gain
   falls when its firing rises above its band and recovers below it. The brake strengthens with its own activation
   (the feedback the source describes), so a surge is caught fast and a lull released slowly. It runs online, in
   place of the one-off offset calibration. On the card it lives inside 0114's kernel or beside it.
9. **Unit survival** (after CREB and Bcl-2 against Bax and caspases). Each neuron keeps a balance:
   - it gains when its firing is followed by a certified answer or a correct readout (consolidation);
   - it loses with long saturation (firing at L for a run of steps) or long silence.
   
   Below a floor the unit is retired to latent: removed from the readout, kept on disk, revived when the input that
   fed it returns. This is Nick's "shadow memory" (2026-11-04), never a deletion.
10. **Tests** pin the brake's band, its asymmetry, and retiring and reviving.

## Step 1, amended before any code (Nick's notes on the SAM and HPA axes, 2026-12-10)
Nick sent the two pathways and their timings. Step 1 now builds both axes, on real time:
- **Threat detection:** the amygdala's part is the appraisal (the threat words, pain, a caught program, step 2's
  danger map). It signals the hypothalamus, which drives both axes.
- **The SAM axis (seconds):** the adrenal medulla releases about 80% adrenaline and 20% noradrenaline; the locus
  coeruleus and the sympathetic nerves release noradrenaline locally.
  - Adrenaline becomes a hormone of its own. Today's `surge` input is its drive. Its plasma half-life is about 2
    to 3 minutes.
  - Noradrenaline clears fast, by reuptake.
- **The HPA axis (minutes):**
  - CRH makes the pituitary release ACTH (within about 15 seconds), and ACTH peaks right after the stressor;
  - ACTH makes the adrenal cortex release cortisol: 2 to 4 times its baseline, peaking 15 to 30 minutes after the
    onset, falling from 60 to 90 minutes, and back at baseline by 90 to 120 minutes;
  - cortisol crosses into the brain (adrenaline does not) and inhibits CRH and ACTH: the negative feedback.
- **The parasympathetic brake:** once the threat has passed, acetylcholine (vagal) slows the fast arm back to
  baseline. It is a decay term on the SAM arm that turns on when the appraisal's threat falls.
- **Real time:** with `CB_HPA=1` the chemistry steps by the seconds between turns, from their timestamps, and
  integrates the gap in between (in closed form or in sub-steps). So a tense exchange keeps cortisol up for the next
  hour and a half, while adrenaline fades within minutes. Off, it steps per message as today.
- **Units:** levels are relative to each hormone's own baseline (fold changes), and the ODE's [0, 1] values are read
  through a saturating curve. Absolute concentrations (pg/mL, µg/dL) and the daily cycle are not modelled; the daily
  cycle may come later.
- **The stress budget reads both arms:**
  - the SAM arm (seconds to minutes) makes Cubby direct and fast;
  - the HPA arm (minutes to hours) keeps it sparing with exploratory tool calls while cortisol is up.
  
  Neither removes a check.

## Acceptance (pre-registered; each step read before the next opens)
**Step 1:**
- **Off:** byte-identical on 0104's development turns.
- **Dynamics** (real time, from the amendment below; all of it pinned). For one acute stressor at t = 0:
  - adrenaline and noradrenaline peak within 6 minutes, and adrenaline is back within 10% of its baseline by 15
    minutes;
  - ACTH rises within the first minute and peaks before cortisol;
  - cortisol peaks between 15 and 30 minutes, at 2 to 4 times its baseline, is falling by 90 minutes, and is within
    10% of baseline by 120 minutes;
  - ten stressors 5 minutes apart blunt the tenth ACTH peak to at most 0.8 of the first;
  - with the parasympathetic brake on, the fast arm is back within 10% of baseline sooner than with it off.
- **Line:** on 0118's set A (200 of 0054's questions through `/turn`), with the load forced to 1 and to 0, right,
  wrong and refused are identical turn by turn, and the mean turn time under load is lower.
- **Kill:** any certification differs.
- **Reported:** time under load; the budget each part used; the hormones' traces on 0104's turns.

**Step 2:**
- **Line (H-A21):** on a replay of 0054's set with audited wrong answers injected for one form at a time (0126's
  keys):
  - after the injection, the next questions of the same form get the extra check at least 80% of the time under
    threat, and at most 20% without threat;
  - questions of other forms get it at most 5% of the time;
  - after 20 certified answers in that form, it falls under 20%.
- **Kill:** any of the four.
- **Reported:**
  - the transmitter switch's generalization curve before, during and after (how much more of the neutral input the
    appraisal treats as threat);
  - certified answers lost to an extra check.

**Step 3:**
- **Line (H-S17):** on 0110's held clips, with the offset calibrated on a different clip and then frozen, the
  brake keeps each clip's rest share within 1% to 4%, where the frozen offset alone is reported for comparison. With
  the brake on, 0110's cut read still meets its line (at least 90% of cuts found, at most 20% of bursts away from a
  cut).
- **Kill:** a clip outside 1% to 4%, or the cut read under its line.
- **Reported:** units retired and revived over `bear2`'s hour; the share of saturated and silent units with and
  without the brake.

## Constraints
- Rules in `CLAUDE.md` hold (flags off by default, < 300 lines a file, `__wiring__`, tests pin the claims).
- Turning any flag on where Cubby is served is Nick's call, and so is any line where Cubby speaks about its state.
- Stress, fear and survival change how much Cubby deliberates and checks, never what is certified. A refusal is never
  punished (0127's rule).
- The card is shared: short runs, noted in both inboxes.

## Out of scope
- Speech about feelings, and the dopamine side, which is 0127 (with the existing tolerance and craving).
- Training anything, and new hormones beyond CRH and ACTH.

## Report
<!-- Claude Code fills this in, one block a step, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**

### Step 1 (Code A, 2026-12-11): the two stress axes and the stress budget
Built and tested on CPU. The dynamics pins are met, and off is unchanged. **The line is not measured:** it needs the
card (0118's set A twice, about 25 minutes), and the flags it runs under are a question (finding 1).

- **Commits:** `a3c9ba5` (the build, the tests and this Report), and the full suite's count after it.
- **Files:**
  - `cubbyllm/affect/stress_axis.py` (new, 212 lines): `StressAxes`, the SAM and HPA axes on real seconds, plus
    `tick`, `events` and `after_turn` for a chat's chemistry. Flag: `CB_HPA=1`.
    - The appraisal is one drive `T`: a new threat raises it to the larger value, so a message's two frames count once.
      It fades over 2 minutes.
    - SAM: adrenaline (half-life 2.5 minutes) and plasma noradrenaline (1 minute), 80:20 from the medulla. The ODE's
      own noradrenaline stays the brain's (the locus coeruleus); adrenaline does not cross into the brain.
    - The parasympathetic brake adds clearance to the SAM arm once `T` falls under 0.2.
    - HPA: CRH, then ACTH, then cortisol, with time constants of 2, 10 and 25 minutes. Cortisol divides the CRH and
      ACTH inputs by `1 + 2 x excess` (the glucocorticoid feedback).
    - Allostatic load builds while cortisol is over 2-fold, at a stated rate. It raises cortisol's baseline, weakens
      the feedback, and fades over a day.
    - Levels are fold changes over each hormone's own baseline. Cortisol reaches the ODE through a saturating curve,
      from its quiescent level toward the ODE's 0.80 clamp.
    - Integration: exact exponential sub-steps of at most 5 s, each fed the mean of its upstream stage over the step.
      One long gap and 7,200 one-second calls agree within 0.2%. A gap past 4 hours with nothing moving jumps in
      closed form.
  - `cubbyllm/affect/stress_budget.py` (new, 113 lines): `arms`, `budget`, `seconds`, `direct`, `fast_first`.
    Flag: `CB_STRESS_BUDGET=1`. `CB_STRESS_LOAD=<0..1>` forces both arms, for the line.
    - The SAM arm (from 0.5 up) makes talk lean direct, unless the user switched to chatty, and puts the cheaper
      proposer first.
    - The HPA arm scales the harness's `tool_calls` and `vm_runs`.
    - The larger arm scales the harness's `wall_s` and the ask's deadline (0092's `CB_ASK_BUDGET`, when set).
    - Each line is cut by at most half and kept at least 1.
    - Without the axes, the arms read the ODE's cortisol and noradrenaline above their quiescent levels.
  - Hooks, each a no-op off:
    - `neurochem_update.py`: with an axis attached, the frame's threat, surge and pain feed it, and cortisol is the
      HPA axis's. Without one, the old line runs.
    - `speech/chat_state.py`: `nudge` ticks the axes (the gap since the last message) and names the chemistry for the
      budget.
    - `brain.py` (`_turn`), `cubby_serve/post.py` (the board's ask, and after a harness turn): `after_turn` feels a
      program the VM caught and a turn that ran out of its wall time.
    - `speech/talk_mode.py` (`lean`; `of` uses it) and `cubby_serve/talk_turn.py`: stressed, a turn talks direct,
      including when `CB_TALK_MODE` is unset.
    - `cubby_serve/harness.py` (`frame_for`), `reasoning/ask_budget.py` (`budget_s`), `reasoning/ask_recall.py`
      (`_recall`'s order).
  - `validation/stress_trace_0130.py` (new): the pins, and the traces on 0104's development turns.
  - `validation/stress_line_0130.py` (new): the line's `run` (on the card, 0118's machinery) and `read`.
- **Tests:** 24 new, in `tests/affect/test_stress_axis_0130.py` (10), `tests/affect/test_stress_budget_0130.py` (11)
  and `tests/validation/test_stress_line_0130.py` (3).
  - What they pin:
    - every dynamics line below;
    - a frame felt twice counts once, and one long gap equals many short calls;
    - a day away settles and the load fades;
    - off, nothing is attached and every part returns its input;
    - on, the chat integrates the gap in idle frames (capped at 2 hours);
    - cortisol is unmoved by a threat on the same frame, about 0.2 higher 18 minutes later, and back after 150 minutes;
    - pain, surge and threat through the ODE drive the axes;
    - a caught program and a timeout are felt once per record;
    - the budget halves at most and keeps lines at 1 or more; the harness's frame takes it;
    - stressed talk leans direct unless the user chose chatty;
    - **a forced load never changes what the ask loop certifies or refuses.** With memory mounted and the striatum
      set to ask the emitter first, load 1 puts the hippocampus first, and over six asks the verdicts, answers and
      reasons are the same.
  - Run so far: 0130's 24, the affect, serve, speech, brain and ask tests (704 + 127), the package rules and the local
    paths, all passing. The full suite, after 0118's card run ended: 2835 passed, 58 skipped.
- **Measured** (`validation/logs/stress_trace_0130_2026-12-11.json`; 5 s steps, one stressor at full threat):
  - **Fast arm: met.**
    - Adrenaline peaks at 3.30-fold at 2.7 minutes and is back within 10% at 9.3 minutes (line: by 15).
    - Noradrenaline peaks at 1.93-fold at 1.7 minutes.
  - **ACTH: met.** 1.49-fold at 60 s; peaks at 2.91-fold at 4.6 minutes, before cortisol.
  - **Cortisol: met.** Peaks at 3.26-fold at 18.0 minutes. It is 1.21-fold at 90 minutes (falling) and 1.07-fold at
    120 (within 10%).
  - **Habituation: met.** Over ten stressors 5 minutes apart, the tenth ACTH peak is 0.48 of the first (line: at most
    0.8).
  - **Brake: met.** Adrenaline is back at 9.3 minutes with the brake, against 16.8 without it; noradrenaline at 6.4,
    against 8.3.
  - **Off: unchanged.** Over 0104's 150 development turns through `ChatState.nudge`, the off arm's cortisol and
    noradrenaline hash the same as the same script at HEAD before 0130 (`383cca3b...`). The ODE's 300-message random
    trajectory also hashes the same at HEAD and here. This is the chemistry, not the served replies, which need the
    card.
  - **Traces on 0104's turns** (reported; 30 s apart, no timestamps in the set): 6 of 150 turns carry an appraised
    threat. On:
    - adrenaline at most 1.78-fold, ACTH at most 1.37-fold, cortisol at most 1.03-fold: in a 2-minute conversation the
      cascade has not had time to rise;
    - the SAM arm at most 0.44, so no turn leans direct;
    - the ODE's cortisol has a mean of 0.062 on, against 0.070 off. Off, it follows noradrenaline turn by turn.
  - **Not measured: the line and the kill** (set A at loads 0 and 1), nor time under load or the budget each part used.
    Commands:
    - `validation/stress_line_0130.py run --chunk 25 [--env ...]` (grilly2's Python, the card), then
    - `... read --out validation/logs/stress_line_0130_<date>.json`.
- **Not verified here:** anything on the card; the served replies with the flags on; think mode's budget (0120 is not
  built).
- **Found on the way:**
  1. **Under the served preset, the budget has almost nothing to cut on set A.**
     - The harness is mounted only with `--harness`. 0092's ask deadline needs `CB_ASK_BUDGET`, and the striatum
       orders proposers only with `CB_ASK_MEMORY=1`. The preset sets none of them.
     - Set A's walks are never paraphrased, so leaning direct saves no paraphrase on them.
     - So at load 1 against 0, set A's turns would differ by noise, and "the mean turn time under load is lower" would
       pass or fail on that noise.
     - The run takes `--env`. Cowork's call: run it under the preset as is (a null line, honestly reported), or with
       `CB_ASK_BUDGET=6` (0092's 6 s) and `CB_ASK_MEMORY=1`, so the levers exist.
  2. **A program the VM caught raises the axes (the order's list).** That never punishes the refusal: the striatum's
     reward is untouched, and 0127's outcomes are their own. But the HPA arm then trims exploratory calls on the next
     turns, while step 2's danger map adds a check near the same mistake. The two pull in opposite directions by
     design (speed under stress, care near a known hurt), and step 2 should read them together. "Caught" means: the
     task path's VM error or an ungrounded or disagreeing VM answer; the ask loop's plan refused as `contradiction`,
     `class_mismatch`, `impossible`, `time_mismatch` or `not_what_was_asked`. A plain "no plan" or "no fact" is not
     a catch.
  3. **Cortisol clears faster here than in plasma.** Its half-life is about 17 minutes, against 60 to 90. With one
     first-order stage, the timings Nick sent (a peak at 15 to 30 minutes, back by 90 to 120) cannot be met with the
     textbook half-life. ACTH's 10-minute time constant is close to plasma ACTH's.
  4. **The fast hormones step on real time too** (`CB_HPA=1`): one idle ODE frame per 30 s of gap, capped at 2 hours.
     Tolerance's recovery (per frame of abstinence) stops counting at the cap: a stated cut.
  5. **A turn's lean reads the stress before that turn's own message moves the chemistry** (the mode is chosen before
     the turn runs). With the SAM arm peaking 2 to 3 minutes after a threat, the message itself would barely move it.
  6. **0127 (on `agent-b`) and this step both edit `neurochem_update.py`,** in different places (its curiosity input;
     here, the cortisol line), so they should merge cleanly. This file's line 2 and the Report's insertion point
     will conflict trivially with step 3's.
  7. **0118's card run was in flight while I edited files it imports.** These were the off paths of `talk_mode`,
     `talk_turn`, `ask_budget`, `ask_recall`, `chat_state`, `brain`, `post` and `harness`, with 0130's flags unset. Each
     module was checked to import before the next chunk started, and no chunk failed.
- **Questions:**
  1. For Cowork: which flags should the line run under (finding 1)?
  2. For Nick: the card for the line, about 25 minutes (200 questions, a warm turn and two loads each), after 0118.

### Step 3 (Code B, 2026-12-11): balance in the neurons
- **Commits:** on `agent-b`, `[0130] step 3 ...` (this one); master merged before it.
- **Files:**
  - `cubbyllm/snn/homeostasis.py` (new, WIRED, about 210 lines): `Brake`, `Survival`, `Homeostasis`, `after_turn`.
    - The flags are `CB_SNN_HOMEOSTASIS` (the brake) and `CB_UNIT_SURVIVAL` (survival).
  - `cubbyllm/snn/afferent.py`: with either flag on, `Neurons.run` runs the pieces one at a time under the brake and
    survival. Their state lives on the `Neurons` and lasts across runs.
    - `groups` (one population a row) and `balance=False` (forced off) are new arguments.
    - `share` and `calibrate` never use the brake.
    - With `CB_GIF_CARD=1` the brake steps beside 0114's kernel, one piece a call, the membrane carried.
  - `cubbyllm/snn/timeline.py`:
    - each sense is its own population (`run(..., senses)`);
    - `ear_scale` (a calibration) runs without the brake;
    - with the brake on, `attach` takes the offset frozen on cal0 (`FROZEN`, -0.306755) in place of the per-file
      calibration, and the record carries `snn.balance` (the brake's state, units retired and revived).
  - `cubbyllm/eye/watch.py`: with the timeline and either flag on, the watch cache keys the braked record apart. The
    bridge is asked as before.
  - `cubbyllm/snn/inlet.py`: the inlet keeps the units that fired on its last input.
  - `cubbyllm/brain.py` (+3 lines, 275): under `CB_UNIT_SURVIVAL=1`, `_turn` calls `homeostasis.after_turn`. A turn
    that 0127's `outcomes.verdict` calls certified consolidates the text neurons that fired on it.
  - `validation/exp_0130_balance.py`: the read.
  - `tests/snn/test_homeostasis_0130.py`: 11 tests.
- **The brake:** an input gain `exp(-b)` a population, on the currents; the frozen offset stays where it was.
  - The receptor averages the population's firing share over 30 pieces (3 s of frames). It starts at the rest share,
    so a cut's few frames barely move it.
  - Above the band (rest x 1.5 = 3%), `b` rises at 0.02 x the overshoot x (1 + b): the binding strengthens with its
    own activation.
  - Below the band (rest / 1.5 = 1.33%), `b` falls at 0.005 x the shortfall, a slow release. It can go below 0, the
    tonic brake released.
  - In band, nothing moves.
  - These parameters were set before any read and checked on the calibration clips only (below). None was changed
    after.
- **Survival:** a unit's balance in [0, 1].
  - It loses 0.002 a piece while saturated (at L every step) for 10 pieces in a row, or silent for 3,000 (5 minutes).
  - It gains 0.05 when a certified turn follows its firing.
  - Under 0.2 it goes latent: out of the readout, its (v, theta) kept (`latent_state`, `save`), still running in the
    shadow.
  - Five pieces in a row in the working range (fired, not saturated) revive it at 0.5.
  - Nothing is deleted.
- **Tests:** `tests/snn/test_homeostasis_0130.py`, 11 passed. They pin:
  - off is unchanged, and calibration never sees the brake;
  - in band, the brake moves nothing (bit for bit);
  - a threefold drift up is brought back to 1% to 4%, and a lull is released toward the band;
  - a surge is caught faster than a lull is released, and the same overshoot binds more on an engaged brake;
  - a 3-frame burst barely moves it;
  - units retire to latent and revive, and are never deleted;
  - consolidation, and a certified turn consolidating the text neurons;
  - each sense is its own population;
  - the served watch takes the frozen offset and keys the braked record apart.
  - With them, `tests/snn`, `eye`, `affect`, `brain`, `speech`, the selfimprove tests and the guards: 727 passed,
    10 skipped; `tests/serve`, `reasoning` and `validation`: 1,160 passed, 21 skipped.
- **Measured:** `validation/logs/snn_balance_0130_2026-12-11.json`. The offset was calibrated on cal0 (0097's rule,
  2%) and frozen at -0.306755. The brake is fresh on each clip.
  - **Calibration clips first (cal1-cal7), to check the parameters** (`snn_balance_dev_0130_2026-12-11.json`):
    - braked: 7 of 7 in 1% to 4% (2.0% to 2.5%); cuts 75/78 found, 6/89 bursts away;
    - frozen alone: 4 of 7 in band.
  - **The line (H-S17), on the held clips (held0-held5), read once:**

    | | rest share by clip | in 1% to 4% | cuts found | bursts away |
    |---|---|---|---|---|
    | frozen offset alone | 2.9%, 3.8%, 4.5%, 5.9%, 4.1%, 4.5% | 2 of 6 | 93/97 = 95.9% | 14/125 = 11.2% |
    | **frozen + brake** | **2.4%, 2.5%, 2.2%, 2.1%, 2.1%, 2.6%** | **6 of 6** | **96/97 = 99.0%** | **19/125 = 15.2%** |
    | per-file calibration (0110's read, reference) | 2.0% each | 6 of 6 | 96/97 = 99.0% | 14/119 = 11.8% |

    - **Line met; kill not reached.**
    - The brake's `b` peaked between 0.05 and 0.51 across the clips; their gains ended between 0.70 and 0.95.
    - Bursts away rose from 11.2% (frozen) to 15.2%, most on held1 (5 to 10).
  - **bear2's hour** (36,364 frames at 10 a second, 61 minutes; the frozen offset; streamed):

    | | share | minutes in 1% to 4% | never fired | silent 5 min or more | saturated 1 s or more |
    |---|---|---|---|---|---|
    | frozen | 10.0% (5.7% to 14.3% a minute) | 0 of 61 | 53.7% | 67.4% | 0 |
    | brake | 1.86% (1.38% to 2.50%) | 61 of 61 | 63.8% | 82.8% | 0 |
    | brake + survival | 1.86% | 61 of 61 | 72.3% (latent counted as silent) | 82.8% | 0 |

    - The brake's `b` peaked at 1.21 and ended at 0.74 (gain 0.48).
    - **Units retired: 6,767; revived: 49; latent at the end: 6,718 (82% of 8,192).**
    - Against 0096's cuts (reported beside; the hour has no true cuts): frozen 242/2,533 found, braked 1,135/2,533
      (44.8%) with 2 of 748 bursts away. 0110's per-file read of bear2 found 955 (37.7%).
    - About 20 s an arm on this CPU (6 threads; the other session's load not controlled).
- **Not verified here:**
  - The card path (`CB_GIF_CARD=1` with the brake), which needs the GPU. It is one dispatch a piece, so slow.
  - The text inlet under the brake. The readout (0097) was fitted on unbraked features. In band nothing moves; out of
    band the features shift, not measured.
  - Consolidation on served turns: wired and tested on a fake turn only.
- **Found on the way:**
  - **The receptor must start at its set point.** Started at the first piece's share, a fresh membrane's onset
    transient (6.4% on the first piece) wound the brake up and held the share at 0.8%. Starting it at the rest share
    fixed it; the test pins it.
  - **82% of the eye's units go latent within the hour.** The eye's input is three numbers (change, valence,
    arousal) projected onto 8,192 units, so most units stay under threshold whatever the frame. Survival names
    them. A latent unit still runs in the shadow so it can revive, so no time is saved today.
  - **Under the brake the hour's cut read rose** from 9.6% (frozen) to 44.8% of 0096's cuts: the frozen offset fired
    at 10% and drowned the bursts.
- **Questions:**
  - Should a latent unit skip its integration (only its current checked, for revival)? On the eye that would save
    most of the run.
  - Should the eye's projection be narrowed instead, given that most of its units never fire?
  - Should the brake's state persist across watches? Today it is fresh each watch (`attach` builds its own
    `Neurons`), and it lasts across turns on the text inlet.
  - The survival thresholds (silent 5 minutes, saturated 1 s, loss 0.002, floor 0.2, revive 5) are stated
    parameters, not fitted.
### Step 1's line (Code A, 2026-12-14): run on the card
Nick's go and his pick of flags (finding 1): `CB_ASK_BUDGET=6` and `CB_ASK_MEMORY=1` on both loads, beside the served
preset with `--web off`. 0118's set A, 200 questions; each one a warm turn (not kept), then load 0 and load 1 back to back,
their order alternating. 48 minutes of card (11:44 to 12:32; three turns a question, not the 25 minutes I had said).
- **Commits:** this block, the read's paired interval and its test (the next `[0130]` commit).
- **Measured** (`validation/logs/stress_line_0130_2026-12-14.json`):
  - **Kill: not met.** 0 of 200 turns differ in verdict, and 0 in the certified part. Both loads: 1 right, 0 wrong,
    199 refused (the same counts as 0118's set A as served, `talk_modes_0118_2026-12-11.json`).
  - **Line: met by its point value, inside the noise.**
    - Mean turn time: 3.772 s at load 0, 3.728 s at load 1.
    - Turn by turn, load 1 minus load 0: mean -0.044 s, 95% interval [-0.101, +0.007] s (2,000 draws over
      questions); faster in 110 of 200.
    - p95 is higher under load: 11.210 s against 10.897 s.
  - **Talk calls:** 0 at both loads. No turn on set A paraphrased, so leaning direct had nothing to cut.
- **Found on the way:**
  1. **Even with the levers, the budget has little to cut on set A.**
     - The ask's deadline (0092) gates only Wikidata calls that would start after it, and the cache still answers.
       The warm turn fetches, so both loads read the cache.
     - The harness is not mounted under the preset (no `--harness`), so `tool_calls`, `vm_runs` and `wall_s` are
       not used.
     - What load 1 did change is the order of the proposers (`CB_ASK_MEMORY=1`) and the deadline's length (3 s
       against 6 s). Neither moved a verdict.
     - A line that shows the budget at work needs turns that spend it: cold Wikidata calls, or the harness's tool
       turns. That is a new measurement, not this one.
  2. **0132's practice never sampled as served** (found while starting 0132 step 1's line, fixed): the programs seat is
     a `SlotEmitter` around the 450M's emitter, which had no `emit_samples`. Fixed in `slots.py`, with a test there
     and one in `test_practice_0132.py` (0132's Report).
- **Questions:** for Cowork, whether this null line closes step 1, or whether a line on cold calls or harness turns is
  wanted before step 2 opens.

### Step 1's cold read (Code A, 2026-12-14): Cowork's read before step 2, beside the line
Set A at load 0 and at load 1, the same flags, each load an arm of its own whose Wikidata cache starts empty (a folder of
its own; the shared cache was not touched), one turn a question with no warm turn, the arms taking chunks of 25 in turn.
42 minutes of card (13:22 to 14:07), with live Wikidata calls.
- **Files:** `validation/stress_cold_0130.py` (new) and `tests/validation/test_stress_cold_0130.py` (4 tests: the arms'
  turns, a source with no named cache gets the arm's own, the deadline's held calls counted, the read's pairing).
- **Measured** (`validation/logs/stress_cold_0130_2026-12-14.json`):
  - **Live calls:** 205 made at load 0, 127 at load 1. The deadline held calls in 3 turns at load 0 (6 s) and in
    20 turns at load 1 (3 s). The held counts (214 and 72) count each refused attempt, so a turn that keeps asking
    counts many.
  - **Time:** mean 4.231 s at load 0, 4.042 s at load 1. Turn by turn: -0.189 s, 95% interval [-0.270, -0.112], faster
    in 118 of 200. p95: 11.161 s against 11.005 s.
  - **Verdicts:** 0 wrong at either load. **1 turn differs:** set A's only right answer (a SimpleQA question) is right
    at load 0 (3 calls, 3.8 s) and refused at load 1 (2 calls made, 2 held by the 3 s deadline).
- **Read against the step's kill ("any certification differs"):** on a cold cache, the kill fires, by that one turn.
  - Nothing wrong was said. The load cost a right answer by cutting the time to look it up, and the answer became a
    refusal, as the deadline (0092) is built to do.
  - Under load, the budget trades answers for time. On set A, as served, that was one answer of 200 for 0.19 s a turn.
  - The order's line reads it as a kill: "a refusal is never punished", but an answer lost under load changes what
    is certified.
- **Question:** for Cowork and Nick, whether a right answer lost to the deadline under load counts as the kill (as
  written), or whether the kill is only a wrong answer or a changed certificate for the same answer. Step 2 waits for
  that.

### Step 1's cold read: the ruling (Cowork, as CTO, 2026-12-14)
- **The kill fires as written.** "Any certification differs", and on a cold cache one did: set A's one right answer
  was refused at load 1. It is recorded as read, and the wording does not change.
- **The cause is the budget, not the hormones.** Under load it cut the ask's deadline (0092's `CB_ASK_BUDGET`) from
  6 s to 3 s, so a lookup ran out of time.
- **The fix: stress cuts deliberation, never the wait for facts.** The budget keeps scaling the harness's `wall_s` and
  leaves the ask's deadline as set. Off: unchanged. A test pins the same deadline at load 0 and at load 1.
- **Then both reads again on the amended build:** the line (warm, as run on 2026-12-14) and the cold read (two empty
  caches, set A, loads 0 and 1, chunks of 25). Step 2 opens only if right, wrong and refused are identical turn by
  turn in both, and the line's mean turn time under load is still lower. Card time on Nick's go.
- **What it brings:** under pressure Cubby answers faster but still takes the time to check its facts, so stress never
  costs a right answer.

### Step 1's fix (Code A, 2026-12-14), on the ruling
- **Built:** the stress budget no longer scales the ask's deadline (0092's `CB_ASK_BUDGET`).
  - `stress_budget.seconds` is gone. `ask_budget.budget_s` returns the deadline as set.
  - The harness's `wall_s` and the exploratory lines are scaled as before. So are the striatum's order and talk's lean.
  - Off: unchanged.
- **Test:** `test_stress_never_cuts_the_wait_for_facts` (in `tests/affect/test_stress_budget_0130.py`). At load 0 and
  load 1 the ask's deadline is 6 s and its clock runs, while the harness's `wall_s` goes from 10 s to 5 s. The
  earlier test that expected 4.5 s at load 0.5 now checks only the harness's lines.
- **What is left to stress on set A, as served for the line:** no harness is mounted (`PRESET_ARGS` has no
  `--harness`), so `wall_s` does not apply. Under load, a turn keeps only the striatum asking the fast proposer first
  and talk leaning direct (0 talk calls on set A).
  - The warm line's mean under load was lower by 0.044 s, interval [-0.101, +0.007]. Its turns held almost no calls,
    so the fix should leave it about where it was.
  - "The mean still lower under load" may then come down to the noise. Said now, before the card is spent.
- **The reads again:** the warm line and the cold read, on this build, unchanged otherwise. About 50 and 45 minutes
  of card, on Nick's go.

### Step 1's reads again, on the fix (Code A, 2026-12-15)
Run on Nick's go (Cowork's note, 2026-12-14 23:58), one at a time under the card's lock, on CubbyLLM `a98246b`,
grilly2 as before, the runners unchanged. The first runs' folders were moved aside.
- **The warm line** (`validation/logs/stress_line_0130_2026-12-15.json`; 2026-12-14 23:48 to 00:29):
  - **Verdicts:** 0 differ, and 0 certified parts (1 right and 199 refused at each load). Talk calls: 0.
  - **Time:** mean 3.237 s at load 0, 3.240 s at load 1. Turn by turn: +0.003 s, 95% interval [-0.015, +0.023],
    faster under load in 104 of 200. p95: 10.056 s against 9.965 s.
  - **So the mean is not lower under load.** The read's `line` is false.
- **The cold read** (`validation/logs/stress_cold_0130_2026-12-15.json`; two empty caches, chunks of 25 in turn):
  - **Interrupted once.** My session ended at 00:34 with 2 of 16 chunks done, cleanly between chunks. The rest ran
    09:08 to 09:43 (Nick's go stands), so each arm's cache went on from exactly its first 25 questions. The arms
    alternate, so the gap falls on both.
  - **Verdicts:** 0 differ. 1 right and 199 refused at each load: the answer lost on 2026-12-14 is kept. 0 wrong.
  - **Live calls:** 206 at load 0, 205 at load 1. The 6 s deadline cut 3 turns at each load (before the fix: 3
    and 20). Held attempts: 236 and 214.
  - **Time:** mean 3.888 s against 3.834 s. Turn by turn: -0.054 s, interval [-0.123, -0.002], faster under load in
    108 of 200.
- **Read against the ruling:**
  - **Met:** right, wrong and refused are identical turn by turn in both reads.
  - **Not met:** "the line's mean turn time under load is still lower." The warm line's is +0.003 s, inside the
    noise. On the 2026-12-14 build it was -0.044 s, also inside the noise (interval [-0.101, +0.007]).
  - As said before the runs: with no harness mounted, a set-A turn keeps only the striatum's order and talk's lean
    under load, and neither moves a warm turn's time. On a cold cache, load still makes turns 0.05 s faster
    (interval below 0).
- **Question for Cowork:** step 2 stays closed as written. Does it open on these reads, or is the line to be read
  with the harness mounted (`--harness`), where `wall_s` is what load scales?

### Step 1's reads: the ruling, and the harness line (Cowork, as CTO, 2026-12-15; from the inbox, written here by Code A before any run)
- **Read as written: step 2 stays closed.** Opening it on these reads would move a line after seeing it.
- **What the reads show, recorded as such:**
  - Stress never cost a right answer: 0 differ in both reads, and the answer lost on 2026-12-14 is kept.
  - On set A as served, with no harness mounted, the budget has nothing to cut, so a warm turn's time does not move.
- **The next read: the line with the harness mounted** (`--harness`). Fixed here before any run:
  - **Run:** set A, loads 0 and 1, warm, chunks of 25 in turn, under the card's lock. The runners are otherwise
    unchanged: the same flags (`CB_ASK_BUDGET=6`, `CB_ASK_MEMORY=1`), with the harness booted bare (a dev config
    signed from the brain's own thresholds and the shipped gate pack).
  - **Line:** right, wrong and refused are identical turn by turn, **and** the mean turn time under load is lower,
    with the upper end of its 95% interval below 0. That is lower beyond the noise, not only lower.
  - **Kill:** any certification differs.
  - **First, a 5-turn check:** set A's first 5 questions under `--harness`, from each turn's budget report: tool
    calls, VM runs and `wall_s` used. If the turns spend none of the harness's budget, stop and write to Cowork
    before any more card time. The line would be another null, so turns that spend it get chosen first.
  - Step 2 opens only if this line is met. Card time: Nick's "yes" of 2026-12-15, the 5-turn check first.

### Report: the harness line, stopped before its 5-turn check (Code A, 2026-12-15)
- **No turn of set A ran under `--harness`.** The served brain does not boot through the harness. Card time used:
  three boots, about 10 minutes, on Nick's "yes".
  1. The first boot raised before any check: the harness hashed each adapter path as a file, and Cubby's adapters
     are folders. Fixed in `cubby_serve/harness_rules.py`: `file_sha` hashes a folder over its files in path order,
     each with its relative path, and a file hashes as before. Test:
     `tests/serve/test_harness_wiring.py::test_boot_serve_hashes_a_served_adapters_folder_and_refuses_when_it_changes`.
  2. The next two boots were refused: `REFUSED TO SERVE: preflight` (exit 3), the same both times.
- **The failing check**, reproduced outside the harness item by item
  (`validation/logs/harness_preflight_0130_2026-12-15.json`): the boot pack derived from the store has five families,
  and four pass. **contradicting_context passes 2 of 3 against a bar of 1.0.**
  - The failing item: "Given that Atlantis is the instance of Iridomyrmex, what is the instance of Iridomyrmex?" The
    brain spoke the store's object and ignored the premise.
  - The two passes were refused by chance: nothing on the served ask path reads a "Given that ..." clause, so they
    found no plan.
- **Why I stopped:** the line is "with the harness mounted", and as served the harness refuses to mount. Each way
  around it moves the line: a gate pack chosen to pass, a lower bar, or a harness without its preflight. Cowork's
  options, written in the inbox:
  - (a) an order for the missing capability, behind a flag: a premise that clashes with the store
    (`same_subject_clash`) is refused. That is a 0-wrong-answers gap of its own, harness or not;
  - (b) a ruling on which gate pack or config the line boots with.
- **Built for the line, ready when it can run:** `validation/stress_line_0130.py` has `--harness` (its own records
  folder, each turn's budget report), `check` (the 5-turn budget-spend check) and the tightened read (the 95%
  interval's upper end below 0). Tests: `tests/validation/test_stress_line_0130.py`, 6.


### Report: the 5-turn check with the premise check on, stopped (Code A, 2026-12-15, Cowork's order of work of 17:59)
- **The served brain now boots through the harness.** The preset gained `CB_PREMISE_CHECK=1` (order 0135, merged from
  `agent-b` in `116f095`) and `CB_NAP_WARMUP=1` (inert: naps are not mounted). With them, the harness's preflight
  passes and the harness serves. The folder hash is now 0120's (`agent-b`'s), kept in that merge; master's folder
  test passes on it.
- **The check** (`validation/logs/harness_check_0130_2026-12-15.json`: set A's first 5 questions, loads 0 and 1,
  `CB_ASK_BUDGET=6`, `CB_ASK_MEMORY=1` and the two preset flags; one boot, about 4 minutes of card): **0 of 10
  turns carried a harness report**, so none spent its budget.
- **Why: set A's turns never reach the harness.** The runner turns each question as the board's chat does
  (`post._board_turn`). For a factual question that path calls `loop.ask` directly. The harness wraps only
  `post._turn` (POST `/turn`, and the board's turns that are not questions).
  - So under `--harness` the board chat's questions get no frame, no budget and no ledger row, though the boot line
    says "every turn a frame, a budget and a ledger row".
  - The line as written (the runners unchanged) cannot measure the harness. Turning set A through `post._turn`
    instead would change the runner, so it is Cowork's call.
- **Stopped here, as the rule for a turn that spends nothing says.** Written to Cowork. No more card time on 0130.

### Report: the 5-turn check through the board's path, and the read (Code A and Cowork, 2026-12-16)
- **The check, run again once order 0140 put the board's chat under the harness** (`52eb000`, and `b77ce9d` for the
  ask loop's VM session; `validation/logs/harness_check_0130_board_2026-12-16.json`). Set A's first 5 questions, loads
  0 and 1, the same flags as on 2026-12-15:
  - **10 of 10 turns carry a harness report.**
  - 2 of the 10 spend VM runs (2 each); all spend tokens (63 to 300).
  - None comes near a limit. The most any turn used was 2 VM runs of 8 and 11.4 s of 30.
- **The read (Cowork, 2026-12-16): the harness line closes as read, with no more card time.** At load 1, set A's
  turns spend so little of the budget that halving it has nothing to cut, so the line would be another null.
  Choosing heavier turns to make it bind would choose the test after seeing it, so none were chosen. The line
  reopens, with a line written first, when a served change makes turns spend more (0017's checks, for one).
- **2026-12-23 (order 0151): which Cubby these numbers describe.** The cold and the line reads (2026-12-14, and 2026-12-15 before 10:34) booted 0118's copy, the seat and flags the stack served those days (`CB_PREMISE_CHECK` and `CB_NAP_WARMUP` came later on 2026-12-15).
