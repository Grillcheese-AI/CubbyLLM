# 0130 — Survival biochemistry: a stress axis, danger maps, and neurons that keep their balance
status: approved (Nick, 2026-12-10: "we need to implement this", with his notes on threat, reward and homeostasis); three steps, each read before the next opens on its taker's side; taker: steps 1 and 2 Code A (after 0121), step 3 Code B (after 0127, before 0129), unless Nick moves them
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
