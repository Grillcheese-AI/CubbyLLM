"""Order 0131, step 1's redo: the STG reworked on the development material (Nick, 2026-12-12, "rework the stg").

    python validation/exp_0131_stg_dev.py --store <pangram_0131 folder> --protocol <protocol log> --out <log>

The design, the grid and the pick are the order's (written before this ran). A1 is calibrated once, as the read does
(2 s of silence), and its spikes kept for every reading; it is the same whatever the STG. For each of the 16 settings
(onset share, ``band``, ``surround``, ``tau_sus``) the STG's offsets are calibrated on that silence, then:
- **the rest line** on another 2 s of silence (the nerve's next seed): the layer's share in 1% to 4%, none saturated;
- **the phrase line** as the read computes it: a burst within -50 ms to +150 ms of "That" and of "Look", every reading,
  on the onset population (Nick, 2026-12-14, "Restart; read on onset cells"; the layer's and the sustained
  population's counts are reported);
- **the decoding** of each phone's manner under the protocol grid's pick (``--protocol``), one ElevenLabs
  voice held out at a time.
Under the pick (below), the onset and the sustained populations are also decoded alone. Nick's readings are not
read.

The round (Nick's "one more", the order's rule written before it ran): the first pass's 16 settings, then on its
best axonal delays (none or up to 40 ms) and recurrence (``g`` 0, 0.5 or 1); every setting decoded under the protocol
(``--protocol``, the protocol grid's log) at its C, 0.003 and 0.001. The pick over both passes: the best decoding
among the settings meeting the rest and phrase lines (the phrase line on the onset population, as amended), or the
rest line alone when none meets the phrase line; on a tie the protocol's own C, then the larger C, then the first
pass, then the simpler setting.

``--phrase`` (after the grid, a diagnostic, no pick): the phrase line on each population alone and on the layer, with
the share of the other words that get a burst too, and the pause before "Look" in each reading.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import itertools
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cubbyllm.ear.cortex import nucleus as Nu                          # noqa: E402
from cubbyllm.ear.cortex.cochlea import Cochlea                        # noqa: E402
from cubbyllm.ear.cortex.sheet import REST, Sheet, _neurons            # noqa: E402
import exp_0131_measures as M                                          # noqa: E402
from exp_0131_decode_dev import features, loso                         # noqa: E402

__wiring__ = "STANDALONE"
GRID = [{"onset": o, "band": w, "surround": s, "tau_sus": t}
        for o, w, s, t in itertools.product((0.25, 0.5), (1, 3), (0.0, 0.5), (5.0, 20.0))]


GRID2 = [{"onset": 0.5, "band": 1, "surround": 0.5, "tau_sus": 20.0, "delays": d, "recur": g}
         for d in (0, 40) for g in (0.0, 0.5, 1.0)]


def _simpler(g: dict) -> tuple:
    if "delays" in g:
        return (g["delays"], g["recur"])
    return (g["surround"] > 0, g["tau_sus"], g["band"], -g["onset"])


def phrase(stg: np.ndarray, words: list[dict]) -> tuple[bool, bool]:
    """(ms, STG) spikes -> a burst at "That", a burst at "Look" (the read's own computation)."""
    T = stg.shape[0] // 10
    share = stg[:T * 10].reshape(T, 10, -1).mean((1, 2))
    bb = np.array(M.bursts(share, REST)) / 100.0
    at = [bool(np.any((bb >= w["start"] - 0.05) & (bb <= w["start"] + 0.15))) for w in words]
    look = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
    return at[0], at[look]


def bursts_at(stg: np.ndarray, words: list[dict]) -> list[bool]:
    T = stg.shape[0] // 10
    bb = np.array(M.bursts(stg[:T * 10].reshape(T, 10, -1).mean((1, 2)), REST)) / 100.0
    return [bool(np.any((bb >= w["start"] - 0.05) & (bb <= w["start"] + 0.15))) for w in words]


def phrase_diag(reads: list, a1_cal: np.ndarray) -> dict:
    out = {"pause_before_look_ms": []}
    for g in GRID:
        sh = Sheet(**{**AS_RAN, **g})
        sh.calibrate_stg(a1_cal)
        name = "onset {onset} band {band} surround {surround} tau {tau_sus}".format(**g)
        for part, cut in (("layer", slice(None)), ("onset", slice(0, sh.n_on)), ("sustained", slice(sh.n_on, None))):
            that = look = 0
            other = []
            for a1, _, words in reads:
                at = bursts_at(sh.stg_layer(a1)[:, cut], words)
                k = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
                that, look = that + at[0], look + at[k]
                other.append(np.mean([v for i, v in enumerate(at) if i not in (0, k)]))
            out.setdefault(name, {})[part] = {"that": that, "look": look, "other_words": round(float(np.mean(other)), 3)}
        print(name, out[name], flush=True)
    for _, _, words in reads:
        k = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
        out["pause_before_look_ms"].append(round(1000 * (words[k]["start"] - words[k - 1]["end"])))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--phrase", action="store_true")
    ap.add_argument("--protocol", help="the protocol grid's log (its pick)")
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    base = Sheet(onset=1.0)                              # A1 alone is used: the same whatever the STG
    sil = np.zeros(2 * M.FS)
    base.calibrate(Nu.nucleus(Cochlea()(sil)))
    a1_of = lambda nuc: _neurons(base.a1_currents(base.drive(nuc)) + np.float32(base.a1_offset)).astype(np.uint8)
    a1_cal, a1_rest = a1_of(Nu.nucleus(Cochlea()(sil))), a1_of(Nu.nucleus(Cochlea(seed=132)(sil)))
    reads, y, spk = [], [], []
    for rd in (r for r in man["readings"] if r.get("variant") == "original"):
        al = json.loads((store / (rd["file"] + ".chars.json")).read_text(encoding="utf-8"))
        ph = M.phones_by_chars(al, fx["words"], fx["manner"])
        reads.append((a1_of(Nu.nucleus(Cochlea(seed=131)(M.decode(str(store / rd["file"]))))), ph,
                      M.words_by_chars(al, fx["words"])))
        y += [p["manner"] for p in ph]
        spk += ["_".join(pathlib.Path(rd["file"]).stem.split("_")[1:-1])] * len(ph)
        print(rd["file"], flush=True)
    y, spk = np.array(y), np.array(spk)
    if a.phrase:
        log = {"order": "0131", "step": "1, redo: the STG's phrase line by population (diagnostic)", **phrase_diag(reads, a1_cal)}
        pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
        return
    proto = json.loads(pathlib.Path(a.protocol).read_text(encoding="utf-8"))["pick"]
    log = {"order": "0131", "step": "1, redo: the STG round (Nick's 'one more')", "phones": int(len(y)),
           "protocol": proto, **stg_round(reads, y, spk, a1_cal, a1_rest, proto)}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "grid"}), flush=True)


