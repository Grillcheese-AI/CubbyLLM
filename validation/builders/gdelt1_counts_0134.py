"""validation/builders/gdelt1_counts_0134.py -- GDELT 1.0's events, 1979 on, as (day, root, country) counts
(order 0134, step 1m's B1 over the whole span; Cowork, 2026-12-23, 15:47: "fetch it by column projection").

    python -I validation/builders/gdelt1_counts_0134.py fetch  <out dir>  [workers]
    python -I validation/builders/gdelt1_counts_0134.py build  <out dir>

The source: the parquet snapshot ``hsilvosa/gdelt-events`` (GDELT 1.0, 1979 to 2026-08-14, 929 shards; cite the
GDELT Project, its author credited beside). Only five columns are read, by range requests on each shard's column
chunks: ``event_date``, ``event_root_code``, ``action_geo_country_code``, ``date_added``, ``source_archive``. Each
shard becomes one small file of counts in ``<out>/agg/``, the same rule as 2.0's ``counts``
(``cubbyllm.cascades.history._count_key``): a row counts when its root code is two digits (a date added is not
asked: the annual archives before 2006 have none, and 1f's ruling puts a row before April 2013 as reported the day
after its event; the rows without one are counted beside); the key is (event day since 1970-01-01, root, the action's FIPS country). The rows dated 1920-01-01 to 1920-01-06
(the snapshot's anomaly, its card) are counted apart and dropped. Rows by ``source_archive`` go beside, for the
three-archive check against GDELT's own files. ``fetch`` resumes (a shard with its file is skipped); ``build``
joins them into ``<out>/counts1.sqlite`` (``counts(day, root, country, n)``, as the 2.0 store's).

Wired: STANDALONE (step 1m reads ``counts1.sqlite``).
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import time

__wiring__ = "STANDALONE"

REPO = "datasets/hsilvosa/gdelt-events"
COLS = ["event_date", "event_root_code", "action_geo_country_code", "date_added", "source_archive"]
ANOMALY = (dt.date(1920, 1, 1), dt.date(1920, 1, 6))


def shards() -> list[str]:
    from huggingface_hub import HfFileSystem
    return sorted(HfFileSystem().glob(f"{REPO}/**/*.parquet"))


def one(path: str, out: pathlib.Path) -> dict:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem
    name = path.rsplit("/", 1)[-1].replace(".parquet", "")
    done = out / "agg" / f"{name}.json"
    if done.exists():
        return json.loads(done.read_text(encoding="utf-8"))
    fs = HfFileSystem()
    t0 = time.time()
    with fs.open(path, "rb", block_size=2**20, cache_type="none") as fh:
        f = pq.ParquetFile(fh)
        md = f.metadata
        idx = [md.schema.to_arrow_schema().get_field_index(c) for c in COLS]
        fetched = sum(md.row_group(g).column(i).total_compressed_size for g in range(md.num_row_groups) for i in idx)
        t = f.read(columns=COLS)
    rows = t.num_rows
    by_archive = t.group_by("source_archive").aggregate([("source_archive", "count")]).to_pylist()
    root = pc.utf8_trim_whitespace(pc.fill_null(t["event_root_code"], ""))
    ok = pc.and_(pc.equal(pc.utf8_length(root), 2), pc.utf8_is_digit(root))
    n_no_added = int(pc.sum(pc.cast(pc.is_null(t["date_added"]), pa.int64())).as_py() or 0)
    ok = pc.and_(ok, pc.is_valid(t["event_date"]))
    d = t["event_date"]
    anomaly = pc.and_(pc.greater_equal(d, pa.scalar(ANOMALY[0], pa.date32())),
                      pc.less_equal(d, pa.scalar(ANOMALY[1], pa.date32())))
    n_anomaly = int(pc.sum(pc.cast(pc.and_(ok, pc.fill_null(anomaly, False)), pa.int64())).as_py() or 0)
    ok = pc.and_(ok, pc.invert(pc.fill_null(anomaly, False)))
    k = pa.table({"day": pc.cast(pc.cast(d, pa.int32()), pa.int32()),
                  "root": root, "country": pc.fill_null(t["action_geo_country_code"], "")}).filter(ok)
    agg = k.group_by(["day", "root", "country"]).aggregate([("day", "count")]).rename_columns(
        ["day", "root", "country", "n"])
    pq.write_table(agg, out / "agg" / f"{name}.parquet", compression="zstd")
    rec = {"shard": name, "rows": rows, "counted": int(k.num_rows), "anomaly_1920": n_anomaly, "no_date_added": n_no_added,
           "bytes_fetched": int(fetched), "seconds": round(time.time() - t0, 1),
           "archives": {r["source_archive"]: r["source_archive_count"] for r in by_archive}}
    done.write_text(json.dumps(rec), encoding="utf-8")
    return rec


def fetch(out: pathlib.Path, workers: int) -> None:
    (out / "agg").mkdir(parents=True, exist_ok=True)
    paths = shards()
    print(f"{len(paths)} shards", flush=True)
    got, t0 = 0, time.time()
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(one, p, out): p for p in paths}
        for fu in cf.as_completed(futs):
            try:
                r = fu.result()
            except Exception as e:  # noqa: BLE001 -- a shard that fails is named and rerun, never skipped silently
                print(f"FAILED {futs[fu]}: {type(e).__name__}: {e}", flush=True)
                continue
            got += r["bytes_fetched"]
            print(f"{r['shard']} rows {r['rows']} counted {r['counted']} {r['bytes_fetched'] / 1e6:.1f} MB "
                  f"({time.time() - t0:.0f} s, {got / 1e9:.2f} GB this run)", flush=True)


def build(out: pathlib.Path) -> None:
    import pyarrow.parquet as pq
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((out / "agg").glob("*.json"))]
    db = sqlite3.connect(out / "counts1.sqlite")
    db.execute("DROP TABLE IF EXISTS counts")
    db.execute("CREATE TABLE counts(day INTEGER, root TEXT, country TEXT, n INTEGER, "
               "PRIMARY KEY(day, root, country)) WITHOUT ROWID")
    up = "INSERT INTO counts VALUES (?,?,?,?) ON CONFLICT(day, root, country) DO UPDATE SET n = n + excluded.n"
    for r in recs:
        t = pq.read_table(out / "agg" / f"{r['shard']}.parquet")
        db.executemany(up, zip(*(t[c].to_pylist() for c in ("day", "root", "country", "n"))))
    db.commit()
    archives = {}
    for r in recs:
        for a, n in r["archives"].items():
            archives[a] = archives.get(a, 0) + n
    summary = {"shards": len(recs), "rows": sum(r["rows"] for r in recs),
               "counted": sum(r["counted"] for r in recs), "anomaly_1920": sum(r["anomaly_1920"] for r in recs),
               "no_date_added": sum(r.get("no_date_added", 0) for r in recs),
               "bytes_fetched": sum(r["bytes_fetched"] for r in recs), "archives": archives,
               "shards_of_archive": {}}
    for r in recs:
        for a in r["archives"]:
            summary["shards_of_archive"].setdefault(a, []).append(r["shard"])
    (out / "counts1_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print({k: v for k, v in summary.items() if k not in ("archives", "shards_of_archive")})


if __name__ == "__main__":
    import pyarrow as pa
    pa.set_cpu_count(6)
    pa.set_io_thread_count(6)
    cmd, out = sys.argv[1], pathlib.Path(sys.argv[2])
    fetch(out, int(sys.argv[3]) if len(sys.argv) > 3 else 4) if cmd == "fetch" else build(out)
