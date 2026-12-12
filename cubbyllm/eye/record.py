"""The watch record (order 0096): what CubeMind's analyzer returned on one file (`cubbyllm.bridges.eye_client.run`),
in the shape Cubby speaks from, and the store of the watches made (off the repo, at ``CUBBY_EYE_STORE``).

The record holds the file's SHA-256, its duration and the part watched, the frames read, the scenes (CubeMind's
segments joined where it split only because 5 s had passed: a scene ends at a change it saw), the valence and arousal
it met (the scenes' means, by duration), its taste score, the nearest earlier watches with their dates, the settings
and CubeMind's commit. The same file, settings and taste give the same record, byte for byte (`dumps`); no clock in it.

Wired: WIRED (`cubbyllm.eye.watch`).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

__wiring__ = "WIRED"

VERSION = 1
SETTINGS = {"subsample": 0, "max_frames": 0, "cap_frames": 6000, "seed": 42}


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dumps(rec: dict) -> str:
    return json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def scenes(segments: list[dict]) -> list[dict]:
    """CubeMind's segments -> scenes: a segment that began only because 5 s had passed ("time") continues the scene."""
    out: list[dict] = []
    for s in segments:
        if out and s.get("reason") == "time":
            out[-1]["end_s"] = s["end_s"]
        else:
            out.append({"start_s": s["start_s"], "end_s": s["end_s"], "change": s.get("change", 0.0)})
    for s in out:
        s["duration_s"] = round(s["end_s"] - s["start_s"], 3)
    return out


def _mean(segments: list[dict], key: str) -> float:
    w = [(max(0.0, s["end_s"] - s["start_s"]), float(s.get(key) or 0.0)) for s in segments]
    total = sum(d for d, _ in w)
    return round(sum(d * v for d, v in w) / total, 4) if total else 0.0


def similarity(a: str, b: str) -> float:
    """1 - the Hamming distance between two fingerprints (hex), over their bits."""
    if not a or not b or len(a) != len(b):
        return 0.0
    x = int(a, 16) ^ int(b, 16)
    return round(1.0 - bin(x).count("1") / (4 * len(a)), 4)


def build(digest: str, result: dict, settings: dict, commit: str | None, nearest: list[dict]) -> dict:
    segs = result.get("segments") or []
    sc = scenes(segs)
    return {
        "version": VERSION, "sha256": digest, "cubemind": commit, "settings": dict(sorted(settings.items())),
        "duration_s": result["duration_s"], "covered_s": result.get("covered_s", result["duration_s"]),
        "fps": result.get("fps"), "width": result.get("width"), "height": result.get("height"),
        "frames_read": result["frames_read"], "frame_step": result.get("subsample"), "scenes": sc, "cuts": max(0, len(sc) - 1),
        "valence": _mean(segs, "valence"), "arousal": _mean(segs, "arousal"), "taste": result["taste_score"],
        "fingerprint": result.get("fingerprint", ""), "nearest": list(nearest),
        **({"decoder": result["decoder"]} if result.get("decoder") else {}),   # order 0129: absent unless asked for
    }


class Store:
    """The watches made: ``watches.jsonl`` (one line a watch: its key, the date, the fingerprint), ``records/<key>.json``
    (the record as `dumps` wrote it) and ``taste/cubemind_*`` (CubeMind's own taste files, which it reads and writes)."""

    def __init__(self, folder) -> None:
        self.folder = Path(folder)
        (self.folder / "records").mkdir(parents=True, exist_ok=True)
        (self.folder / "taste").mkdir(exist_ok=True)

    @property
    def taste(self) -> str:
        return str(self.folder / "taste" / "cubemind")

    @staticmethod
    def key(digest: str, settings: dict, commit: str | None) -> str:
        tag = hashlib.sha256(json.dumps([settings, commit], sort_keys=True).encode()).hexdigest()[:12]
        return f"{digest[:24]}_{tag}"

    def _index(self) -> list[dict]:
        f = self.folder / "watches.jsonl"
        if not f.is_file():
            return []
        return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]

    def get(self, key: str) -> str | None:
        f = self.folder / "records" / f"{key}.json"
        return f.read_text(encoding="utf-8") if f.is_file() else None

    def nearest(self, fingerprint: str, digest: str, k: int = 2) -> list[dict]:
        """The `k` earlier watches of other files closest to this one, with their dates (ties: the earlier first)."""
        seen: dict[str, dict] = {}
        for w in self._index():
            if w["sha256"] != digest and w["sha256"] not in seen:
                seen[w["sha256"]] = {"date": w["date"], "similarity": similarity(fingerprint, w["fingerprint"])}
        best = sorted(seen.values(), key=lambda x: (-x["similarity"], x["date"]))
        return best[:k]

    def add(self, key: str, rec: dict, date: str) -> str:
        text = dumps(rec)
        (self.folder / "records" / f"{key}.json").write_text(text, encoding="utf-8")
        with open(self.folder / "watches.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"key": key, "sha256": rec["sha256"], "date": date,
                                 "fingerprint": rec["fingerprint"]}, sort_keys=True) + "\n")
        return text
