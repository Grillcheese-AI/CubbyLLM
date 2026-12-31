"""validation/inventory_0191.py -- order 0191, items 0 and 1: every entry of the list measured, read-only.

    python validation/inventory_0191.py <out.json> <grillcheese_bbpe128k.json> [--only <name>,...] [--licence-only]

For each entry of `inventory_0191_spec.ROWS`: its files and bytes (a `.cache`, `.venv` or `__pycache__` folder is
counted apart), its rows by file kind, its rows by split where the spec names the field (counts only), its licence
line quoted from the file the spec names, and, for an entry whose state is new or in already and whose spec says
what to read, its tokens and languages on a sample.

- **The sample:** up to `K` (400) records drawn evenly through each file named (every n-th line, the first at n//2),
  on the side that may go in only (the spec's `where`). A held or test set is never sampled: an entry whose state is
  held or a benchmark's split gets counts only, whatever its spec says.
- **The tokens:** the trunk's tokenizer (`grillcheese_bbpe128k`) on each sampled record's text (the spec's fields,
  joined by a newline); the estimate is the mean per record times the side's rows.
- **The languages:** `lang_count_0191.share` on each sampled record, summed: the token shares in English, French and
  other.
- **Nothing of a record is kept:** the output holds counts, field names, file names and the licence lines of the
  cards. A path is written as its folder's name (`$CUBBY_DATASETS/...`), never as a drive path.

Wired: STANDALONE (order 0191's inventory; nothing imports it).
"""
from __future__ import annotations

import csv
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "validation"))

from inventory_0191_licence import LIC, leaves_dicts, licence, licence_of  # noqa: E402,F401
from lang_count_0191 import share  # noqa: E402

__wiring__ = "STANDALONE"
K = 400
SKIP_DIRS = {".cache", ".venv", "__pycache__", "nltk_data"}
csv.field_size_limit(1 << 30)


def walk(path: str) -> dict:
    """Files and bytes under `path` (a file counts as itself); a skipped folder's are counted apart."""
    if os.path.isfile(path):
        return {"files": 1, "bytes": os.path.getsize(path), "aside_files": 0, "aside_bytes": 0}
    out = {"files": 0, "bytes": 0, "aside_files": 0, "aside_bytes": 0}
    for root, dirs, files in os.walk(path):
        aside = any(p in SKIP_DIRS for p in os.path.relpath(root, path).replace("\\", "/").split("/"))
        for f in files:
            n = os.path.getsize(os.path.join(root, f))
            out["aside_files" if aside else "files"] += 1
            out["aside_bytes" if aside else "bytes"] += n
    return out


def _open(p: str):
    return gzip.open(p, "rt", encoding="utf-8", errors="replace") if p.endswith(".gz") else \
        open(p, encoding="utf-8", errors="replace", newline="")


def records(p: str, key: str | None = None):
    """The records of a file: a JSON line, a parquet row, a CSV row (a dict), a JSON list's item (or `key`'s list),
    a line of anything else."""
    low = p.lower()
    if low.endswith(".parquet"):
        import pyarrow.parquet as pq
        for batch in pq.ParquetFile(p).iter_batches(batch_size=2048):
            yield from batch.to_pylist()
    elif low.endswith((".jsonl", ".jsonl.gz")):
        with _open(p) as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    elif low.endswith(".json"):
        d = json.load(open(p, encoding="utf-8"))
        yield from (d[key] if key else d) if isinstance(d, (list, dict)) and (key or isinstance(d, list)) else [d]
    elif low.endswith((".csv", ".tsv")):
        with _open(p) as f:
            yield from csv.DictReader(f, delimiter="\t" if low.endswith(".tsv") else ",")
    elif low.endswith(".xlsx"):
        from xlsx_rows import rows
        yield from rows(p)
    else:
        with _open(p) as f:
            for line in f:
                if line.strip():
                    yield line.rstrip("\n")


def count(p: str, key: str | None = None, by: str | None = None) -> dict:
    """Rows of a file, and by the value of `by` (a field name) when given. Counts only."""
    if p.lower().endswith(".parquet") and not by:
        import pyarrow.parquet as pq
        return {"rows": pq.ParquetFile(p).metadata.num_rows}
    n, split = 0, {}
    for r in records(p, key):
        n += 1
        if by:
            v = str(r.get(by)) if isinstance(r, dict) else "?"
            split[v] = split.get(v, 0) + 1
    return {"rows": n, **({"by_" + by: dict(sorted(split.items()))} if by else {})}


def leaves(v) -> list[str]:
    """Every string inside `v` (a record's text when the spec names no field)."""
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return [s for x in v.values() for s in leaves(x)]
    if isinstance(v, (list, tuple)):
        return [s for x in v for s in leaves(x)]
    return []


SPEAKER = re.compile(r"(?m)^(user|assistant):")    # a flat chat's turns open their line with the speaker's label


def text_of(rec, fields: list[str] | None) -> str:
    """The record's text: each field ("a.b", "replies[].text", "turns[role=user].content": a list's items whose key
    has that value; "text@user": a flat chat's turns of that speaker), or every string in it."""
    if not fields:
        return "\n".join(leaves(rec))
    out = []
    for f in fields:
        if "@" in f:                                 # "text@user": a flat chat's turns of that speaker only
            f, who = f.split("@")
            parts = SPEAKER.split(str(rec.get(f, "")) if isinstance(rec, dict) else "")
            out.extend(parts[i + 1].strip() for i in range(1, len(parts) - 1, 2) if parts[i] == who)
            continue
        vals = [rec]
        for part in f.split("."):
            nxt = []
            for v in vals:
                m = re.fullmatch(r"(\w+)\[(?:(\w+)=([\w-]+))?\]", part)
                if m:
                    x = v.get(m[1]) if isinstance(v, dict) else None
                    nxt.extend(i for i in (x or []) if not m[2] or (isinstance(i, dict) and str(i.get(m[2])) == m[3]))
                else:
                    nxt.append(v.get(part) if isinstance(v, dict) else None)
            vals = nxt
        out.extend(s for v in vals for s in leaves(v))
    return "\n".join(out)


