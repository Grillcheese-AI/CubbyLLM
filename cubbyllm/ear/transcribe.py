"""A timed transcript for a video (order 0098): the chain, the transcript record, its store and a whole folder at once.

The chain, in order: a caption file beside the video; a subtitle track inside it; its sound through a local speech
model (`cubbyllm.bridges.ear_client`); no sound, no words, and the record says so. The record holds each cue (a
caption's cue, or one word from an engine) with its start, end, text, language and source, a stretch the engine is
unsure of marked `unsure` (never dropped); the engine with its licence and settings; the file's SHA-256. No clock in
it. A transcript is what the video says: never a fact of the store, never a training row without Nick's word.

    python -m cubbyllm.ear.transcribe <folder> [--engine parakeet|whisper]   # every video, skipping what is done

Store (off the repo, ``CUBBY_EAR_STORE``): ``records/<key>.json`` and ``manifest.jsonl`` (file, length, source of the
words, engine, seconds taken, word count).

Wired: WIRED (the batch command; `cubbyllm.ear.join` reads its records).
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from .. import local_paths
from ..bridges import ear_client
from . import captions as C

__wiring__ = "WIRED"

VERSION = 1
VIDEO = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v"}
CAPTIONS, TRACK, SILENT = "the file's captions", "a subtitle track in the file", "no sound"
UNSURE = {"parakeet": ("logprob", -1.0), "whisper": ("p", 0.4)}   # below: marked unsure


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dumps(rec: dict) -> str:
    return json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _engine_cues(got: dict, key: str, lang: str | None) -> list[dict]:
    field, floor = UNSURE[key]
    return [{"start": w["start"], "end": w["end"], "text": w["text"], "lang": lang, "source": got["engine"]["name"],
             "unsure": w.get(field) is not None and w[field] < floor} for w in got["words"]]


def transcribe(video, *, engine: str = "parakeet", lang: str = "auto", use_captions: bool = True,
               listen=ear_client.listen) -> dict:
    """-> {"ok": True, "record": ...} or {"ok": False, "error": ...}. `use_captions=False` asks the engine even when
    the file has captions (the pilot)."""
    digest = sha256(video)
    rec = {"version": VERSION, "sha256": digest, "engine": None, "settings": {"engine": engine, "lang": lang,
           "use_captions": use_captions}, "has_sound": C.has_sound(video)}
    tag = None if lang == "auto" else lang
    cues, source = [], None
    if use_captions:
        side = C.beside(video)
        if side is not None:
            cues, source = C.parse(side.read_text(encoding="utf-8", errors="replace")), CAPTIONS
        else:
            for t in C.tracks(video):
                cues = C.from_track(video, t["index"])
                if cues:
                    source, tag = TRACK, t.get("lang") or tag
                    break
    if source is not None:
        cues = [dict(c, lang=tag, source=source, unsure=False) for c in cues]
    elif not rec["has_sound"]:
        source = SILENT
    else:
        got = listen(video, engine, lang=lang)
        if not got.get("ok"):
            return {"ok": False, "error": got.get("error") or "could not listen"}
        tag = got.get("language") or tag
        cues, source = _engine_cues(got, engine, tag), got["engine"]["name"]
        rec["engine"] = got["engine"]
        rec["settings"].update(got.get("settings") or {})
    rec.update(source=source, language=tag, cues=cues, words=sum(len(c["text"].split()) for c in cues))
    return {"ok": True, "record": rec}


class Store:
    def __init__(self, folder) -> None:
        self.folder = Path(folder)
        (self.folder / "records").mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key(digest: str, engine: str, lang: str) -> str:
        return f"{digest[:24]}_{engine}_{lang}"

    def has(self, key: str) -> bool:
        return (self.folder / "records" / f"{key}.json").is_file()

    def add(self, key: str, rec: dict, row: dict) -> None:
        (self.folder / "records" / f"{key}.json").write_text(dumps(rec), encoding="utf-8")
        with open(self.folder / "manifest.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def batch(folder, *, engine: str = "parakeet", lang: str = "auto", keep: Store | None = None,
          listen=ear_client.listen) -> list[dict]:
    """Every video under `folder`, skipping one already done (by hash, engine and language) -> the manifest rows
    written this time."""
    keep = keep or Store(local_paths.value("CUBBY_EAR_STORE") or Path(folder) / "_transcripts")
    rows = []
    for v in sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in VIDEO and p.is_file()):
        key = keep.key(sha256(v), engine, lang)
        if keep.has(key):
            continue
        t0 = time.perf_counter()
        got = transcribe(v, engine=engine, lang=lang, listen=listen)
        took = round(time.perf_counter() - t0, 1)
        if not got["ok"]:
            rows.append({"file": v.name, "error": got["error"], "seconds": took})
            continue
        rec = got["record"]
        row = {"file": v.name, "length_s": C.duration(v), "source": rec["source"],
               "engine": (rec["engine"] or {}).get("name"), "seconds": took, "words": rec["words"], "key": key}
        keep.add(key, rec, row)
        rows.append(row)
    return rows


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="a timed transcript for every video in a folder (order 0098)")
    ap.add_argument("folder")
    ap.add_argument("--engine", default="parakeet", choices=sorted(ear_client.ENGINES))
    ap.add_argument("--lang", default="auto")
    a = ap.parse_args()
    for r in batch(a.folder, engine=a.engine, lang=a.lang):
        print(json.dumps(r, ensure_ascii=False))
