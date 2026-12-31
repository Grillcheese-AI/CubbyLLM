"""validation/lang_share_0191.py -- order 0191, item 2: the French share of the 1B's mix, measured on samples.

    python validation/lang_share_0191.py <out.json> <grillcheese_bbpe128k.json> [<mix2_0191 json> <inventory_0191 json>]

- **A built shard** (the 13 of the pinned cache, 0109's and 0115's): `N` (256) windows of `W` (512) tokens at seeded
  places (seed 191) on its train side only (before its held-out tail: `_holdout.json`, or its meta's
  `held_out_tokens`), each decoded and shared out by `lang_count_0191.share`. Its shares, and the standard error of
  the French share over the windows.
- **A source not built yet:** read from what its builder's log counted by language (creative: 0144's creative
  inventory, the before-1929 groups; facts: 0144's dev facts, its shown entities by language, a two-language one
  counted half each), or sampled from its train-side file as `inventory_0191` samples (`UNBUILT_FILES`: schema_plan's dev
  side, route's train rows); else
  "not measured", with its share. conversation_new: its inventory's sets by language (`conv_langs`).
- **The mix's share:** each source's option-b share times its French share, summed over the measured sources; the
  unmeasured sources' shares are given apart (their French share lies between 0 and their share). With the new
  sources (`inventory_0191`'s rows a proposal takes), the same over the second version's shares (`mix2_0191`).
- Nothing of a window is kept: counts and shares only.

Wired: STANDALONE (order 0191's measure; nothing imports it).
"""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "validation"))

from lang_count_0191 import share  # noqa: E402

__wiring__ = "STANDALONE"
N, W, SEED = 256, 512, 191
CACHE = "$CUBBY_TRAINING_DATA/token_cache_cont"
C3 = {"entities": "$CUBBY_DATASETS/shards_0109/_entities_only", "chat": "$CUBBY_DATASETS/shards_0109",
      "convs": "$CUBBY_DATASETS/shards_0109", "math": "$CUBBY_DATASETS/shards_0109",
      "plans": "$CUBBY_DATASETS/shards_0115/part0"}


def shard_langs(tk, path: str, hold: int, n: int = N, w: int = W, seed: int = SEED) -> dict:
    """The train side's shares by language on `n` windows of `w` tokens (see the module's first point)."""
    import numpy as np
    arr = np.memmap(path, dtype=np.uint32, mode="r")
    train = len(arr) - int(hold)
    rng = np.random.default_rng(seed)
    starts = np.sort(rng.integers(0, max(1, train - w), size=n))
    texts = tk.decode_batch([arr[s:s + w].tolist() for s in starts], skip_special_tokens=False)
    tot = {"en": 0.0, "fr": 0.0, "other": 0.0}
    frs = []
    for t in texts:
        s = share(w, t)
        for k, v in s.items():
            tot[k] += v
        frs.append(s["fr"] / w)
    m = sum(frs) / len(frs)
    se = math.sqrt(sum((x - m) ** 2 for x in frs) / max(1, len(frs) - 1) / len(frs))
    return {"tokens": len(arr), "train_tokens": train, "windows": n, "window": w,
            "langs": {k: round(v / (n * w), 4) for k, v in tot.items()}, "fr_se": round(se, 4)}


def creative_langs(log: str) -> dict:
    """0144's creative inventory: the before-1929 groups' tokens by language."""
    g = json.load(open(log, encoding="utf-8"))["groups"]
    t = {"en": 0, "fr": 0, "other": 0}
    for k, v in g.items():
        parts = k.split("|")
        if "before_1929" in parts and parts[-1] in t:
            t[parts[-1]] += v["tokens"]
    n = sum(t.values())
    return {"from": os.path.basename(log), "tokens": n, "langs": {k: round(v / n, 4) for k, v in t.items()}}


def facts_langs(log: str) -> dict:
    """0144's dev facts: entities by language over the shown tiers (a two-language one counted half each)."""
    d = json.load(open(log, encoding="utf-8"))["by_tier_languages"]    # flat keys: "<tier>/<languages>"
    top: dict = {}
    for k, v in d.items():                           # the shown tiers (30, 60, 100); "None/never" is the held side
        tier, lang = k.split("/", 1)
        if tier.isdigit():
            top[lang] = top.get(lang, 0) + v
    en, fr, both = top.get("en", 0), top.get("fr", 0), top.get("en+fr", 0)
    n = en + fr + both
    return {"from": os.path.basename(log), "entities": n,
            "langs": {"en": round((en + both / 2) / n, 4), "fr": round((fr + both / 2) / n, 4), "other": 0.0},
            "note": "entities, not tokens"}


def conv_langs(log: str, hf: str) -> dict:
    """0144's conversation_new from its inventory's in-sets: each set's tokens by the language its card gives
    (Claire's subsets and French-Alpaca French; DiaBLa half each; OASST2 by its own `lang` column's rows; the rest
    English)."""
    import pyarrow.parquet as pq
    sets = [r for r in json.load(open(log, encoding="utf-8"))["sets"] if r["verdict"].startswith("in:")]
    lang = pq.read_table(os.path.join(hf, "oasst2_train.parquet"), columns=["lang"]).column("lang").to_pylist()
    en, fr = lang.count("en"), lang.count("fr")
    t = {"en": 0.0, "fr": 0.0, "other": 0.0}
    for r in sets:
        n, name = r["tokens"], r["set"]
        f = 1.0 if name.startswith(("claire", "french_alpaca")) else 0.5 if name == "diabla" else \
            fr / (en + fr) if name.startswith("oasst2") else 0.0
        t["fr"] += n * f
        t["en"] += n * (1 - f)
    tot = sum(t.values())
    return {"from": os.path.basename(log), "tokens": int(tot), "langs": {k: round(v / tot, 4) for k, v in t.items()},
            "note": "by set, the language its card gives; OASST2 by its rows' lang (en, fr)"}


