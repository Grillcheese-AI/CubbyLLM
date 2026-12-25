"""screen_0144_report -- order 0144's screen: the counts and the drop list from the blocks' lines (``screen_0144.py``).

Per set: the items found by a whole sentence, by a 13-token run only, and either way (an item once). Per source (cache
and shard) and set: the passages and tokens flagged. The flagged passages by how they matched (``kinds``). The drop list (gzipped): each flagged passage once, with every set it
holds. Per shard: the training region's tokens, those scanned, and the passages cut at ``CAP``. Counts, ids and
positions only: no text.

Wired: STANDALONE (``validation/screen_0144.py``).
"""
from __future__ import annotations

import gzip
import json
import pathlib
import time
from collections import defaultdict

__wiring__ = "STANDALONE"
LOGS = pathlib.Path(__file__).resolve().parent / "logs"


def tally(lines: list[dict], items: list) -> tuple[dict, dict, list]:
    """-> ({set: {sentence, run13, any ids}}, {source: {set: [passages, tokens]}}, drop list)."""
    found = defaultdict(lambda: {"sentence": set(), "run13": set()})
    by_source = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    drop = []
    for x in lines:
        cache, shard, _ = x["job"]
        for s, e, by_s, by_r in x["hits"]:
            names = set()
            for k in by_s:
                found[items[k][0]]["sentence"].add(items[k][1])
                names.add(items[k][0])
            for k in by_r:
                found[items[k][0]]["run13"].add(items[k][1])
                names.add(items[k][0])
            for n in names:
                by_source[f"{cache}/{shard}"][n][0] += 1
                by_source[f"{cache}/{shard}"][n][1] += e - s
            drop.append([cache, shard, s, e, sorted(names)])
    drop.sort(key=lambda d: (d[0], d[1], d[2]))
    return found, by_source, drop


def kinds(lines: list[dict], items: list) -> dict:
    """The flagged passages by how they matched (Cowork, 03:50): by a whole sentence, or by 13-token runs only. In
    all, and per set: a passage counts under a set by sentence if one of that set's sentences is in it. Per set too,
    the 10 items found in the most passages, and their share of the set's (item, passage) pairs. Per source, the
    passages to drop and their tokens, each passage once (``by_source`` counts a passage under each set it holds)."""
    every, per = {"sentence": 0, "run13_only": 0}, defaultdict(lambda: {"sentence": 0, "run13_only": 0})
    each = defaultdict(lambda: defaultdict(int))                    # set -> item -> passages it is found in
    src = defaultdict(lambda: [0, 0])                               # source -> passages, tokens, each passage once
    for x in lines:
        for s, e, by_s, by_r in x["hits"]:
            src[f"{x['job'][0]}/{x['job'][1]}"][0] += 1
            src[f"{x['job'][0]}/{x['job'][1]}"][1] += e - s
            ss, rr = {items[k][0] for k in by_s}, {items[k][0] for k in by_r}
            for k in {*by_s, *by_r}:
                each[items[k][0]][items[k][1]] += 1
            every["sentence" if ss else "run13_only"] += 1
            for n in ss:
                per[n]["sentence"] += 1
            for n in rr - ss:
                per[n]["run13_only"] += 1
    for n, d in each.items():                        # how much of a set's flagging its 10 most found items make
        top = sorted(d.items(), key=lambda kv: (-kv[1], str(kv[0])))[:10]
        per[n]["top10"] = [[i, c] for i, c in top]
        per[n]["top10_share"] = round(sum(c for _, c in top) / max(sum(d.values()), 1), 4)
    return {"passages": every, "sets": dict(sorted(per.items())),
            "by_source": {k: {"passages": v[0], "tokens": v[1]} for k, v in sorted(src.items())}}


def report(lines: list[dict], items: list, caches: dict, todo: list, a, took: float, peak: float) -> int:
    found, by_source, drop = tally(lines, items)
    sizes, scanned, cut = {}, defaultdict(int), defaultdict(int)
    for cache, path, _, _, n in todo:
        sizes[f"{cache}/{pathlib.Path(path).stem}"] = n
    for x in lines:
        scanned[f"{x['job'][0]}/{x['job'][1]}"] += x["scanned"]
        cut[f"{x['job'][0]}/{x['job'][1]}"] += x["cut"]
    per_set = defaultdict(list)
    for name, iid in items:
        per_set[name].append(iid)
    out = {"order": "0144", "what": "the screen of the run's corpus", "date": time.strftime("%Y-%m-%d"),
           "partial": bool(a.limit_jobs), "seconds": round(took), "workers": a.workers, "block": a.block,
           "min_words": a.min_words, "window": 13, "peak_memory_gb": round(peak, 2),
           "caches": {k: v[0].name for k, v in caches.items()},
           "tokens": {"training": sum(sizes.values()), "scanned": sum(scanned.values())},
           "shards": {k: {"training": n, "scanned": scanned[k], "cut": cut[k]} for k, n in sorted(sizes.items())},
           "sets": {}, "by_source": {k: {n: {"passages": v[0], "tokens": v[1]} for n, v in sorted(d.items())}
                                     for k, d in sorted(by_source.items())},
           "drop": {"passages": len(drop), "tokens": sum(d[3] - d[2] for d in drop)}, "kinds": kinds(lines, items)}
    for name, ids in per_set.items():
        f = found.get(name, {"sentence": set(), "run13": set()})
        either = f["sentence"] | f["run13"]
        out["sets"][name] = {"items": len(ids), "sentence": len(f["sentence"]), "run13": len(f["run13"]),
                             "any": len(either), "rate": round(len(either) / max(len(ids), 1), 6),
                             "ids": sorted(either, key=str)[:2000]}
        print(name, {k: v for k, v in out["sets"][name].items() if k != "ids"}, flush=True)
    tag = f"{out['date']}{'_partial' if a.limit_jobs else ''}"
    (LOGS / f"screen_0144_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with gzip.open(LOGS / f"screen_0144_drop_{tag}.json.gz", "wt", encoding="utf-8") as f:   # 15 MB plain
        f.write(json.dumps({"order": "0144", "unit": "passage", "fields": [
            "cache", "shard", "start", "end", "sets"], "passages": drop}) + "\n")
    print(f"-> screen_0144_{tag}.json, screen_0144_drop_{tag}.json.gz; {len(drop)} passages, "
          f"{out['drop']['tokens']:,} tokens; {took:.0f}s; peak {peak:.2f} GB", flush=True)
    return 0


__all__ = ["kinds", "report", "tally"]
