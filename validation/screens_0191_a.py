"""Order 0191, the screens before any shard (Cowork, 2026-12-31 02:49): screens 1 to 3, by text, id and hash.

1. **Dolly-15k against 0077's held prompts:** every Dolly row's instruction, normalized, against every candidate of
   0077's dev_real, test_real and test_dolly (`real_prompts_0077.sets`, a superset of the prompts drawn), by id
   (`dolly:<line>`) and by text (equal, or inside a held prompt when 20 characters or more). A row that matches goes out.
2. **GSM8K train against its test and the 329:** the train problems against the test by question text and by 10-word
   runs (`import_tinygsm.shingles`, 0115's), and against 0078's 329 dev ids. Then 0078's kept TinyGSM programs (the
   plans' cut) against the same eval questions (`tinygsm_all.eval_banned`, 0115's screen, re-run).
3. **The rule and long rows:** v4_asked's train split against its dev, new_wording and every `*_test` split (with
   v4_asked_real's), by instruction text; 0074's train and pair rows against its dev, test, test_long and test_longer
   by instruction text, and the held rows checked against the read's manifest by `read_rows`' hash.
The log holds counts and the SHA-256 of each source's sorted drop list, never a held text or a held id; the shard
build calls the same functions and checks the hash. `$CUBBY_DATA` names the folder of the emitter's files.

    python validation/screens_0191_a.py validation/logs/screens_0191_2026-12-31.json [--only 1,2,3]

Wired: STANDALONE (0191's screens; the shard build reads them).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation", ROOT / "validation" / "builders", ROOT / "validation" / "sft"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cubbyllm.local_paths import value  # noqa: E402

__wiring__ = "STANDALONE"

DS = Path(value("CUBBY_DATASETS") or ".")
DATA = Path(value("CUBBY_DATA") or ROOT / "standin" / "data" / "out")
_WS = re.compile(r"\s+")


def norm(s: str) -> str:
    return _WS.sub(" ", unicodedata.normalize("NFKC", s or "").lower()).strip(" .?!:;,\"'")


def rd(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def drop_hash(ids) -> str:
    return hashlib.sha256("\n".join(sorted(map(str, ids))).encode("utf-8")).hexdigest()


def dolly_drops() -> tuple[set, dict]:
    import real_prompts_0077 as RP
    sets, _ = RP.sets(bench=None)
    held = {k: sets[k] for k in ("dev_real", "test_real", "test_dolly")}
    ids = {sid for v in held.values() for sid, _, _ in v}
    texts = [norm(p) for v in held.values() for _, _, p in v]
    exact, by_id, by_text = set(texts), set(), set()
    rows = rd(DS / "dolly15k" / "databricks-dolly-15k.jsonl")
    for i, r in enumerate(rows):
        ins = norm(r.get("instruction", ""))
        if f"dolly:{i}" in ids:
            by_id.add(i)
        elif ins in exact or (len(ins) >= 20 and any(ins in t for t in texts)):
            by_text.add(i)
    drop = by_id | by_text
    return drop, {"rows": len(rows), "held_candidates": {k: len(v) for k, v in held.items()},
                  "out_by_id": len(by_id), "out_by_text_only": len(by_text), "out": len(drop),
                  "kept": len(rows) - len(drop), "drop_sha256": drop_hash(drop)}


def gsm8k_drops() -> tuple[set, dict]:
    import import_tinygsm as T
    train, test = rd(DS / "gsm8k" / "train.jsonl"), rd(DS / "gsm8k" / "test.jsonl")
    dev = set(json.load(open(DS / "gsm8k" / "dev_ids.json", encoding="utf-8")))
    tq = {norm(r["question"]) for r in test}
    tsh = set().union(*(T.shingles(r["question"]) for r in test))
    c, drop = Counter(), set()
    for r in train:
        why = ("dev" if r.get("dev") or r["id"] in dev else "test_text" if norm(r["question"]) in tq
               else "test_10_words" if T.shingles(r["question"]) & tsh else None)
        if why:
            c[why] += 1
            drop.add(r["id"])
    return drop, {"rows": len(train), "test_rows": len(test), "dev_ids": len(dev), **{f"out_{k}": v for k, v in c.items()},
                  "out": len(drop), "kept": len(train) - len(drop), "drop_sha256": drop_hash(drop)}


def tinygsm_cut() -> dict:
    import import_tinygsm as T
    import tinygsm_all as TA
    banned, src = TA.eval_banned(str(DATA), str(DS))
    files = sorted((DATA / "tinygsm_0078_nop6").glob("tinygsm_s*.jsonl"))
    n = hit = 0
    for p in files:
        for line in open(p, encoding="utf-8"):
            n += 1
            hit += bool(T.shingles(json.loads(line).get("question", "")) & banned)
    return {"eval_questions": src, "files": len(files), "programs": n, "hit_10_words": hit}


def rule_drops() -> tuple[set, dict]:
    rows = rd(DS / "rule_rows_0067_v4_asked" / "rows.jsonl")
    real = rd(DS / "rule_rows_0067_v4_asked_real" / "rows.jsonl")
    held = {norm(r["instruction"]) for r in rows if r["split"] != "train"}
    held |= {norm(r["instruction"]) for r in real if str(r.get("split", "")).endswith("_test")}
    train = [r for r in rows if r["split"] == "train"]
    drop = {r["id"] for r in train if norm(r["instruction"]) in held}
    return drop, {"train": len(train), "held_instructions": len(held),
                  "held_splits": dict(Counter(r["split"] for r in rows if r["split"] != "train")),
                  "real_test_splits": dict(Counter(r["split"] for r in real if str(r.get("split", "")).endswith("_test"))),
                  "out": len(drop), "kept": len(train) - len(drop), "drop_sha256": drop_hash(drop)}


def long_drops() -> tuple[set, dict]:
    d = DS / "long_rows_0074"
    raw = (d / "rows.jsonl").read_bytes()
    rows = [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]
    pairs = rd(d / "pair_rows.jsonl")
    splits = ("dev", "test", "test_long", "test_longer")
    kept = [{k: r[k] for k in ("id", "split", "instruction")} for s in splits for r in rows if r["split"] == s]
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept).encode("utf-8")
    man = json.load(open(ROOT / "validation" / "logs" / "long_rows_0074_read_rows.manifest.json", encoding="utf-8"))
    held = {norm(r["instruction"]) for r in kept}
    train = [r for r in rows if r["split"] == "train"] + [r for r in pairs if r["split"] == "train"]
    drop = {r["id"] for r in train if norm(r["instruction"]) in held}
    return drop, {"train_rows": sum(r["split"] == "train" for r in rows), "pair_rows": len(pairs), "held": len(kept),
                  "read_rows_sha256_matches": hashlib.sha256(body).hexdigest() == man["sha256"],
                  "rows_sha256_matches": hashlib.sha256(raw).hexdigest() == man["rows_sha256"],
                  "out": len(drop), "kept": len(train) - len(drop), "drop_sha256": drop_hash(drop)}


SCREENS = {"1": lambda: {"dolly15k": dolly_drops()[1]},
           "2": lambda: {"gsm8k": gsm8k_drops()[1], "tinygsm_cut": tinygsm_cut()},
           "3": lambda: {"rule_rows_0067_v4_asked": rule_drops()[1], "long_rows_0074": long_drops()[1]}}


def run(out: str, only: list[str], screens: dict) -> None:
    log = json.load(open(out, encoding="utf-8")) if Path(out).exists() else {"order": "0191", "screens": {}}
    for k in only:
        log["screens"][k] = screens[k]()
        print(k, json.dumps(log["screens"][k])[:400], flush=True)
        json.dump(log, open(out, "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else list(SCREENS)
    run(args[0], only, SCREENS)
