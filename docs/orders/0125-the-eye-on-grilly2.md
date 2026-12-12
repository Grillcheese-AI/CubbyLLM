# 0125 — Cubby's eye on grilly2: a learned visual encoder in place of the grid statistics
status: review (Code A, 2026-12-11: the gate is met on the card, equality within 2.4e-6 and the 5-minute clip in 31.6 s against 60; 0110's held read with the encoder falls short, 80/97 found at a gain refit on calibration; approved by Nick: "Both", 2026-12-10, after "conv2d is fixed in grilly2"); taker: Code A, after 0118 (its place against 0121 is Nick's call), unless Nick names Code B
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: none (an engineering order) · follows: 0096 (the eye), 0110 (the timeline), 0114 (the GIF on the card)

## Why
Cubby's eye (0096, `CB_EYE=1`) runs CubeMind's scene analyzer in CubeMind's own process (`cubbyllm/bridges/eye_runner.py`).
With no face module, each frame's features are a grid of brightness statistics: the mean and spread of each cell,
104 numbers (`SceneAnalyzer._extract_frame_features`). The runner keeps grilly v1 from loading, so all of it is numpy.
A grid of statistics sees light and dark patches, not what is in the picture. Nick's rules are that the senses go
through the SNN and that this work runs on grilly2. grilly2 now has a tiled conv2d forward kernel, 8 to 12 times its
direct one (`b48aff8` on its `rife` branch), and torchvision's ResNet-18 ImageNet weights are already on this machine
(`resnet18-f37072fd.pth` in the torch hub cache, 46,830,571 bytes), so no download is needed.
- **What it brings:** each frame the eye reads becomes 512 numbers from a trained visual encoder (objects, textures,
  layout), computed on the home card, feeding the same spiking encoder and the same timeline.
- **Over a conventional model:** a vision encoder usually needs a CUDA stack; here it runs on the AMD card through
  the same torch-style library as the trunk, and its output makes spiking neurons fire instead of going straight into
  a transformer.
- **In plain words:** Cubby's eye goes from seeing patches of light and dark to recognising what's in the picture,
  on the home graphics card.

