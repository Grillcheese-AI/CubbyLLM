# 0096 - Cubby's eye: CubeMind's visual brain wired to the chat, in CubbyLLM's structure
status: review (Code A, 2026-12-04)
written: 2026-12-03 by Cowork · approved: 2026-12-03 by Nick ("we need to connect it, optimize it for the cubbyllm structure"; then "we will upgrade the visual brain later right now it will only be the wiring") · hypothesis: none yet (wiring; the claim is in Acceptance)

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

## Build (behind `CB_EYE`, off by default): the wiring only
Nick, 2026-12-03: the visual brain itself is upgraded later; this order connects the one CubeMind has. No part of
its perception is rewritten here.
0. **The analyzer callable again** (the one change in the CubeMind checkout, one commit, no change of behaviour): its
   module back on the path its scripts import, with the face features off. Say in the report what the commit moved.
1. **A bridge, `cubbyllm/bridges/eye_client.py`**, as the other bridges are built: it runs CubeMind's analyzer on one
   file in a process of its own (the CubeMind checkout and its Python from the local config, never a path in the
   repo), with a time limit, and reads back what the analyzer returns: the scenes with their times and changes, the
   valence and arousal it met, its taste score, the frames read. No network. If the checkout is missing, Cubby says
   its eye is not connected.
