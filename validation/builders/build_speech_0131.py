"""Order 0131's second redo: the development material, picked by a fixed seed and written for the local aligner.

    python -I validation/builders/build_speech_0131.py --src <$CUBBY_SPEECH/_downloads> --ear <the ear store's
        pangram_0131 folder> --out <$CUBBY_SPEECH/dev_0131> --speakers validation/hearing_0131/speakers.json

The picks (seed 131, fixed before any audio is read through the cochlea; the order's section 1 and section 8):
- **LibriSpeech** dev-clean and dev-other (CC BY 4.0): two utterances a speaker, read from the tar files.
- **MLS French** dev, test and 9-hour (CC BY 4.0): two utterances a speaker.
- **WorldSpeech fr_ca** test (CC BY-NC 4.0, development only): the segments whose CER is at most 0.05, then up to
  four a sitting. A sitting is the date and the room in the video's name (``20251210_CH``); the set has no speaker ids.
- **ElevenLabs' 14 readings and Nick's three takes** (the ear store): the pangram, every reading.

Each pick becomes ``<out>/<set>/<speaker>/<utt>.wav`` (16 kHz mono, 16-bit, through ffmpeg) and ``<utt>.lab`` (its
transcript, for the aligner). ``--speakers`` gets the committed list: every speaker and sitting id with its counts,
numbers and set names only (no transcript, no name). Nothing of the audio comes into the repo.

Wired: STANDALONE (order 0131's data builder).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import tarfile
from collections import defaultdict
from pathlib import Path

__wiring__ = "STANDALONE"
SEED = 131


def to_wav(raw: bytes | None, out: Path, src: Path | None = None) -> float:
    """Decode audio (bytes, or a file) to 16 kHz mono 16-bit WAV; return its length in seconds."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src) if src else "pipe:0", "-ac", "1", "-ar", "16000",
           "-sample_fmt", "s16", str(out)]
    subprocess.run(cmd, input=raw, check=True)
    return (out.stat().st_size - 44) / 32000.0


def librispeech(src: Path, out: Path, rng: random.Random) -> dict:
    got = {}
    for part in ("dev-clean", "dev-other"):
        with tarfile.open(src / "librispeech" / f"{part}.tar.gz") as tf:
            members = {m.name: m for m in tf.getmembers() if m.isfile()}
            trans, flac = {}, defaultdict(list)
            for name, m in members.items():
                if name.endswith(".trans.txt"):
                    for line in tf.extractfile(m).read().decode("utf-8").splitlines():
                        uid, text = line.split(" ", 1)
                        trans[uid] = text
                elif name.endswith(".flac"):
                    flac[name.split("/")[-3]].append(name)
            spk = {}
            for s in sorted(flac, key=int):
                for name in rng.sample(sorted(flac[s]), 2):
                    uid = Path(name).stem
                    d = out / f"librispeech_{part}" / s
                    secs = to_wav(tf.extractfile(members[name]).read(), d / f"{uid}.wav")
                    (d / f"{uid}.lab").write_text(trans[uid], encoding="utf-8")
                    spk.setdefault(s, []).append(round(secs, 2))
            got[f"librispeech_{part}"] = spk
    return got


def parquet_rows(path: Path, cols: list[str]):
    import pyarrow.parquet as pq
    f = pq.ParquetFile(path)
    for g in range(f.num_row_groups):
        yield from f.read_row_group(g, columns=cols).to_pylist()


def mls_french(src: Path, out: Path, rng: random.Random) -> dict:
    got = {}
    for part in ("dev", "test", "9_hours"):
        path = src / "mls_french" / f"{part}.parquet"
        ids = defaultdict(list)
        for i, r in enumerate(parquet_rows(path, ["speaker_id", "id"])):
            ids[r["speaker_id"]].append((r["id"], i))
        pick = {i for s in sorted(ids, key=int) for _id, i in rng.sample(sorted(ids[s]), min(2, len(ids[s])))}
        spk = {}
        for i, r in enumerate(parquet_rows(path, ["audio", "transcript", "speaker_id", "id"])):
            if i not in pick:
                continue
            d = out / f"mls_french_{part}" / r["speaker_id"]
            secs = to_wav(r["audio"]["bytes"], d / f"{r['id']}.wav")
            (d / f"{r['id']}.lab").write_text(r["transcript"], encoding="utf-8")
            spk.setdefault(r["speaker_id"], []).append(round(secs, 2))
        got[f"mls_french_{part}"] = spk
    return got


def sitting(url: str) -> str:
    m = re.search(r"/(\d{8})_([A-Z]+)_\d+\.mp4$", url)
    return f"{m.group(1)}_{m.group(2)}" if m else "unknown"


