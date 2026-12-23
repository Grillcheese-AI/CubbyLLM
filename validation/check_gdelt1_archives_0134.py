"""validation/check_gdelt1_archives_0134.py -- 1f's check of the GDELT 1.0 snapshot against GDELT's own files, before
any read (order 0134; Cowork, 2026-12-23, 15:47: "then 1f's three-archive check ... any mismatch to me").

    python -I validation/check_gdelt1_archives_0134.py <gdelt1 dir>

Three archives, one of each kind GDELT published: an annual one (``1995.zip``), a monthly one (``200907.zip``), a
daily one (``20140115.export.CSV.zip``), fetched from ``data.gdeltproject.org/events/``. For each: its row count, and
a sha256 over its rows' (GLOBALEVENTID, SQLDATE, EventRootCode, ActionGeo_CountryCode), sorted, against the same
over the snapshot's rows whose ``source_archive`` names it (read from the shards the fetch's summary lists for it).
Any difference stops the step. Writes ``validation/logs/gdelt1_archive_check_<date>.json``.

Wired: STANDALONE.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import sys
import urllib.request
import zipfile

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHIVES = ("1995.zip", "200907.zip", "20140115.export.CSV.zip")
URL = "https://data.gdeltproject.org/events/"
# GDELT 1.0's columns (its codebook, v1.03): 0 GLOBALEVENTID, 1 SQLDATE, 28 EventRootCode, 51 ActionGeo_CountryCode
ID, DAY, ROOT_CODE, COUNTRY = 0, 1, 28, 51
REPO = "datasets/hsilvosa/gdelt-events/data/events/"


def key_hash(keys) -> str:
    h = hashlib.sha256()
    for k in sorted(keys):
        h.update(("\t".join(k) + "\n").encode("utf-8"))
    return h.hexdigest()


def gdelt_rows(name: str, keep: pathlib.Path) -> list[tuple]:
    path = keep / name
    if not path.exists():
        urllib.request.urlretrieve(URL + name, path)
    with zipfile.ZipFile(path) as z:
        inner = z.namelist()[0]
        text = io.TextIOWrapper(z.open(inner), encoding="utf-8", errors="replace", newline="")
        return [(r[ID], r[DAY], r[ROOT_CODE].strip(), r[COUNTRY].strip())
                for r in csv.reader(text, delimiter="\t", quoting=csv.QUOTE_NONE) if len(r) > COUNTRY]


def snapshot_rows(name: str, shards: list[str]) -> list[tuple]:
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem
    fs, out = HfFileSystem(), []
    cols = ["global_event_id", "event_date", "event_root_code", "action_geo_country_code", "source_archive"]
    for s in shards:
        with fs.open(REPO + s + ".parquet", "rb", block_size=2**20, cache_type="none") as fh:
            t = pq.ParquetFile(fh).read(columns=cols)
        t = t.filter(pc.equal(t["source_archive"], name))
        for gid, d, root, c in zip(*(t[x].to_pylist() for x in cols[:4])):
            out.append((str(gid), d.strftime("%Y%m%d") if d else "", (root or "").strip(), (c or "").strip()))
    return out


def main() -> None:
    out_dir = pathlib.Path(sys.argv[1])
    keep = out_dir / "_check"
    keep.mkdir(exist_ok=True)
    summary = json.loads((out_dir / "counts1_summary.json").read_text(encoding="utf-8"))
    res = {}
    for name in ARCHIVES:
        g = gdelt_rows(name, keep)
        s = snapshot_rows(name, summary["shards_of_archive"].get(name, []))
        gh, sh = key_hash(g), key_hash(s)
        res[name] = {"gdelt_rows": len(g), "snapshot_rows": len(s), "summary_rows": summary["archives"].get(name),
                     "gdelt_sha256": gh, "snapshot_sha256": sh, "match": len(g) == len(s) and gh == sh}
        if not res[name]["match"]:
            gs, ss = set(g), set(s)
            res[name]["only_gdelt"] = len(gs - ss)
            res[name]["only_snapshot"] = len(ss - gs)
            res[name]["examples_only_gdelt"] = sorted(gs - ss)[:5]
            res[name]["examples_only_snapshot"] = sorted(ss - gs)[:5]
        print(name, {k: v for k, v in res[name].items() if "sha" not in k}, flush=True)
    today = dt.date.today().isoformat()
    log = {"order": "0134", "step": "1m (B1 from GDELT 1.0): 1f's three-archive check", "date": today,
           "source": "hsilvosa/gdelt-events against data.gdeltproject.org/events (cite the GDELT Project)",
           "fields": "GLOBALEVENTID, SQLDATE, EventRootCode, ActionGeo_CountryCode", "archives": res,
           "all_match": all(r["match"] for r in res.values())}
    (ROOT / "validation" / "logs" / f"gdelt1_archive_check_{today}.json").write_text(
        json.dumps(log, indent=1), encoding="utf-8")
    print("all match" if log["all_match"] else "MISMATCH: to Cowork before anything else")


if __name__ == "__main__":
    main()
