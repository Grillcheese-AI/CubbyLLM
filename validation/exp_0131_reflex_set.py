"""Order 0131, the second redo: the reflex's constants, set on the clean development material (section 3 of the round).

    python validation/exp_0131_reflex_set.py --dev <$CUBBY_SPEECH/dev_0131> --out validation/hearing_0131/reflex.json

**The rule** (written in the order before any read): the gate's sets, clean, through the cochlea's front only (the
scaling, the basilar membrane, the hair cell: no spikes, no nucleus, no decoder). Each channel's floor (the reflex's
own: the minimum of the 20 ms envelope over the last second, every 10 ms) is gathered over every utterance, and that
channel's ``ref_db`` is the 95th percentile of its floors in dB. So clean speech engages the reflex in about one frame
in twenty at most, and a floor above what clean speech reaches (steady noise) turns the channel down. The other
constants stay at ``reflex.DEFAULT``. No noisy material and no decoding result enters the setting.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

__wiring__ = "STANDALONE"
FS = 16000
GATE = ("librispeech_dev-clean", "librispeech_dev-other", "mls_french_dev", "mls_french_test", "mls_french_9_hours",
        "elevenlabs", "nick")
PCT = 95.0


def main() -> None:
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import reflex
    from cubbyllm.ear.cortex.cochlea import basilar, erb_space, hair_cell, scaled
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cf, P, n = erb_space(), reflex.DEFAULT, 0
    floors = [[] for _ in cf]
    for s in GATE:
        for wav in sorted((pathlib.Path(a.dev) / s).glob("*/*.wav")):
            sr, x = wavfile.read(wav)
            ihc = hair_cell(basilar(scaled(x.astype(np.float64) / 32768.0), cf))
            fl = reflex.floor(ihc, FS, P["smooth_ms"], P["frame_ms"], P["window_s"])
            db = 20 * np.log10(np.maximum(fl, 1e-9))
            for c in range(len(cf)):
                floors[c].append(db[c].astype(np.float32))
            n += 1
    ref = [round(float(np.percentile(np.concatenate(f), PCT)), 2) for f in floors]
    out = {"order": "0131", "rule": f"each channel's ref_db: the {PCT:.0f}th percentile of its floors over the gate's "
           "sets, clean; the rest DEFAULT", "utterances": n, "constants": {**P, "ref_db": ref}}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(n, "utterances; ref_db from", min(ref), "to", max(ref))


if __name__ == "__main__":
    main()
