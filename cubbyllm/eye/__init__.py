"""cubbyllm.eye -- Cubby's eye (order 0096, behind ``CB_EYE=1``): what is CubbyLLM's own around CubeMind's scene
analyzer, which the bridge runs (`cubbyllm.bridges.eye_client`). `record` (the watch record and its store), `watch`
(one watch, end to end), `react` (what it does to Cubby's mood), `lines` (the talk seat's `Watch:` lines) and `guard`
(nothing the eye cannot see). Nothing from a watch enters the fact store, the sleep cycle or a training row.

Wired: WIRED (`cubby_serve.watch`; `cubbyllm.speech.chat` reads `guard`).
"""
__wiring__ = "WIRED"
