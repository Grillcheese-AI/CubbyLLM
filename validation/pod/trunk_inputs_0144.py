"""trunk_inputs_0144 -- at home: the trunk leg's corpus for the box (order 0144; Cowork 2026-12-31 07:30, 0161's ruling
12; Nick: "Yes, c3 (~34 GB)"). It reads ``mix_0144.json``'s leg, takes each source with a share above 0 from the
first folder that holds ``<name>.u32`` (``--cache``: token_cache_c3, then ``--shards``: shards_0191), and writes, in
``--out``:

- ``_holdout.json`` and ``_sizes.json``: the cache's own for its shards, and for a 0191 shard its meta's
  ``held_out_tokens`` and ``train_tokens`` (its ``.u32`` is its training documents, then that tail);
- ``trunk_inputs.json``: every file the box fetches, with its bytes and sha256.

Nothing is changed in either folder. ``--upload`` then copies each file to ``s3://<bucket>/<prefix>/inputs/<corpus>/``
with the aws CLI (``admin_profile`` and the bucket from ``launch_0161.local.json``); without it, nothing leaves the PC.

    python validation/pod/trunk_inputs_0144.py --cache <c3> --shards <shards_0191> --out <dir> [--upload --prefix 0144-g6e-s2]

Wired: STANDALONE (at home, before the trunk's line; ``kit_0144_trunk`` fetches what it lists).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIX = os.path.join(os.path.dirname(HERE), "builders", "mix_0144.json")
CORPUS = "trunk_c3"

__wiring__ = "STANDALONE"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def plan(cache: str, shards: str, leg: str = "leg_1") -> dict:
    """{name: (path, held-out tokens, training tokens)} for each source of the leg with a share above 0."""
    m = json.load(open(MIX, encoding="utf-8"))[leg]
    holds = json.load(open(os.path.join(cache, "_holdout.json"), encoding="utf-8"))
    sizes = json.load(open(os.path.join(cache, "_sizes.json"), encoding="utf-8"))
    out, missing = {}, []
    for s in m["sources"]:
        n = s["name"]
        if s["share"] <= 0:
            continue
        if os.path.exists(os.path.join(cache, n + ".u32")):
            out[n] = (os.path.join(cache, n + ".u32"), int(holds[n]), int(sizes[n]))
        elif os.path.exists(os.path.join(shards, n + ".u32")):
            meta = json.load(open(os.path.join(shards, n + "_meta.json"), encoding="utf-8"))
            out[n] = (os.path.join(shards, n + ".u32"), int(meta["held_out_tokens"]), int(meta["train_tokens"]))
        else:
            missing.append(n)
    if missing:
        raise SystemExit(f"the leg names shards in neither folder: {missing}")
    return out


def build(cache: str, shards: str, out: str, leg: str = "leg_1") -> dict:
    os.makedirs(out, exist_ok=True)
    p = plan(cache, shards, leg)
    json.dump({n: h for n, (_p, h, _t) in p.items()}, open(os.path.join(out, "_holdout.json"), "w", encoding="utf-8"), indent=1)
    json.dump({n: t for n, (_p, _h, t) in p.items()}, open(os.path.join(out, "_sizes.json"), "w", encoding="utf-8"), indent=1)
    files = {}
    for n, (path, _h, _t) in sorted(p.items()):
        files[n + ".u32"] = {"bytes": os.path.getsize(path), "sha256": sha256(path), "from": path}
    for j in ("_holdout.json", "_sizes.json"):
        files[j] = {"bytes": os.path.getsize(os.path.join(out, j)), "sha256": sha256(os.path.join(out, j)),
                    "from": os.path.join(out, j)}
    man = {"leg": leg, "corpus": CORPUS, "files": {k: {"bytes": v["bytes"], "sha256": v["sha256"]} for k, v in files.items()}}
    json.dump(man, open(os.path.join(out, "trunk_inputs.json"), "w", encoding="utf-8"), indent=1)
    json.dump({k: v["from"] for k, v in files.items()}, open(os.path.join(out, "_from.local.json"), "w", encoding="utf-8"), indent=1)
    return man


def upload(out: str, prefix: str, aws: str, cfg: dict, run=subprocess.run) -> None:
    src = json.load(open(os.path.join(out, "_from.local.json"), encoding="utf-8"))
    base = f"s3://{cfg['bucket']}/{prefix}/inputs/{CORPUS}/"
    for name, path in sorted(src.items()) + [("trunk_inputs.json", os.path.join(out, "trunk_inputs.json"))]:
        run([aws, "s3", "cp", path, base + name, "--only-show-errors", "--profile", cfg["admin_profile"]], check=True)
        print(f"up: {name}", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--leg", default="leg_1")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--aws", default=shutil.which("aws") or "aws")
    a = ap.parse_args(argv)
    man = build(a.cache, a.shards, a.out, a.leg)
    print(f"{len(man['files'])} files, {sum(f['bytes'] for f in man['files'].values()) / 1e9:.2f} GB -> {a.out}", flush=True)
    if a.upload:
        if not a.prefix:
            raise SystemExit("--upload needs --prefix (the session's)")
        sys.path.insert(0, HERE)
        import launch_0161 as L
        cfg = L.load_local()
        if not cfg.get("admin_profile"):
            raise SystemExit("launch_0161.local.json names no admin_profile (Nick's own sign-in, never root)")
        upload(a.out, a.prefix, a.aws, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
