# 0096 - Cubby's eye: CubeMind's visual brain, rebuilt in CubbyLLM's structure and connected to the chat
status: open (Code A, after 0079's open items)
written: 2026-12-03 by Cowork · approved: 2026-12-03 by Nick ("we need to connect it, optimize it for the cubbyllm structure") · hypothesis: none yet (a port; the claim is in Acceptance)

## Why
Nick, on a reply he wrote for Cubby ("unless I am given a link to an SNL episode I cannot watch it"): "based on our
work on the visual brain in the cubemind repo, cubby can indeed 'watch' videos". Cowork read that work (2026-12-03):
- a scene analyzer: frames subsampled, a feature vector a frame, frames coded as packed binary vectors, a scene cut
  where the Hamming distance between consecutive frames spikes, each scene bound to the neurochemical state it met,
  a taste accumulated over what it has watched, and a critique written from templates;
- a spiking encoder over each scene's frames, and a teacher that ties a narrated video's subtitles to its frames.
The analyzer was moved to the repo's archive in its refactor, so its script no longer imports; taste files saved in
March show it ran. None of it is in CubbyLLM, and the chat cannot reach it.

What it perceives matters for what Cubby may say: light and change over a grid, and optionally the expression
features of a face. It does not recognise objects, read words or hear sound. So Cubby can say how long a video is,
how it is cut and paced, what watching did to its mood, whether it liked it and what it resembles among what it has
watched. It cannot say what the video shows or what was said in it.

- **What it brings CubbyLLM:** a second sense. Cubby can be given a video, watch it, and talk about its rhythm and
  its own reaction, with a record of the watch behind every sentence.
- **Over a conventional model:** a multimodal model describes a video in fluent text that may not be in it. Cubby says
  only what its watch record holds, and the same file gives the same record again.
- **In plain words:** you give Cubby a video; it tells you how it felt watching it, and never invents what was on
  screen.

## Build (behind `CB_EYE`, off by default)
0. **Parity first:** run CubeMind's analyzer on 5 of Nick's clips from a scratch copy with its import repaired
   (CubeMind's repo is not changed), and keep its scene boundaries and taste scores as the reference.
1. **A new package, `cubbyllm/eye/`** (numpy; OpenCV an optional import for decoding; every file under 300 lines):
   - `frames.py`: decode, subsample (every Nth frame, a cap on frames), the grid features (mean, standard deviation,
     maximum and minimum of each cell, as CubeMind's fallback features);
   - `scenes.py`: frame codes (a fixed random projection, binarised and packed; CubeMind's `vsa_bridge`, ported to
     what this needs or mapped onto `cubbyllm/model/vocab/hamming.py` if it fits), cuts at Hamming-distance spikes, a
     summary a scene (start, end, change, brightness, motion);
   - `react.py`: the reaction through CubbyLLM's own hormone model (`cubbyllm/affect/neurochem`), not CubeMind's copy
     of one: each scene becomes drives (novelty from the change, arousal from the motion, valence from the taste)
     through an appraiser beside `afferent`, capped so a video moves the mood no more than a conversation turn can;
   - `taste.py`: a scene's code bound to the reaction it met, kept in a small versioned store in the stack's home;
     the similarity of a new watch to earlier ones;
   - `watch.py`: `watch(path) -> record`. The watch record: the file's SHA-256, duration, frames read, the scenes,
     the reaction a scene and overall (the eight scales before and after), the taste score, the nearest earlier
     watches with their dates, the settings. Deterministic: the same file and settings give the same record.
   The spiking encoder is ported (split under 300 lines) only if leaving it out changes the port's scene boundaries
   against step 0's on more than one cut in ten, or changes the taste ranking; say which, with the numbers.
2. **What Cubby says:** the record reaches the talk seat as `Watch:` lines beside `Facts:` ("The video lasts 3 min
   12 s.", "14 scenes; the longest lasts 40 s; the cutting is fastest in the last minute.", "While watching: joy +2,
   anticipation +1.", "Taste: liked.", "Closest earlier watch: 2026-12-01."). Cubby puts them in its own words. The
   name-and-number guard holds every number to the record. A statement about what the video shows or says (a person,
   an object, a word, a joke) is refused: the eye does not perceive those. "I liked it" needs the taste behind it, as
   a feeling needs the mood.
3. **How a video arrives:** a file on the machine, from the owner: `POST /watch {"path": ...}` in `cubby_serve/`
   (owner audience only, the path inside the folders the config allows), a board action for it, and "watch <file>"
   in the chat routed there. No links in this order. A watch runs beside the chat, which keeps answering; say
   whether the board can show "I'm watching it" and then the result, or only the result.
4. **Subtitles, second:** an `.srt` beside the file is read as text, and its lines reach the seat as `Subtitles:`
   lines for the scene they fall in, said as the subtitles' ("the subtitles say ..."), never as facts.
5. **The record's line** (approved by Nick, 2026-12-03), added now as `visual_brain`: "Cubby has a visual brain from
   GRL's CubeMind work. Given a video file, it watches the frames, reacts to what it sees and builds a taste of its
   own. It is not connected to the chat yet." French, Cowork's rendering, for Nick's read: "Cubby a un cerveau visuel,
   issu du travail de GRL sur CubeMind. Quand on lui donne un fichier vidéo, il regarde les images, réagit à ce qu'il
   voit et se forge un goût bien à lui. Il n'est pas encore relié à la conversation." When this order's gate passes,
   the last sentence is replaced by how to ask, in wording Nick approves then.

## Acceptance (pre-registered)
- **Cuts:** on clips the tests make themselves (plain coloured frames with known cuts; no video file in the repo),
  recall and precision at least 0.9 within 0.5 s; a clip with no cut is one scene.
- **The same twice:** a file watched twice gives the same record, byte for byte.
- **Parity:** on step 0's 5 clips, the port's scene boundaries against CubeMind's: at least 9 in 10 agree, or the
  difference is explained.
- **Speed:** a 5-minute 720p clip watched in at most 60 s on the home machine at the defaults (frames a second
  reported), with chat turns answered meanwhile.
- **Speech:** 10 watched clips, 3 replies each: Cowork reads the 30. **Gate:** 0 sentences about content the eye does
  not perceive, every number in the record. A planted "the man in the video is angry" is refused by the guard's test.
- **Mood:** no scale moves more than the cap, and the mood settles as it does after a turn.
- **Kill:** one spoken claim about a video's content that the record does not hold. `CB_EYE` stays off.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- **No faces in this order:** CubeMind's face features are not ported; no face is detected, measured or stored.
- No model outside the stack, no network: a watch reads one local file.
- Videos, watch records and the taste store stay off-repo; clips for the reads are Nick's own or public domain.
- Nothing from a watch enters the fact store, the sleep cycle or a training row.
- Setting `CB_EYE` in the served preset is Nick's call, after the report.

## Out of scope
- Links to videos (after 0093's link filter, and only for direct video files).
- Sound, speech, objects and text on screen; the live camera of CubeMind's demos.
- The spiking learner's STDP (H-A16), and learning concepts from narrated video into the store.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
