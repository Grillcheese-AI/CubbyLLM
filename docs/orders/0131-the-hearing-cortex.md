# 0131 — Cubby's hearing cortex: a cochlea, the brainstem's cells and a cortex sheet, tested on Nick's pangram; then hearing itself speak
status: in progress, step 1's second redo: real voices (Code B, 2026-12-16; Cowork's yes at 07:08 to the round as written in `a1718a3`, its answers in section 8) · proposed (Code B, 2026-12-16, from Cowork's round of 06:48) · review, step 1's redo: the held read (Code B, 2026-12-16): kill reached on two lines, the onsets (69.1%) and the decoding (STG 38.4%, the majority class 38.9%); the other six met · in progress, step 1's redo: the round run and frozen (Code B, 2026-12-14): the STG's pick reads 59.7% on the development material; the development read again, frozen: every line met (STG 59.9%); Nick's readings next, once, when they land · the round restarted (Code B, 2026-12-14; Nick: "Restart; read on onset cells": the phrase line read on the onset population) · step 1's redo (Code B, 2026-12-12; Nick: "Redo with the redesign"): the development read meets every line but the decoding; the decoding protocol reworked on the development material (Nick, 2026-12-12) and frozen: the manner reaches 50% through A1, the STG reads 44.8%; Nick's readings not read; the STG reworked on the development material (Nick, 2026-12-12: "rework the stg"), its grid and pick written before any run · step 1 read (Code B, 2026-12-11): kill reached on three lines, the read stands · approved (Nick, 2026-12-10: the test sentence; "Both arms" for the front end; "Both" for the audio; his two notes on the auditory pathway and on hearing against speaking); taker: Code B after 0130 step 3 (before 0129 unless Nick says otherwise); the audio by Cowork
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: H-S18 (step 1), H-S19 (step 2), new · follows: 0097 (the ear as sound, planned), 0098 (timed words), 0110 and 0114 (the SNN on the card)

## Why
Cubby's ear today is words: a local engine's timed transcript (0098) goes into the SNN as text (0110). The ear as sound
was planned in 0097 and waited on a download. Nick has now set the test: *"That quick beige fox jumped in the air
over each thin dog. Look out, I shout, for he's foiled you again, creating chaos."* It is a phonetic pangram. In the
CMU dictionary's first pronunciations it holds all 39 of its phonemes: 72 sounds in 23 words, 21 of them once only
(checked 2026-12-10). Nick's notes describe what each stage of the auditory pathway does with it, and how hearing
differs from speaking:
- **Hearing:**
  - auditory-nerve fibres phase-lock to the voice below a few kHz and code sibilants by rate above;
  - bushy cells keep timing;
  - octopus cells fire one spike at plosive and word onsets;
  - choppers carve out formants;
  - in the cortex, PV+ interneurons mark onsets and offsets and gaps, SST+ interneurons suppress background noise,
    and STG ensembles code speaker-normalized features, with an onset burst after a pause.
- **Speaking:**
  - the STG plans the word about 250 ms ahead;
  - Broca's area hands the plan to the motor cortex and goes quiet during articulation;
  - the motor cortex's corollary discharge suppresses the STG's response to one's own voice, so a mismatch (a wrong
    word, a shifted pitch) makes it surge.

These are models after the biology, named as such. Some of the notes' finer claims (for example, the order in which
/d/ and /b/ recruit high and low frequencies) are reported, not gated, because they could not be checked here.
- **What it brings:** Cubby hears sound, not only words: who spoke, how, and when something happens, as spikes on the
  same timeline as the eye. When it has a voice, it can hear its own mistakes as they happen.
- **Over a conventional model:** speech models turn audio into text and stop. Here, the brainstem's cell types and a
  cortex sheet turn sound into spikes on the home card, and the speaker's own voice is predicted and cancelled the way
  a brain does it.
- **In plain words:** Cubby gets real ears, and later it will notice when it says something wrong out loud.

## Build
**Step 1: hearing** (`cubbyllm/ear/cortex/`, STANDALONE until wired; the neurons on grilly2, as 0114's `CardGIF`).
1. **The cochlea:** a gammatone filterbank (64 channels, ERB-spaced, 80 Hz to 8 kHz, 16 kHz mono input), then the
   inner hair cell (half-wave rectification, compression, and a low-pass near 1 kHz that limits phase locking at high
   frequencies), then Type I auditory-nerve fibres: a few per channel, at low, mid and high spontaneous rates.
2. **The cochlear nucleus:**
   - **bushy cells:** coincidence of several fibres of one channel (the endbulb), primary-like and precisely timed;
   - **octopus cells:** broadband, needing synchrony across many channels, so they fire once at transients;
   - **choppers (stellate):** narrowband, with regular firing whose rate follows the channel's level, and inhibitory
     sidebands that sharpen spectral peaks.
3. **A1, a tonotopic sheet** of excitatory GIF neurons fed by the three cell types, with two inhibitory populations:
   - **PV+:** fast, at onsets, offsets and gaps, with gain control;
   - **SST+:** slower, suppressing a steady background.
4. **STG,** a sparse layer over A1 whose linear readouts are the speaker-normalized features: manner, voicing, and a
   phrase onset.
5. **Arm 2:** EfficientAT `mn10_as`'s low and high layers as currents into the same A1 sheet, in place of the
   brainstem. It is 4.88M parameters, MIT; the download is approved by "Both arms". Say its size and licence as
   fetched.
5b. **Arm 3 (added 2026-12-10, Nick: "yes"):** Spiking-LEAF (Song et al., ICASSP 2024, arXiv 2309.09469), a
   learnable auditory front end for spiking networks, feeding the same A1 sheet.
   - Its filterbank is trained by us, on the readout's task (each phone's manner), from a licensed speech set chosen
     when the step opens. Its size and licence are said before any download, which needs Nick's yes.
   - The authors' code is used only if its licence allows; otherwise it is built from the paper.
   - The pangram readings stay test-only, never trained on.
6. **The test material** (Cowork; off the repo, in the ear store's `pangram_0131/`):
   - Nick's readings (at least 3);
   - readings in several ElevenLabs voices;
   - the sentence's 72 phones as a fixture (from the CMU dictionary);
   - word times from 0098's engine. Phones split each word's span evenly; this is approximate, and is said so.
7. `validation/exp_0131_hearing.py`: the reads below. Its log holds numbers only.

**Step 2: hearing itself speak** (opens after step 1's read).
8. **The blueprint (Broca's part):** for each word Cubby is about to say, its phone plan (the fixture's dictionary)
   is ready at least 250 ms before the word's audio, and the planner stays idle while the word plays.
9. **The corollary discharge:** while Cubby's voice plays a known text, the STG layer receives the prediction of
   that text's response and subtracts it, so its own voice is suppressed. Where what is heard departs from what was
   meant, the difference surges.
10. **Cubby's voice:** there is none yet (no speech synthesis in CubbyLLM). Until there is, an ElevenLabs reading of
   the text stands in as "Cubby speaking", with the intended text known. Cubby's own voice (a local TTS, or a vocal
   tract driven by a motor map) is a later order, on Nick's word.

## Acceptance (pre-registered)
**Step 1 (H-S18):**
- **Determinism:** the same file twice gives identical spikes on the card.
- **At rest:** in silence, the rest share is within 1% to 4%, and nothing saturates.
- **Onsets (octopus):** at least 80% of the acoustic onsets get an octopus spike within 10 ms. An acoustic onset is a
  broadband rise of 6 dB or more within 10 ms, found in the waveform, at least 50 ms apart. During steady vowels (80 ms
  or more), octopus cells fire at most 10 times a second.
- **Phase locking (nerve):** in voiced frames, fibres under 2 kHz lock to the voice's pitch with a vector strength of
  at least 0.3, and fibres over 4 kHz at most 0.1.
  - **Amended for step 1's redo only** (Nick, 2026-12-12, "Redo with the redesign"; written before the redo; step 1's
    read stands as read): in voiced frames, fibres under 2 kHz lock to the harmonic of the pitch nearest their centre
    with a vector strength of at least 0.3, and fibres over 4 kHz at most 0.1 against it. The locking to the pitch
    itself is reported, not gated.
  - **The redo's material:** ElevenLabs' readings are development material, used to set the redesign. Phones are
    placed by ElevenLabs' character timestamps (no forced aligner, nothing downloaded). Nick's own readings are the
    held set: read once, after everything is frozen.
  - **Nick's readings' labels** (Nick, 2026-12-12, "ElevenLabs aligns mine"): ElevenLabs' forced alignment of his
    audio to the pangram's text places the phones there (the "no forced aligner" above is for ElevenLabs' own
    readings). Fetched and frozen before anything reads Nick's audio through the cochlea; checked only for covering
    the sentence's 23 words, never against spikes (`validation/fetch_0131_alignments.py --nick`).
  - **Phones in a word** are placed by their letters: a fixed map of the 23 words' spellings to the fixture's 72
    phones (`LETTERS` in `validation/exp_0131_measures.py`, written before any decoding), each phone spanning its
    letters' times.
