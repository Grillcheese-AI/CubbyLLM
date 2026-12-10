# 0110 — The SNN input, stage 2: what Cubby sees and hears on one timeline into the same neurons, then what fired into the trunk
status: approved (step 2 opened by Nick, 2026-12-09: "yes"; step 1 checked by Cowork: the held read passes, 96/97 found, 14/119 away); taker: Code B
written: 2026-12-08 by Cowork · approved: 2026-12-08 by Nick ("yes") · taker: Code B (built 0097's stage 1) · hypothesis: H-S13 · follows: 0097 (stage 1), 0096 (the eye's record), 0098 (timed words)

## Why
Nick, 2026-12-08, two proposals:
- **A timeline hook:** stream CubeMind's scene segments, or the frames' change and valence currents, into the same
  8,192 GIF neurons on the card, so the spiking population fuses what was seen with the words in one Vulkan pass.
- **Injection:** project the 8,192 spike rates back to the trunk's width through a low rank (8,192 → r → 1,024) and
  add them to the trunk's state before decoding, instead of reading them only for the facts/talk route.

Read the same day:
- **With text alone, the spikes carry nothing the trunk lacks.** T is the trunk's own state re-encoded (0053's fixed
  up-projection), W the word codes the trunk already reads. 0097's read: the dense controls routed as well or better
  (readouts alone, of 400: W 280 against its dense 290, T 285 against 301). Injected back, they would hand the trunk a
  noisier copy of itself.
- **The timeline gives them something new:** what was seen and heard. And it is where spikes fit: neurons that fire on
  change make a cut a burst and a still shot almost free.
- So the hook comes first (step 1), and the injection is read after it (step 2), against the text route 0096 already
  has: the watch record reaches the talk seat as `Watch:` lines.

- **What it brings:** Cubby's sight and hearing arrive in the same neurons as its words, on one timeline, with one
  record of what fired; then what fired shapes how it talks about a video.
- **Over a conventional model:** a multimodal model bolts a vision encoder on through a projector nobody can inspect.
  Here the input passes through a sparse, event-driven record kept with the turn, the hormones act on it by a stated
  rule, and every fact Cubby states about a video stays tied to a checked record.
- **In plain words:** Cubby watches with neurons that light up when something changes, and what lit up helps shape what
  it says, while what it states stays checkable.

## Step 1: the timeline into the neurons (`CB_SNN_TIMELINE`, off by default)
1. **The eye's current.** The bridge (`eye_runner.py`, CubeMind's analyzer unchanged) also returns its per-frame
   signal: each read frame's time and change, and the valence and arousal it met, as CubeMind computes them (say
   which values exist). A `Current` with `times` per frame, through a fixed random up-projection like W. The same file
   and settings give the same current, byte for byte.
2. **The ear as words:** 0098's timed words through stage 1's W encoder, each at its time, in the same `Current`
   timeline. (The ear as sound, the layered features of a small sound network, waits for Nick's yes to its download:
   say size and licence first.)
3. **The neurons:** 0097's 8,192 GIF neurons and its hormone rules, unchanged. On the card with grilly2's LIF step in
   one pass for the whole timeline only if it matches the numpy neuron on 0053's recorded fixture; otherwise numpy on
   CPU. Say which, and the time per minute of video.
4. **The record, bound by scene:** between two cuts of 0096's record, the frames' and the words' spikes side by side
   with their times, on the watch record (no text of its own beyond what 0098 already keeps).
5. **The read** (lines fixed here; on the one-hour documentary and ten short clips of different pace, the clips'
   licences said):
   - **Bursts against cuts:** a burst (the firing share over 3 times its running median) within 0.5 s of a cut of
     0096's record. **Line:** at least 90% of the cuts found, and at most 20% of the bursts away from any cut.
   - **Event-driven:** spikes a second in the 20% stillest stretches at most a quarter of those in the 20% busiest
     (the stretches ranked by 0096's change). **Line** as stated.
   - **Against the dense control** (the same currents, no neurons): the same two reads, reported side by side.
   - **Reported:** the share of neurons firing, the cost per minute, the hormones' effect at three states.
   - **Kill:** bursts find under 70% of the cuts. Then the eye's current is wrong, and step 2 does not open.
6. **Changed before the held read** (Cowork, 2026-12-09, on Code B's findings in the inbox; the lines keep their
   numbers):
   - **The cuts to find are true cuts** on held synthetic clips at six paces (`tests/eye/make_clip.py` with its drift,
     seeds never used to set anything). Once there is motion, 0096's detector flags far more than the true cuts (1 true
     cut gave 95, 4 gave 63, 7 gave 50), so its cuts are no ground truth. On the real clips, the bursts against 0096's
     cuts are reported beside the line, not as it.
   - **A burst** is the firing share over 3 times its running median, the median floored at the rest share (0097's
     2%), so a burst is at least 6% of the neurons. The eye's gain is 10, as calibrated; nothing is set on held clips.
   - **The clips:** CubeMind's four short clips and the hour as they are on the machine (counts only, nothing of them
     in the repo), beside the six synthetic paces; no download.
   - **The neurons run on the CPU:** grilly2's LIF step (one binary spike a step, a fixed threshold) cannot match
     0053's GIF (up to 16 a step, an adaptive threshold). A GIF step on the card is Nick's call, as an order of its own.

