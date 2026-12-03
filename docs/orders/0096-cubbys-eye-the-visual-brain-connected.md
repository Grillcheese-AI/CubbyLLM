# 0096 - Cubby's eye: CubeMind's visual brain wired to the chat, in CubbyLLM's structure
status: open (Code A, after 0079's open items)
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

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
