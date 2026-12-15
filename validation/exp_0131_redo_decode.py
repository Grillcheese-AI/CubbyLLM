"""Order 0131, step 1's redo (development material only): where the phones' manner is lost on the way up.

    python validation/exp_0131_redo_decode.py --store <pangram_0131 folder> --out validation/logs/x.json

The redo's development read (``exp_0131_hearing.py --redo``) met every line but the decoding: the STG 28.8%, A1 38.1%,
the filterbank 45.0%, the majority class 38.9%. Here the same phones (character-timed), the same decoder (logistic
regression, C = 0.1, one speaker held out) read each stage on the ElevenLabs readings: the filterbank, the nerve's
rate by channel, each cell type of the nucleus, A1 and the STG; then A1 and the STG again with the octopus cells
silenced at the sheet's input (the redesign fires at every onset: does that drown the sheet?). Nothing here is a line:
it says where to look before anything is frozen. Nick's readings are not read.

Wired: STANDALONE (order 0131's development diagnostics).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cubbyllm.ear.cortex import nucleus as Nu                          # noqa: E402
from cubbyllm.ear.cortex.cochlea import Cochlea                        # noqa: E402
from cubbyllm.ear.cortex.sheet import Sheet                            # noqa: E402
import exp_0131_measures as M                                          # noqa: E402
from exp_0131_hearing import at_rest, decode_manner                    # noqa: E402

__wiring__ = "STANDALONE"
FS = M.FS


def _rows(a: np.ndarray, spans: list[tuple[int, int]], scale: int = 1) -> list[np.ndarray]:
    """Each phone's mean of ``a`` (rows x time) over its span (time in ms x ``scale`` samples)."""
    return [a[:, s * scale:max(s * scale + 1, e * scale)].mean(1) for s, e in spans]


def stages(x: np.ndarray, ph: list[dict], sheet: Sheet) -> dict[str, list[np.ndarray]]:
    nerve = Cochlea(seed=131)(x)
    nuc = Nu.nucleus(nerve)
    spans = [(int(p["start"] * 1000), int(p["end"] * 1000)) for p in ph]
    n = nerve["cf"].shape[0]
    rate = Nu.per_channel(nerve["spikes"], nerve["channel"], n).astype(np.float32)
    out = {"fb": [10 * np.log10(v + 1e-12) for v in _rows(nerve["bm"].astype(np.float64) ** 2, spans, FS // 1000)],
           "nerve": _rows(rate, spans, FS // 1000)}
    for k in ("bushy", "chopper", "octopus"):
        out[k] = _rows(nuc[k].astype(np.float32), spans, FS // 1000)
    full = sheet(nuc)
    quiet = sheet({**nuc, "octopus": np.zeros_like(nuc["octopus"])})
    for name, r in (("a1", full["a1"]), ("stg", full["stg"]), ("a1_no_octopus", quiet["a1"]),
                    ("stg_no_octopus", quiet["stg"])):
        out[name] = _rows(r.T.astype(np.float32), spans)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    sheet = Sheet(onset=1.0)                             # as it ran: step 1's layer (the defaults then)
    at_rest(sheet)                                       # calibrated as the read calibrates it
    F, y, spk = {}, [], []
    for rd in (r for r in man["readings"] if r.get("variant") == "original"):
        al = json.loads((store / (rd["file"] + ".chars.json")).read_text(encoding="utf-8"))
        ph = M.phones_by_chars(al, fx["words"], fx["manner"])
        for k, v in stages(M.decode(str(store / rd["file"])), ph, sheet).items():
            F.setdefault(k, []).extend(v)
        y += [p["manner"] for p in ph]
        spk += ["_".join(pathlib.Path(rd["file"]).stem.split("_")[1:-1])] * len(ph)
        print(rd["file"], flush=True)
    F = {k: np.stack(v) for k, v in F.items()}
    got = decode_manner(F, np.array(y), np.array(spk))
    log = {"order": "0131", "step": "1, redo (development diagnostics)", "phones": len(y),
           "dims": {k: int(v.shape[1]) for k, v in F.items()}, "decoding": got}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps(log), flush=True)


if __name__ == "__main__":
    main()
