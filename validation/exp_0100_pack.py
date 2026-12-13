"""exp_0100_pack -- order 0100: the sets' files in one zip for the Colab notebook (`notebooks/eval_0100.ipynb`), which
scores CroissantLLM and LFM2.5-2.6B there (over six hours each on this CPU; Nick runs it). The zip keeps each file's
path under ``$CUBBY_DATASETS`` (the book under ``book/items.jsonl``) and a manifest of their SHA-256, so the notebook
reads the very bytes the CPU arms read. It is written off the repo (``$CUBBY_DATASETS/_colab_0100/``): the sets' text
never enters the repo. XNLI's licence is evaluation only: this is an evaluation, on Nick's own Colab.

  python validation/exp_0100_pack.py --book <the 0095 book's items.jsonl>

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import zipfile

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
FILES = ("blimp/blimp.jsonl", "qfrblimp/release/annotations.tsv", "multiblimp/fra/data.tsv",
         "xnli/en/test-00000-of-00001.parquet", "xnli/fr/test-00000-of-00001.parquet",
         "wiki_new_0100/en_pieces.jsonl", "wiki_new_0100/fr_pieces.jsonl",
         "wiki_new_0100/en_articles.jsonl", "wiki_new_0100/fr_articles.jsonl")


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pack(datasets: pathlib.Path, book: pathlib.Path, out: pathlib.Path) -> dict:
    """Writes ``out``; returns its manifest ({path in the zip: {"sha256", "bytes"}})."""
    files = {rel: datasets / rel for rel in FILES} | {"book/items.jsonl": book}
    missing = [rel for rel, p in files.items() if not p.is_file()]
    if missing:
        raise SystemExit(f"missing before packing: {missing}")
    man = {rel: {"sha256": sha256(p), "bytes": p.stat().st_size} for rel, p in files.items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, p in files.items():
            z.write(p, rel)
        z.writestr("MANIFEST_0100_colab.json", json.dumps(man, indent=1) + "\n")
    return man


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True)
    a = ap.parse_args(argv)
    ds = pathlib.Path(expand("$CUBBY_DATASETS"))
    out = ds / "_colab_0100" / "sets_0100.zip"
    man = pack(ds, pathlib.Path(a.book), out)
    print(json.dumps({k: v["sha256"][:16] for k, v in man.items()}, indent=1))
    print(f"-> sets_0100.zip ({out.stat().st_size / 1e6:.1f} MB) in $CUBBY_DATASETS/_colab_0100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
