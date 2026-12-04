"""Order 0098's pilot: each speech engine on a video with its own captions, against those captions (lower case, no
punctuation): the share of caption words the engine agrees with (a longest-match alignment), the offset of each cue's
first word (engine's start minus the cue's start, where that word is matched), the time taken and the engine
process's peak memory; and where the two disagree most (the longest caption runs an engine missed).

    python -m validation.ear_pilot_0098 <video> --engines parakeet whisper --lang en --out <log.json>
    python -m validation.ear_pilot_0098 <video> --music ...   # also: the engine's words outside every caption cue

Wired: STANDALONE -- a measurement script.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import threading
import time
from difflib import SequenceMatcher
from pathlib import Path

import psutil

from cubbyllm.ear import captions as C
from cubbyllm.ear import transcribe as T

__wiring__ = "STANDALONE"
_W = re.compile(r"[a-z0-9à-ÿ']+")


def norm(text: str) -> list[str]:
    return [w.strip("'") for w in _W.findall(text.lower().replace("’", "'")) if w.strip("'")]


class Peak:
    """The largest resident memory of this process's children while it runs (polled every 0.5 s)."""

    def __init__(self) -> None:
        self.mb, self._stop = 0.0, threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        me = psutil.Process()
        while not self._stop.is_set():
            total = 0
            for c in me.children(recursive=True):
                try:
                    total += c.memory_info().rss
                except psutil.Error:
                    pass
            self.mb = max(self.mb, total / 2**20)
            self._stop.wait(0.5)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a) -> None:
        self._stop.set()
        self._t.join()


def score(cues: list[dict], words: list[dict]) -> dict:
    ref, ref_cue, firsts = [], [], []
    for i, c in enumerate(cues):
        toks = norm(c["text"])
        if toks:
            firsts.append((len(ref), c["start"]))
        ref += toks
        ref_cue += [i] * len(toks)
    hyp, hyp_t = [], []
    for w in words:
        for t in norm(w["text"]):
            hyp.append(t)
            hyp_t.append(w["start"])
    sm = SequenceMatcher(None, ref, hyp, autojunk=False)
    match = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            match[a + k] = b + k
    offs = [hyp_t[match[i]] - start for i, start in firsts if i in match]
    missed = []
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag in ("replace", "delete") and a1 - a0 >= 3:
            missed.append({"at_s": cues[ref_cue[a0]]["start"], "captions": " ".join(ref[a0:a1])[:160],
                           "engine": " ".join(hyp[b0:b1])[:160], "words": a1 - a0})
    missed.sort(key=lambda m: -m["words"])
    return {"caption_words": len(ref), "engine_words": len(hyp), "agreed": round(len(match) / max(len(ref), 1), 4),
            "cues_timed": len(offs), "cues": len(firsts),
            "offset_median_abs_s": round(statistics.median(abs(o) for o in offs), 3) if offs else None,
            "offset_median_s": round(statistics.median(offs), 3) if offs else None, "disagree_most": missed[:5]}


def outside(cues: list[dict], words: list[dict], pad: float = 0.5) -> list[dict]:
    """The engine's words starting outside every caption cue (with `pad` s either side)."""
    return [w for w in words if not any(c["start"] - pad <= w["start"] <= c["end"] + pad for c in cues)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--engines", nargs="+", default=["parakeet", "whisper"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--music", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cues = C.parse(C.beside(a.video).read_text(encoding="utf-8", errors="replace"))
    out = {"order": "0098", "date": time.strftime("%Y-%m-%d"), "video": Path(a.video).name, "lang": a.lang,
           "threads": 6, "duration_s": cues[-1]["end"] if cues else None, "engines": {}}
    for eng in a.engines:
        t0 = time.perf_counter()
        with Peak() as peak:
            got = T.transcribe(a.video, engine=eng, lang=a.lang, use_captions=False)
        took = time.perf_counter() - t0
        if not got["ok"]:
            out["engines"][eng] = {"error": got["error"], "seconds": round(took, 1)}
            continue
        rec = got["record"]
        row = {"engine": rec["engine"], "seconds": round(took, 1), "peak_mb": round(peak.mb), "settings": rec["settings"],
               "unsure_words": sum(c["unsure"] for c in rec["cues"]), **score(cues, rec["cues"])}
        if a.music:
            extra = outside(cues, rec["cues"])
            row["outside_captions"] = {"words": len(extra), "text": " ".join(w["text"] for w in extra)[:400]}
        out["engines"][eng] = row
        print(eng, {k: v for k, v in row.items() if k not in ("disagree_most", "engine", "settings")}, flush=True)
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