## Build
1. **The encoder:** `cubbyllm/ops/grilly_vision.py` (only `ops/` imports grilly). It runs ResNet-18's forward pass
   in grilly2's torch-style API, so the same code runs on torch (the 1:1 rule):
   - each BatchNorm is folded into its conv when the weights load;
   - ReLU after the convs, as in the network;
   - the stem's 3x3 max pool, either composed from strided slices and an elementwise max, or as a grilly2 kernel on a
     branch (merging grilly2 branches is Nick's call);
   - a global average pool, then a 512-number vector of unit length.
   
   Input: the frame resized to 224 x 224 (grilly2's `interpolate`), with ImageNet's mean and spread. Frames go in
   batches.
2. **The eye:** `CB_EYE_FEATURES=resnet18` switches the encoder on. Unset, the grid statistics stay, byte for byte.
   - With the flag on, the analyzer's `feature_dim` is 512 (its spiking encoder and its LSH take `d_input` from it),
     and 0110's `--frames` output reads the new features unchanged.
   - grilly v1 never loads.
   - The taker picks the seam and says why in the Report: the frames encoded in CubbyLLM's process and handed to the
     runner, or the runner importing the ops module under grilly2's Python.
3. **Licence:** the weights' licence goes in `LICENCES`, as recorded on this machine.
4. **Tests:**
   - with the flag off, the eye's result is byte-identical to today's;
   - the composed path on grilly2 equals it on torch;
   - the encoder against torchvision's `resnet18` with the same weights on fixed frames.

## Acceptance (pre-registered)
- **Equality:** on 64 frames of `bear2` (0110's hour), each embedding is within 1e-3 relative L2 of torchvision's
  on CPU torch, and grilly2's composed path equals its torch run.
- **Speed (the gate):** 0096's 5-minute 720p clip is watched with the encoder in at most 60 s on the card. That is
  0096's own budget; today's run takes 45.3 s, most of it the grey conversion of each frame.
- **Kill:** equality not met, or over 60 s. Then the flag stays off, and the Report says where the time goes.
- **Reported, not gated:**
  - the encoder's time a frame, on the card and on CPU torch, and its memory;
  - 0110's held read with the encoder, beside step 1's (96 of 97 cuts found, 14 of 119 bursts away from any cut);
  - the first call's cost.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claims), and so do grilly2's
  (its torch-style API, its tolerances, no import of v1).
- This machine's `python3` imports grilly2 from its checkout, which is now on the `rife` branch. Before building,
  check that the checkout is on the branch you need, say so in the inbox, and keep grilly2's own tests passing.
- No download. The card is shared: short runs, noted in both inboxes. The machine ran low on memory today (Code B's
  note), so the encoder's memory is reported.

## Out of scope
- Training or fine-tuning the encoder, a face module, and other encoders (SigLIP, DINO). Turning the flag on where
  Cubby is served is Nick's call.

## Report
<!-- Claude Code fills this in, then sets status: review -->
Code A, 2026-12-11: the CPU side (`ea609d6`), then the card runs on Nick's go (18:11). **Both gate lines are met.**
0110's held read with the encoder, reported and not gated, falls short of 0110's line: see the findings.

- **Commits:** `ea609d6` (the CPU side; full suite 2772 passed, 58 skipped), and this Report's commit (the card runs,
  the `held` step).
- **Files:**
  - `cubbyllm/ops/grilly_vision.py` (new, 173 lines). ResNet-18's forward pass is written once, against a torch-like
    namespace, so the same code runs on torch and on grilly2.
    - Each BatchNorm is folded into its conv as the weights load.
    - The max pool is composed from nine strided slices and an elementwise maximum. It follows a ReLU, so zero
      padding is the same as -inf padding. No grilly2 branch is needed.
    - The input is BGR to RGB, channel first, in one host copy. It is resized to 224 x 224 by the backend's
      `interpolate`, then normalized on the backend.
    - Frames go through the network in batches of 32. They are uploaded 64 MB at a time (5 frames of 720p), so a
      batch never sits whole on the card.
    - `available()` reads grilly2's files instead of importing it: importing any grilly opens the card.
  - `cubbyllm/eye/features.py` (new, 187 lines): the flag, the seam, and the pre-pass.
  - `cubbyllm/bridges/eye_runner.py`: `--features <.npy>` replaces the analyzer's extractor with the file's rows,
    in the order it reads its frames, and sets `feature_dim` to the file's width. A count that differs is an error.
  - `cubbyllm/bridges/eye_client.py`: `run(features=...)` runs the pre-pass first and hands its file to the runner.
    The result's `encoder` says what the pre-pass cost.
  - `cubbyllm/eye/watch.py`: with the flag on, the settings carry `"features": "resnet18/<backend>"`, so the
    record has its own key. CubeMind's taste is kept in its own files (`..._resnet18`), because CubeMind saves its
    spiking encoder's weights with the taste, shaped by the feature size.
  - `LICENCES` (new): the weights file, its size and sha256, torchvision's BSD 3-Clause as recorded on this machine
    (the package's LICENSE and METADATA), and the ImageNet note.
  - `validation/eye_features_0125.py` (new): the `equality`, `speed` and `held` steps, for grilly2's Python.
    `held --no-watch` reads the dumps again without the card.
- **The seam, and why:** the frames are encoded in a process of their own: CubbyLLM's code under this process's
  Python (`sys.executable`; when served, grilly2's). CubeMind's runner stays under CubeMind's Python, with grilly kept
  out, and reads the features from a .npy.
  - Not the runner under grilly2's Python: CubeMind's optional `grilly.nn.snn_neurons` import would find grilly2's
    LIF and move the analyzer's spiking encoder onto the card, changing its numbers.
  - Not a thread of the server: the 450M seat runs on grilly2 from the chat's thread, and a watch must not share the
    card's queue with a turn.
  - The process ends with its watch, and so does its memory on the card.
  - The cost: the file is decoded twice (the pre-pass reports its read time apart).
- **Tests:** 19 new, in `tests/ops/test_grilly_vision_0125.py` and `tests/eye/test_eye_features_0125.py`.
  - What they pin:
    - The network against torchvision's `resnet18`: random weights with random BatchNorm statistics (< 1e-4), and
      the ImageNet weights where the file is (< 1e-3, the order's line).
    - The composed max pool equals torch's (odd, even and small sizes).
    - The input equals the textbook transform, in RGB order.
    - Batches and upload chunks change nothing.
    - `available()` never imports grilly.
    - The pre-pass reads the analyzer's frames (its grab / retrieve rule) and plans as the runner does.
    - Off: the watch's settings and taste, and the runner's command, are as before.
    - On: the watch has its own key and taste; the features reach the runner and are deleted after; a failed
      pre-pass is "could not watch".
    - With CubeMind's own analyzer: 20 rows of 512 are read, 0110's `change` is computed from them, and 19 or 25
      rows are an error.
  - grilly2 against torch is a test too; it runs only where this Python has grilly2, so it was skipped here.
  - Run with the flag off, the old and new runners gave byte-identical output on a 20 s clip with 4 cuts: plain
    (1,679 bytes) and with `--frames` (20,487 bytes).
- **Measured** (on the card, 18:17 to 18:24, from the repo's root under `python3`; grilly2 on `grilly-live` at
  `9c0d01a`, its `_C.pyd` built 02:46; no other session's job was running when the runs began):
  - **Equality: met** (`validation/logs/eye_features_0125_equality_2026-12-11.json`; 64 frames spread over `bear2`,
    640 x 360). Line: within 1e-3 relative L2.
    - CPU torch against torchvision: at most 2.1e-6 (mean 1.3e-6).
    - grilly2 against torchvision: at most 1.9e-6 (mean 9.8e-7). grilly2 against its torch run: at most 2.4e-6
      (mean 1.2e-6).
    - Time a frame: 4.9 ms on the card, 18 ms on CPU torch. The first batch: 0.22 s on the card, 0.60 s on CPU.
    - Memory: the card held 166 MB for the process after loading and 1,066 MB after the run. The host peaked at
      1,210 MB.
  - **Speed: met** (`..._speed_2026-12-11.json`; 0096's 5-minute 720p clip, 29 cuts). Line: at most 60 s.
    - With the encoder: **31.6 s**. Of that, encoding 1,800 frames took 19.5 s, reading them 3.3 s and loading
      1.8 s; the first call took 0.41 s; the encoder's process peaked at 756 MB.
    - Today's arm, beside it: 46.3 s. Both found 29 of 29 cuts in 30 scenes.
  - **0110's held read with the encoder** (reported; `..._held_2026-12-11.json`). Code B's 14 clips were watched
    at step 1's own settings, and each frame count matches step 1's dumps. All 14 took 75 s of watching, 26.8 s of
    it encoding. The read is step 1's: per-file offsets, floor 0.02, against the true cuts of held0-5.

    | arm | cuts found | bursts away | 0110's line (>= 90%, <= 20%) |
    |---|---|---|---|
    | today (the grid statistics), reproduced | 96/97 | 14/119 | pass |
    | the encoder, step 1's gain (10) | **0/97** | 0/0 | fail |
    | the encoder, gain chosen on the calibration clips (100) | 80/97 = 82.5% | 6/90 = 6.7% | fail (found) |

    The calibration clips alone chose the gain: 10 and 30 give no bursts, 100 gives 56/80 found and 7/65 away,
    300 gives 65/80 and 21/94, and 1000 gives 64/80 and 22/96. No gain meets the line on them.
- **Not verified here:** the order's 1:1 rule beyond these frames (only `bear2` and the synthetic clips were read).
- **Found on the way:**
  - **The encoder's `change` does not carry the timeline's cuts as the grid statistics do.** On held3, the
    encoder's change has a median of 0.0056 and reaches at most 0.0154 at a cut, about 2.7 times its median. The
    grid statistics have a median of 0.0127 and reach 0.17 at a cut, about 13 times. 0110's gain and floor were set
    on the grid's scale. Refit on the calibration clips, the encoder arm still finds only 80 of 97 cuts. CubeMind's
    own scene cuts are unaffected (29 of 29 on the speed clip).
    - So, with the flag on, the timeline's cut read gets worse, and the flag stays off for the timeline.
    - Two ways on, for Cowork: keep the grid statistics' `change` for the timeline while the features feed CubeMind
      (both are then computed; their cost together is not measured), or give the timeline a change measure suited to an
      embedding, such as the cosine distance normalized by its running median. Either is a new order.
  - grilly2's last conv commit (`91153f6`, 02:52, a small tile of the 3x3 kernel) is six minutes newer than its
    `_C.pyd`. I measured what is built and have not rebuilt it: someone is working in that tree.
  - `import grilly` resolves to grilly2 from the repo's root. From a folder holding the grilly v1 checkout, the
    working directory shadows it (Python puts `''` first).
  - At step 1's gain the encoder arm gives no bursts at all. A careless read would call that "no false bursts",
    when it means no signal.
- **Commands** (grilly2's Python, from the root; note both inboxes first):
  `python validation/eye_features_0125.py equality|speed|held --out validation/logs/eye_features_0125_<step>_<date>.json`.
- **Questions:**
  - For Cowork: which of the two ways on for the timeline (finding 1), or neither until 0129's decode lands?
