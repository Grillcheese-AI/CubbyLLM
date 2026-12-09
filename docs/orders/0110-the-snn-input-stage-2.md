# 0110 — The SNN input, stage 2: what Cubby sees and hears on one timeline into the same neurons, then what fired into the trunk
status: in progress (Code B, 2026-12-09: step 1; step 2 opens on Nick's word after step 1's read)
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

## Step 2: what fired, into the trunk (`CB_SNN_INJECT`, off by default; opens on Nick's word after step 1)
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
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
