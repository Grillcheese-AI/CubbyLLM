"""Order 0131, the second redo: rooms and noise (section 3 of the round), from OpenSLR SLR28 (RIRS_NOISES, Apache 2.0).

    python -I validation/exp_0131_noise.py --rirs <the SLR28 folder holding RIRS_NOISES> --dev <$CUBBY_SPEECH/dev_0131>
        --out validation/hearing_0131/noise.json

**The manifest** (committed: names and numbers only), written before any read: for every development utterance, by a
fixed seed (131), one real room response (``real_rirs_isotropic_noises/rir_list``) and one noise (the lists'
background noises: the point-source noises marked background, and the rooms' own isotropic recordings), and where in
the noise to start. The same response and noise serve the three levels.

**The mix:** the utterance through the response (its first channel; the response shifted so its strongest peak, the
direct path, falls at 0, so the aligner's times hold), then the noise (looped when shorter) scaled so the speech's power
over the noise's, both over the whole utterance, is 20, 10 or 5 dB. The cochlea then sets the level as for any input.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random

import numpy as np

__wiring__ = "STANDALONE"
FS, SEED = 16000, 131


def _list(path: pathlib.Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts:
            continue
        d = {parts[i][2:]: parts[i + 1] for i in range(0, len(parts) - 1, 2) if parts[i].startswith("--")}
        d["file"] = parts[-1]
        out.append(d)
    return out


def catalog(root: pathlib.Path) -> dict:
    base = root / "RIRS_NOISES"
    rirs = [d["file"] for d in _list(base / "real_rirs_isotropic_noises" / "rir_list")]
    noises = [d["file"] for d in _list(base / "real_rirs_isotropic_noises" / "noise_list")
              + _list(base / "pointsource_noises" / "noise_list")
              if d.get("noise-type") == "isotropic" or d.get("bg-fg-type") == "background"]
    return {"rirs": sorted(set(rirs)), "noises": sorted(set(noises))}


def _read(root: pathlib.Path, rel: str) -> np.ndarray:
    from scipy.io import wavfile
    sr, a = wavfile.read(root / "RIRS_NOISES" / rel.replace("RIRS_NOISES/", ""))
    assert sr == FS, (rel, sr)
    a = a[:, 0] if a.ndim > 1 else a
    if a.dtype.kind == "i":
        a = a.astype(np.float64) / np.iinfo(a.dtype).max
    return a.astype(np.float64)


def mix(x: np.ndarray, item: dict, snr_db: float, root: pathlib.Path) -> np.ndarray:
    from scipy.signal import fftconvolve
    h = _read(root, item["rir"])
    d = int(np.argmax(np.abs(h)))
    y = fftconvolve(x, h)[d:d + len(x)]
    n = _read(root, item["noise"])
    reps = int(np.ceil((item["offset"] + len(x)) / len(n)))
    n = np.tile(n, max(1, reps))[item["offset"]:item["offset"] + len(x)]
    ps, pn = float(np.mean(y ** 2)), float(np.mean(n ** 2))
    if pn <= 0 or ps <= 0:
        return y
    return y + n * np.sqrt(ps / (pn * 10 ** (snr_db / 10)))


def manifest(root: pathlib.Path, dev: pathlib.Path) -> dict:
    cat = catalog(root)
    lengths = {rel: None for rel in cat["noises"]}
    from scipy.io import wavfile
    for rel in lengths:
        sr, a = wavfile.read(root / "RIRS_NOISES" / rel.replace("RIRS_NOISES/", ""), mmap=True)
        lengths[rel] = int(a.shape[0])
    rng, items = random.Random(SEED), {}
    for wav in sorted(dev.glob("*/*/*.wav")):
        key = f"{wav.parent.parent.name}/{wav.parent.name}/{wav.stem}"
        n = cat["noises"][rng.randrange(len(cat["noises"]))]
        items[key] = {"rir": cat["rirs"][rng.randrange(len(cat["rirs"]))], "noise": n,
                      "offset": rng.randrange(max(1, lengths[n]))}
    return {"order": "0131", "seed": SEED, "source": "OpenSLR SLR28 RIRS_NOISES (Apache 2.0)",
            "snr_db": [20, 10, 5], "rirs": len(cat["rirs"]), "noises": len(cat["noises"]), "items": items}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rirs", required=True)
    ap.add_argument("--dev", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m = manifest(pathlib.Path(a.rirs), pathlib.Path(a.dev))
    pathlib.Path(a.out).write_text(json.dumps(m, indent=0), encoding="utf-8")
    print(m["rirs"], "responses,", m["noises"], "noises,", len(m["items"]), "utterances")


if __name__ == "__main__":
    main()