- **Phrase onset (STG):** a population burst at "That" and at "Look" (after the pause) in every reading.
  - **Amended for step 1's redo only** (Nick, 2026-12-14, "Restart; read on onset cells", through Cowork; written
    before the round restarts and before Nick's readings are read): the burst is read on the STG's onset population
    (its share of the layer with step 1's wiring), not on the whole layer. The layer's own count is reported.
- **Decoding:** the manner of each phone (vowel, stop, fricative, affricate, nasal, approximant) is read from the
  STG's spike counts, holding out one speaker at a time, with at least 50% right (chance is about a sixth).
- **Kill:** any line above missed.
- **Reported:**
  - the same decoding on the raw filterbank, on arm 2 and on arm 3;
  - how well the choppers follow the formants;
  - PV+ latencies at onsets and offsets;
  - SST+ suppression with babble noise at 0 dB;
  - the /d/ against /b/ order across frequencies (Nick's note);
  - the card time.

**Later, when Cubby listens live** (a live microphone; a step of its own, on Nick's word): a wake gate built from
the octopus cells' onsets and the STG's phrase-onset burst decides when the 450M wakes.
- **Kill:** it misses more than 2% of real triggers.
- **Reported:** false wakes per hour against a simple energy-based voice-activity detector on the same audio, and
  the card time.

**Step 2 (H-S19):**
- **Suppression:** with the prediction on, the STG's response to "Cubby's" reading is at most half its response to
  the same audio heard as someone else's.
- **Mismatch:** with one word changed in what is heard ("dog" heard as "cat"), or that word's pitch shifted by 200
  cents, the STG's response at that word rises to at least 1.5 times the suppressed level, and stays suppressed
  elsewhere.
- **Blueprint:** every word's plan is ready at least 250 ms before its audio.
- **Kill:** suppression or mismatch missed.

## Constraints
- Rules in `CLAUDE.md` hold (flags off by default, < 300 lines a file, `__wiring__`, tests pin the claims). The SNN
  runs on grilly2 (Nick's rule); the filterbank may start in numpy and move to grilly2's conv.
- Audio stays off the repo, and logs hold numbers only. The card is shared: short runs, noted in both inboxes.
- ElevenLabs readings are test material only, never a training row for an adapter that ships.

## Out of scope
- Cubby's own voice, words recognised from spikes (0098's engine gives the words), the prefrontal working memory in
  Nick's note (the trunk's job), and sound localisation.

## Report
<!-- Claude Code fills this in, one block a step, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**

### Step 1 (Code B, 2026-12-11): hearing. **Kill reached on three lines** (onsets, locking under 2 kHz as worded, decoding)
- **Commits:** on `agent-b`, `[0131] step 1 ...` (this one).
- **Files:**
  - `cubbyllm/ear/cortex/` (new, STANDALONE): `cochlea.py`, `nucleus.py` and `sheet.py`.
  - `validation/exp_0131_hearing.py` (the read), `exp_0131_measures.py` (its measures), `exp_0131_diagnose.py`
    (after the read).
  - `tests/ear/test_cortex_0131.py`: 6 tests.
- **What was built:**
  - **The cochlea:**
    - 64 gammatone channels, ERB-spaced, 80 Hz to **7.5 kHz** (8 kHz is the Nyquist frequency at 16 kHz, where a
      gammatone cannot sit).
    - The input is scaled to a fixed level.
    - The inner hair cell: half-wave, cube root, then a 1 kHz low-pass of second order. The order was set on pure
      tones against the physiology's fall (0.55 at 500 Hz, 0.13 at 2 kHz, under 0.1 from 3 kHz).
    - 6 fibres a channel (low, mid and high spontaneous rates). A fibre's mean rate saturates on the hair cell's level
      while its moment-to-moment rate keeps the timing. A seeded draw with refractory periods turns rates into spikes.
  - **The nucleus:**
    - bushy cells: coincidence of two spikes within 0.5 ms;
    - 3 octopus cells, each pooling the fibres of a wide span of channels and firing when the pooled rate jumps 1.5x,
      with adaptation;
    - choppers: a 5 ms integrator over each channel's spikes above spontaneous, less the sidebands.
  - **A1:** 32 GIF neurons a channel (2,048).
    - **SST+:** a 300 ms average subtracted.
    - **PV+:** the drive's change, dividing it.
    - Both are rate populations, not spiking neurons.
  - **STG:** 1,024 GIF neurons over A1, through depressing synapses (recovery 400 ms).
  - **Offsets:** both calibrated on silence to 2%.
- **How the parameters were set:** on sounds made here (two synthetic vowels, a noise and a tone burst, silence, and
  pure tones for the phase locking), before any reading went through them.
  - That first pass also fixed the measures: 5 ms energy windows read each glottal pulse as an onset (now 20 ms),
    the steady spans started before the sound, and a static rate curve lost the timing at saturation.
  - Nothing was changed after the pangram read.
- **Tests:** `tests/ear`, 13 passed (6 new). They pin:
  - ERB spacing; the seed fixes the spikes; the spontaneous rates in silence;
  - fibres lock to 500 Hz (VS >= 0.4) and not to 5 kHz (<= 0.1);
  - octopus cells fire once at an onset and never in a steady vowel; choppers follow the level;
  - the sheet rests in band and the STG bursts after a pause.
- **Measured** (`validation/logs/hearing_0131_2026-12-11.json`): ElevenLabs' 14 readings (7 voices x 2 takes; the "cat"
  ones wait for step 2), their word times from the manifest, each word's phones split evenly.

  | line | result | |
  |---|---|---|
  | at rest: 1% to 4%, none saturated | A1 1.91%, STG 1.93%, none saturated | met |
  | determinism (CPU here) | every spike equal, nerve to STG | met |
  | **onsets: >= 80% with an octopus spike within 10 ms** | **176/410 = 42.9%** | **missed** |
  | steady vowels: <= 10 octopus spikes a second | 0, 0 and 0.04 a second (25 s of steady vowel) | met |
  | **under 2 kHz: VS against the pitch >= 0.3** | **median 0.0 (0 to 0.12 by reading)** | **missed** |
  | over 4 kHz: VS against the pitch <= 0.1 | 0 to 0.018 | met |
  | a burst at "That" and at "Look", every reading | 14 of 14 | met |
  | **manner from the STG, one speaker held out: >= 50%** | **40.2%** (majority class 38.9%, chance 16.7%) | **missed** |

  - **Reported:**
    - the same decoding on A1: 46.5%; on the filterbank: 43.5%;
    - fine-structure locking (against the harmonic nearest each channel's centre): 0.34 to 0.38 under 2 kHz in every
      reading, at most 0.065 over 4 kHz;
    - the STG bursts at 86% to 100% of the other words too: an onset response, not a phrase one;
    - choppers against the spectrum: r 0.59 to 0.69 a voiced frame;
    - the PV+ peak 27 to 37 ms after an onset;
    - about 9 s a 9 s reading on this CPU (6 threads).
- **Why, from the diagnostics** (`hearing_0131_diagnose_2026-12-11.json`, run after the read; no line is re-read
  there):
  - **Onsets:**
    - Speech's onsets come about every 0.3 s (410 in 126 s). An octopus cell's adaptation (100 ms) blocks the next one:
      3 of 50 hit when the last octopus spike was under 0.1 s before, and 15 of 69 at 0.1 to 0.2 s, against 84 of 168
      at 0.2 to 0.5 s.
    - And 229 of the 234 misses rose less than 1.5x in the pooled nerve rate (median 1.29). The nerve compresses, so
      a 6 dB rise in the sound is a smaller rise in spikes.
    - The cells were set on onsets from silence, 150 ms or more apart. Speech has smaller, denser ones.
  - **Locking under 2 kHz:** the line measures against the pitch, but a fibre under 2 kHz locks to the harmonic near
    its centre. One locked to the 4th harmonic fires at four phases of each pitch cycle, so its strength against the
    pitch is near 0. Only channels near the pitch lock to it (0.40 at 170 Hz on the synthetic vowel). Nick's note says
    the fibres "phase-lock to the voice below a few kHz", which is the fine structure, and that reads 0.34 to 0.38.
    **The line's wording, not the cochlea, is what missed.**
  - **Decoding:** the labels are the limit, not the neurons.
    - Even the raw filterbank on the middle half of each phone reaches only 44.5% (majority 38.9%), and voicing 72.6%
      (majority 70.8%). Voicing should be easy from the spectrum when the phones are in the right place.
    - Splitting each word evenly into its phones misplaces them. The word times themselves sit near the acoustic onsets
      (median distance 44 ms; the first onset 30 to 90 ms after the first word).
- **Not verified here:**
  - **The card:** determinism on the card and the card time, which need the GPU and a note to Code A.
  - **Arm 2** (EfficientAT `mn10_as`): not fetched yet. With these labels its decoding would hit the same limit.
  - **Arm 3** (Spiking-LEAF): needs a licensed speech set, its size and licence stated, and Nick's yes.
  - SST+ with babble at 0 dB, and the /d/ against /b/ order: not measured yet.
  - The cross-check of the word times against 0098's engine.
- **Found on the way:**
  - The order's 8 kHz top is the Nyquist frequency at 16 kHz; the top channel is at 7.5 kHz.
  - A static rate-level curve on the instantaneous hair-cell output kills phase locking at saturation (vector
    strength 0 at 1.6 kHz on a synthetic vowel). Real fibres keep their timing, so the level and the timing are now
    separate.
- **Proposal (for Cowork and Nick):**
  - Count ElevenLabs' readings as spent: they are development material now.
  - Then, before a second read:
    - (1) amend the locking line to the fine structure (under 2 kHz >= 0.3, over 4 kHz <= 0.1, against the nearest
      harmonic). The pitch can stay reported, or be read as envelope locking in the mid channels.
    - (2) give the labels a phone-level alignment: ElevenLabs' character timestamps, if the API returns them, or a
      forced aligner (a download: its size and licence first).
    - (3) redesign the octopus cells for speech, on the ElevenLabs readings: a lower rise, and a shorter adaptation
      that still holds the steady-vowel line.
  - Then read Nick's own readings (none have landed yet) once, as the held set.

### Step 1's redo (Code B, 2026-12-12): the development read. Every line met but the decoding; the redo's premise does not hold
On ElevenLabs' 14 readings (7 voices, development material). Nick's readings are not read.
- **Built:**
  - the octopus cells, redesigned on these readings (`63fb785`;
    [log](../../validation/logs/hearing_0131_octopus_dev_2026-12-12.json));
  - the phones placed by ElevenLabs' character times through a letter map of the 23 words (`d44095c`);
  - the 16 readings' alignments, fetched from their history items, each matched to its own take (`912a360`);
  - `exp_0131_hearing.py --redo` (the new labels, the locking line as amended).
- **The read** ([log](../../validation/logs/hearing_0131_redo_dev_2026-12-12.json)):
  - at rest 1.9% and 1.95% (A1, STG), none saturated; deterministic;
  - **onsets 87.3%** (358 of 410; step 1, 42.9%);
  - steady vowels at most 2.8 a second a cell;
  - **locking against the nearest harmonic:** 0.34 to 0.38 under 2 kHz and at most 0.065 over 4 kHz, every reading;
  - a burst at "That" and "Look" in every reading;
  - **decoding: STG 28.8%** (A1 38.1%, the filterbank 45.0%, the majority class 38.9%; step 1: 40.2%, 46.5%, 43.5%).
- **Where the manner is lost** ([log](../../validation/logs/hearing_0131_redo_decode_2026-12-12.json); the same phones and the same
  decoder at every stage): the filterbank 43.3%, the nerve 40.7%, bushy 38.9%, chopper 39.4%, octopus 38.9%, A1 38.6%,
  STG 28.9%. With the octopus cells silenced at the sheet's input: A1 36.4%, STG 29.2%, so the redesign is not the cause.
- **What it says:**
  1. **The labels were not the limit.** Character-timed phones lift the spectrum's own reading by 1.5 points, to 45%.
     Under this protocol (a phone's mean over its span, six classes, one speaker held out, about 1,000 phones) the
     line of 50% is above what the spectrum carries. The nucleus is already at the majority class, and the sheet
     falls below it: the STG's 1,024 binary neurons, fitted on about 860 training phones, read 10 points under
     the majority class.
  2. **The burst line does not discriminate:** the STG bursts within -50 to +150 ms of 90% to 100% of all words, so
     "That" and "Look" pass by default (step 1 the same: 86% to 100%).
- **Not done, and why:** nothing is frozen and Nick's readings are not read. The decoding line cannot be met by the
  redesign as ordered, and reading the held set once would spend it on a known miss. What next is Cowork's call (the
  inbox), e.g.:
  - read the held set on the five lines that pass here, with the decoding reported, not lined;
  - first change the decoding protocol (a phone's time course rather than its mean, its neighbours' context);
  - change the STG's readout.

- **Nick's call** (2026-12-12, "rework the decoding protocol on the ElevenLabs readings first"). The decoding protocol
  is set on the development material, then frozen before Nick's readings are read once. It is written here before any
  run:
  - **features:** each phone's span cut into 1 or 3 equal parts (each part's mean), with or without its context (the
    mean of the 50 or 100 ms before and after it), and the span's log duration always;
  - **the decoder:** the same (standardized, logistic regression), its C one of 0.01, 0.1 and 1;
  - **the pick:** the protocol with the best STG reading, one ElevenLabs voice held out at a time (the simpler on a
    tie). Each stage is then reported under it, beside step 1's protocol.
  - **The line is unchanged:** manner from the STG >= 50%. On the held read, it is fitted on the 7 ElevenLabs voices
    and tested on Nick's readings.
- **The decoding protocol, reworked** (`exp_0131_decode_dev.py`;
  [log](../../validation/logs/hearing_0131_decode_dev_2026-12-12.json); the grid and the pick as written above, before the run):
  - **The pick:** one mean over the span, 50 ms of context on each side, the log duration, C = 0.01: **STG 44.8%**
    (by voice 39.6% to 50.7%). The grid's 18 STG readings run from 29.0% to 44.8%. Context is what counts: every
    protocol without it reads 29% to 34%, every one with it 38% to 45%. Three parts over one adds nothing.
  - **Each stage under the pick** (under step 1's protocol): the filterbank 52.1% (45.1%), the nerve 55.4% (41.1%),
    bushy 54.5% (38.7%), chopper 53.9% (39.4%), octopus 40.2% (38.5%), A1 50.2% (38.1%), STG 44.8% (28.9%); the
    majority class 38.9%. Step 1's protocol here gives the STG 28.9%, the read's own 28.8%, so the two scripts agree.
  - **What it says:** under the reworked protocol the manner reaches 50% through the nerve, the nucleus and A1. **The
    STG is now where it is lost** (A1 50.2%, STG 44.8%). The decoding line is not met on the development material.
  - **The pick is frozen** for the held read as written. The grid's best sits at its edge (C = 0.01, the smallest
    tried). A smaller C was not tried: choosing it now would be a choice made after seeing the result.
  - **Not done:** Nick's readings are still not read. What next is Nick's call: rework the STG on this development
    material, or read the held set with the decoding line expected to miss.
- **Nick's call** (2026-12-12, "rework the stg"). Written before any run:
  - **The design**, after the human STG's two zones: an onset zone that answers a phrase's start after silence, and
    a sustained zone tuned to spectrotemporal features such as manner (Hamilton, Edwards & Chang 2018; Mesgarani et
    al. 2014). The STG gets two populations:
    - **onset:** a share of the layer keeps step 1's wiring (a random fan over all of A1, depressing synapses);
    - **sustained:** the rest. Each neuron has a home channel. It reads `FAN` A1 neurons within `w` channels of it
      (excitatory) and `FAN` from the next `2w` channels on each side (inhibitory, scaled by `s`). Its synapses do not
      depress, and its current is low-passed over `tau` ms.
    - Each population's offset is calibrated on silence to `REST`. A1 is unchanged, bit for bit.
  - **The grid** (16): onset share 0.25 or 0.5; `w` 1 or 3; `s` 0 or 0.5; `tau` 5 or 20 ms.
  - **The pick:** the best STG decoding under the frozen protocol (ElevenLabs' 7 voices, one held out at a time).
    It is chosen among the settings that meet, on this material, the rest line (1% to 4%, none saturated) and the
    phrase line ("That" and "Look" in every reading, as the read computes it). On a tie, the simpler: no surround,
    then the shorter `tau`, then the narrower band, then the larger onset share.
  - **Then:** the pick becomes the sheet's default; `onset=1.0` gives step 1's layer bit for bit. The full
    development read runs again (`--redo`, its decoding under the frozen protocol), then Nick's readings once.
- **The STG's first pass** (`exp_0131_stg_dev.py`; [log](../../validation/logs/hearing_0131_stg_dev_2026-12-12.json)):
  - decoding from 47.5% to **51.6%** (onset 0.5, `w` 1, `s` 0.5, `tau` 20, and `w` 3 the same);
  - the rest line met by all 16 (1.91% to 1.97%, none saturated);
  - **the phrase line missed by all 16:** "That" 14 of 14, "Look" 11 of 14, on the layer as the read computes it.
    So no setting is picked.
- **Nick's direction** (2026-12-12, a note on spiking auditory networks): a convolutional layer for spectrotemporal
  patterns, recurrence for a short-term memory (a liquid state machine) and axonal delays for coincidence. The ear has
  the front end it names (gammatone, rate and phase-locked spikes, change detectors) and integrate-and-fire neurons.
  The STG has neither delays nor recurrence. **The second pass**, written before it ran:
  - **delays:** each sustained synapse gets a fixed axonal delay drawn from 0, 10, 20, 30 and 40 ms, so a neuron reads
    a pattern over its band and 40 ms;
  - **recurrence:** each sustained neuron gets 16 synapses from the others. A fifth of the neurons are inhibitory (a
    neuron's sign is its own), four times as strong, so the two balance. One ms's spikes enter the next through a 5 ms
    synapse, and the whole is scaled by `g`;
  - **the grid** (6), on the first pass's best: onset 0.5, `w` 1, `s` 0.5, `tau` 20; delays none or up to 40 ms; `g` 0,
    0.5 or 1 (no delays and `g` 0 is the first pass's own setting, so it should give 51.6% again);
  - **the pick:** as the first pass's; the phrase line also read on each population alone, reported.
- **Found: the phone ends were wrong** (Code B, 2026-12-12). In these Flow history items, ElevenLabs'
  `character_end_times_seconds` hold each character's duration (start plus it is the next start, in all 16 files). I
  read them as end times, so every character-timed phone spanned about 1 ms. **Void:** the decoding numbers of the
  development read (28.8%), of the by-stage read, of the protocol grid (its pick, 3769ec2, is not frozen) and of the
  STG's first pass (51.6%). **Stand:** the onset, locking, rest and phrase lines, which do not use phone ends.
  - The fix: the fetch makes durations absolute and says so in each file (`ends_given_as`). The reader refuses an
    end before its start. Both are tested. The 16 files were fetched again: phones now last 13 to 200 ms (median
    60), and the word ends match the manifest's.
  - The phrase line on each population ([log](../../validation/logs/hearing_0131_stg_phrase_2026-12-12.json); starts only, it stands):
    on the layer "Look" 11 of 14 in all 16 settings; on the onset population alone 14 of 14 in all 16; the onset
    population bursts at 94% of the other words, the layer at 40% to 56%.
- **The round** (Nick, 2026-12-12, "One more cortex round", through Cowork: one bounded rework of the STG's readout,
  its grid here before it runs, a C below the last grid's edge included, ElevenLabs' readings only, one voice held
  out at a time; then freeze and Nick's readings once, pass or fail). Written before any of it runs:
  1. **the protocol grid again**, on the fixed labels, exactly as written (8ea2082), to a new pick;
  2. **the STG's first pass** (ea9f732, its 16 settings); then **the second pass** (4d754d2: delays none or up to
     40 ms, `g` 0, 0.5 or 1) on the first pass's best. Every setting is decoded under the new protocol at three Cs:
     the protocol's own, 0.003 and 0.001;
  3. **the pick**, over every setting and C of both passes: the best decoding among those meeting the rest line and
     the phrase line as the read computes it (on the layer). If none meets the phrase line, the pick is among those
     meeting the rest line, and the held read reads the phrase line on the layer as before: a miss stays a miss,
     unless Nick and Cowork say how it is read before the held read. On a tie, the simpler: the protocol's own C
     before a smaller one, then the passes' own orders. The first pass's best (for the second pass's base) is chosen
     by the same rule;
     - **Amended** (Nick, 2026-12-14, "Restart; read on onset cells"; written before the round restarts): the
       phrase line in this pick, in the development read again and in the held read is read on the onset
       population, as the acceptance line now says. The layer's count is reported beside it;
  4. **freeze:** the sheet's defaults become the pick, and the protocol's C becomes the pick's; the full development
     read again (`--redo`); then Nick's readings once.
- **The round, run** (Code B, 2026-12-14; after Nick's "Restart; read on onset cells", `4c32473`; ElevenLabs' 7
  voices, 1,008 phones, one voice held out at a time; Nick's readings not read):
  1. **The protocol grid** on the fixed labels ([log](../../validation/logs/hearing_0131_decode_dev_2026-12-14.json)): the
     pick is **3 parts, 50 ms of context, C = 0.1**. Under it: the filterbank 53.8%, the nerve 61.6%, bushy 55.0%,
     chopper 53.9%, octopus 45.2%, A1 53.7%, step 1's STG 48.8% (step 1's protocol: 50.1%, 53.9%, 48.6%, 51.8%, 38.3%,
     47.6%, 42.1%); the majority class 38.9%.
  2. **The STG's two passes** ([log](../../validation/logs/hearing_0131_stg_round_2026-12-14.json); 63 rows, each setting
     at C 0.1, 0.003 and 0.001):
     - the first pass's 16: 51.0% to 56.9%, every one meeting the rest line (1.91% to 1.97%) and the phrase line on
       the onset cells ("That" and "Look" 14 of 14). Its best: onset 0.5, `w` 1, `s` 0.5, `tau` 5 ms (56.9% at
       C = 0.003);
     - the second pass on it: delays up to 40 ms without recurrence 57.6% to **59.7%**; recurrence costs (`g` 0.5:
       48.6% to 51.9%; `g` 1: 46.1% to 48.2%) and its rest is out of band with `g` 1 (0.98% without delays, 8.43%
       with), so 6 rows miss the rest line;
     - on the layer, "Look" is 11 of 14 without recurrence and 0 of 14 with it; on the onset cells 14 of 14 in all 63.
  3. **The pick:** onset 0.5, `w` 1, `s` 0.5, `tau` 5 ms, **delays up to 40 ms, no recurrence, C = 0.1: STG 59.7%**
     (by voice 54.2% to 66.7%; the onset cells alone 47.3%, the sustained alone 54.9%). It meets the rest and phrase
     lines; **the decoding line (>= 50%) is met on the development material.**
  4. **Frozen** (this commit, before the development read again): the sheet's defaults are the pick
     (`cubbyllm/ear/cortex/sheet.py`; `onset=1.0` is still step 1's layer, bit for bit), the decoding protocol is the
     grid's pick (`exp_0131_decode_dev.FROZEN`), and the read (`exp_0131_hearing.py --redo`) reads the phrase line
     on the onset cells, the layer's beside it. The earlier scripts name their sheet as they ran (`onset=1.0`; the
     round's first pass without delays). Next: the development read again, then Nick's readings once, when they land.
- **The development read again, frozen** ([log](../../validation/logs/hearing_0131_redo_dev_2026-12-14.json); the 14
  readings, CPU, 129 s of simulation): **every line met.**
  - at rest 1.94% and 1.97% (A1, STG), none saturated; deterministic;
  - onsets 87.3% (358 of 410); steady vowels at most 2.8 a second a cell;
  - locking against the nearest harmonic 0.34 to 0.38 under 2 kHz, at most 0.065 over 4 kHz;
  - the phrase line on the onset cells: "That" 14 of 14, "Look" 14 of 14 (the layer 14 and 11);
  - **decoding: STG 59.9%** (A1 54.1%, the filterbank 53.7%; the majority class 38.9%).
  - **Still true:** the onset cells burst at 90.5% to 100% of the other words too, so the phrase line passes but does
    not tell a phrase's start from a word's (as in step 1 and the first redo).
  - **Next:** Nick's readings, read once with everything as frozen here (fitted on the 7 ElevenLabs voices, tested on
    his). They have not landed yet (Cowork has reminded him). The line is not changed; the held read's Report gives
    the onset cells' burst rate on the other words beside the phrase line, so its pass is read for what it is
    (Cowork, 2026-12-14). The read logs it per reading (`burst_other_words`).

### Step 1's redo, the held read (Code B, 2026-12-16): Nick's readings, read once. **Kill reached on two lines**

- **The material:** Nick's three takes, recorded on his phone (`nick_take1..3.wav` in the ear store, 16-bit mono,
  48 kHz; 12.56 s, 11.37 s and 13.42 s; peaks -1.3, -0.6 and -0.1 dBFS; none clipped).
  - **Labels:** ElevenLabs' forced alignment of each take to the pangram, fetched and frozen before the read
    (`fetch_0131_alignments.py --nick`). Each covers the 23 words. Its loss is 0.69, 0.61 and 0.61.
  - **No take is cut:** the last word ends 1.7 s, 1.3 s and 1.9 s before the file does.
  - **The first fetch was refused** (HTTP 401: the key lacked the `forced_alignment` permission). Nick enabled it and
    the second fetch ran.
  - The log keeps each alignment's SHA-256.
- **The read:** `exp_0131_hearing.py --redo --held` (`05aa222`, committed before it ran), CPU. The lines are read on
  his three takes alone. The decoder is fitted on the 7 ElevenLabs voices (1,008 phones) and tested on his takes
  (216 phones). The 14 development readings, recomputed alongside, match the committed development log in every field
  but wall time.
- **The results** ([log](../../validation/logs/hearing_0131_held_2026-12-16.json)):

  | line | Nick's takes | development (frozen) | |
  |---|---|---|---|
  | at rest (A1, STG) 1% to 4%, none saturated | 1.94%, 1.97%, none | the same (no audio) | met |
  | deterministic | yes (take 1 twice) | yes | met |
  | **onsets >= 80% with an octopus spike within 10 ms** | **69.1%** (56 of 81: 18/31, 16/26, 22/24) | 87.3% | **missed** |
  | steady vowels <= 10 a second, each cell | at most 1.96 | 2.8 | met |
  | locking under 2 kHz >= 0.3 (nearest harmonic) | 0.40, 0.41, 0.39 | 0.34 to 0.38 | met |
  | locking over 4 kHz <= 0.1 | 0.098, 0.062, 0.038 | at most 0.065 | met (take 1 at the edge) |
  | phrase: a burst at "That" and at "Look" (onset cells) | 3 of 3, 3 of 3 | 14 and 14 of 14 | met |
  | **manner from the STG >= 50%** (fitted on ElevenLabs, tested on Nick) | **38.4%** (36.1%, 40.3%, 38.9%) | 59.9% (one voice held out) | **missed** |

  - **Reported beside the phrase line (Cowork, 2026-12-14):** the onset cells burst at 90.5% of the other words in
    each take. The layer as a whole bursts at neither "That" nor "Look" in any take. So the phrase line's pass does
    not tell a phrase's start from a word's, as on the development material.
  - **The decoding sits at the majority class** (38.9% of Nick's phones are vowels). A1 reads 39.8% and the raw
    filterbank 44.0%. What the STG learns from ElevenLabs' seven synthetic voices does not carry to a phone recording
    of a real voice. The filterbank carries a little more.
  - **The onsets:** take 3 reaches 22 of 24, takes 1 and 2 only 18 of 31 and 16 of 26. Takes 1 and 2 have more
    detected onsets per second, in rooms whose noise is louder (take 1's floor is the highest). This suggests the
    onset detector marks noise events the octopus cells rightly ignore. That is a reading of the counts, not checked
    (no audio is kept or listened to). The line is read as written.
  - **Reported:** the choppers follow the spectrum at r = 0.74, 0.74 and 0.71. PV+ onset latency is 21 to 31.5 ms.
    The CPU time is about real time (12.8 s, 11.4 s and 13.4 s for 12.6 s, 11.4 s and 13.4 s of audio).
- **The held set is spent.** Per the round's terms ("then freeze and Nick's readings once, pass or fail"), nothing is
  tuned after it. H-S18's status is Cowork's to record.
- **What the read suggests (for Cowork and Nick, not done):**
  - the development material (synthetic voices, clean) does not stand in for a phone recording in a room;
  - a next round, if there is one, needs real voices in its development set (more of Nick's readings, held apart
    from a fresh held set), and the onset line needs a detector that is not moved by room noise, set on development
    material;
  - the filterbank decoding beating the STG's on the held set is the plainest sign of where the loss is.

### Step 1's second redo: real voices (proposed by Code B, 2026-12-16, from Cowork's round of 06:48). **Written before any run; Cowork's yes on 2026-12-16 at 07:08**

Nick asked how we fix it. This round goes after the held read's two losses:
- **the decoding:** what the STG learned from seven clean synthetic voices did not carry to a phone recording in a
  room, and the raw filterbank read more than the STG did;
- **the onsets:** the yardstick, energy jumps in the waveform, seems to count room noise.

Nothing below runs until Cowork says yes; then the round is set on development material, frozen, and read once on a
fresh held set.

**1. The development material** (all off the repo; licences recorded; sizes as listed before fetching; with Nick's
pointers through Cowork, 2026-12-16 06:52 and 06:53):
- **English: LibriSpeech dev-clean and dev-other** (OpenSLR SLR12, CC BY 4.0, credited; 337 MB and 314 MB).
  - LibriVox volunteers reading at home on their own microphones: 40 and 33 speakers. "Other" holds the harder,
    noisier readers.
  - Two utterances per speaker, picked by a fixed seed before anything is read: 146 utterances, about 30 minutes.
  - train-clean-100 (6.3 GB, 251 speakers) only if the development read needs more voices. It is written here before
    it is fetched.
- **French: Multilingual LibriSpeech's French dev, test and 9-hour sets** (`facebook/multilingual_librispeech` on
  Hugging Face, CC BY 4.0, credited; 157, 158 and 142 MB).
  - LibriVox readings already cut into utterances, each with its transcript and speaker id.
  - The same picking: two utterances per speaker, by a fixed seed.
  - The held set is English, so French is development only. It widens the voices, and the read reports whether the
    manner holds across the two languages.
- **LibriVox's catalog** (`mrfakename/librivox-full-catalog-archive`, CC0; 1.2 MB, 19.2K books, no audio), only for
  readers neither set covers, and not in the first pass.
  - Picked by reader, not by book: one section per reader, a few minutes of it. The readers of each section come from
    LibriVox's own API.
  - Its sections run a chapter long, too long for the aligner. Each is cut at the pauses that 0098's local engine
    (Parakeet TDT 0.6B v3, CC BY 4.0) finds, and the engine's words are matched to the book's text from Project
    Gutenberg. A piece whose words disagree with the book's beyond a share set before any read is dropped, and the
    count is reported.
  - LibriVox puts its recordings in the US public domain.
- **The speakers are listed.**
  - Every speaker and reader id used (numbers only) goes in a committed list, `validation/hearing_0131/speakers.json`,
    made before any read. No voice is in development and in a held set.
  - LibriSpeech and MLS both come from LibriVox. Where their ids can be matched to one LibriVox reader, they are, and
    the check is reported.
- **Common Voice: blocked; a question for Cowork and Nick.**
  - Since October 2025 it is downloaded only through a Mozilla Data Collective account, under that site's terms of
    service.
  - English's scripted release is about 87 GB. A spontaneous-speech English set exists (CC0, about 18 hours), behind
    the same account.
  - The account and its terms are Nick's to take. Without Common Voice the round runs on LibriSpeech, which has more
    quiet rooms and fewer phones than Common Voice.
- **ElevenLabs' seven readings** stay as one more development voice, as Cowork said.
- **Proposed: Nick's three spent takes join the development set.**
  - Their held read is recorded, and nothing was tuned on them. They are the only phone recordings in a real room we
    have.
  - The fresh held set (section 6) replaces them as the test.
  - If Cowork says no, they stay out.

**2. The labels: a local forced aligner** (no outside service).
- **The aligner:** Montreal Forced Aligner (MIT), with its English (US) ARPA acoustic model and dictionary (CC BY 4.0;
  the model is trained on LibriSpeech).
  - It installs through conda (conda-forge). This machine has no conda, so Miniforge goes in first (local and free;
  about 3 GB with the aligner's environment, on the system disk).
  - conda-forge's Windows build may lag the newest release. The version used is recorded.
- **French:** the aligner's French MFA acoustic model and dictionary (CC BY 4.0).
- **The phones:** each aligned ARPA phone maps to its manner by the fixture's existing table (the same ARPAbet
  alphabet, so no new mapping is written). French phones get their own table, committed before any read:
  - the nasal vowels are vowels;
  - /j/, /w/, /ɥ/ and /l/ are approximants;
  - /ʁ/ is a fricative.
- **Every set is aligned the same way:** LibriSpeech, ElevenLabs' readings, Nick's takes, and later the held set. The
  held set's alignments are made and frozen before anything reads its audio through the cochlea, and are checked only
  for covering the sentence's 23 words.
- **The files go on the system disk,** in `$CUBBY_SPEECH` (a new folder variable; its path goes in `CLAUDE.local.md` and
  `paths.local.json`). The two data disks have 9.4 GB and 6.6 GB free, too little under the rule of three times the
  size; the system disk has 135 GB.

**3. Noise and rooms.**
- **The source: OpenSLR SLR28, "RIRS_NOISES"** (Apache 2.0; one 1.3 GB zip).
  - Real room impulse responses, from the RWCP, REVERB 2014 and Aachen AIR sets.
  - Point-source noises taken from MUSAN.
- **In place of MUSAN itself,** whose one 11 GB archive is over my 10 GB line and would need 33 GB free on a disk.
  If Cowork wants MUSAN in full, that is Cowork's go (up to 50 GB), on the system disk.
- **The mix:** each development utterance is kept clean, and also reverberated through one real room response and
  mixed with one noise at 20, 10 and 5 dB SNR. The response, the noise and the offsets are chosen by a fixed seed and
  written to a manifest before any read.
- **The pathway's noise handling: an efferent reflex** (the medial olivocochlear system), in `cubbyllm/ear/cortex/`.
  - A per-channel floor estimate (the minimum of the smoothed envelope over about a second) turns down the inner hair
    cell's drive in that channel.
  - Its attack and release take hundreds of milliseconds; its most attenuation is a few tens of dB.
  - Its constants are set on the development material only, and it is off by default (a meta key at its default).
  - With the reflex off, the cochlea is unchanged bit for bit (a test pins it).

**4. The onset yardstick.**
- **The new onsets:** the aligner's word starts and syllable starts, in place of energy jumps. A syllable start is
  the start of the consonants before each vowel inside a word, or the vowel itself when none come before it.
- **The tolerance: a question for Cowork.** The aligner's boundaries fall on a 10 ms grid, so one frame of label error
  costs a whole window. Option A keeps the window at "an octopus spike within 10 ms after". Option B widens it to
  "from 10 ms before to 10 ms after". I'd write B, and report A beside it. Either way it is fixed before any run.
- **The steady-vowel line** reads its vowels from the aligner's spans.

**5. Each layer earns its place** (development material only, before any held read).
- **Decoding read at three levels:** manner, at the filterbank, A1 and the STG. One speaker is held out at a time,
  both clean and in each noise.
- **The gate:** the STG must beat the filterbank on the clean development material, and not fall below it at 10 dB.
  If it does not, the STG's learning gets fixed (reworked on development material) before any held read, and that
  rework is written here first.
- **Reported beside it:** A1 against the filterbank; the reflex on against off.

**6. The fresh held set.**
- Nick's pangram, five takes in different rooms, recorded once the round is frozen.
- The takes are kept unread until the read. The only exception is the aligner's labels, made and frozen first.
- Read once, pass or fail, with step 1's lines as worded, the onset yardstick of section 4, and the decoder fitted on
  every development speaker and tested on Nick's five takes.
- Other voices are added only with their owners' yes.

**7. What this needs, and in what order:**
1. Cowork's yes to the round, with answers to the questions in sections 1, 2 and 4: Common Voice, Nick's spent takes,
   the onset window, and the files on the system disk.
2. The downloads, with inbox notes and the licences recorded:
   - LibriSpeech's two dev sets (0.65 GB);
   - MLS French's dev, test and 9-hour sets (0.46 GB);
   - SLR28 (1.3 GB);
   - Miniforge and the aligner (about 3 GB, software);
   - the aligner's English and French models;
   - the data comes to 2.4 GB, or 8.7 GB with train-clean-100.
3. The alignments and the noise manifest, committed (names and numbers only).
4. The reflex and the onset yardstick, with tests.
5. The development read.
6. The freeze (committed).
7. Nick's five takes, recorded.
8. The held read, once.

The CPU runs at about real time, so a development pass over the clean and noisy sets (about 2 hours of audio) takes
about 2 hours on six threads. The card is not needed.

**8. Cowork's answers (2026-12-16, 07:08), written in before any run.**
- **Yes** to the round as written in `a1718a3`, and to:
  - SLR28 in place of MUSAN;
  - `$CUBBY_SPEECH` on the system disk;
  - Miniforge and the aligner;
  - onset window B, with A reported beside it;
  - the noise reflex off by default and set on development material only;
  - the gate before any held read.
- **Nick's three spent takes join development.** Their held read stands as recorded. They are aligned again by the
  local aligner, like every other set.
- **Common Voice stays out** (it needs Nick's account).
- **The go:** up to 15 GB for this round, on `$CUBBY_SPEECH`. The licences are recorded in master's rights file by Cowork.
- **Added (Nick): WorldSpeech's `fr_ca` test split** (`disco-eth/WorldSpeech` on Hugging Face; 10.9K segments, 1.4 GB in
  11 files; CC BY-NC 4.0).
  - Sittings of the Assemblée nationale du Québec, at 24 kHz. Each segment carries the Journal des débats text, an
    ASR text, and the CER between the two. It gives Québec French, which MLS lacks.
  - **Development only,** and never in weights that are sold.
  - **The CER line, set before reading:** a segment is kept if its CER is at most 0.05. The aligner gets the
    Journal's text. A segment the aligner fails on is dropped, and the count is reported.
  - **No speaker ids:** the sitting is the unit. Up to four segments per sitting are taken, by a fixed seed, and the
    sittings are listed in `speakers.json`.
  - **Held out by sitting, not by speaker.** Members speak in many sittings, so this read is not a speaker
    hold-out. It is reported beside the gate, not counted in it. The gate is read on the sets held out by speaker:
    LibriSpeech, MLS, ElevenLabs' voices, and Nick's takes as one speaker.
  - `ca_fr` (1.2M segments, 159 GB, earlier sittings) is left for later.

**9. Details fixed before any read (Code B, 2026-12-16), from building the picks** (`validation/hearing_0131/speakers.json`).
- **The picks** (seed 131):
  - LibriSpeech: 73 speakers, 146 utterances, 17 min.
  - MLS French: 66 speakers, 132 utterances, 33 min.
  - ElevenLabs: 7 voices, 14 readings.
  - Nick: 3 takes.
  - WorldSpeech: 5,467 of 10,919 segments under the CER line; 304 sittings, 1,184 segments, 5.9 h.
- **A sitting** is the date and the room in the video's name (`20251210_CH`). Committees sit in many rooms, so there
  are 304, not the few dozen expected. How much of WorldSpeech is read is a question for Cowork, and it is answered
  before the read.
- **The onsets** (section 4): every word start and every syllable start from the alignment. Two onsets closer than
  20 ms count once. Phones the aligner marks `spn` (spoken noise, or a word not in its dictionary) give no syllable
  start and no manner.
- **The steady vowels:** the aligner's vowels of 80 ms or more.
- **The labels:** the aligner's own phones; a word not in its dictionary is aligned as `spn`. ARPA stress digits are
  stripped before the fixture's table; French phones go through `manner_fr.json`.
- **The noise** (section 3; `validation/exp_0131_noise.py`, its manifest `validation/hearing_0131/noise.json`, seed 131):
  - each utterance gets one real room response (`real_rirs_isotropic_noises/rir_list`) and one background noise (the
    point-source noises marked background, and the rooms' own isotropic recordings), and a start point in the noise;
    the same pair serves the three levels;
  - the response's first channel, shifted so its strongest peak (the direct path) falls at 0, so the aligner's times
    hold; the noise looped when shorter; the SNR is taken over the whole utterance.
- **The reflex's constants** (section 3; `validation/exp_0131_reflex_set.py`, written to
  `validation/hearing_0131/reflex.json` and committed before the read):
  - each channel's floor of reference is the 95th percentile of its floors over the gate's sets, clean, through the
    cochlea's front only; the other constants stay at `reflex.DEFAULT`;
  - no noisy material and no decoding result enters the setting.
- **The decoding at this size** (section 5): 147 speakers and about 37,000 phones make one model per held-out speaker
  too slow on this CPU (A1's features hold 10,241 numbers a phone). So:
  - at most 100 phones a speaker, picked by seed 131;
  - ten folds by speaker: no phone is predicted by a model that saw its speaker;
  - the protocol (`FROZEN`) is unchanged. Flagged to Cowork; nothing before the decoding depends on it.
- **What is read:** the gate's sets, clean and at 20, 10 and 5 dB, the reflex off and on.
- **WorldSpeech (Cowork, 07:48: one segment a sitting):** the first of each sitting's seeded picks that the aligner
  aligned, listed in `validation/hearing_0131/worldspeech_one.json` (304 segments, 1.54 h) before any read. Read
  clean and at 10 dB, the reflex off (the gate's two conditions), on three processes so Code C's run can share the
  CPU. Its 18 segments over 30 s are read one at a time (the longest needs about 8 GB). Ten folds by sitting.
- **The folds (Cowork, 07:48: yes):** at most 100 phones a speaker, ten folds by speaker, `FROZEN` unchanged.
  An utterance the aligner fails on is dropped and counted.
- **The alignments:** every gate utterance (295 of 295); WorldSpeech 1,182 of 1,184 (2 dropped). The aligner marked
  0.4–0.5% of LibriSpeech's words `spn`, 1.8–2.4% of MLS's, none of ElevenLabs' or Nick's.
- **Found before the read: section 4's yardstick measures the wrong event** (Code B, 2026-12-16, 07:46; development:
  Nick's take 1).
  - Only 3 of the aligner's 28 onsets have an octopus spike within ±10 ms. The aligner starts a stop at its closure
    (silence), and the burst comes 30–100 ms later; the octopus cells fire at the burst (K +36 ms, D +43 ms, B +48 ms),
    as step 1's energy jumps do. No onset detector could meet the line against these starts.
  - The cache keeps every octopus spike and the clean speech's energy onsets, so the yardstick Cowork picks is scored
    without running the audio again. None is scored before the pick. Proposed: (b) the energy jumps with an aligned
    word or syllable start within 50 ms before them; (c) the aligned vowel starts; (a) as written. A chance line beside
    it (the spikes shifted by a random offset).

**10. The development read: the gate missed** (Code B, 2026-12-16, 11:08;
[`hearing_0131_dev_2026-12-16.json`](../../validation/logs/hearing_0131_dev_2026-12-16.json)).
- **The audio:** 295 utterances (52.3 min; 147 speakers), clean and at 20, 10 and 5 dB, the reflex off and on: 2,360
  items, no errors. Decoded so far: clean and 10 dB with the reflex off (13,971 phones after the cap).

  | manner, ten folds by speaker | filterbank | A1 | STG | majority class |
  |---|---|---|---|---|
  | clean | **77.9%** | 66.9% | 64.1% | 41.3% |
  | 10 dB | **69.9%** | 53.7% | 50.5% | 41.3% |

  By language, clean: filterbank 75.2% English, 81.0% French; STG 62.7% and 65.7%.
- **The gate is missed on both counts:** the STG is 13.8 points under the filterbank clean, and 19.4 under it at 10 dB.
- **The reflex on, beside the gate** (its constants by section 9's rule): the STG reads 64.0% clean (64.1% off) and
  49.6% at 10 dB (50.5% off). The filterbank is the same either way (77.9%, 69.9%), as it should be: the reflex acts
  after the basilar membrane. The reflex as set does not help, and it slightly hurts at 10 dB.
- **Every condition** (every noisy one is reverberated too, so most of the drop from clean to 20 dB is the room):

  | the gate's sets | clean | 20 dB | 10 dB | 5 dB |
  |---|---|---|---|---|
  | filterbank | 77.9% | 71.7% | 69.9% | 68.1% |
  | A1, reflex off / on | 66.9 / 66.8% | 56.0 / 55.2% | 53.7 / 52.5% | 50.8 / 50.5% |
  | STG, reflex off / on | 64.1 / 64.0% | 52.8 / 52.1% | 50.5 / 49.6% | 47.0 / 46.5% |

- **WorldSpeech, beside the gate** (304 sittings, one segment each, 92.3 min; 28,847 phones after the cap; ten folds by
  sitting, so not a speaker hold-out): filterbank 79.7%, A1 63.2%, STG 60.4% clean; 70.3%, 50.1% and 49.2% at 10 dB
  (majority 44.3%). The same order as the gate: Québec parliament French reads like the gate's sets.
- **The loss is mostly before the STG.** A1 is already 11.0 points under the filterbank clean, and the STG loses 2.8
  more. So section 5's remedy, reworking the STG's learning, aims at the wrong stage. The STG has no learning (fixed
  random sparse weights from A1), and it cannot read what A1 no longer carries.
- **The onsets as written** (section 4's yardstick, kept beside): 10.7% in window B, 5.7% in A (clean); this confirms
  the flaw found before the read (above). Cowork's choice of yardstick is open.
- **Proposed next, before any rework is written (a question for Cowork):** find where the information goes.
  - The same clean gate material, decoded under `FROZEN` (ten folds, the cap) at every stage: the hair cell's output
    (dB, no spikes), the nerve's rates (before the spike draw), the nerve's spikes, the bushy and chopper cells, A1,
    the STG. The filterbank's 77.9% is the reference.
  - The first stage more than 3 points under the filterbank is where the rework goes. My guess, to test, not to
    act on: the spike draw. The nerve has 6 fibres a channel (384 in all), where a human ear has thousands, so each
    phone's counts carry a lot of sampling noise.
  - About 1 h on three CPU processes, and nothing reads a held set.

**11. Two diagnostics, and the rework's grid, written before any rework runs** (Code B, 2026-12-22;
[`hearing_0131_diag_2026-12-22.json`](../../validation/logs/hearing_0131_diag_2026-12-22.json); development material
only).
- **The spiking health** (ten development utterances, clean): the cells are not too sparse; they fire too much and vary
  too little. My guess in section 10 (the nerve's 6 fibres) is not where to start.

  | | mean rate | dead | over 150 a second |
  |---|---|---|---|
  | A1 (2,048) | 92 Hz (9.2% of neurons a ms, against the 2% it is calibrated to at rest) | 0% | 4% |
  | STG onset half (512) | 25 Hz, P10 to P90 only 21 to 28 | 0% | 0% |
  | STG sustained half (512) | 205 Hz | 0% | **90%** |

- **Why, from the code:**
  - **Sustained:** 64 excitatory synapses (about +8 in all) against 64 surround synapses at half the weight (about
    -4): a net gain of about +4 on A1's mean rate, so A1's 92 Hz pins them near their ceiling.
  - **Onset:** U = 0.3 and 400 ms recovery at about 0.092 A1 spikes a ms leave a synapse's resource at
    1 / (1 + 0.3 × 0.092 × 400) ≈ 0.08; the drive (rate × resource) is then nearly independent of the rate.
- **The confusion by class** (recall; ten folds by speaker, the cap):

  | | vowel | stop | fricative | affricate | nasal | approximant |
  |---|---|---|---|---|---|---|
  | filterbank, clean | 92.6% | 77.4% | 74.3% | 31.0% | 63.7% | 42.5% |
  | A1, clean | 82.6% | 66.5% | 66.0% | 15.9% | **40.3%** | 33.0% |
  | STG, clean | 80.3% | 67.5% | 61.3% | 15.9% | **35.7%** | **25.7%** |
  | filterbank, 10 dB | 91.3% | 66.0% | 61.6% | 15.9% | 45.8% | 32.0% |
  | A1, 10 dB | 75.0% | 45.4% | 51.1% | 3.5% | 21.1% | 20.1% |
  | STG, 10 dB | 69.6% | 44.4% | 45.2% | 6.2% | 25.5% | 20.0% |

  Clean, the STG loses most on the steady voiced classes (nasals -28, approximants -17). At 10 dB, A1 already loses
  what the STG loses. **A1 clean already loses 23.4 points on nasals** (approximants 9.5): by the rule below, stage A
  runs.

**The rework's grid** (Nick's go, 2026-12-23: "run it"; written before any of it ran). All off by default (meta keys at today's values,
today's outputs bit for bit), development material only.
- **The split, so the pick is not read on the material it was picked on:** the gate's 147 speakers split by seed 131
  into a tuning half (74) and a check half (73). The grid is decoded on the tuning half; the check half is read once,
  after the pick is frozen, and the gate (STG above the filterbank clean, not under it at 10 dB) is read there.
- **Stage A, A1's gain set on speech** (runs only if A1 clean loses 15 points or more against the filterbank on nasals
  or approximants): A1's offset calibrated so that 2%, 3% or 5% of its neurons fire a ms over the tuning half's clean
  speech, in place of 2% on silence. Three points; A1 and the STG decoded, clean and 10 dB.
- **Stage B, the STG on the A1 that stage A leaves:**
  - the surround's weight: 0.5 (today) or 1.0 (excitation and inhibition balanced);
  - ON/OFF pairs: none (today) or each sustained neuron paired with one of the opposite sign, so a dip (a nasal's
    antiformant) drives a neuron too;
  - the onset synapses' depression (U, recovery): (0.3, 400 ms) today, (0.09, 90 ms), (0.2, 125 ms). At 92 Hz and at
    25 Hz these leave the resource near 0.57 and 0.62;
  - each population's offset calibrated so 2% fire a ms over the tuning half's clean speech;
  - 2 × 2 × 3 = 12 points. A1's spikes are computed once an utterance and kept, so a point costs only the STG layer.
- **The pick:** the point with the highest mean of the STG's clean and 10 dB accuracy on the tuning half. Within 0.5
  points of it, the one with fewest changes from today.
- **Stage C, a tonic stream in A1** (16 of its 32 neurons a channel without the 300 ms subtraction), only if the steady
  classes still trail the filterbank by more than 10 points after stage B. Its own grid would be written here first.
- **Then:** the freeze (committed), the check half read once, and the gate read there. Only then Nick's five new takes.
- **Cost:** stage A about 2 h on three processes; stage B about 3 h; no card.

**12. Stage A read, and A1 pooled** (Code B, 2026-12-23; the tuning half, 74 speakers;
[`hearing_0131_stage_a_2026-12-23.json`](../../validation/logs/hearing_0131_stage_a_2026-12-23.json),
[`hearing_0131_pooled_2026-12-23.json`](../../validation/logs/hearing_0131_pooled_2026-12-23.json)).

| tuning half | STG clean | STG 10 dB | mean (the pick's measure) | A1 clean | A1 10 dB |
|---|---|---|---|---|---|
| filterbank | 77.6% | 68.2% | | | |
| today (A1 set at rest) | 65.0% | 52.0% | 58.5% | 67.4% | 54.7% |
| A1 at 2% on speech | 66.4% | 53.2% | **59.8%** | 70.0% | 54.9% |
| A1 at 3% on speech | 66.7% | 52.6% | 59.6% | 70.2% | 54.6% |
| A1 at 5% on speech | 66.1% | 52.7% | 59.4% | 70.1% | 54.1% |

- **The pick: A1 at 2% on speech** (offset -0.104). It gains 1.3 points of STG, and almost nothing at 10 dB: the
  calibration closes little of the gap.
- **A1 pooled by channel** (from the cache, no audio; 64 values a window in place of 2,048): 68.6% clean and 55.2% at
  10 dB today; **71.9% and 59.9%** at the pick. With A1 set on speech, pooling adds 5 points at 10 dB, so part of the
  noise loss was the readout (10,241 sparse columns under C = 0.1), not lost information. Pooled, A1 is still 5.7
  points under the filterbank clean and 8.3 at 10 dB: the rest is lost before the readout.
- **Next:** stage B (the STG's grid) on the pick. Because the readout matters, stage B's report gives the STG pooled
  beside the STG as read (pooled by home channel for the sustained half), the pick still made on the STG as read.
- **Stage B's grid, amended before any of it runs** (Code B, 2026-12-23). The depression points were written for A1 at
  92 Hz; at the pick A1 runs near 20 Hz (2% a ms), where (0.09, 90 ms) leaves a resource of 0.86, barely depressing.
  - The depression points become (0.3, 400 ms) today (resource 0.29 at 20 Hz), (0.2, 125 ms) (0.67) and
    (0.3, 125 ms) (0.57). Still 2 × 2 × 3 = 12 points; nothing else changes.
  - ON/OFF pairs: each OFF neuron carries its ON partner's weights negated (a dip below the surround drives it).
  - **A preflight, reported, not a pick criterion:** the spiking health on ten tuning utterances at each point (the
    sustained half's rate and share over 150 Hz; the onset half's P10 to P90 spread).
  - A1's spikes at the pick are computed once an utterance and kept, so each point runs only the STG layer. Each point's
    STG offsets are set so 2% of each population fires a ms over twenty tuning utterances' clean speech.

**13. Stage B read** (Code B, 2026-12-23; the tuning half, on stage A's pick;
[`hearing_0131_stage_b_2026-12-23.json`](../../validation/logs/hearing_0131_stage_b_2026-12-23.json)).
- **The health:** set on speech, every point's populations fire near 21 Hz, none over 150 Hz (today's sustained half
  ran at 205 Hz). The onset half's P10 to P90 stays narrow (16 to 26 Hz at the faster depressions, 18 to 24 today).
  ON/OFF pairs on today's surround leave the OFF half dead (48% of the sustained half), as a net-positive surround
  predicts; on the balanced surround none is dead.

  | point | surround / ON-OFF / depression | STG clean | STG 10 dB | mean | pooled clean | pooled 10 dB | sustained dead |
  |---|---|---|---|---|---|---|---|
  | 0 | 0.5 / no / (0.3, 400 ms) | 65.7% | 54.5% | 60.1% | 66.6% | 57.0% | 1% |
  | 1 | 0.5 / no / (0.2, 125 ms) | 65.8% | 55.1% | 60.5% | 66.4% | 57.4% | 1% |
  | 2 | 0.5 / no / (0.3, 125 ms) | 66.4% | 54.9% | 60.7% | 66.2% | 57.4% | 1% |
  | 3 | 0.5 / yes / (0.3, 400 ms) | 65.9% | 53.6% | 59.8% | 67.7% | 57.4% | 48% |
  | 4 | 0.5 / yes / (0.2, 125 ms) | 65.6% | 53.9% | 59.8% | 67.7% | 58.1% | 48% |
  | 5 | 0.5 / yes / (0.3, 125 ms) | 66.6% | 54.4% | 60.5% | 67.9% | 58.1% | 48% |
  | 6 | 1.0 / no / (0.3, 400 ms) | 68.0% | 54.3% | 61.1% | 67.1% | 56.4% | 0% |
  | 7 | 1.0 / no / (0.2, 125 ms) | 68.2% | 54.8% | 61.5% | 67.0% | 56.8% | 0% |
  | 8 | 1.0 / no / (0.3, 125 ms) | 68.7% | 54.7% | 61.7% | 67.4% | 56.9% | 0% |
  | 9 | 1.0 / yes / (0.3, 400 ms) | 67.9% | 54.2% | 61.0% | 65.6% | 54.8% | 0% |
  | 10 | 1.0 / yes / (0.2, 125 ms) | 67.8% | 53.9% | 60.9% | 66.2% | 55.3% | 0% |
  | 11 | 1.0 / yes / (0.3, 125 ms) | 68.6% | 54.9% | 61.8% | 66.3% | 55.2% | 0% |

  The filterbank on the same half: 77.6% clean, 68.2% at 10 dB.
- **The pick: point 8** (surround 1.0, no ON/OFF, depression (0.3, 125 ms)). Point 11 reads 0.07 points higher, within
  the 0.5 margin, with one change more, so the rule takes point 8. It gains 1.9 points of mean over stage A's pick
  (61.7% against 59.8%): the balanced surround gives most of it (about 2.5 points clean); the faster depression a
  little; ON/OFF pairs nothing as read.
- **The gate is still far:** point 8 trails the filterbank by 8.9 points clean and 13.5 at 10 dB. Stage B closed the
  part of the gap that was the STG's own; the rest is lost before A1's spikes.
- **Next, by the grid:** stage C (a tonic stream in A1) runs if the steady classes still trail the filterbank by more
  than 10 points at point 8. Their recall is decoded next.
- **The steady classes at point 8** ([`hearing_0131_stage_b_classes_2026-12-23.json`](../../validation/logs/hearing_0131_stage_b_classes_2026-12-23.json);
  recall, tuning half): clean, nasals 44.8% against the filterbank's 63.2% (-18.4), approximants 33.3% against 45.0%
  (-11.7), vowels 86.3% against 92.8% (-6.5). At 10 dB every class trails (nasals -22.8). Two steady classes trail by
  more than 10 points, so **stage C runs.**

**14. Stage C's grid: a tonic stream in A1, written before it runs** (Code B, 2026-12-23; under Nick's go for the
grid). Off by default (a sheet field at 0: today's A1, bit for bit).
- **The change:** in each channel, the last `tonic` of A1's 32 neurons take their drive without the 300 ms SST
  subtraction (the steady background kept); the PV gain control and everything else as today. The other neurons are
  today's (phasic).
- **The points:** `tonic` = 0 (stage B's pick as it stands), 8, 16 of the 32. Three points.
- **At each point:** A1's offset set again on speech (2% a ms, stage A's rule and calibration speech); the STG at
  point 8's settings, its offsets set on speech (stage B's rule); the tuning half read clean and at 10 dB (the reflex
  off), decoded as read and pooled, and the steady classes' recall.
- **The pick:** the highest mean of the STG's clean and 10 dB accuracy as read; within 0.5 points, the fewest tonic
  neurons.
- **Then the freeze:** the picks of stages A, B and C committed as the round's settings; the check half (73 speakers)
  read once, and the gate read there.
- **Cost:** about 2.5 h on three processes; no card; memory kept under about 9 GB (longest items first, three
  processes).

**15. Stage C read, and the freeze** (Code B, 2026-12-23;
[`hearing_0131_stage_c_2026-12-23.json`](../../validation/logs/hearing_0131_stage_c_2026-12-23.json),
[`frozen_redo2.json`](../../validation/hearing_0131/frozen_redo2.json)).

| tonic neurons a channel | STG clean | STG 10 dB | mean | nasal, clean | approximant, clean | nasal, 10 dB |
|---|---|---|---|---|---|---|
| 0 (stage B's pick) | 68.7% | 54.7% | 61.7% | 44.8% | 33.3% | 20.6% |
| 8 | 68.4% | 55.6% | 62.0% | 42.8% | 33.6% | 24.0% |
| 16 | 68.5% | 53.7% | 61.1% | 44.1% | 31.3% | 24.4% |

- **The pick: 0** (8 is 0.3 points higher, within the margin, with more change). Keeping the steady background in A1
  does not bring the nasals or approximants back, so the 300 ms subtraction is not where they are lost either.
- **Frozen** (committed before the check half is read): A1's offset -0.104 (2% on speech); the STG's surround 1.0,
  no ON/OFF, depression (0.3, 125 ms), its offsets set on speech (-0.0026 and 0.0241); no tonic neurons; the reflex
  off; the decoding as before.
- **Next:** the check half (73 speakers) read once at these settings, clean and at 10 dB, and the gate read there.

**The check half, read once at the frozen settings: the gate missed** (Code B, 2026-12-23;
[`hearing_0131_check_2026-12-23.json`](../../validation/logs/hearing_0131_check_2026-12-23.json); 73 speakers, nothing
set on them).

| check half | filterbank | STG | A1 pooled |
|---|---|---|---|
| clean | **77.4%** | 68.1% | 72.4% |
| 10 dB | **69.8%** | 56.3% | 61.2% |

- The STG is 9.3 points under the filterbank clean and 13.5 at 10 dB: the gate is missed on both counts.
- The check half reads like the tuning half (68.7% and 54.7% there), so the picks did not fit the tuning speakers.
- Against the first development read (64.1% and 50.5% on all 147 speakers), stages A to C gain about 4 points clean
  and 6 at 10 dB. A1 pooled stays above the STG: the STG still loses part of what A1 carries.
- Nick's five fresh takes are not recorded or read while the gate is missed: section 5's rule (rework first).

**16. The nerve check, written before it runs** (Nick's yes, 2026-12-23: "I accept the proposal"; development only).
- **Why:** after stages A to C the STG still trails the filterbank by about 9 points clean and 13.5 at 10 dB, and
  nasals by about 18 whatever A1 and the STG do. So the loss is before A1.
- **What:** `exp_0131_stages.py` on the tuning half (74 speakers), clean and at 10 dB (the same room and noise
  manifest), today's cochlea (the reflex off). Manner decoded under `FROZEN` (the cap, ten folds by speaker) at the
  hair cell (dB, no spikes), the nerve's rates (the spike draw's expectation), the nerve's spikes, and the bushy and
  chopper cells. The filterbank on the same half is the reference (77.6% clean, 68.2% at 10 dB).
- **How it is read:** the first stage more than 3 points under the filterbank, at each level, is where the next rework
  goes. If the rates hold and the spikes fall, it is the spike draw (6 fibres a channel); if the rates already fall,
  it is the hair cell or the rate's saturation; if both hold and the bushy or chopper cells fall, it is the nucleus.
  Nothing is tuned here.
- **Cost:** about 1.5 h on three processes, after the check half's read.

**The nerve check's result** (Code B, 2026-12-23;
[`hearing_0131_nerve_2026-12-23.json`](../../validation/logs/hearing_0131_nerve_2026-12-23.json); the tuning half).

| manner | filterbank | hair cell | nerve rates | nerve spikes | bushy | chopper |
|---|---|---|---|---|---|---|
| clean | 77.6% | 77.9% | 78.3% | **71.1%** | 66.1% | 64.8% |
| 10 dB | 68.2% | 68.8% | 68.3% | **59.9%** | 51.7% | 52.5% |

- **The cochlea is not the loss:** the hair cell and the nerve's rates match the filterbank, clean and at 10 dB.
- **The spike draw is the first stage more than 3 points under** (-7.2 clean, -8.3 at 10 dB): 6 fibres a channel
  carry too few spikes for a phone. **The nucleus loses 5 to 8 more** (bushy and chopper), most at 10 dB.
- A1's 70% and the STG's 68.7% sit near what the nucleus leaves them: the cortex layers mostly pass on a signal that is
  already degraded.
- **What this points to (a proposal, not started):** first more fibres a channel (a binomial draw at 16 kHz with the
  dead-time correction, so phase locking is kept, behind a cochlea option, off by default), then the nucleus's cells
  read again on the larger nerve. Its grid is written here before it runs.

**17. More fibres: the grid, written before it runs** (Cowork's yes, 2026-12-23 10:00; development speakers only).
- **The check half is spent** (Cowork): it is never read again for a gate. The next gated read is Nick's five fresh
  takes, once, at settings frozen before it.
- **The change** (a cochlea option, `population`, off by default: today's per-fibre draw, bit for bit):
  - each channel's fibres drawn as a population: for each spontaneous-rate class, its count of spikes a sample is
    binomial over the class's fibres, at the class's rate corrected for dead time (rate / (1 + rate × 1.75 ms), the
    absolute 0.75 ms and the relative 1 ms refractory periods together). At 16 kHz, so phase locking is kept.
  - the classes keep today's shares (1 low, 2 mid, 3 high in every 6).
  - the nucleus sees each channel's count scaled by 6 / N, so its thresholds, set on 6 fibres, keep their meaning: the
    mean drive is today's; only the sampling noise falls.
- **The points:** N = 6 a channel (the population draw at today's count: what the draw's form changes alone), 30 and
  60. Today's per-fibre nerve (the nerve check, section 16) is the reference.
- **What is read:** the tuning half (74 speakers), clean and at 10 dB, the reflex off; manner under `FROZEN` (the cap,
  ten folds by speaker) at the nerve's spikes and at the bushy and chopper cells.
- **The pick:** the smallest N whose nerve spikes come within 2 points of the nerve's rates (78.3% clean, 68.3% at
  10 dB) at both levels; if none does, the largest. Nothing about the nucleus or the cortex enters the pick.
- **Then:** the nucleus at the pick, compared with the nerve's spikes; if it still loses more than 3 points, its own
  grid is written here first. A1 and the STG are read again on the pick after that, still on the tuning half.
- **Cost:** about 20 minutes a point on three processes; no card.

**Section 17's read: the fibres** (Code B, 2026-12-23; the tuning half;
[`hearing_0131_fibres_n6_2026-12-23.json`](../../validation/logs/hearing_0131_fibres_n6_2026-12-23.json),
[`_n30_`](../../validation/logs/hearing_0131_fibres_n30_2026-12-23.json),
[`_n60_`](../../validation/logs/hearing_0131_fibres_n60_2026-12-23.json)).

| the nerve | nerve spikes, clean | 10 dB | bushy, clean | 10 dB | chopper, clean | 10 dB |
|---|---|---|---|---|---|---|
| the nerve's rates (the ceiling) | 78.3% | 68.3% | | | | |
| today: 6 fibres, each drawn with its refractory periods | 71.1% | 59.9% | 66.1% | 51.7% | 64.8% | 52.5% |
| population draw, 6 fibres | 69.2% | 55.9% | 63.8% | 48.3% | 62.4% | 47.7% |
| population draw, 30 | 74.6% | 63.2% | 53.2% | 46.4% | 68.2% | 53.0% |
| population draw, 60 | **75.4%** | **65.6%** | 40.9% | 40.2% | **70.4%** | **55.9%** |

- **The pick: 60** (no count comes within 2 points of the rates at both levels, so the rule takes the largest; 60 is
  2.9 under clean and 2.7 at 10 dB).
- **At 6 fibres the population draw is worse than today's** (-1.9 clean, -4.0 at 10 dB): the dead-time correction keeps
  the mean but not the refractory periods' regularity (a dead-time renewal process's counts have a Fano factor of
  about (1 - rate x dead time)^2, 0.4 for a busy fibre, against 1 for the binomial draw). More fibres outweigh it:
  60 gains 4.3 points clean and 5.7 at 10 dB over today's nerve.
- **The variance trap, as watched:** with the counts scaled to 6 fibres' mean but far smoother, today's bushy cells
  (a fixed threshold of 1.5) stop firing: 40.9% at 60 fibres. Section 18's under-2 kHz bushy cells, their threshold set
  on speech, are the answer the grid already holds. The choppers gain (70.4% and 55.9%, against today's 64.8% and
  52.5%) but still lose 5.0 and 9.7 points against the nerve at 60.
- **Left for later (not started):** the rest of the gap to the rates (about 3 points) would need each fibre's own
  refractory state (exact, slower), or more fibres.
- Section 18's grid started at 10:53 on 60 fibres.

**18. The nucleus's grid, written before it runs** (Nick, 2026-12-23: "write the nucleus grid now"; it runs after
section 17's fibre pick; development speakers only).
- **Why:** on today's nerve the bushy cells lose 5.0 points against the nerve's spikes clean and 8.2 at 10 dB, and the
  choppers 6.3 and 7.4 (section 16). The cells were set on synthetic sounds; on speech they clip weak channels to zero.
- **Today's cells:**
  - **bushy, one a channel:** a 0.5 ms membrane, firing at 1.5 coincident spikes, a 0.7 ms refractory period;
  - **chopper, one a channel:** the count above its spontaneous mean, minus 0.5 × its sidebands (2 to 4 channels
    away), into a 5 ms integrator firing at 1, a 1 ms refractory period.
- **The options** (nucleus options, off by default: today's cells, bit for bit):
  - **(i) sideband inhibition:** subtractive (today), or divisive: `drive / (1 + g × sidebands)`, with g set so the mean
    drive over clean tuning speech equals the subtractive one's (a rule, not a fit);
  - **(ii) chopper population:** one a channel (today), or three, at gains of 0.5, 1 and 2 times today's (staggered
    thresholds, so weak and strong channels both drive one);
  - **(iii) bushy cells:** today's, or kept only in the channels under 2 kHz (where fibres phase-lock), their threshold
    set so their mean rate over clean tuning speech equals today's bushy rate there (a rule, set on speech, not tones).
- **The points:** 2 × 2 × 2 = 8, on the fibre pick's nerve (with its count scaling).
- **What is read:** the tuning half, clean and at 10 dB, the reflex off; manner under `FROZEN` (the cap, ten folds by
  speaker) on the bushy cells, on the choppers, and on the two together (A1's input). The nerve's spikes at the pick
  are the reference.
- **The pick:** the highest mean of clean and 10 dB on the bushy and choppers together; within 0.5 points, the fewest
  changes. **The line, reported:** the nucleus within 3 points of the nerve's spikes at both levels. If it is still
  more than 3 under, that is written here before anything else is tried.
- **Then:** A1 and the STG read again on the pick's nucleus (the tuning half), and their own settings checked again
  (stage A's speech calibration, stage B's pick). Still no gated read before Nick's fresh takes, at settings frozen
  before them.
- **Watched, not picked on:** the spiking health of each population (rate, dead share, share over 150 Hz), since with
  many fibres scaled to six the counts fluctuate less and a fixed threshold can stop firing in quiet channels.
- **Section 18 amended before it runs** (Code B, 2026-12-23; a smoke test on one development take, no read): the
  divisive rule as written cannot be met. The subtractive drive's mean is pulled down by negative values, which a
  divisive drive never reaches (g ran to its bound). The chopper floors its integrator at zero, so the rule becomes:
  **g so the mean positive drive equals the subtractive one's.** The smoke test also showed the trap the grid watches:
  at 30 fibres, today's bushy cells fire at 0.8 Hz on the smoother counts, while the under-2 kHz variant, its threshold
  set on speech (0.80), fires at 94 Hz, today's rate there.