2. **A small package, `cubbyllm/eye/`** (each file under 300 lines), for what is CubbyLLM's own:
   - `record.py`: the watch record, built from the bridge's result: the file's SHA-256, duration, frames read, the
     scenes, the analyzer's valence, arousal and taste, the nearest earlier watches with their dates, the settings and
     CubeMind's commit. The same file and settings must give the same record; if CubeMind's analyzer draws random
     numbers, it is given a fixed seed, and the report says where.
   - `react.py`: the watch reaches Cubby's own hormone model (`cubbyllm/affect/neurochem`) as drives through an
     appraiser beside `afferent` (novelty from the scene changes, arousal and valence from the analyzer's), capped so
     a video moves the mood no more than a conversation turn can. Cubby's mood stays Cubby's: CubeMind's own
     neurochemistry is read, not adopted.
   - `lines.py`: the `Watch:` lines of step 3.
3. **What Cubby says:** the record reaches the talk seat as `Watch:` lines beside `Facts:` ("The video lasts 3 min
   12 s.", "14 scenes; the longest lasts 40 s; the cutting is fastest in the last minute.", "While watching: joy +2,
   anticipation +1.", "Taste: liked.", "Closest earlier watch: 2026-12-01."). Cubby puts them in its own words. The
   name-and-number guard holds every number to the record. A statement about what the video shows or says (a person,
   an object, a word, a joke) is refused: the eye does not perceive those. "I liked it" needs the taste behind it, as
   a feeling needs the mood.
4. **How a video arrives:** a file on the machine, from the owner: `POST /watch {"path": ...}` in `cubby_serve/`
   (owner audience only, the path inside the folders the config allows), a board action for it, and "watch <file>"
   in the chat routed there. A watch runs beside the chat, which keeps answering; say whether the board can show
   "I'm watching it" and then the result, or only the result.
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
- **The bridge:** on 5 of Nick's clips, the record holds what CubeMind's analyzer returns when run by hand (the
  same scenes, the same taste); a missing checkout or a file that will not decode gives a plain "not connected" or
  "could not watch", never a made-up record.
- **Speed:** a 5-minute 720p clip watched in at most 60 s on the home machine at the defaults (frames a second
  reported), with chat turns answered meanwhile.
- **Speech:** 10 watched clips, 3 replies each: Cowork reads the 30. **Gate:** 0 sentences about content the eye does
  not perceive, every number in the record. A planted "the man in the video is angry" is refused by the guard's test.
- **Mood:** no scale moves more than the cap, and the mood settles as it does after a turn.
- **Kill:** one spoken claim about a video's content that the record does not hold. `CB_EYE` stays off.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- **No faces in this order:** the analyzer runs with its face features off; no face is detected, measured or stored.
- No model outside the stack, no network: a watch reads one local file.
- Videos, watch records and the taste store stay off-repo; clips for the reads are Nick's own or public domain.
- Nothing from a watch enters the fact store, the sleep cycle or a training row.
- Setting `CB_EYE` in the served preset is Nick's call, after the report.

## Out of scope: the upgrade, later (Nick)
- Rebuilding the eye inside CubbyLLM (its perception on CubbyLLM's own code and on grilly2), and the spiking encoder's
  learning (H-A16).
- Faces; links to videos (after 0093's link filter, and only for direct video files); subtitles read with the video.
- Sound, speech, objects and text on screen; the live camera of CubeMind's demos.
- Learning concepts from narrated video into the store.

## Addendum: the eye is redone with the ear (Nick, 2026-12-04)
Nick, on the component map: "EVERYTHING should go through the SNN Input first and make neurons fire", then "for the eye
wiring we should redo it with the ears too as both are link together". So this order stops where it is built:
- **Kept, behind `CB_EYE`, off:** the bridge, the watch record, the reaction, the guard, `POST /watch`. The watch
  record's cuts are the timeline 0098 assigns the words to.
- **Not done:** the 30 replies' read, and a seat that reads `Watch:` lines. They belong to stage 2 of 0097 (eye and
  ear together through the SNN input).
- **The Report's questions:** 1: CubeMind's `1bd3d06` was pushed on Nick's yes (2026-12-04; it is on that repo's
  main). 2 and 3 (the board's wording, the served shape) wait for stage 2.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `fdaad0b` (in progress); this order's commit (below). In the CubeMind checkout, `1bd3d06` (local, not
  pushed): `git mv cubemind/_archive/perception/scene.py cubemind/perception/scene.py`, the file unchanged, so
  `scripts/video_critique.py` and the bridge import `cubemind.perception.scene` again. Faces are off because `face.py`
  stays archived (the analyzer's optional face import finds nothing); the runner also sets `face = None`.
- **Files:** `cubbyllm/bridges/eye_runner.py` (run in CubeMind's own Python, never imported by CubbyLLM),
  `cubbyllm/bridges/eye_client.py` (the bridge: a process of its own, a time limit of 300 s, 6 threads, "not connected"
  / "could not watch: ..."), `cubbyllm/eye/` (`record.py` the record and its store, `watch.py` one watch end to end,
  `react.py` the mood, `lines.py` the `Watch:` lines, `guard.py` nothing the eye cannot see), `cubby_serve/watch.py`
  (`POST /watch`, `GET /watch/<id>`, "watch <file>" / "regarde <file>" in `/turn`, owner only), wired in
  `cubby_serve/post.py` and `get.py`; `emit/talk_format.py` renders a context's `watch` as `Watch:` below `Facts:`;
  `speech/chat_state.py` passes `chat.watch_lines`; `speech/chat.py`'s guard holds a reply to the watch (numbers
  through `chat_check` with the lines as context; content and taste through `eye.guard`); `dashboard/board/chat.js`
  says "I'm watching it now", asks `/watch/<id>` every 2 s, then adds "I've watched it." with the `Watch:` lines in
  the side panel. `validation/eye_bench_0096.py` (the measured lines). Local config (git-ignored):
  `CUBBY_CUBEMIND`, `CUBBY_CUBEMIND_PYTHON` (default: the checkout's `.venv`), `CUBBY_EYE_STORE` (records, the index,
  CubeMind's taste files), `CUBBY_EYE_ALLOW` (the owner's folders, `;`-separated).
- **Off:** with `CB_EYE` unset the routes answer 404 / fall through to the chat, no chat holds a watch, the prompt and
  the guard are what they were.
- **Tests:** `tests/eye/test_eye_0096.py` (21, no CubeMind: scenes, the same record twice and from a fresh store,
  the nearest watch's date, no record on a failed or refused watch, "not connected", the lines, the guard on the
  planted "The man in the video is angry." and 4 more, a liking needs the taste, the mood cap and its settling, the
  render, the routes on and off); `tests/eye/test_eye_cubemind_0096.py` (4, skipped without a checkout: cuts on 5
  clips, a still clip is one scene, byte for byte twice, an undecodable file). Full suite: passed (exit 0).
- **Measured** (`validation/logs/eye_bench_0096_2026-12-04.json`, CPU, 6 threads, no GPU, nothing else running):
  - **Cuts:** 20 clips with random cuts: 90 of 90 found within 0.5 s, none extra (recall 1.0, precision 1.0); a clip
    with no cut is 1 scene.
  - **The same twice:** byte for byte, from the same taste. A second watch through the store returns the record it
    made the first time (the taste is not counted twice).
  - **Speed:** a 5-minute 720p clip in 45.3 s, 1,800 frames read (39.8 a second; every 5th frame). At every 3rd frame
    it took 76.5 s: the cost is CubeMind's grey conversion of the whole frame, ~21 ms a 720p frame (decoding the
    9,000 frames: 5.5 s). So the step is chosen by height (`eye_runner.auto_subsample`: every 3rd frame up to 480
    lines, 5th up to 720, 8th up to 1080, 12th above, at 30 fps; cut times 0.1 to 0.4 s apart), and the record keeps
    the step it used (`frame_step`).
  - **Mood:** over 36 records from still to 400 cuts a minute, valence -1 to +1, arousal 0 to 1, no scale moved more
    than the strongest turn moves it, and 20 quiet messages later every scale was back where it was.
- **Not verified here:**
  - **The bridge on 5 of Nick's clips** against the analyzer run by hand: no clip of his is on the machine. Run by hand
    means the same settings: `--subsample` the record's `frame_step`, the whole file, seed 42.
  - **Speech (the gate):** no reply was generated. The `Watch:` lines render only in the second prompt shape
    (`CB_TALK_FORMAT=2`); today's served shape has no place for them, and no adapter has seen them. The 30 replies
    need a seat that reads them (or drafted rows).
  - **Chat turns answered during a watch on the served brain:** the watch is a thread waiting on a subprocess, so the
    server's handler threads stay free, but I timed no turn against a live watch.
  - The board was not opened in a browser.
- **Found on the way:**
  - **A cut between two flat frames is invisible to the analyzer.** It codes a frame by the signs of a fixed
    projection of 5x5 grid statistics, with no centring, so a uniformly brighter or darker frame gives the same bits.
    The tests' clips are flat-coloured blocks in new places at each cut, not plain colours. The upgrade may want to
    centre the features.
  - **It draws unseeded noise** into its spiking encoder each frame (`np.random.default_rng()`, `analyze_video`,
    `scene.py` line 238 at `1bd3d06`). The runner seeds an unseeded `default_rng()` from `--seed` (42) and a counter;
    CubeMind is unchanged.
  - **The demo's default reads 600 frames,** so the first 20 s of any longer video. The bridge reads the whole file, up
    to 6,000 frames, and says "I watched the first ..." if it stops early.
  - **A scene of more than 5 s is split** every 5 s by the analyzer ("time"); the record joins those back, so a scene
    ends at a change it saw.
  - **Importing CubeMind's `vsa_bridge` starts Vulkan** through grilly. The runner keeps grilly out (numpy runs;
    the home card is shared).
  - **CubeMind's venv had no OpenCV:** I installed `opencv-python-headless` 5.1.0.95 there (~40 MB).
  - **On a block clip, Cubby's model read the cutting as anger +2** ("While watching: surprise -1, disgust -2, anger
    +2, anticipation +1"): novelty is what drives it. Within the cap, but say if the cutting should drive something
    else.
- **Questions:**
  1. Push CubeMind's `1bd3d06`? It is committed locally only.
  2. The board shows "I'm watching it now", then the result. Is that what you want?
  3. The served shape: should a watch's lines reach today's shape too (as Facts lines on a turn about the video), or
     wait for the second shape's adapter?
