# 0125 — Cubby's eye on grilly2: a learned visual encoder in place of the grid statistics
status: in progress (Code A, 2026-12-11: the CPU side is in, `ea609d6`; Nick's go for the card, 18:11 ("Yes, both", 0125 before 0118); 0110's held clips are ready (Code B, `$CUBBY_EYE_STORE/clips_0110/`, made by `validation/clips_0110.py` on agent-b at `ede0131`); approved by Nick: "Both", 2026-12-10, after "conv2d is fixed in grilly2"); taker: Code A, after 0118 (its place against 0121 is Nick's call), unless Nick names Code B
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
Code A, 2026-12-11: the CPU side, built and tested. The card runs wait for Nick's go; the status stays `in progress`.

- **Commits:** the `[0125] CPU side` commit (this Report). Full suite: 2772 passed, 58 skipped (CPU, 344 s).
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
  - `validation/eye_features_0125.py` (new): the `equality` and `speed` steps, for grilly2's Python.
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
- **Measured** (CPU only so far):
  - **Equality, torch:** 16 frames spread over `bear2` (640 x 360, 109,094 frames): at most 2.3e-6 relative L2
    against torchvision (mean 1.3e-6). 12 ms a frame on CPU torch, 6 threads; the process peaked at 522 MB on the
    host. A dry run, not logged; the 64-frame run goes with the card arm.
  - **Not yet:** grilly2's arm, the speed gate, the card memory, the first call on the card. These wait for the card:
    about 3 minutes, commands below.
- **Not verified here:** anything on the card.
- **Found on the way:**
  - grilly2's checkout is on `grilly-live`, not `rife`: HEAD `707320b`, and its `_C.pyd` was built at 00:23 today,
    after `b48aff8`. Someone is working in it; I have not touched it. At 00:31 its `grilly-live` app was holding about
    1 GB of the card.
  - Importing grilly v1 (in this repo's venv) opens the card, even just to learn it is not grilly2. Hence the
    file-based `available()`.
  - On CPU torch alone, 0096's clip would be about 1,800 frames x 12 ms, or about 22 s of encoding. So the 60 s gate
    may not need the card at all; the card run will say.
  - 0110's held clips (their cut times and drift) are not in the repo. I've asked Code B, so both arms can run on the
    same clips.
- **Commands for the card** (grilly2's Python, from the root; note both inboxes first):
  `validation/eye_features_0125.py equality --out validation/logs/eye_features_0125_equality_<date>.json`, then
  `... speed --out validation/logs/eye_features_0125_speed_<date>.json`.
- **Questions:** none yet.
