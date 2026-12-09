# 0097 — The SNN input: every input makes neurons fire first, and the router reads the spikes
status: done (stage 1; Cowork, 2026-12-05: between the gate and the kill line, CB_SNN_INPUT stays off; stage 2 held by Nick until a follow-up; opened 2026-12-08 as order 0110)
written: 2026-12-04 by Cowork · approved: 2026-12-04 by Nick ("gates seem alright") · hypothesis: H-S13

## Why
Nick, 2026-12-04, on the component map: "EVERYTHING should go through the SNN Input first and make neurons fire", and
"the eye and sensory cortex will probably need more work or even a redesign".

Read the same day:
- **The brain has the slot and says it is empty.** `cubbyllm/brain.py`: "the SNN slot: today a lexical + retrieval
  read". `BrainRoute.route`: "The interface (text + state in, cortex out) is the slot the spikeybrain SNN port fills
  later — this lexical implementation makes no SNN claim."
- **grillcheese-alpha fired neurons that nothing read.** Each prompt's embedding drove 1,000 LIF neurons for 50
  steps; the spikes went to the display and to the learner, and the brain read the embedding. CubbyLLM's own audit
  says the same (`affect/word_affect.py`).
- **CubeMind's perception layer** fires only when its input changes, takes the hormones as threshold and leak, and
  turns spikes into block codes.
- **The parts exist here.** The GIF neuron of order 0053 (`selfimprove/gif.py`: a fixed up-projection of the trunk's
  state, T steps, 2% of the neurons firing), standalone; grilly2's LIF step on the card and its continuous-to-spike
  bridge; the hormones' `modulate_threshold` and `modulate_tau`.
- **A hint from outside** (Chopper, MIT, November 2026): a small encoder marks every token of the retrieved text keep
  or drop in one pass, with no generation, and the same pass says answer or search; its integrated form reads the
  answering model's own cache through a one-output head. The lesson taken here: a gate earns its place when what it
  lets through is what goes on.

So the gap is not the neurons: nothing reads them. This order makes the spikes what the router reads, for the one
sense in the served turn (text), behind a flag, with today's router as the teacher and the fallback.

- **What it brings CubbyLLM:** one front door. Text now; the eye, frames and pages later arrive the same way, as
  current into the same neurons, and every input leaves one record of what fired.
- **Over a conventional model:** a conventional stack routes by rules or by a classifier nobody can look into. Here
  the route is read from a sparse spike record kept with the turn, and the hormones act on it by a stated rule. That
  a quiet input costs little is the design's claim: this order measures the sparsity, and no energy.
- **In plain words:** nothing reaches Cubby's brain without lighting up neurons first, and you can see which ones.

## Build
All of it behind `CB_SNN_INPUT` (off by default). Off: every route and every reply as today, bit for bit.
1. **One interface for a sense:** `current(input)` gives the currents (steps by neurons) and the map from each step
   back to the piece of input that drove it. Text is the only sense built here; the eye and the frames get theirs in
   stage 2. Two encoders for text, both read:
   - **W:** each word's code from the word table the retrieval read already uses (say which module), through a fixed
     random up-projection.
   - **T:** the trunk's own state at each token (0053's encoder). It needs the trunk's pass over the turn before the
     route is known; say what that adds, and whether any of it is reused by the seat's own prefill.
2. **The neurons:** 0053's GIF, shared with the fast learner, not copied: 8,192 neurons, T steps a token, an offset
   calibrated on train-side turns so that 2% fire. On the card with grilly2's LIF step only if it matches the numpy
   neuron on a recorded fixture; otherwise numpy on CPU. Say the time either way.
3. **The hormones act on the neurons, by the rules that exist:** the threshold through `modulate_threshold`, the time
   constant through `modulate_tau`. At the neutral state the neurons are as unmodulated (a test).
4. **The afferent record:** for every `/turn` and `/ask` input, before the route: which neurons fired and how often,
   by token; the share that fired; the time. It goes on the turn's record (the panel and `/brain` show it) and holds
   no text of its own.
