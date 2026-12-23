"""Order 0131, the second redo: the labels, from the local aligner's JSON (Montreal Forced Aligner 3.4.5).

What the order fixes before any read (sections 2, 4 and 9):
- **phones:** the aligner's own; `spn` (spoken noise, or a word not in its dictionary) and silences give no phone.
  ARPA stress digits are stripped, then the fixture's table gives the manner; French phones go through
  ``validation/hearing_0131/manner_fr.json``.
- **onsets:** every word start, and every syllable start inside a word: the start of the consonants before each vowel
  (back to the previous vowel or the word's start), or the vowel itself when none come before it. Two onsets closer
  than 20 ms count once (the first kept). A word holding a `spn` phone gives its word start only.
- **steady vowels:** the aligned vowels of 80 ms or more.

Wired: STANDALONE (order 0131's development and held reads).
"""
from __future__ import annotations

import json
import pathlib

__wiring__ = "STANDALONE"
HERE = pathlib.Path(__file__).resolve().parent
MERGE_S, STEADY_S = 0.020, 0.080


def manner_table(lang: str, fixture: dict | None = None) -> dict:
    """The phone -> manner table: ``fixture`` is the pangram fixture's (English, ARPA); French from the committed file."""
    if lang == "fr":
        return json.loads((HERE / "hearing_0131" / "manner_fr.json").read_text(encoding="utf-8"))["manner"]
    return dict(fixture["manner"])


def _phone(p: str, lang: str) -> str:
    return p.rstrip("012") if lang == "en" else p


def read(path: str | pathlib.Path, lang: str, manner: dict) -> dict:
    """One alignment -> {"words", "phones", "onsets", "steady", "spn"}: times in seconds."""
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    words = [{"start": float(a), "end": float(b), "text": t} for a, b, t in d["tiers"]["words"]["entries"]
             if t and t not in ("<eps>", "")]
    raw = [(float(a), float(b), _phone(t, lang)) for a, b, t in d["tiers"]["phones"]["entries"] if t]
    phones, onsets, spn = [], [], 0
    for w in words:
        inside = [r for r in raw if r[0] >= w["start"] - 1e-6 and r[1] <= w["end"] + 1e-6]
        onsets.append(w["start"])
        if any(p == "spn" for _a, _b, p in inside):
            spn += 1
            continue
        run_start = None
        for a, b, p in inside:
            m = manner.get(p)
            if m is None:
                continue
            phones.append({"start": a, "end": b, "phone": p, "manner": m})
            if m == "vowel":
                onsets.append(run_start if run_start is not None else a)
                run_start = None
            elif run_start is None:
                run_start = a
    onsets = sorted(onsets)
    kept = []
    for o in onsets:
        if not kept or o - kept[-1] >= MERGE_S:
            kept.append(o)
    steady = [(p["start"], p["end"]) for p in phones if p["manner"] == "vowel" and p["end"] - p["start"] >= STEADY_S]
    return {"words": words, "phones": phones, "onsets": kept, "steady": steady, "spn": spn}


def hits(spike_times: list, onsets: list[float]) -> dict:
    """Onsets with a spike of any cell in window B (-10 ms to +10 ms) and in window A (0 to +10 ms)."""
    import numpy as np
    ts = np.sort(np.concatenate([np.asarray(t, float) for t in spike_times])) if spike_times else np.zeros(0)
    b = a = 0
    for o in onsets:
        i = np.searchsorted(ts, o - 0.010)
        if i < len(ts) and ts[i] <= o + 0.010:
            b += 1
        j = np.searchsorted(ts, o)
        if j < len(ts) and ts[j] <= o + 0.010:
            a += 1
    return {"onsets": len(onsets), "hit_b": b, "hit_a": a}
