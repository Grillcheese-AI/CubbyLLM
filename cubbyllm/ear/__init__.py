"""cubbyllm.ear -- a video's words with their times (order 0098): `captions` (the file's own), `transcribe` (the
chain, the record, its store, a folder at once), `join` (each cue on the eye's scenes). The engines run in processes
of their own behind `cubbyllm.bridges.ear_client`. Nothing here is on the serving path.

Wired: STANDALONE (the batch command `python -m cubbyllm.ear.transcribe`; no production module imports it).
"""
__wiring__ = "STANDALONE"