AS_RAN = {"delays": 0, "recur": 0.0}                    # the defaults when the round ran (the pick is the default now)


def simulate(g: dict, reads: list, a1_cal, a1_rest):
    sh = Sheet(**{**AS_RAN, **g})
    sh.calibrate_stg(a1_cal)
    rest = sh.stg_layer(a1_rest)
    return sh, rest, [sh.stg_layer(a1).astype(np.uint8) for a1, _, _ in reads]


def stg_round(reads, y, spk, a1_cal, a1_rest, proto: dict) -> dict:
    """The order's round (written before it ran): the first pass, its best as the second pass's base, the pick."""
    Cp = proto["C"]
    Cs = [Cp] + [c for c in (0.003, 0.001) if c != Cp]

    def evaluate(g: dict, n: int) -> list[dict]:
        sh, rest, stg = simulate(g, reads, a1_cal, a1_rest)
        base = {**g, "pass": n, "rest_share": round(float(rest.mean()), 4), "saturated": int((rest.mean(0) > 0.5).sum()),
                "sus_share_speech": round(float(np.mean([s[:, sh.n_on:].mean() for s in stg])), 4)}
        for part, cut in (("layer", slice(None)), ("onset", slice(0, sh.n_on)), ("sustained", slice(sh.n_on, None))):
            at = [phrase(s[:, cut], w) for s, (_, _, w) in zip(stg, reads)]
            base[f"phrase_{part}"] = [sum(t for t, _ in at), sum(k for _, k in at)]
        base["rest_ok"] = 0.01 <= base["rest_share"] <= 0.04 and not base["saturated"]
        base["phrase_ok"] = base["phrase_onset"] == [len(reads), len(reads)]    # on the onset cells (Nick, 12-14)
        X = np.concatenate([features(s.T, ph, proto, False) for s, (_, ph, _) in zip(stg, reads)])
        rows = []
        for C in Cs:
            acc, by_voice = loso(X, y, spk, C)
            rows.append({**base, "C": C, "stg": acc, "by_voice": by_voice})
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "by_voice"}), flush=True)
        return rows

    def pick(rows: list[dict]) -> tuple[dict, str]:
        ok = [r for r in rows if r["rest_ok"] and r["phrase_ok"]]
        how = "the rest and phrase lines"
        if not ok:
            ok, how = [r for r in rows if r["rest_ok"]], "the rest line (no setting met the phrase line on the onset cells)"
        key = lambda r: (-r["stg"], r["C"] != Cp, -r["C"], r["pass"], _simpler(r))
        return min(ok, key=key), how

    rows1 = [r for g in GRID for r in evaluate(g, 1)]
    first, how1 = pick(rows1)
    base = {k: first[k] for k in GRID[0]}
    rows2 = [r for d in (0, 40) for g in (0.0, 0.5, 1.0) if (d, g) != (0, 0.0)
             for r in evaluate({**base, "delays": d, "recur": g}, 2)]
    best, how = pick(rows1 + rows2)
    g = {k: best[k] for k in (GRID2[0] if best["pass"] == 2 else GRID[0])}
    sh, _, stg = simulate(g, reads, a1_cal, a1_rest)
    alone = {}
    for name, cut in (("onset", slice(0, sh.n_on)), ("sustained", slice(sh.n_on, None))):
        X = np.concatenate([features(s[:, cut].T, ph, proto, False) for s, (_, ph, _) in zip(stg, reads)])
        alone[name] = loso(X, y, spk, best["C"])[0]
    return {"Cs": Cs, "first_pass_best": {**base, "C": first["C"], "stg": first["stg"], "chosen_on": how1},
            "pick": {**g, "C": best["C"]}, "pick_stg": best["stg"], "pick_by_voice": best["by_voice"],
            "chosen_on": how, "pick_alone": alone, "line_on_development": best["stg"] >= 0.50,
            "grid": rows1 + rows2}

if __name__ == "__main__":
    main()
