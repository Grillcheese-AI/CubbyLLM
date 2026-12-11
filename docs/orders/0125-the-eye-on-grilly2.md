# 0125 — Cubby's eye on grilly2: a learned visual encoder in place of the grid statistics
status: in progress (Code A, 2026-12-11; approved by Nick: "Both", 2026-12-10, after "conv2d is fixed in grilly2"); taker: Code A, after 0118 (its place against 0121 is Nick's call), unless Nick names Code B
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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
