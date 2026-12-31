"""trunk_inputs_0144 -- at home: the trunk leg's corpus for the box (order 0144; Cowork 2026-12-31 07:30, 0161's ruling
12; Nick: "Yes, c3 (~34 GB)"). It reads ``mix_0144.json``'s leg, takes each source with a share above 0 from the
first folder that holds ``<name>.u32`` (``--cache``: token_cache_c3, then ``--shards``: shards_0191), and writes, in
``--out``:

- ``_holdout.json`` and ``_sizes.json``: the cache's own for its shards, and for a 0191 shard its meta's
  ``held_out_tokens`` and ``train_tokens`` (its ``.u32`` is its training documents, then that tail);
- ``trunk_inputs.json``: every file the box fetches, with its bytes and sha256.

Nothing is changed in either folder. ``--upload`` sends each file to ``s3://<bucket>/<prefix>/inputs/<corpus>/``
read once (hashed as it streams to ``aws s3 cp -``: the Drive mirror's client ran out of cache reading it twice),
a failed read tried again, the files done kept for a rerun, and the manifest last, with the aws CLI
(``admin_profile`` and the bucket from ``launch_0161.local.json``); without it, nothing leaves the PC.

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
import time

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


BLOCK = 1 << 28                                     # bytes a reopen: the Drive client caches an open file whole
GUARD = {"path": None, "floor_gb": 3.0}             # the disk the Drive client caches on (``--guard-disk``)


def room(sleep=None, free=None) -> None:
    """Wait while the guarded disk has under ``floor_gb`` free (the cache of the block just closed draining)."""
    if not GUARD["path"]:
        return
    for _ in range(90):
        if (free or (lambda: shutil.disk_usage(GUARD["path"]).free))() >= GUARD["floor_gb"] * 1e9:
            return
        (sleep or time.sleep)(10)
    raise OSError(f"{GUARD['path']} stayed under {GUARD['floor_gb']} GB free for 15 minutes")


def stream_put(path: str, dest: str, aws: str, profile: str, popen=subprocess.Popen, block: int | None = None) -> str:
    """``path`` to ``dest`` read once: each block hashed and written to ``aws s3 cp -``; the sha256 of what went up.
    The file is opened again for each block, so a Drive mirror's client drops its cache of it between blocks (an
    open file is cached whole on its disk: C: fell from 6 to 2 GB on a 4.9 GB shard). A read that fails kills the
    copy (S3 keeps no object of an unfinished upload) and raises."""
    h, size, block = hashlib.sha256(), os.path.getsize(path), block or BLOCK
    p = popen([aws, "s3", "cp", "-", dest, "--expected-size", str(size), "--only-show-errors", "--profile", profile],
              stdin=subprocess.PIPE)
    try:
        for off in range(0, size, block):
            room()
            with open(path, "rb") as f:
                f.seek(off)
                left = min(block, size - off)
                while left:
                    b = f.read(min(1 << 23, left))
                    if not b:
                        raise OSError(f"{os.path.basename(path)} ended at {off + block - left} of {size} bytes")
                    h.update(b)
                    p.stdin.write(b)
                    left -= len(b)
        p.stdin.close()
    except BaseException:
        p.kill()
        p.wait()
        raise
    if p.wait() != 0:
        raise OSError(f"aws s3 cp exited {p.returncode} for {os.path.basename(path)}")
    return h.hexdigest()


def with_retries(fn, name: str, tries: int = 5, wait_s: float = 120.0, sleep=None):
    """``fn()``, again after ``wait_s`` on an OSError (the Drive client's cache full, a blink), ``tries`` times."""
    for i in range(1, tries + 1):
        try:
            return fn()
        except OSError as e:
            if i == tries:
                raise
            print(f"{name}: {e}; again in {wait_s:g} s ({i} of {tries})", flush=True)
            (sleep or time.sleep)(wait_s)


def build(cache: str, shards: str, out: str, leg: str = "leg_1", put=None) -> dict:
    """The merged files and the manifest in ``out``. ``put(path, name)`` (the upload) returns the sha256 of what it
    sent, read once; without it each file is hashed here. Files done are kept in ``_progress.local.json``: a rerun
    skips them."""
    os.makedirs(out, exist_ok=True)
    p = plan(cache, shards, leg)
    json.dump({n: h for n, (_p, h, _t) in p.items()}, open(os.path.join(out, "_holdout.json"), "w", encoding="utf-8"), indent=1)
    json.dump({n: t for n, (_p, _h, t) in p.items()}, open(os.path.join(out, "_sizes.json"), "w", encoding="utf-8"), indent=1)
    prog_path = os.path.join(out, "_progress.local.json")
    prog = json.load(open(prog_path, encoding="utf-8")) if os.path.exists(prog_path) else {}
    files = {}
    for n, (path, _h, _t) in sorted(p.items()):
        name, size = n + ".u32", os.path.getsize(path)
        if prog.get(name, {}).get("bytes") != size:
            sha = with_retries(lambda: put(path, name) if put else sha256(path), name)
            prog[name] = {"bytes": size, "sha256": sha}
            json.dump(prog, open(prog_path, "w", encoding="utf-8"), indent=1)
            print(f"{'up' if put else 'hashed'}: {name} ({size / 1e9:.2f} GB)", flush=True)
        files[name] = {"bytes": size, "sha256": prog[name]["sha256"], "from": path}
    for j in ("_holdout.json", "_sizes.json"):
        files[j] = {"bytes": os.path.getsize(os.path.join(out, j)), "sha256": sha256(os.path.join(out, j)),
                    "from": os.path.join(out, j)}
    man = {"leg": leg, "corpus": CORPUS, "files": {k: {"bytes": v["bytes"], "sha256": v["sha256"]} for k, v in files.items()}}
    json.dump(man, open(os.path.join(out, "trunk_inputs.json"), "w", encoding="utf-8"), indent=1)
    json.dump({k: v["from"] for k, v in files.items()}, open(os.path.join(out, "_from.local.json"), "w", encoding="utf-8"), indent=1)
    return man


def upload_small(out: str, base: str, aws: str, profile: str, run=subprocess.run) -> None:
    """The merged json files, then the manifest last (the box fetches only what a manifest on S3 lists)."""
    for name in ("_holdout.json", "_sizes.json", "trunk_inputs.json"):
        run([aws, "s3", "cp", os.path.join(out, name), base + name, "--only-show-errors", "--profile", profile], check=True)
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
    ap.add_argument("--guard-disk", default=None, help="pause while this disk has under --guard-gb free")
    ap.add_argument("--guard-gb", type=float, default=3.0)
    a = ap.parse_args(argv)
    GUARD.update(path=a.guard_disk, floor_gb=a.guard_gb)
    put, base, cfg = None, "", {}
    if a.upload:
        if not a.prefix:
            raise SystemExit("--upload needs --prefix (the session's)")
        sys.path.insert(0, HERE)
        import launch_0161 as L
        cfg = L.load_local()
        if not cfg.get("admin_profile"):
            raise SystemExit("launch_0161.local.json names no admin_profile (Nick's own sign-in, never root)")
        base = f"s3://{cfg['bucket']}/{a.prefix}/inputs/{CORPUS}/"
        put = lambda path, name: stream_put(path, base + name, a.aws, cfg["admin_profile"])   # noqa: E731
    man = build(a.cache, a.shards, a.out, a.leg, put)
    print(f"{len(man['files'])} files, {sum(f['bytes'] for f in man['files'].values()) / 1e9:.2f} GB -> {a.out}", flush=True)
    if a.upload:
        upload_small(a.out, base, a.aws, cfg["admin_profile"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
