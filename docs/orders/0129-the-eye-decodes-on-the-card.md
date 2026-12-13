# 0129 — Cubby's eye decodes on the card: H.264 through Vulkan Video in grilly2, no OpenCV, frames straight to the neurons
status: review (Code B, 2026-12-12: the RGB line restated by Nick and met, `vdecode` and the GIF kernel merged into grilly2's main `76311c4`; 2026-12-11: the RGB mean line against OpenCV missed by swscale's rounding, see Report; grilly2 branch `vdecode` from `grilly-live` `9c0d01a`, worktree `grilly2-b`) · approved (Nick, 2026-12-10: "Vulkan decode directly", then "will also be easier to link the output to the neurons directly"); taker: Code B after 0127, in a grilly2 worktree of its own (`grilly2-b`), unless Nick names Code A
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
    - **Amended by Nick on 2026-12-12, after the read** ("Restate, and merge"): each frame is within a mean of 1.0
      and a maximum of 4 levels of the exact BT.601 limited-range formula on the same planes (float64), and within
      a maximum of 4 of OpenCV's RGB (OpenCV's max kept). The line as first written stands as read: missed on the
      mean.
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
  - grilly2, branch `vdecode` (worktree `grilly2-b`, from `grilly-live` `9c0d01a`; not pushed, merging is Nick's call):
    - `43be5c0`: the MP4 reader and the H.264 parser;
    - `de9a0d9`: the decode on the card's video queue (Vulkan Video);
    - `35d2d22`: the Python face (`HardwareDecoder`, `decode(backend="vulkan")`), docs and tests.
  - CubbyLLM, `agent-b`: `[0129] step 5` (this commit).
- **Files:**
  - grilly2:
    - `crates/grilly-video/src/{mp4.rs, h264/*, decode.rs}`;
    - `crates/grilly-sys/shim/gc_video.cpp` (+ `gc_shim.h`, `build.rs`, the device's decode queue);
    - `crates/grilly-core/src/vdec.rs`;
    - `crates/grilly-py/src/video.rs`, `python/grilly/video/__init__.py`;
    - tests `crates/grilly-video/tests/{h264_order, h264_decode}.rs`, `tests/python/test_video_decode.py`;
    - `docs/video.md` ("Decoding on the card"), `docs/kernels.md`.
  - CubbyLLM:
    - new `cubbyllm/ops/grilly_video.py` (the reader, and the grid statistics on the card);
    - `cubbyllm/ops/grilly_vision.py` (`prepare_rgb`, `encode_prepared`);
    - `cubbyllm/eye/features.py` (`encode_card`, `--decode vulkan --kind`);
    - `cubbyllm/bridges/eye_runner.py` (`--timeline`: CubeMind's analyzer gets features and frame times and opens no
      file);
    - `cubbyllm/bridges/eye_client.py` (the decode pass, OpenCV when refused);
    - `cubbyllm/eye/watch.py` (`CB_EYE_DECODE=vulkan`), `cubbyllm/eye/record.py` (`decoder`);
    - `tests/eye/test_eye_decode_0129.py`;
    - `validation/{bench_decode_0129, eye_gate_0129, held_0129}.py`.
- **Tests:**
  - CubbyLLM: `tests/eye` + the guards, 71 passed. Among them, `test_eye_decode_0129.py`'s 10 check that:
    - with the flag off, the watch and the runner's command are unchanged;
    - with it on, the watch has its own key and the record names the decoder;
    - a refused file is read by OpenCV, and the record says why;
    - a failed card pass is "could not watch";
    - `grid` equals CubeMind's statistics;
    - `encode_card` writes one row per read frame, plus the timeline, and says when there is no decoder;
    - the timeline capture decodes nothing;
    - the runner with a timeline opens no file: on a missing path it gives the same result as the real file.
  - grilly2, on the card (RX 6750 XT, AMD 2.0.353):
    - `h264_decode`: 5 tests, every luma and chroma sample equal to ffmpeg's on whole clips. They cover
      Baseline/CAVLC, Main with B frames and cropping, High with B-pyramid and 4 references, `cqm=jvt` scaling, and
      1080p with an IDR every 5 frames.
    - `h264_order`: 7, display order against ffprobe's, MMCO, and refusals by name.
    - `test_video_decode.py`: 10 (planes against ffmpeg, RGB against the exact formula and OpenCV, the colour from
      the VUI, refusals, backend names), with `test_video.py` 46 passed, 1 skipped.
- **Measured:**
  - **Frames.**
    - **Counts equal OpenCV's** on every H.264 clip here: 0096's 720p clip as H.264 (9,000 frames), a 1080p clip
      (1,800), `bear` (762), `emotion_relief` 4096x1974 (788), `music_video_explosions` (4,516) and `bear2`
      (109,094). Logs: [validation/logs/decode_frames_0129_2026-12-11.json](validation/logs/decode_frames_0129_2026-12-11.json),
      [validation/logs/decode_frames_bear2_0129_2026-12-11.json](validation/logs/decode_frames_bear2_0129_2026-12-11.json).
    - **Luma bit-exact:** yes. Luma and chroma equal ffmpeg's raw yuv420p, sample for sample, over the first 120
      frames of each of the six clips, and over whole clips in grilly2's tests.
    - **RGB, within a mean of 1.0 and a max of 4 levels of OpenCV's: missed on the mean.**
      - The max is 3 on every frame compared, so that part holds.
      - The mean is over 1.0 on every clip: the worst frame 1.10-1.48, the average frame 1.03-1.27; `bear2`'s
        average is 1.13 over 364 frames. By the letter, this is the kill line.
      - **The cause is OpenCV's conversion, not the decoder.** The same planes through the exact BT.601
        limited-range formula, in float64, give ours to the bit: mean 0.000, max 1, the max being a rounding
        boundary. That formula's distance to OpenCV is the same as ours.
      - OpenCV's swscale converts in fixed point, about one level below the formula. On a flat frame at luma 39,
        every OpenCV pixel is 26 where the formula gives 26.8.
      - So the line measures swscale's rounding. The flag stays off, as it is by default; see Questions.
  - **Speed (the gate): passes.** 0096's 5-minute 720p clip with `CB_EYE_DECODE=vulkan` and the ResNet on is watched
    in **24.3 s** ([validation/logs/eye_gate_vulkan_0129_2026-12-11.json](validation/logs/eye_gate_vulkan_0129_2026-12-11.json)).
    - Where the time goes:
      - 17.7 s decoding all 9,000 frames, of which 1,800 become RGB and are resized and normalised for the ResNet
        (H.264 needs every frame as a reference);
      - 2.7 s for the ResNet;
      - 1.6 s for its load;
      - about 2.3 s for the runner and CubeMind's analyzer on the timeline.
    - The OpenCV path, ResNet on, takes 32.1 s
      ([validation/logs/eye_gate_opencv_0129_2026-12-11.json](validation/logs/eye_gate_opencv_0129_2026-12-11.json)).
    - Both find the same 30 scene starts, and both find the clip's 29 cuts.
  - **On the card end to end (`bear2`, `CB_GIF_CARD=1`):**
    - **The eye pass through the card's decoder:** 138.4 s for the hour
      ([validation/logs/eye_bear2_vulkan_0129_2026-12-11.json](validation/logs/eye_bear2_vulkan_0129_2026-12-11.json)): reading 113.8 s, grid
      4.8 s, the rest CubeMind on the timeline. It read 36,364 frames, as OpenCV did, with the same times.
    - **The eye's per-frame values against 0110's OpenCV dump** (largest difference): change 0.0077, spike rate
      0.0078 (on average one of the 256 neurons), arousal 0.0084, valence 0.0126.
    - **The timeline, 0114's setup** (frames and 7,981 words, 24 bisection runs), results in
      [validation/logs/held_bear2_0129_2026-12-11.json](validation/logs/held_bear2_0129_2026-12-11.json):

      | | offset | time (s) | spikes |
      |---|---|---|---|
      | OpenCV frames | -0.61192 (0114's exactly) | 55.2 | 38,444,672 |
      | card frames | -0.61238 | **54.1** | 38,416,520 |
      | 0114 | -0.61192 | 53.8 | — |

    - **The activity is not bit-equal:**
      - 99.78% of the (row, neuron) counts are equal;
      - total spikes are 0.07% apart;
      - the rows' firing shares correlate at 0.99989, largest difference 0.0071;
      - 0110's bursts: 7,837 from the card's frames against 7,851, 7,820 of them the same rows.
    - Scenes: 2,636 segments against 2,666, with 2,536 starts the same.
    - The time is 0114's: the timeline is the same work. End to end, the hour is 138.4 s of eye pass plus 54.1 s
      of timeline.
  - **Reported:**
    - **Decode, frames a second** (planes copied out, nothing to the host; the first pass on each clip, file cold).
      CPU is one core's share; memory is the process's dedicated card memory at its peak
      ([validation/logs/decode_speed_0129_2026-12-11.json](validation/logs/decode_speed_0129_2026-12-11.json)):

      | clip | planes | to RGB | CPU | card memory, peak |
      |---|---|---|---|---|
      | 640x360 (Main) | 561 | 532 | 7% / 13% | 536 MB* |
      | 1280x720 (High) | **372** | 433 | 4% / 10% | **170 MB** |
      | 1920x1080 (High) | **273** | 288 | 1% / 6% | 328 MB (+194 MB over the device's) |
      | 1080x1920 (High) | 230 | 232 | 4% / 4% | 329 MB* |
      | 4096x1974 (High) | 91 | 88 | 1% / 7% | 776 MB (+513 MB) |

      \* The clips ran in turn in one process, and grilly keeps the buffers it freed, so a later clip's peak includes
      earlier ones. The 720p row, run first, is the whole process: device, session, DPB, copies and RGB tensors.
    - **Files refused, and why:**
      - `fastpaced.mp4`: High 4:2:2 (profile_idc 122), refused by name and out of scope.
      - 0110's held and calibration clips, and 0096's original clip: MPEG-4 Part 2 (`mp4v`, from OpenCV's writer),
        refused by name. The eye then reads them through OpenCV, and the record says so; tested.
      - 0096's clip was measured as an H.264 copy, transcoded with libx264.
- **Not verified here:**
  - **Spikes in the same process as the decode.** The decoder is on `vdecode`, the GIF kernel on `grilly-gif`: the
    eye pass ran with one grilly2 build, the timeline with the other. Production needs a grilly with both: the two
    branches merged (Nick's call).
  - The served watch with the flag on: the gate ran through `eye_client.run`, the function the watch calls.
  - Another card or driver. The path for cards that keep decode output in the DPB (COINCIDE) is written but not run;
    AMD offers only DISTINCT.
  - JVT conformance streams (they need your yes). The coverage is libx264's clips and CubeMind's five; POC type 1
    and long-term references are parsed, but no clip here has them.
- **Found on the way:**
  - AMD's driver (2.0.353) keeps decode output apart from the DPB (DISTINCT only). It also decodes into layer 0 of a
    one-layer view, whatever the view's base layer: the third frame of every clip was wrong until the DPB became one
    array view with the slot in `baseArrayLayer`, as ffmpeg does it.
  - swscale's BGR sits about one level below the BT.601 formula (above). Any test against OpenCV's colours has that
    floor.
  - The time is in the decode, not the features: 114 of `bear2`'s 138 s, because every frame is decoded even when
    1 in 3 is kept. The decoder waits for each picture before the next one; two or three in flight is the next speed
    step.
  - The OpenCV arm of the held read reproduces 0114's offset to the bit; its time, 55.2 s against 53.8 s, shows the
    run-to-run spread.
- **Questions:**
  - **The RGB line.** It measures OpenCV's rounding, not ours. Restate it against the exact formula (ours: mean
    0.000, max 1), keeping OpenCV's max of 4 as the cross-check? Or keep it, and give the kernel a mode that copies
    swscale's fixed-point bias? I advise against the second: it builds a reference's error into a path that has
    none. Until you say, the flag stays off.
  - **Merging grilly2's `vdecode`, and joining it with `grilly-gif`,** so one grilly has both decode and GIF: your
    call, and the step that makes "on the card end to end" one process.

### The restated line and the merges (Code B, 2026-12-12)
- **The restated RGB line, read on the frames already decoded (no new decode): met on every H.264 clip**
  ([validation/logs/decode_frames_restated_0129_2026-12-12.json](validation/logs/decode_frames_restated_0129_2026-12-12.json)).
  - Ours against the exact formula: a worst mean of 0.000 on every clip, and a worst max of 1 (0 on three clips).
  - Ours against OpenCV: a worst max of 3 on every clip.
  - Frames compared: 0096's 720p clip 300, the 1080p clip 60, `bear` 26, `emotion_relief` 27,
    `music_video_explosions` 151, `bear2` 364. `fastpaced` is refused (High 4:2:2), as before.
  - So no kill line is crossed. `CB_EYE_DECODE` stays off by default (flag-gated); turning it on where Cubby is served
    is Nick's call.
- **The merges into grilly2's main (Nick's yes, 2026-12-12): main is now `76311c4`.**
  - #12 merged `vdecode` (`35d2d22`) as `bf9a69b`.
  - #13 merged the GIF kernel as `76311c4`. That is `gif`'s one commit (`d777593`) picked onto main as `136a0c1`, plus
    `ee2c909` (a citation). I did not merge `gif` itself: it was cut from `public-cleanup`, grilly2's open #5 (it
    removes grilly2's `CLAUDE.md`), and merging `gif` would have merged #5 as well. #5 stays Nick's call.
  - The pick conflicted only where #5 moves `CLAUDE.md §9` to `docs/testing.md`, which main lacks. Main's citation is kept.
  - **The suite on the merged tree, on the card, before merging** (main `65abff0` + both; the tree is the one now on main,
    `git diff` empty):
    - fmt and clippy `-D warnings` clean;
    - `cargo test --workspace --release`: 157 passed, 0 failed, 6 ignored (49 binaries);
    - `pytest tests/python`: 1,386 passed, 0 failed, 17 skipped.
  - **CI on lavapipe failed the same two tests on both PRs as on main itself** (main's run after #10). Neither comes from these
    branches, and both pass on the card:
    - `fused_autograd.rs::every_unary_rule_matches_eager_bit_for_bit`: Clamp gives +0 against eager's -0, lavapipe's
      min/max sign of zero;
    - `test_transposed_matmul.py::test_the_gradients_are_the_ones_the_eager_route_gave`: last bits, accumulation order.
    - Main has been red on lavapipe since #7 to #10. That is for whoever owns those PRs; it is said on #12 and #13.
  - So one grilly now has the decoder and the GIF kernel, and "spikes in the same process as the decode" can be run.
    It has not been run yet: the served stack imports grilly from grilly2's main checkout, which is on `docs` and is
    not mine to move.
