# 0129 — Cubby's eye decodes on the card: H.264 through Vulkan Video in grilly2, no OpenCV, frames straight to the neurons
status: in progress (Code B, 2026-12-11; grilly2 branch `vdecode` from `grilly-live` `9c0d01a`, worktree `grilly2-b`) · approved (Nick, 2026-12-10: "Vulkan decode directly", then "will also be easier to link the output to the neurons directly"); taker: Code B after 0127, in a grilly2 worktree of its own (`grilly2-b`), unless Nick names Code A
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: none (an engineering order) · follows: 0096 (the eye), 0110 (the timeline), 0114 (the GIF on the card), 0125 (the ResNet)

## Why
Cubby's eye reads video through OpenCV in four places:
- the runner's file probe (`bridges/eye_runner.py`);
- 0125's frame reader (`eye/features.py`);
- the test-clip maker (`tests/eye/make_clip.py`);
- CubeMind's own analyzer, which decodes the file again and converts each frame to grey (about 21 ms a 720p frame;
  0096's Report).

Each frame is decoded on the CPU, copied up to the card for 0125's encoder, and its currents copied up again for
0114's GIF neurons. 0114 found that, apart from the kernel, the time goes to copying 1.2 to 1.45 GB of currents up
and the counts back each run. The card's driver exposes Vulkan Video decoding: `VK_KHR_video_queue`,
`VK_KHR_video_decode_h264`, `_h265` and `_av1` on the RX 6750 XT (checked with `vulkaninfo`, 2026-12-10). grilly2's
`grilly-video` crate already converts NV12 to RGB on the card. Nick chose the fully custom path, with no FFmpeg, PyAV
or OpenCV.
- **What it brings:** a video file goes to the card compressed and never comes back as pixels. Each frame is
  decoded, turned into features (0125), turned into currents, and makes Cubby's neurons fire (0114) on the card;
  only spike counts come home.
- **Over a conventional model:** a vision pipeline usually decodes on the CPU with FFmpeg or OpenCV and copies every
  frame to a CUDA card. Here the decoder, the encoder and the spiking neurons are one library's work on an AMD card.
- **In plain words:** Cubby watches a video entirely on the graphics card, from the compressed file to its neurons
  firing, with no outside video library.

## Build
**grilly2** (a branch `vdecode` from `grilly-live`, where `grilly-video`'s newest work is, in its own worktree; the
checkout that `python3` imports is left alone; merging is Nick's call):
1. **An MP4 reader of our own** (`grilly-video`, Rust, with a Python face in `grilly.video`). It covers progressive
   ISO BMFF: `ftyp`, `moov`/`trak`/`mdia`/`minf`/`stbl` (`stsd` with `avc1`/`avcC`, `stsz`, `stco`/`co64`, `stsc`,
   `stts`, `stss`), and yields each access unit's length-prefixed NAL units with its time, plus the SPS and PPS from
   `avcC`. Anything else is refused by name, never guessed: fragmented MP4, MKV/WebM, and other codecs.
2. **An H.264 parser:** NAL units, emulation prevention, exp-Golomb, SPS, PPS and slice headers, as far as Vulkan's
   `StdVideoH264*` structures need. It also computes picture order counts, marks references (sliding window and
   MMCO), and manages the decoded picture buffer. Scope: Baseline, Main and High, 8-bit 4:2:0, progressive frames.
3. **The decode:**
   - a video session on the decode queue, its parameters from the SPS and PPS, the bitstream in a buffer, and the
     DPB as images;
   - each frame decoded into an NV12 image, then turned into RGB by `grilly-video`'s kernel on the compute queue,
     with the two queues synchronised by semaphores;
   - the API is today's: `grilly.video.decode(path, backend="vulkan")` yields (3, H, W) float32 tensors on the card.
   
   A file the card or the parser can't take is refused with its reason.
4. **Tests in grilly2's style:**
   - the MP4 reader and the parser on small files;
   - the decode against a reference;
   - `docs/video.md` and `docs/kernels.md` updated.

**CubbyLLM** (master):
5. **`CB_EYE_DECODE=vulkan`** (off: today's OpenCV path, byte for byte). The eye's frames come from grilly2's decoder
   in CubbyLLM's process (0125's seam), and every feature is computed there, on the card:
   - the grid statistics (the mean and spread of each cell, as CubeMind computes them);
   - or 0125's ResNet, with `CB_EYE_FEATURES=resnet18`.
   
   CubeMind's analyzer then gets features and frame times only, so it opens no file. With 0114's `CB_GIF_CARD=1`,
   the features become currents and the currents become spikes on the card, and only the counts come back (the
   timeline's `run_held`). A file the decoder refuses is read by the OpenCV path, and the record says which decoder
   read it.

## Acceptance (pre-registered)
- **Frames:**
  - on the clips on this machine (0096's 5-minute 720p clip, 0110's held clips and `bear2`, where they are H.264),
    every frame is decoded, and the count equals OpenCV's;
  - each frame is within a mean of 1.0 and a maximum of 4 levels (of 255) of OpenCV's RGB. OpenCV is kept as a
    test-only reference, and the colour conversions differ slightly;
  - where a raw-YUV reference exists, the luma is bit-exact (H.264 decoding is exactly specified).
- **Speed (the gate):** 0096's 5-minute 720p clip is watched within 60 s with `CB_EYE_DECODE=vulkan` and the ResNet
  on (0096's budget).
- **On the card end to end:** with `CB_GIF_CARD=1`, 0110's held read on the `bear2` hour gives the same spike
  activity as the OpenCV path within the frames' tolerance above, and its time is reported against 0114's 53.8 s.
- **Kill:** frames outside the tolerance, or the clip over 60 s. Then the flag stays off, and the Report says where
  the time goes.
- **Reported:**
  - decode frames per second at 720p and 1080p;
  - the CPU's share;
  - the card's memory;
  - the files refused, and why.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claims), and grilly2's
  (domain modules outside the torch API, as `grilly-video` is; its tests and tolerances; no import of v1).
- **No download.** Test clips are the ones on this machine. Conformance bitstreams (JVT) need Nick's yes.
- **The card is shared:** short runs, noted in both inboxes. Someone else is working on `grilly-live` in grilly2, so
  say in the inbox what you branch from.

## Out of scope
- H.265 and AV1 (the next steps, the same session code), encoding, and interlaced or MBAFF streams.
- 10-bit or 4:2:2 video, fragmented MP4 and MKV, and audio.
- Removing OpenCV from CubeMind itself.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
