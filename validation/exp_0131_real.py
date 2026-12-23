"""Order 0131, the second redo: the development read on real voices (sections 3 to 5 and 9 of the round).

    python validation/exp_0131_real.py --dev <$CUBBY_SPEECH/dev_0131> --align <$CUBBY_SPEECH/align_0131>
        --rirs <the SLR28 folder> --cache <$CUBBY_SPEECH/read_0131> --sets nick,elevenlabs,... --conds clean,10
        --reflex off,on --workers 6

Each item (an utterance, a condition, the reflex off or on) runs through the cochlea, the nucleus and the sheet, one
process an item (six at most, one thread each), and leaves one ``.npz`` in the cache (resumable: a cached item is
skipped). It holds the frozen protocol's features for each phone (``exp_0131_decode_dev.features``, ``FROZEN``) at
the filterbank, A1 and the STG; each phone's manner; the onsets hit by an octopus spike (windows B and A); the
octopus spikes in the steady vowels; and, so another onset yardstick can be scored without running the audio again,
every octopus spike's time and cell, and the clean speech's energy onsets (``exp_0131_measures.onsets``). ``exp_0131_real_decode.py`` pools the cache and decodes. Nothing of the audio
comes into the repo; the cache stays in ``$CUBBY_SPEECH``.

- **The conditions:** ``clean``, or the utterance through its room response and with its noise at 20, 10 or 5 dB
  (``exp_0131_noise.py``, the committed manifest).
- **The reflex:** ``off`` (the cochlea as before) or ``on`` (``REFLEX``, set on the development material by the rule
  written in the order before any read).
- **The sheet** is calibrated once at rest, on 2 s of silence with the reflex off (as every earlier read), and the
  same sheet reads every item.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"
FS = 16000
HERE = pathlib.Path(__file__).resolve().parent
FRENCH = ("mls_french_dev", "mls_french_test", "mls_french_9_hours", "worldspeech_fr_ca")
REFLEX_FILE = HERE / "hearing_0131" / "reflex.json"          # the reflex's constants, written by the setting rule
LONG_S = 30                         # an item over this (WorldSpeech's longest, to 87 s) takes ~8 GB: read one at a time
_SHEETS: dict = {}


def lang_of(set_name: str) -> str:
    return "fr" if set_name in FRENCH else "en"


def items(dev: pathlib.Path, sets: list[str]) -> list[tuple[str, str, str]]:
    out = []
    for s in sets:
        for wav in sorted((dev / s).glob("*/*.wav")):
            out.append((s, wav.parent.name, wav.stem))
    return out


def _sheet(a1_offset: float | None = None):
    """The sheet calibrated at rest (today's rule); with ``a1_offset`` (section 11's stage A), A1's offset set to it and
    the STG's offsets set again at rest on the A1 it gives."""
    if a1_offset not in _SHEETS:
        from cubbyllm.ear.cortex import nucleus as Nu
        from cubbyllm.ear.cortex.cochlea import Cochlea
        from cubbyllm.ear.cortex.sheet import Sheet, _neurons
        sh, nuc = Sheet(), Nu.nucleus(Cochlea()(np.zeros(2 * FS)))
        sh.calibrate(nuc)
        if a1_offset is not None:
            sh.a1_offset = float(a1_offset)
            sh.calibrate_stg(_neurons(sh.a1_currents(sh.drive(nuc)) + np.float32(sh.a1_offset)))
        _SHEETS[a1_offset] = sh
    return _SHEETS[a1_offset]


