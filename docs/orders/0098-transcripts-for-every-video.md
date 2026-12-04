# 0098 — A timed transcript for every video: the file's captions when it has them, a local speech model when not
status: review (Code A, 2026-12-04)
written: 2026-12-04 by Cowork · approved: 2026-12-04 by Nick ("yes" to the two engines' downloads) · hypothesis: none of its own (it feeds stage 2 of 0097, H-S13)

## Why
Nick, 2026-12-04: "for the eye wiring we should redo it with the ears too as both are link together we were using
video transcripts for cubby to read and assign to timestamps it sees. We need something to either extract all
transcripts or another method."

Read the same day:
- **What CubeMind did** (`scripts/srt_teacher.py`): for each subtitle window, the frame at that time goes through the
  spiking perception, the hormones react, and the window's keywords are bound to what was seen and felt.
- **Where the words came from:** `.srt` files beside the videos. Of CubeMind's five clips two have one (a one-hour
  narrated documentary with 554 cues, a music video with 40). No clip carries a subtitle track in the file; three have
  sound and two are silent.
- **This machine:** `ffmpeg` and `ffprobe` are installed; none of the speech tools Cowork looked for is.
- **Open speech models with timestamps** (two comparison pages of 2026, read by Cowork, not measured here):
  - Parakeet TDT 0.6B v3 (NVIDIA, CC BY 4.0, 25 European languages with French, word and segment times documented);
  - Whisper large-v3-turbo (OpenAI, MIT, 99 languages; `whisper.cpp` runs on AMD cards through Vulkan: one user
    reports about 8 times real time on a Radeon RX 9070 XT with the large models, February 2026).

So "extract" covers few files; most videos need the words made from their sound.

- **What it brings CubbyLLM:** the words of any video with their times, so that what is said can be bound to what is
  seen at that moment; and a record of where each word came from.