## Step 2: what fired, into the trunk (`CB_SNN_INJECT`, off by default; opened by Nick, 2026-12-09)
- **Before anything is read** (Cowork, on step 1's findings (c) and (d)): the words get an offset of their own,
  calibrated on the calibration seeds to the same rest share (2%) as each file's frames, so one sense does not fill
  the shared neurons (on the hour the words fire at 8.4% against the frames' 1.5%); step 1's line is read again with
  it and must still pass. The record stays off the repo; the report says what a day of it weighs, and keeps fewer
  than 16 neurons a row only if the read does not change.
- **The projector:** 8,192 → r → 1,024 (r = 64 unless the report says why not), its output layer at zero, so at step
  0 the seat's output is today's bit for bit. k prefix vectors a scene (k = 4 unless said), in time order, before the
  talk turn; the trunk and the talk adapter frozen; only the projector trains.
- **The data, said before anything is built:** watch questions whose answers depend on the timeline and are not
  already in the `Watch:` lines, rule-written from records (no Claude-written row trains anything that could serve),
  with a held set of videos never trained on.
- **Arms:** L (the `Watch:` lines only, 0096 as is); I-S (lines + injection from the spikes); I-D (lines + injection
  from the dense control). Each on the held videos' questions, scored right, wrong, refused.
- **Line:** I-S at least 5 points over L, its spoken-wrong not above L's, and 0096's name-and-number guard unchanged:
  a number, a time or a scene Cubby states comes from the record's lines, never from a vector.
- **The spikes' own line:** I-S at least I-D − 1. If I-D does better, the injection may still be kept, from the dense
  currents, and the Report says plainly that the neurons add nothing there.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- Port, don't link: nothing imported from cubemind or grillcheese-alpha; CubeMind's analyzer changes only to return
  what it already computes.
- No download without Nick's yes (size and licence first). No claim about energy: nothing here measures watts.
- The card is shared: the read runs when nothing else is timing or drafting. No local paths in committed files.
- Held videos and held questions are never trained on and never shown to a writer.

## Out of scope
- Learning on the spikes (stage 3: 0053's three-factor rule on what fired, the VM's verdict as reward).
- Sound rebuilt from spikes, words recognised from spikes, faces.
- The neurons on a 2D map (0097 stage 2's arm), unless step 1's read asks for it.
- The circadian cells (proposed to Nick separately).

## Report
Step 1 (Code B, 2026-12-09). Log: `validation/logs/snn_timeline_0110_2026-12-09.json`.

- **Commits:**
  - `190c392`: the build, behind `CB_SNN_TIMELINE`.
  - `00dbe5d`: 0111's order had a venv name in it, which `test_local_paths` failed on after the merge.
  - The `[0110] step 1 read` commit: the neurons run in chunks, the held read, this Report.
- **Files:**
  - `cubbyllm/bridges/eye_runner.py`, `eye_client.py`: `--frames` / `frames=True`.
  - `cubbyllm/snn/timeline.py` (new, 166 lines).
  - `cubbyllm/eye/watch.py`: the flag; with it on, the record is kept under its own key.
  - `cubbyllm/snn/afferent.py`: `Neurons.run(chunk=1024)` carries the GIF's state from chunk to chunk. Same spikes
    as one pass; the hour in one pass would need about 9.5 GB.
  - `validation/exp_0110_read.py` (new).
  - `tests/eye/make_clip.py`: `drift`, blocks that bounce. Without it the old clips are byte-identical.
  - `tests/snn/test_snn_timeline_0110.py` (new, 10 tests).
- **Tests:** 10 new.
  - What they pin:
    - The eye's current is byte-identical for the same frames and fixed by its seed.
    - Each word sits at its place in its cue.
    - One timeline, ordered by time, a frame first at a tie; the membrane carries across the senses.
    - The record is bound by scene and holds no text.
    - The dense control is the current itself.
    - Off: no frames are asked for and the record is byte-identical. On: the record carries `snn` and comes back
      from the cache.
    - The read's counts; the chunked run gives the same spikes as one pass.
  - The snn, eye, guard, package and local-path tests pass (CPU).
- **What each value is** (step 1.1):
  - The bridge returns each read frame's `t` (index times frame step over the rate, as CubeMind times its segments).
  - `change`: the analyzer's own `frame_delta`, the mean absolute difference of its features from the last frame.
  - `spike_rate`: its encoder's mean spike on the frame.
  - `valence` and `arousal`: its per-frame neurochemistry snapshot.
  - All are read by wrapping the analyzer's feature extractor and encoder step; CubeMind is unchanged.
  - The eye's current is (change x 10, valence, arousal) through a seeded random projection onto the 8,192 neurons.
  - The offset is calibrated on each file's own frames, to 0097's 2%, as the served watch does.
- **The neurons:** numpy on the CPU (item 6). 0114 takes the card.
- **Measured** (held clips: fresh seeds 2001-2006, 60 s each at 3, 8, 15, 25, 40 and 60 cuts a minute, never used to
  set anything; gain 10 and the floor were fixed on calibration seeds 1000-1007 first):

| | cuts found | bursts away | line (>= 90%, <= 20%) | kill (< 70%) |
|---|---|---|---|---|
| neurons, floored rule (item 6) | **96/97 = 99.0%** | **14/119 = 11.8%** | **pass** | no |
| neurons, the literal rule | 97/97 = 100% | 71/228 = 31.1% | fail (away) | no |
| dense control, same currents | 55/97 = 56.7% | 0/55 = 0% | fail | yes |

  - **Against 0096's cuts, reported beside (item 6):** neurons with the floor 40.2% found, 0.2% away; dense 9.3%.
    - 0096's detector flags 2,533 cuts in the hour (one every 1.4 s) and 45-106 on each 60-s held clip where 3-27
      are true.
    - On `music_video_explosions` the neurons find 108 of its 129, with 2 bursts away.
    - On `bear`, `fastpaced` and `emotion_relief` there are no bursts. Their flagged cuts are `change:static` or
      sit inside steady motion.
  - **Event-driven** (stillest 20% of 1-s stretches against the busiest 20%; line at most 0.25):
    - Neurons: 8 of 11 files pass, with a median of 0.12.
    - The three that fail: `held0` (3 cuts a minute) 0.36, `bear` 0.59, `emotion_relief` 0.39. Those have the
      least change, so "busiest" is barely busier there.
    - Dense: 0 of 11 pass (0.65-0.86).
  - **Share firing:** 2.0% on every file, by calibration.
  - **Cost:**
    - About 330 ms a minute of video for the eye alone: 8,192 neurons, T 8, about 600 frames a minute, CPU,
      6 threads. The hour (36,364 frames) took 19.9 s.
    - With the ear's 7,981 words on the hour: 25.3 s, 418 ms a minute.
    - Measured while Code A ran nothing timed.
  - **Hormones**, spikes against rest:
    - Stressed (cortisol 0.9): 0.69-0.86.
    - Alert (noradrenaline 0.9, dopamine 0.8): 1.19-1.30.
    - Threshold and tau: 1.12 and 7.5 stressed; 0.79 and 8.8 alert.
- **Not verified here:**
  - The ear is not in the line. The read scores the eye's bursts; the words ride on the same timeline.
  - On the hour, 1,619 of 2,534 scenes carry words, but nothing scores what the words do to the bursts.
  - No GPU numbers (0114's to take).
  - No real clip has true cuts.
- **Found on the way:**
  - (a) 0096's cut detector over-flags once there is motion; item 6 came from this.
  - (b) The literal burst rule fires on any spike over a median of 0. The floor fixes that.
  - (c) Word rows fire at 8.4% against the frames' 1.5% on the hour. The offset is calibrated on frames only, and a
    word's W current is louder than a frame's. Step 2 may want a per-sense offset.
  - (d) The record for the hour is 7 MB: 44k rows, each with its top 16 neurons. Step 2 may want fewer.
  - (e) The eye's 6,000-frame cap stops at about 5 minutes at a 3-frame step. The read raised it (`cap_frames`).
    The served watch keeps 6,000.
- **Questions:**
  - Does step 2 open? The line passed on true cuts; the event-driven line holds on 8 of 11 files.
  - Is a per-sense offset for the words wanted before step 2?
