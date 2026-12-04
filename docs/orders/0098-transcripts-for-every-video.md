# 0098 — A timed transcript for every video: the file's captions when it has them, a local speech model when not
status: in progress (Code A, 2026-12-04)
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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
