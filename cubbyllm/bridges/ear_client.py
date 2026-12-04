"""ear_client -- the speech engine of order 0098, in a process of its own: a video's sound as 16 kHz mono WAV
(`ffmpeg`), then words with their times from Parakeet TDT 0.6B v3 (NVIDIA, CC BY 4.0), its ONNX export through
`onnx-asr` on CPU (`ear_runner.py` under the ear's Python), over chunks cut at pauses (`chunks`). The pilot's second
engine, Whisper large-v3-turbo, was removed after it (Nick, 2026-12-04: it wrote into stretches with no speech);
`5e7d6b3` keeps it reproducible. No network. Where they are comes from the local config, never the repo:
  ``CUBBY_EAR_ENGINES``  the folder holding ``parakeet-tdt-0.6b-v3-onnx/``;
  ``CUBBY_EAR_PYTHON``   the Python with `onnx-asr` (default: ``venv`` beside the engines' folder).
A missing engine: {"ok": False, "error": "not connected"}; a failed run: "could not listen: ...". Never made-up words.

Wired: STANDALONE (`cubbyllm.ear.transcribe`, a batch command; nothing serves it).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .. import local_paths

__wiring__ = "STANDALONE"

RUNNER = Path(__file__).with_name("ear_runner.py")
ENGINES = {
    "parakeet": {"name": "Parakeet TDT 0.6B v3 (ONNX, onnx-asr, CPU)", "licence": "CC BY 4.0",
                 "credit": "NVIDIA, nvidia/parakeet-tdt-0.6b-v3; ONNX export istupakov/parakeet-tdt-0.6b-v3-onnx"},
}
CHUNK_S = 24.0


def home() -> Path | None:
    got = local_paths.value("CUBBY_EAR_ENGINES")
    return Path(got) if got and Path(got).is_dir() else None


def _paths(engine: str) -> dict | None:
    h = home()
    if h is None:
        return None
    py = Path(local_paths.value("CUBBY_EAR_PYTHON") or h.parent / "venv" / "Scripts" / "python.exe")
    model = h / "parakeet-tdt-0.6b-v3-onnx"
    ok = engine in ENGINES and py.is_file() and (model / "vocab.txt").is_file()
    return {"python": py, "model": model} if ok else None


def wav(video, out: Path, ffmpeg: str = "ffmpeg") -> bool:
    r = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
                        "-c:a", "pcm_s16le", str(out)], capture_output=True, timeout=1800)
    return r.returncode == 0 and out.is_file() and out.stat().st_size > 44


def chunks(audio: Path, total: float, ffmpeg: str = "ffmpeg", most: float = CHUNK_S) -> list[list[float]]:
    """[start, end] pieces of at most `most` seconds, cut at the middle of a pause where there is one."""
    r = subprocess.run([ffmpeg, "-v", "info", "-i", str(audio), "-af", "silencedetect=noise=-35dB:d=0.3", "-f",
                        "null", "-"], capture_output=True, text=True, timeout=1800)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    pauses = [(a + b) / 2 for a, b in zip(starts, ends)]
    out, at = [], 0.0
    while total - at > most:
        cut = max((p for p in pauses if at + 2.0 < p <= at + most), default=at + most)
        out.append([round(at, 3), round(cut, 3)])
        at = cut
    if total - at > 0.05:
        out.append([round(at, 3), round(total, 3)])
    return out


def _parakeet(p: dict, audio: Path, total: float, tmp: Path, threads: int, timeout: float) -> dict:
    (tmp / "chunks.json").write_text(json.dumps(chunks(audio, total)), encoding="utf-8")
    out = tmp / "words.json"
    r = subprocess.run([str(p["python"]), str(RUNNER), str(audio), str(tmp / "chunks.json"), str(p["model"]), str(out),
                        "--threads", str(threads)], capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, OMP_NUM_THREADS=str(threads), PYTHONIOENCODING="utf-8"))
    if not out.is_file():
        return {"ok": False, "error": "could not listen: " + ((r.stderr or "").strip().splitlines() or ["?"])[-1][:200]}
    return json.loads(out.read_text(encoding="utf-8"))


def listen(video, engine: str, *, lang: str = "auto", threads: int = 6, timeout: float = 3600.0) -> dict:
    """-> {"ok": True, "words": [{"start", "end", "text", ...}], "engine": ENGINES[engine], "settings": ...} or
    {"ok": False, "error": ...}."""
    p = _paths(engine)
    if p is None:
        return {"ok": False, "error": "not connected"}
    with tempfile.TemporaryDirectory(prefix="ear_") as d:
        tmp = Path(d)
        audio = tmp / "sound.wav"
        if not wav(video, audio):
            return {"ok": False, "error": "could not listen: no sound decoded"}
        total = (audio.stat().st_size - 44) / 32000.0
        try:
            got = _parakeet(p, audio, total, tmp, threads, timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"could not listen: over the time limit ({timeout:.0f} s)"}
    got.update(engine=dict(ENGINES[engine], key=engine), settings={"lang": lang, "threads": threads,
                                                                  "chunk_s": CHUNK_S})
    return got