def keep(rec, where: dict | None) -> bool:
    """The spec's side: each field's value in its list (a missing field never keeps)."""
    return not where or (isinstance(rec, dict) and all(str(rec.get(k)) in map(str, v) for k, v in where.items()))


def sample(p: str, rows: int, where: dict | None, key: str | None = None, k: int = K):
    """Up to `k` records of the side drawn evenly through the file's `rows` records."""
    step = max(1, rows // k)
    for i, r in enumerate(records(p, key)):
        if i % step == step // 2 and keep(r, where):
            yield r


def tokens_and_langs(tk, texts: list[str]) -> dict:
    """The sample's tokens (the trunk's tokenizer) and their shares by language."""
    ids = tk.encode_batch(texts) if texts else []
    langs = {"en": 0.0, "fr": 0.0, "other": 0.0}
    for t, e in zip(texts, ids):
        for k2, v in share(len(e.ids), t).items():
            langs[k2] += v
    tot = sum(len(e.ids) for e in ids)
    return {"records": len(texts), "tokens": tot,
            "langs": {k2: round(v / tot, 4) if tot else 0.0 for k2, v in langs.items()}}


def measure(tk, row: dict, expand, repo: str = ROOT) -> dict:
    """One row of the list, measured (see the module's points)."""
    import glob
    import inventory_0191_special as special
    root = expand(row["root"])
    out = {k: v for k, v in row.items() if k not in ("read", "where", "files_read", "lic_grep", "whole")}
    files = sorted({p for g in row["files"] for p in glob.glob(os.path.join(root, g), recursive=True)
                    if os.path.isfile(p)})
    if not os.path.exists(root):
        out["missing"] = True
    elif row.get("whole", True):                    # the root is the entry's own folder (or file)
        out.update(walk(root))
    else:                                           # a shared folder: the entry's files only
        out.update({"files": len(files), "bytes": sum(os.path.getsize(p) for p in files)})
    out["licence_quoted"] = licence_of(row, root, repo)
    if row.get("special"):
        out["measured"] = getattr(special, row["special"])(tk, root, files)
        return out
    per = []
    for p in files:
        rel = os.path.relpath(p, root).replace("\\", "/")
        try:
            c = count(p, row.get("key"), row.get("by")) if not p.lower().endswith((".u32", ".zip", ".png", ".pdf")) \
                else {"tokens" if p.endswith(".u32") else "bytes": os.path.getsize(p) // (4 if p.endswith(".u32") else 1)}
        except Exception as e:                      # a file the counter can't read: said, not hidden
            c = {"unread": type(e).__name__}
        per.append({"file": rel, **c})
    out["counted"] = per
    if row["state"] == "new" and row.get("read") is not None:
        texts, side = [], 0
        for p in files:
            if row.get("files_read") and os.path.relpath(p, root).replace("\\", "/") not in row["files_read"]:
                continue
            n = next(c.get("rows", 0) for c in per if c["file"] == os.path.relpath(p, root).replace("\\", "/"))
            side += sum(keep(r, row.get("where")) for r in records(p, row.get("key"))) if row.get("where") else n
            texts += [text_of(r, row["read"]) for r in sample(p, n, row.get("where"), row.get("key"))]
        s = tokens_and_langs(tk, texts)
        side = row.get("side_rows", side)
        out["sample"] = s
        out["side_rows"] = side
        out["tokens_est"] = round(s["tokens"] / s["records"] * side) if s["records"] else 0
    return out


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    from inventory_0191_spec import ROWS
    from inventory_0191_spec_b import ROWS as ROWS_B
    a = list(sys.argv[1:] if argv is None else argv)
    only = set(a[a.index("--only") + 1].split(",")) if "--only" in a else None
    tk = Tokenizer.from_file(a[1])
    out = {"order": "0191", "tokenizer": "grillcheese_bbpe128k", "sample_per_file": K, "rows": []}
    if "--licence-only" in a:                       # the licence lines only, into the log already measured
        done = json.load(open(a[0], encoding="utf-8"))
        by = {r["name"]: r for r in ROWS + ROWS_B}
        for r in done["rows"]:
            r["licence_quoted"] = licence_of(by[r["name"]], expand(by[r["name"]]["root"]))
            r.update({k: by[r["name"]][k] for k in ("cls", "who", "of", "what", "lic_note") if k in by[r["name"]]})
        with open(a[0], "w", encoding="utf-8") as f:
            json.dump(done, f, indent=1, ensure_ascii=False)
        return 0
    for row in ROWS + ROWS_B:
        if only and row["name"] not in only:
            continue
        m = measure(tk, row, expand)
        out["rows"].append(m)
        print(f"{row['name']:44s} {row['state']:16s} {m.get('files', 0):>6} files {m.get('bytes', 0):>15,} B"
              f"  tokens_est {m.get('tokens_est', '-')}", flush=True)
    with open(a[0], "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
