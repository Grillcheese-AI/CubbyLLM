# 0097 — The SNN input: every input makes neurons fire first, and the router reads the spikes
status: open (Code B, after 0099: the speed work first, Nick 2026-12-04)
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
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