UNBUILT_FILES = {"schema_plan": "$CUBBY_DATASETS/schema_plan_0144/dev.jsonl",
                 "route": "$CUBBY_DATASETS/route_0120/train.jsonl"}


def file_langs(tk, path: str, name: str, k: int = 400) -> dict:
    """A train-side file's tokens by language on `k` records spread through it (every string of a record)."""
    import inventory_0191 as inv
    n = inv.count(path, None, None)["rows"]
    s = inv.tokens_and_langs(tk, [inv.text_of(r, None) for r in inv.sample(path, n, None, None, k)])
    return {"from": name, "records": n, "sampled": s["records"], "langs": s["langs"]}


def new_langs(row: dict) -> dict | None:
    """A new source's shares by language: its sample's, else the first a special measure gave (a set of turns: its
    people's side, `user`, when it has one)."""
    if row.get("sample"):
        return row["sample"]["langs"]
    stack = [row.get("measured")]
    while stack:
        v = stack.pop(0)
        if isinstance(v, dict):
            if isinstance(v.get("user"), dict) and "langs" in v["user"]:
                return v["user"]["langs"]
            if isinstance(v.get("langs"), dict):
                return v["langs"]
            stack += list(v.values())
        elif isinstance(v, list):
            stack += v
    return None


def mix_share(sources: list[dict], langs: dict, key: str = "b") -> dict:
    """The mix's French, English and other shares over the measured sources, and the unmeasured sources apart."""
    got = {"en": 0.0, "fr": 0.0, "other": 0.0}
    unmeasured, measured = {}, 0.0
    for s in sources:
        sh = s[key]["share"] if isinstance(s.get(key), dict) else s.get("share", 0.0)
        if s["name"] in langs:
            measured += sh
            for k, v in langs[s["name"]].items():
                got[k] += sh * v
        else:
            unmeasured[s["name"]] = sh
    return {"measured_share": round(measured, 4), **{k: round(v, 4) for k, v in got.items()},
            "fr_of_measured": round(got["fr"] / measured, 4) if measured else 0.0, "unmeasured": unmeasured}


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    a = list(sys.argv[1:] if argv is None else argv)
    tk = Tokenizer.from_file(a[1])
    mix = json.load(open(os.path.join(ROOT, "validation", "builders", "mix_0144.json"), encoding="utf-8"))
    cache = expand(CACHE)
    hold = json.load(open(os.path.join(cache, "_holdout.json"), encoding="utf-8"))
    out = {"order": "0191", "seed": SEED, "windows": N, "window": W, "shards": {}, "unbuilt": {}}
    for s in mix["sources"]:
        name = s["name"]
        if name in C3:
            d = expand(C3[name])
            h = json.load(open(os.path.join(d, f"{name}_meta.json"), encoding="utf-8"))["held_out_tokens"]
            path = os.path.join(d, f"{name}.u32")
        elif s["group"].startswith("the 13") and os.path.exists(os.path.join(cache, f"{name}.u32")):
            path, h = os.path.join(cache, f"{name}.u32"), hold.get(name, 0)
        else:
            continue
        out["shards"][name] = shard_langs(tk, path, h)
        print(f"{name:16s} {out['shards'][name]['langs']}  se {out['shards'][name]['fr_se']}", flush=True)
    logs = os.path.join(ROOT, "validation", "logs")
    out["unbuilt"]["creative"] = creative_langs(os.path.join(logs, "creative_inventory_0144_2026-12-25.json"))
    out["unbuilt"]["facts"] = facts_langs(os.path.join(logs, "dev_facts_0144_2026-12-26.json"))
    out["unbuilt"]["conversation_new"] = conv_langs(os.path.join(logs, "conv_inventory_0144_2026-12-25.json"),
                                                    expand("$CUBBY_HF"))
    for src, rel in UNBUILT_FILES.items():           # the train side's file, sampled as the inventory samples
        out["unbuilt"][src] = file_langs(tk, expand(rel), rel)
    langs = {k: v["langs"] for k, v in out["shards"].items()}
    langs.update({k: v["langs"] for k, v in out["unbuilt"].items()})
    out["mix_b"] = mix_share(mix["sources"], langs)
    if len(a) > 3:                  # the second version: mix2's shares; a new source's languages from the inventory
        m2 = json.load(open(a[2], encoding="utf-8"))
        inv = {r["name"]: r for r in json.load(open(a[3], encoding="utf-8"))["rows"]}
        v2 = [{"name": s["name"], "share": m2["thirteen_v2"].get(s["name"], s["b"]["share"])} for s in mix["sources"]]
        for r in m2["new"]:
            v2.append({"name": r["source"], "share": r["share"]})
            got = new_langs(inv[r["source"]])
            if got:
                langs[r["source"]] = got
        out["mix_v2"] = mix_share(v2, langs, key=None)
    with open(a[0], "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out["mix_b"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