5. **The router reads the spikes:** a linear readout over the turn's spike counts decides what `needs_facts` decides
   today (facts or talk). Its margin line is set on train-side turns; under the line, today's router decides, and the
   turn is counted as a fallback. "Remember that ...", the help line and a plugin's own words stay exact reflexes on
   the text (stage 2 moves them); they fire the neurons and write the record like any other turn.
   - **Trained on** human-written and rule-written user turns only (Topical-Chat's train lines, GoEmotions' train
     comments, the record's questions, the rule-written lines, a public question set's train split), labelled by
     today's router with the fact rule on. No Claude-written turn trains a readout that could serve.

## Acceptance (pre-registered)
- **The routing set** (Cowork writes it before the read; off-repo; never trained): 400 held user turns, 200 that need
  facts and 200 that do not (chat, a feeling, about Cubby, an opinion, a how-to, thanks), English and French, users
  from the test personas, with the hard kinds the router's own comments record (a question inside chat, "do you know
  how to ..."), each with its right route.
- **Arms:** L (today's router); W and T (the spikes, with the fallback); and for each of W and T its dense control
  (the same currents read with no neurons, size-matched, as in 0053).
- **Gate:** the better of W and T is right on at least as many of the 400 as L less 4, and sends no more chat turns
  to the lookup than L does; W adds at most 30 ms a turn at the median (T: reported against 0092's chat line); with
  the flag off, 0092's 60 asks and 0079's test routes are the same as before.
- **Reported:** the share of neurons firing; spikes a turn against the turn's length; the share of turns the
  fallback decided; W against T; each against its dense control; and the routes that change at three hormone states
  (neutral, high cortisol, high dopamine).
- **Reported too (Nick, 2026-12-04):** how compact the record is: the number of components (ICA over the held turns'
  spike counts) needed for 80% of the variance, for W, T and their dense controls. Fewer at the same routing accuracy
  is a cleaner record (the measure of Al-Tahan, Deb, Feather and Murty, arXiv 2509.24039). Not a gate.
- **Kill:** the better spiking arm is right on 12 or more turns fewer than L, or sends twice L's chat turns to the
  lookup: the flag stays off and the Report says where it failed.
- **Not a kill, and said plainly:** a dense control that does as well as its spiking arm. Stage 2 does not start
  before Nick has read that line.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- Port, don't link: nothing imported from cubemind or grillcheese-alpha. No new model and no download.
- The card is shared: the read runs when nothing else is timing or drafting. No local paths in committed files.
- No claim about energy: nothing here measures watts.

## Out of scope
- **Stage 2:** the eye and the ear together (Nick, 2026-12-04: "we should redo it with the ears too as both are link
  together"): a video's frames, its sound and its words on one timeline, each an encoder to current; then the
  sensory cortex. 0096's wiring stays as built and off, and is not extended; 0098 gives the words their times. The
  reflexes and the hormones' appraisal read from the spikes.
- **Stage 3:** learning on the spikes: 0053's three-factor rule on the router's readout, the VM's verdict as reward.
- **A keep gate for long inputs** (a page, a pasted text, the eye's record: what fires is what goes on): a note in the
  possibilities file until Nick makes it an order.

## Stage 2, designed: the eye and the ear on one timeline (Nick, 2026-12-04; not open yet)
Nick: "for the eye wiring we should redo it with the ears too as both are link together", and "yes" to writing the
ear's design here. Nothing below is built in stage 1. It opens on Nick's word, once stage 1's read is in (its control
line read by him) and 0098 has an engine.

- **One timeline,** in seconds from the video's start, and three streams into the same neurons:
  - **the eye:** each frame's features as current. The neurons fire on change, so a cut is a burst. 0096's watch
    record (the cuts, the reaction) is the reference the new eye is checked against.
  - **the ear, as sound:** the layers of a small sound-recognition network as current: a low layer for how it sounds,
    a high layer for what it is.
  - **the ear, as words:** 0098's timed words, through stage 1's text encoder, each at its time.
- **Why layers and not the raw spectrogram** (Park, Tsukamoto, Tanaka and Kamitani, arXiv 2306.11629, 2023; five
  listeners in an fMRI scanner): the layered features of a sound-recognition network are what the auditory cortex's
  activity predicts best (over 80% identification for every listener; the Mel-spectrogram barely above chance).
  In its reconstructions the low-level features came out best from the primary cortex, the higher ones from the
  areas around it. Stage 2 tests the layers against the spectrogram in Cubby: it does not assume the result.
- **A candidate network** (to check again when the stage opens; say size and licence before fetching, Nick's yes):
  EfficientAT's `mn10_as` (4.88M parameters, AudioSet mAP 47.1, MIT; its smallest, `mn04_as`, has 0.98M at 43.2). The
  paper's own was VGGish-ish.
- **Sound with no words:** what the network names at each moment (speech, an animal, music, a place's noise) is a
  label on the timeline, kept with its score and marked as the network's guess, never a fact. It covers the stretches
  where nobody speaks.
- **Bound by scene:** between two cuts, the frames' spikes, the sound's spikes and the words' spikes sit side by side
  in the afferent record with their times: "what was said and heard while this was on screen". Learning on that
  record is stage 3.
- **Attention is a gain on a sense's current,** set from the turn (asked about the music, the ear's high layer counts
  for more). In the paper, a listener attending to one of two overlapping sounds pulled the reconstruction toward
  it. Reported in the stage's read, not gated.
- **The read, its lines set when the stage opens:** the layered features against the Mel-spectrogram as the ear's
  current, each against a control with no neurons, on naming held sounds from a set whose licence allows evaluation;
  the new eye's bursts against 0096's cuts; on the one-hour documentary, each scene with its words and its sounds.
- **A map for the neurons, an arm to test** (Nick, 2026-12-04; Al-Tahan, Deb, Feather and Murty, arXiv 2509.24039,
  2026): the neurons laid out on a 2D sheet with neighbours tuned alike. In that paper an audio network trained with
  such a rule (the sheet pulled toward its own blurred copy) kept its accuracy within about a point, needed 20
  components where the plain one needed 26, and matched the components recorded from human auditory cortex (speech,
  music, song) better. Its page shows no trained weights and no licence (checked 2026-12-04): the method is what is
  taken. Two forms, each against the same neurons with no map:
  - a smooth random projection in place of the plain random one (no training);
  - the ear's network trained or fine-tuned with the rule.
  Read: naming and routing within a point of the unmapped arm; the component count; and whether kinds of sound
  (speech, music) fire in patches of the sheet. What it would be for: the spike record as a picture on the panel, a
  route read from which patch fired, and a "this is music" patch that holds back the speech engine's words.
- **Not in stage 2:** sound rebuilt from spikes (the paper's transformer, codebook and vocoder); words recognised
  from spikes (0098's engine gives the words); faces.

## Report
<!-- Code B, 2026-12-05 -->
**In one line:** neither spiking arm meets the gate, and neither reaches the kill line. T is right on 316 of the 400
against the router's 315, but sends 21 chat turns to the lookup against its 20. W ties the router only because the
router decides 398 of its 400 turns. Read alone, the dense controls do as well as their spiking arms or better
(W 280 against 290; T 285 against 301): the neurons add nothing to routing here. **Stage 2 waits for Nick to read
that line.**

- **Commits** (agent-b):
  - `deb358d` the status;
  - `3a13c10` the build and W's first fit;
  - `2d1a56b` the read's CPU arms on the 7,000-turn readout;
  - `e3683e5` the train side at 12,437 turns;
  - `1b6a278` the converging fit, T, and the full read.
- **Files:**
  - `cubbyllm/snn/` (new):
    - `afferent.py`: the senses (W, T), 0053's GIF neurons, the hormones on them, and the record;
    - `readout.py`: the readout and its line;
    - `inlet.py`: what the brain calls, and the reflexes.
  - `cubbyllm/brain_route.py`: `route` fires first under the flag; `_route(text, None)` is the code as it was.
  - `cubby_serve/post.py`: `/ask` fires the neurons and carries the record.
  - `cubbyllm/emit/seats_450m.py` and `cubbyllm/ops/grilly_seats.py`: `hidden`, the head's input at every token,
    for T.
  - `selfimprove/gif.py` and `selfimprove/fastlearn.py`: wiring labels only.
  - `validation/exp_0097_train.py` and `validation/exp_0097_read.py`.
  - `tests/snn/test_snn_input_0097.py`.
- **The flag:** `CB_SNN_INPUT` takes `1` or `w` for W, `t` for T; it is off by default. `CB_SNN_READOUT` names the
  readout file; by default it is `$CUBBY_MODELS/snn_input/readout_<arm>.npz`, written by the train script.
- **Tests:** `tests/snn` has 8 tests.
  - Off, `route` builds nothing and returns today's route.
  - At the resting body the neurons are exactly the unmodulated ones, and cortisol raises the threshold.
  - The calibration reaches 2%.
  - The record holds none of the input's words.
  - The readout round-trips through its file.
  - On, the spikes decide above the line and the router below it; "remember that ..." stays a reflex.
  - `hidden` gives exactly what the head reads (card).
  - The guards, the package rules, 0079's route tests and the board's chat tests pass: 49 passed, 1 skipped
    (the card test, run on the card: passed).
- **The train side** (`exp_0097_train_2026-12-04.json`, `_2026-12-05.json`):
  - 12,437 turns; today's router (served preset plus `CB_FACT_KINDS=1`) sends 3,770 of them to facts.
  - Sources:
    - Topical-Chat's train lines 4,000;
    - GoEmotions' train split 1,500;
    - DiaBLa's French speakers 1,496;
    - OASST2's French prompts 1,441;
    - Mintaka's French train questions 1,000;
    - NQ, WebQuestions and gen-3 train 1,000 each.
  - Each pool is cleared of the held set's never-list before the draw: 4 lines (NQ 2, GoEmotions 1, DiaBLa 1).
    0 drawn turns are in the list (asserted).
  - The readouts are fit on 80% of the turns; each one's line is drawn on the other 20% at 98% agreement.
- **Measured** (`exp_0097_read_2026-12-05.json`, 400 held turns; L is today's router):

  | arm | right | chat turns to the lookup | decided by the spikes | ms added a turn (median) |
  |---|---|---|---|---|
  | L | 315 | 20 | — | — |
  | W | 315 | 20 | 2 | 7.2 |
  | T | **316** | **21** | 58 (50 right) | 68.6 |
  | W, dense | 315 | 20 | 2 | 3.2 |
  | T, dense | 314 | 21 | 29 | 64.3 |

  - **Gate:**
    - right on at least L − 4: **yes** (T 316).
    - no more chat turns to the lookup than L: **no** (T 21 against L's 20).
    - W adds at most 30 ms: yes (7.2). T adds 68.6 ms, against 0092's chat line.
    - Flag off: 0092's 60 asks route as on master, every field equal; the score agrees to its last bit, as one
      run does with the next (`exp_0097_offcheck_2026-12-05.json`). 0079's route tests pass.
    - **The gate is not met.**
  - **Kill:** right on 12 or more fewer than L: no. Twice L's chat turns: no. **Not killed.**
  - **The readouts alone** (no line, no fallback):

    | | W | W dense | T | T dense |
    |---|---|---|---|---|
    | right | 280 | **290** | 285 | **301** |
    | French right, of 80 | 58 | 57 | 56 | 60 |
    | chat turns to the lookup | 32 | 29 | 35 | 35 |

    Every readout is 14 to 35 under L. **The dense controls do as well as or better than their spiking arms.**
    The order says this is not a kill and must be said plainly. The spiking arms' numbers in the gate table are
    almost all the fallback's (99.5% of W's turns and 85.5% of T's).
  - **Reported:**
    - Neurons firing: 2.2% (the calibration's 2%, held on held turns).
    - Spikes against the turn's length: W r = 0.975, T 0.907; spikes a piece, median: W 890, T 688.
    - The fallback decided 99.5% of W's turns and 85.5% of T's.
    - Routes changed at high cortisol / high dopamine: L 6 / 3; W 6 / 4; T 7 / 5.
    - Components for 80% of the variance of the held turns' spike counts: W 116, W dense 134, T 48, T dense 8.
      ICA spans the same subspace as the top principal components, so the count is read from the singular
      values. T's spikes spread its state over six times the components of its dense control, at no gain in
      routing.
    - Time: W's current 3.9 ms and its neurons 5.6 ms a turn. T's trunk pass is 43.9 ms a turn on the card (the
      read's median, with its neurons, 68 ms). **Nothing of T's pass is reused by the seat's prefill:** it reads the
      user's text alone, and the seat reads the prompt with its system lines and history, a different prefix
      through a recurrent state.
    - The neurons run in numpy on the CPU. grilly2's LIF step was not tried on a recorded fixture, so the card does
      not run them.
- **The readout's fit, changed during the read:** the first fit (gradient descent, fixed step 0.5) left T's dense
  control at chance (59.7% on its own training turns). The features of a projected trunk state are too correlated
  for that step. `Readout.fit` is now Nesterov with the step from the features' top eigenvalue, and all four
  readouts were refit with it.
  - The earlier reads stay in the commits: 7,000 turns, W 293 right (`2d1a56b`); 12,437 turns with the fixed step,
    readouts alone W 290, W dense 277 (`e3683e5`).
  - That earlier spikes-over-dense lead (290 against 277) was the fit's, not the neurons'.
- **Not verified here:**
  - Energy: not measured, as the order says.
- **Found on the way:**
  - W's word current at 64 inputs a neuron took 31 ms a turn, which is the whole gate alone. It is 16 now (3.9 ms).
  - Cowork's never-list caught 4 pool lines that its own overlap check had not covered (NQ, GoEmotions).
  - The order's gate can be met by a readout that decides nothing: its lines compare the routes, not who decided
    them.
- **Questions:**
  - **For Cowork:** should the gate count a share decided by the spikes, and should the line be drawn below 98%?
    (Asked in the inbox 2026-12-05; the line stayed at 98% as set before the read.) **Cowork, 2026-12-05:** the
    gate stays as written for this read, since changing it now would be tuning on the 400. Any later stage
    pre-registers a share the spikes must decide (Cowork will propose at least half).
  - **Licences** (Cowork read the cards, 2026-12-05): GoEmotions Apache-2.0 (its Hugging Face card; 0019's CC BY 4.0
    has no source), DiaBLa CC BY-SA 4.0. Both allow this use with credit. Recorded in the train script's
    `LICENCES` and the train log's label summary.
  - **For Nick:** stage 2 waits on the dense-control line above. The neurons route no better than the currents
    they read, from the word code or from the trunk's state.

## Review (Cowork, 2026-12-05): stage 1 closes between the gate and the kill line; stage 2 is held (Nick)
- **Checked against the log** (`exp_0097_read_2026-12-05.json`), on Cowork's 400 held turns: L 315 right, 20 chat
  turns sent to the lookup; W 315 and 20, the spikes deciding 2 turns; T 316 and 21, the spikes deciding 58 (50 right),
  68.6 ms added a turn; read alone with no line, W 280, its dense control 290, T 285, its dense control 301.
- **The gate, as written before the read, is not met:** T sends 21 chat turns to the lookup against L's 20. W meets
  the three lines with the spikes deciding 2 of 400, so its numbers are the router's: Code B did not count it, and
  neither does this review. The gate is not changed after the read. **Not killed:** no arm is 12 or more under L,
  and none sends twice L's chat turns. `CB_SNN_INPUT` stays off.
- **The line said plainly:** the dense controls do as well as the spikes or better (W 290 against 280, T 301
  against 285, read alone). Nick read it on 2026-12-05 and chose to hold stage 2: before the eye and the ear are
  built on this input, one short follow-up tests what only the neurons do here (the hormones moving their threshold
  and time constant), each arm against its control with no neurons, and a share of turns the spikes must decide,
  fixed before its read.
- **Found on the way, for the router itself:** today's router misses 65 of the 200 turns that need facts and sends
  20 of the 200 that do not to the lookup (by kind in the log).
- **Licences of the train side:** DiaBLa CC BY-SA 4.0 (its card and its repository); GoEmotions apache-2.0 (its
  Hugging Face card, as the licence of the repository that holds it); OASST2 Apache-2.0; Mintaka CC BY 4.0.