def worldspeech_picks(src: Path, rng: random.Random, cer: float = 0.05):
    """The segments under the CER line by sitting, and each sitting's seeded picks in the order drawn."""
    files = sorted((src / "worldspeech_fr_ca").glob("test-*.parquet"))
    keep, seen = defaultdict(list), 0
    for fi, path in enumerate(files):
        for i, r in enumerate(parquet_rows(path, ["cer", "source_url", "segment_id"])):
            seen += 1
            if r["cer"] is not None and r["cer"] <= cer:
                keep[sitting(r["source_url"])].append((r["segment_id"], fi, i))
    order = {s: rng.sample(sorted(keep[s]), min(4, len(keep[s]))) for s in sorted(keep)}
    return files, keep, seen, order


def one_a_sitting(src: Path, align: Path, path: Path) -> int:
    """Cowork, 2026-12-16 07:48: one WorldSpeech segment a sitting, the first of its seeded picks the aligner aligned."""
    _f, _k, _s, order = worldspeech_picks(src, random.Random(SEED + 2))
    got = []
    for s, picks in order.items():
        ok = [sid for sid, _fi, _i in picks if (align / "worldspeech_fr_ca" / s / f"{sid}.json").exists()]
        if ok:
            got.append(f"worldspeech_fr_ca/{s}/{ok[0]}")
    path.write_text(json.dumps({"order": "0131", "rule": "one segment a sitting: the first of its seeded picks "
                                "(seed 133) that the aligner aligned", "sittings": len(order), "items": got},
                               indent=1), encoding="utf-8")
    return len(got)


def worldspeech(src: Path, out: Path, rng: random.Random, cer: float = 0.05) -> dict:
    files, keep, seen, order = worldspeech_picks(src, rng, cer)
    pick = {(fi, i) for s in order for _sid, fi, i in order[s]}
    spk = {}
    for fi, path in enumerate(files):
        for i, r in enumerate(parquet_rows(path, ["audio", "human_transcript", "source_url", "segment_id"])):
            if (fi, i) not in pick:
                continue
            s = sitting(r["source_url"])
            d = out / "worldspeech_fr_ca" / s
            secs = to_wav(r["audio"]["bytes"], d / f"{r['segment_id']}.wav")
            (d / f"{r['segment_id']}.lab").write_text(r["human_transcript"], encoding="utf-8")
            spk.setdefault(s, []).append(round(secs, 2))
    return {"worldspeech_fr_ca": spk, "worldspeech_seen": seen,
            "worldspeech_under_cer": sum(len(v) for v in keep.values())}


def pangram(ear: Path, out: Path) -> dict:
    text = json.loads((ear / "pangram_phones.json").read_text(encoding="utf-8"))["sentence"]
    el = sorted(p.name for p in ear.glob("el_*_take*.mp3") if "_cat_" not in p.name)
    got = {"elevenlabs": {}, "nick": {}}
    for name in el:
        voice = name.split("_take")[0]
        d = out / "elevenlabs" / voice
        secs = to_wav(None, d / f"{Path(name).stem}.wav", ear / name)
        (d / f"{Path(name).stem}.lab").write_text(text, encoding="utf-8")
        got["elevenlabs"].setdefault(voice, []).append(round(secs, 2))
    for p in sorted(ear.glob("nick_take*.wav")):
        d = out / "nick" / "nick"
        secs = to_wav(None, d / p.name, p)
        (d / f"{p.stem}.lab").write_text(text, encoding="utf-8")
        got["nick"].setdefault("nick", []).append(round(secs, 2))
    return got


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--ear")
    ap.add_argument("--out")
    ap.add_argument("--speakers")
    ap.add_argument("--one-a-sitting", help="write only WorldSpeech's one-a-sitting list here (needs --align)")
    ap.add_argument("--align", help="the aligner's output folder")
    a = ap.parse_args(argv)
    if a.one_a_sitting:
        print(one_a_sitting(Path(a.src), Path(a.align), Path(a.one_a_sitting)), "segments")
        return
    src, out = Path(a.src), Path(a.out)
    got = {}
    got.update(librispeech(src, out, random.Random(SEED)))
    got.update(mls_french(src, out, random.Random(SEED + 1)))
    got.update(worldspeech(src, out, random.Random(SEED + 2)))
    got.update(pangram(Path(a.ear), out))
    sets = {k: v for k, v in got.items() if isinstance(v, dict)}
    summary = {"order": "0131", "seed": SEED, "cer_line": 0.05,
               "sets": {k: {"speakers": len(v), "utterances": sum(len(x) for x in v.values()),
                            "seconds": round(sum(sum(x) for x in v.values()), 1), "ids": sorted(v)}
                        for k, v in sets.items()},
               "worldspeech_seen": got.get("worldspeech_seen"), "worldspeech_under_cer": got.get("worldspeech_under_cer")}
    Path(a.speakers).parent.mkdir(parents=True, exist_ok=True)
    Path(a.speakers).write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: {x: y for x, y in v.items() if x != "ids"} for k, v in summary["sets"].items()}, indent=1))


if __name__ == "__main__":
    main()
