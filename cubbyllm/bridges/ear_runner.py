"""ear_runner -- run in the ear's own Python (order 0098; `onnx-asr` with `onnxruntime` on CPU), never imported by
CubbyLLM: Parakeet TDT 0.6B v3 (NVIDIA, CC BY 4.0; the ONNX export `onnx-asr` reads) over the chunks of one 16 kHz mono
WAV, each word with its start and end (seconds in the file) and its mean token log-probability.

    python ear_runner.py <audio.wav> <chunks.json> <model dir> <out.json> [--threads 6]

`chunks.json` is [[start_s, end_s], ...] (cut at pauses by `ear_client.chunks`). A token opening with "▁" or a space
starts a word; a word ends where the next starts, or at its chunk's end.

Wired: STANDALONE -- a subprocess script for `cubbyllm.bridges.ear_client`.
"""
from __future__ import annotations

import json
import sys

__wiring__ = "STANDALONE"
MODEL = "nemo-parakeet-tdt-0.6b-v3"


def words_of(tokens, times, logprobs, offset: float, end: float) -> list[dict]:
    out: list[dict] = []
    for i, tok in enumerate(tokens or []):
        lp = float(logprobs[i]) if logprobs is not None and i < len(logprobs) else None
        t = offset + float(times[i])
        if not out or tok.startswith(("▁", " ")):
            text = tok.lstrip("▁ ")
            if out:
                out[-1]["end"] = round(t, 3)
            out.append({"start": round(t, 3), "end": round(end, 3), "text": text, "lps": [] if lp is None else [lp]})
        else:
            out[-1]["text"] += tok
            if lp is not None:
                out[-1]["lps"].append(lp)
    for w in out:
        lps = w.pop("lps")
        w["logprob"] = round(sum(lps) / len(lps), 4) if lps else None
    return [w for w in out if w["text"]]


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    threads = int(argv[argv.index("--threads") + 1]) if "--threads" in argv else 6
    wav, chunks, model_dir, out = argv[:4]
    import numpy as np
    import onnx_asr
    import onnxruntime as ort
    import soundfile as sf
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.inter_op_num_threads = 1
    asr = onnx_asr.load_model(MODEL, model_dir, sess_options=so, providers=["CPUExecutionProvider"]).with_timestamps()
    audio, rate = sf.read(wav, dtype="float32")
    words: list[dict] = []
    for a, b in json.load(open(chunks, encoding="utf-8")):
        piece = np.ascontiguousarray(audio[int(a * rate):int(b * rate)])
        if len(piece) < rate // 10:
            continue
        res = asr.recognize(piece, sample_rate=rate)
        words += words_of(res.tokens, res.timestamps, getattr(res, "logprobs", None), a, b)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"ok": True, "words": words}, fh, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