def one(job: dict) -> str:
    """One item -> its .npz in the cache; returns a short status line."""
    out = pathlib.Path(job["out"])
    if out.exists():
        return f"cached {out.name}"
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    from exp_0131_decode_dev import FROZEN, features
    import exp_0131_labels as L
    import exp_0131_measures as M
    import exp_0131_noise as N
    t0 = time.perf_counter()
    sr, x = wavfile.read(job["wav"])
    assert sr == FS
    x = x.astype(np.float64) / 32768.0
    lab = L.read(job["align"], job["lang"], job["manner"])
    eo = np.asarray(M.onsets(x), np.float32)            # the clean speech's energy onsets (before any room or noise)
    if job["cond"] != "clean":
        x = N.mix(x, job["noise"], float(job["cond"]), pathlib.Path(job["rirs"]))
    nerve = Cochlea(seed=131, reflex=job["reflex_constants"] if job["reflex"] == "on" else None)(x)
    nuc = Nu.nucleus(nerve)
    r = _sheet(job.get("a1_offset"))(nuc)
    T = len(x) // 16
    bm2 = nerve["bm"].astype(np.float64) ** 2
    fb = bm2[:, :T * 16].reshape(bm2.shape[0], T, 16).mean(2)
    ph = lab["phones"]
    F = {"fb": features(fb, ph, FROZEN, True), "a1": features(r["a1"][:T].T, ph, FROZEN, False),
         "stg": features(r["stg"][:T].T, ph, FROZEN, False)} if ph else {k: np.zeros((0, 1)) for k in ("fb", "a1", "stg")}
    oc = nuc["octopus"]
    ots = [np.flatnonzero(oc[k]) / FS for k in range(oc.shape[0])]
    h = L.hits(ots, lab["onsets"])
    st_s = sum(b - a for a, b in lab["steady"])
    st = [int(sum(((t >= a) & (t < b)).sum() for a, b in lab["steady"])) for t in ots]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, fb=F["fb"].astype(np.float32), a1=F["a1"].astype(np.float32),
                        stg=F["stg"].astype(np.float32), y=np.array([p["manner"] for p in ph]),
                        onsets=h["onsets"], hit_b=h["hit_b"], hit_a=h["hit_a"], steady_s=st_s,
                        steady_spikes=np.array(st), spn=lab["spn"], secs=time.perf_counter() - t0, dur=len(x) / FS,
                        oct_t=np.concatenate(ots).astype(np.float32),
                        oct_k=np.concatenate([np.full(len(t), k, np.uint8) for k, t in enumerate(ots)]),
                        energy_onsets=eo)
    os.replace(tmp, out)
    return f"done {out.parent.parent.name}/{out.name} {len(x) / FS:.1f}s in {time.perf_counter() - t0:.1f}s"


def jobs(a) -> list[dict]:
    import exp_0131_labels as L
    dev, al, cache = pathlib.Path(a.dev), pathlib.Path(a.align), pathlib.Path(a.cache)
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    noise = json.loads((HERE / "hearing_0131" / "noise.json").read_text(encoding="utf-8"))["items"] \
        if any(c != "clean" for c in a.conds.split(",")) else {}
    consts = json.loads(REFLEX_FILE.read_text(encoding="utf-8"))["constants"] if "on" in a.reflex.split(",") else None
    only = set(json.loads(pathlib.Path(a.only).read_text(encoding="utf-8"))["items"]) if a.only else None
    out = []
    for s, spk, utt in items(dev, a.sets.split(",")):
        if only is not None and s in {k.split("/")[0] for k in only} and f"{s}/{spk}/{utt}" not in only:
            continue                                    # a set the list names: only its listed utterances
        j = al / s / spk / f"{utt}.json"
        if not j.exists():
            continue                                    # the aligner failed on it: dropped, and counted by the decode
        for c in a.conds.split(","):
            for rf in a.reflex.split(","):
                out.append({"wav": str(dev / s / spk / f"{utt}.wav"), "align": str(j), "lang": lang_of(s),
                            "manner": tables[lang_of(s)], "cond": c, "reflex": rf, "reflex_constants": consts,
                            "noise": noise.get(f"{s}/{spk}/{utt}"), "rirs": a.rirs,
                            "a1_offset": a.a1_offset,
                            "out": str(cache / (f"{c}_{rf}" + (f"_{a.tag}" if a.tag else "")) / s / f"{spk}__{utt}.npz")})
    out.sort(key=lambda d: -os.path.getsize(d["wav"]))       # the longest first, so the pool ends evenly
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="order 0131's development read on real voices")
    ap.add_argument("--dev", required=True)
    ap.add_argument("--align", required=True)
    ap.add_argument("--rirs", default="")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--fixture", required=True, help="the pangram fixture (pangram_phones.json): the ARPA manner table")
    ap.add_argument("--sets", required=True)
    ap.add_argument("--conds", default="clean")
    ap.add_argument("--reflex", default="off")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--a1-offset", type=float, default=None, help="section 11's stage A: A1's offset set on speech")
    ap.add_argument("--tag", default="", help="a suffix for the cache's run folders (e.g. a1_03)")
    ap.add_argument("--only", help="a JSON list ({'items': ['set/speaker/utt', ...]}): in the sets it names, only these")
    a = ap.parse_args()
    js = jobs(a)
    long = [j for j in js if os.path.getsize(j["wav"]) > LONG_S * 2 * FS]
    print(f"{len(js)} items ({len(long)} over {LONG_S} s, read one at a time first)", flush=True)
    from multiprocessing import get_context
    i = 0
    for part, width in ((long, 1), ([j for j in js if j not in long], min(a.workers, 6))):
        with get_context("spawn").Pool(width, maxtasksperchild=20) as pool:
            for line in pool.imap_unordered(one, part):
                i += 1
                print(f"{time.strftime('%H:%M:%S')} {i}/{len(js)} {line}", flush=True)


if __name__ == "__main__":
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    main()
