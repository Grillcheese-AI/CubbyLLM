"""fetch_blimp -- order 0095's public twin: BLiMP (Warstadt et al. 2020, CC BY 4.0), 67 phenomena x 1,000 minimal
pairs, from the Hugging Face Hub (``nyu-mll/blimp``, 67 parquet files, 4.0 MB), into ``$CUBBY_DATASETS/blimp/`` as
one ``blimp.jsonl`` (phenomenon, field, linguistics term, the good and the bad sentence) and its files' hashes.

A dataset build, never on the serving path; ``cubbyllm/`` reads none of it.

  python validation/builders/fetch_blimp.py            (pyarrow: grilly2's python has it)

Wired: STANDALONE (order 0095; ``validation/exp_0095_b2.py --set blimp`` reads ``blimp.jsonl``).
"""
from __future__ import annotations

import hashlib
import io
import json
import pathlib
import sys
import urllib.request

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]
REPO = "https://huggingface.co/api/datasets/nyu-mll/blimp/tree/main?recursive=true"
FILE = "https://huggingface.co/datasets/nyu-mll/blimp/resolve/main/{}"


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "dataset-fetch"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main() -> None:
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import expand
    out = pathlib.Path(expand("$CUBBY_DATASETS")) / "blimp"
    out.mkdir(parents=True, exist_ok=True)
    files = [x["path"] for x in json.loads(_get(REPO)) if x.get("type") == "file" and x["path"].endswith(".parquet")]
    rows, sums = [], {}
    for path in sorted(files):
        raw = _get(FILE.format(path))
        sums[path] = hashlib.sha256(raw).hexdigest()
        for r in pq.read_table(io.BytesIO(raw)).to_pylist():
            rows.append({k: r.get(k) for k in ("UID", "field", "linguistics_term", "sentence_good", "sentence_bad",
                                                "pair_id")})
    with (out / "blimp.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "_files.json").write_text(json.dumps({"source": "nyu-mll/blimp (CC BY 4.0)", "files": sums,
                                                 "rows": len(rows)}, indent=1), encoding="utf-8")
    print(len(files), "files,", len(rows), "pairs ->", out)


if __name__ == "__main__":
    main()