- **Over a conventional model:** a video model is usually handed captions written by another model and treats them
  as truth. Here the words keep their source (the file's own captions, or a speech model named in the record) and
  are said as what the video says, never as checked facts.
- **In plain words:** Cubby gets subtitles for any video, and knows whether a person or a machine wrote them.

## Build
In `cubbyllm/ear/`, with the engine in its own process behind a bridge, as the eye's is. Nothing on the serving path.
1. **The chain,** for one video file, in this order:
   - a caption file beside it (the same name, `.srt` or `.vtt`);
   - a subtitle track inside it (`ffprobe` finds it, `ffmpeg` writes it out);
   - its sound through a local speech model that gives word times;
   - no sound: no words, and the record says so.
2. **Two engines in the pilot, one wired after it:** Parakeet TDT 0.6B v3 (a published ONNX export on CPU or
   DirectML if there is one, else its own runtime on CPU: say which) and
   Whisper large-v3-turbo (`whisper.cpp` built with Vulkan, else `faster-whisper` on CPU). Nick said yes to these
   two downloads on 2026-12-04: before each fetch, write its size, its licence and where it comes from in the inbox,
   then fetch. Anything beyond the two waits for his word. Weights and binaries stay
   off the repo. A binary comes from its project's own releases or is built from its source, never from a third
   party's archive.
3. **The transcript record,** beside the watch record of 0096: each word or cue with its start, its end, its text,
   its language and its source ("the file's captions", or the speech model's name); the engine's settings; the file's
   hash. A stretch the engine is unsure of is marked, not dropped.
4. **Words on the eye's timeline:** each cue is assigned to the scene of the watch record it falls in (cut to cut),
   so the record answers "what was said while this was on screen".
5. **All of them at once:** a command that walks a folder, skips what is done (by hash), and writes a manifest
   (file, length, source of the words, engine, time taken, word count).

## Acceptance (pre-registered)
- **The pilot** on CubeMind's one-hour documentary (English, with its own captions): each engine's words against the
  captions (lower case, no punctuation): the share of words agreed; the offset of each cue's first word from the
  cue's start; the time taken on this machine.
  - **Choice:** the engine that agrees more; within 1 point, the faster one.
  - **Gate:** at least 90% of words agreed, a median offset of at most 0.5 s, the hour done in at most 15 minutes.
  - **Kill:** under 80% agreed or a median offset over 2 s on both engines: none is wired, and the Report says why.
- **French:** the same read on one French clip with captions that Nick names (he will: "ok", 2026-12-04). Until he
  does, French is not claimed.
- **Silence and music:** the two silent clips give no words (a test). On the music video, report what each engine
  wrote during music with no speech; an engine that writes sentences into silence is marked in the Report.
- **The join:** on the documentary, every cue lands in exactly one scene, and a scene's words are those between its
  cuts (a test on a hand-made record).
- **Reported:** the manifest for the five clips; each engine's memory and time; where the two engines disagree most.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where it touches served code: it does not; < 300 lines a file; `__wiring__`;
  tests pin the claim).
- Everything runs on this machine: no sound and no text leaves it. Only files Nick owns or may use; nothing is fetched
  from a video site.
- The licences are recorded with the engine (CC BY 4.0 asks for credit; MIT for Whisper and `whisper.cpp`).
- A transcript is what the video says: it is never a fact of the store and never trains anything without Nick's word.
- The card is shared: the pilot runs when nothing is timing or drafting. No local paths in committed files.

## Out of scope
- **The ear as a sense:** the sound itself turned into current for the SNN input, and the eye redone beside it on one
  timeline: stage 2 of 0097, eye and ear together (Nick, 2026-12-04). This order gives that stage its words.
- **Captions fetched from video sites,** and a model that describes silent video: notes for Nick, not built here.
- **Reading a transcript in the chat** (the `Watch:` lines with words): with stage 2.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `dfc6968` (in progress); this order's commit.
- **Files:** `cubbyllm/ear/` (`captions.py`: a caption file beside the video, a subtitle track inside it, its sound
  and length; `transcribe.py`: the chain, the record, its store and `python -m cubbyllm.ear.transcribe <folder>`;
  `join.py`: each cue on the eye's scenes). `cubbyllm/bridges/ear_client.py` (the engines, each in its own process:
  the sound as 16 kHz mono WAV through `ffmpeg`, then Parakeet over pieces of at most 24 s cut at pauses, or Whisper
  on the whole file); `cubbyllm/bridges/ear_runner.py` (Parakeet under the ear's own Python). `validation/
  ear_pilot_0098.py` (the pilot's read). Off the repo (local config `CUBBY_EAR_ENGINES`, `CUBBY_EAR_PYTHON`,
  `CUBBY_EAR_STORE`): the two engines, a venv with `onnx-asr` 0.12.0 and `onnxruntime` 1.32.0 (CPU), `whisper.cpp`
  v1.9.6 built from its source with MSVC and the Vulkan SDK (no release binary exists for it), the store.
- **The engines:** Parakeet TDT 0.6B v3 in its ONNX export for `onnx-asr` (`istupakov/parakeet-tdt-0.6b-v3-onnx`,
  made with NeMo's `export`; NVIDIA publishes no ONNX), full precision, on CPU (DirectML not tried); CC BY 4.0, credit
  in each record (`engine.credit`). Whisper large-v3-turbo through `whisper.cpp` with Vulkan, its DTW token times for
  this model; MIT. **Wired after the pilot: Parakeet**, the only engine. **Whisper removed** (Nick, 2026-12-04, after
  the pilot): its code left `ear_client` (`5e7d6b3` keeps the pilot reproducible); its model and build moved aside
  to `_discard/` beside the engines. **The export's file approved by Nick** (2026-12-04): the third-party ONNX export
  of NVIDIA's model (`istupakov/parakeet-tdt-0.6b-v3-onnx`, made with NeMo's own `export`), as fetched.
- **Tests:** `tests/ear/test_ear_0098.py` (7: SRT and WebVTT read; captions beside the file win; an engine's unsure
  words marked, not dropped; a failed engine gives no record; no sound, no words, also on a silent file `ffmpeg`
  makes; a folder done once; every cue on exactly one scene of a hand-made watch record, the words between its cuts;
  tokens into words). With `tests/eye`, the local-path and package rules: 54 passed.
- **Measured** (`validation/logs/ear_pilot_0098_bear2_2026-12-04.json`; CubeMind's `bear2.mp4`, one hour, its 554
  captions, 8,243 words; 6 threads, nothing else of mine running; Whisper on the card):

  | | Parakeet (CPU) | Whisper (Vulkan) |
  |---|---|---|
  | caption words agreed | **98.7%** | 98.6% |
  | median offset of a cue's first word | **0.06 s** (engine 0.05 s early) | 0.44 s (0.40 s early) |
  | the hour | 4 min 23 s | 4 min 47 s |
  | peak memory (the engine's process, RAM) | 2.9 GB | 0.8 GB (+ the card's, not read) |
  | words marked unsure | 2 | 173 |

  - **Gate:** both pass (at least 90%, at most 0.5 s, at most 15 minutes). **Choice:** within 1 point, the faster:
    Parakeet. **Kill:** not met.
  - **Where they disagree most:** Parakeet drops short phrases the captions have ("on the mountain side", "at the
    river"). Whisper rewrites a few ("agile elk move cautiously to avoid danger" became "in the stream") and once
    repeats itself ("the gray bear goes on the stream in the stream").
  - **Silence and music:** the two silent clips give no words ("no sound"). On `emotion_relief.mp4` (sound, no
    speech) Parakeet wrote nothing; **Whisper wrote "Thank you."**. On the music video (40 cues) both agree with 87.8%
    of the lyrics' words. Parakeet wrote nothing outside the captions' cues; **Whisper wrote 32 words outside
    them**, a loop ("you killed me and don't think about the people", three times). Whisper is marked: it writes
    sentences into stretches with no speech.
  - **The manifest** (`validation/logs/ear_manifest_0098_2026-12-04.jsonl`): `bear.mp4` and `fastpaced.mp4` no sound;
    `bear2.mp4` (8,241 words) and `music_video_explosions.mp4` (196) from the file's captions; `emotion_relief.mp4`
    through Parakeet, 0 words in 6.8 s.
- **Not verified here:**
  - **French:** no clip yet (Nick names one), so not claimed. Parakeet v3 and Whisper are both multilingual.
  - **The join on the documentary itself:** tested on a hand-made record only. The eye's record of `bear2.mp4` would
    need its frame cap raised (an hour at every 3rd frame is 36,000 frames, past the 6,000 cap).
  - The card's memory under Whisper, and Parakeet on DirectML.
- **Found on the way:**
  - **The documentary's captions look machine-made** (98.7% agreement with an engine, phrasing like "remake in the
    vast"), so the pilot measures agreement with another transcriber, not with a person.
  - **The trained-models disk is full**, so the engines live on another data disk (4.1 GB), under `$CUBBY_EAR_ENGINES`.
- **Questions:** none open (Whisper: removed, Nick).

## Review (Cowork, 2026-12-04): the pilot's gate is met; three things before it closes
- **Checked against the log** (`ear_pilot_0098_bear2_2026-12-04.json`): Parakeet agrees with 98.68% of the captions'
  8,243 words, a median offset of 0.056 s, the hour in 262.7 s; Whisper 98.58%, 0.44 s, 286.5 s. Both meet the gate;
  within 1 point the faster is chosen: Parakeet. Whisper is out on Nick's word, and Nick approved the export's file
  as fetched.
- **Checked in the code:** nothing in `cubbyllm/ear/` or the two bridge files opens a connection; every file is under
  300 lines; no Whisper code is left in the client.
- **What the 98.7% is:** agreement with captions that look machine-made (the Report's own finding). It says two
  transcribers agree, not that the words are right. An accuracy number needs captions a person made: Nick's French
  clip should be one, and an English one of five minutes is enough whenever Nick has it. Not a gate.
- **Before it closes:**
  1. **The join on the documentary itself.** Acceptance asks for it there; it ran on a hand-made record only. Run the
     eye on `bear2.mp4` with its frame cap raised for that run (an argument of the runner; the default stays), then
     report the scenes, the cues, that every cue lands in exactly one scene, and the time taken.
  2. **French:** the same read on the clip Nick names.
  3. **Two small things:** the Report names two drive letters (say it without them); and `cubbyllm/ear/` is marked
     `WIRED` while nothing serves it: say what imports it on a served path, or mark it `STANDALONE` until stage 2.
- **For stage 2 of 0097:** word times 0.06 s from the cue's start are close enough to bind words to scenes. The loss
  to watch is Parakeet dropping short phrases ("on the mountain side").
- Status stays `review`. Code A does 1 and 3 after the learning curve's notebook is in Nick's hands.
