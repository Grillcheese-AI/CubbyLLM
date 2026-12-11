# 0131 — Cubby's hearing cortex: a cochlea, the brainstem's cells and a cortex sheet, tested on Nick's pangram; then hearing itself speak
status: in progress (Code B, 2026-12-11) · approved (Nick, 2026-12-10: the test sentence; "Both arms" for the front end; "Both" for the audio; his two notes on the auditory pathway and on hearing against speaking); taker: Code B after 0130 step 3 (before 0129 unless Nick says otherwise); the audio by Cowork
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
- **Phrase onset (STG):** a population burst at "That" and at "Look" (after the pause) in every reading.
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
