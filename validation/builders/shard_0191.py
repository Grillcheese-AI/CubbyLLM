"""Order 0191: the second mix's new shards (Cowork, 2026-12-31 03:14: "go, on E:, in shards_0191").

Each of the 15 sources (`shard_0191_docs`, `shard_0191_docs_b`) is written as 0109's shards are:
- **The documents**, each ending with `</s>`, tokenized with the base's tokenizer, into `<shard>.u32.tmp`, renamed to
  `<shard>.u32` only once every check passes. The training documents come first, then the held-out tail: every
  document whose SHA-256 of `0191:<shard>:<key>` starts `00` (whole documents, never trained on).
- **The checks:** each screen's drop set against the screens log's SHA-256 (or its count, for the screens that logged
  only counts). A mismatch stops the shard and leaves no `.u32`.
- **The disk line:** under `--stop-under-gb` free (10^9 bytes; 5 by default) the build stops between batches and
  removes its own `.tmp`.
- **`<shard>_meta.json`**: rows in, rows out by screen, tokens (training and tail), the file's SHA-256, the source's
  condition and passes (`mix2_0191`), and `not_for_upload` where Cowork set it (EM-DAT).
The log (`--log`) gathers the manifests and the recount: the second mix with these shards' training tokens.

    python validation/builders/shard_0191.py <out dir> <screens log> --log <log.json> [--only a,b] [--stop-under-gb 5]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "validation", ROOT / "validation" / "builders"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import mix2_0191 as M  # noqa: E402
import screens_0191_a as A  # noqa: E402
from shard_0191_docs import DOCS as D1  # noqa: E402
from shard_0191_docs_b import DOCS as D2  # noqa: E402

__wiring__ = "STANDALONE"

DOCS = {**D1, **D2}
HELD = "00"
SOURCE = {"dolly15k": "dolly15k", "gsm8k": "gsm8k", "rule_rows_v4": "rule_rows_0067_v4_asked",
          "long_rows_0074": "long_rows_0074", "view_programs_0067": "view_programs_0067",
          "cubelang_0067": "cubelang_curriculum_0067", "unimorph_fra": "unimorph_fra",
          "personas_fr": "hf/Nemotron-Personas-France", "meld": "MELD", "helpsteer3": "hf_0105/HelpSteer3",
          "chatbot_arena_users": "chatbot_arena", "conversations_svc": "conversations_svc", "emdat": "EM-DAT",
          "history_events": "historical/epub_pdf_consolidated", "nyt_headlines": "nyt_data"}
# ("hash", screen, log path): the drop set's SHA-256; ("count", the out reason, log path): its count
CHECKS = {"dolly15k": [("hash", "1", ["1", "dolly15k", "drop_sha256"])],
          "gsm8k": [("hash", "2", ["2", "gsm8k", "drop_sha256"])],
          "rule_rows_v4": [("hash", "3", ["3", "rule_rows_0067_v4_asked", "drop_sha256"])],
          "long_rows_0074": [("hash", "3", ["3", "long_rows_0074", "drop_sha256"])],
          "personas_fr": [("hash", "11", ["11", "drop_sha256"])],
          "meld": [("hash", "10", ["10", "drop_sha256"])],
          "helpsteer3": [("hash", "4", ["4", "HelpSteer3", "drop_sha256"])],
          "chatbot_arena_users": [("hash", "4", ["4", "chatbot_arena", "drop_sha256"]),
                                  ("hash", "5", ["5", "chatbot_arena", "drop_sha256"])],
          "conversations_svc": [("count", "screen 5: a person's detail", ["5", "conversations_svc", "out"])],
          "emdat": [("count", "screen 8: scored_shock", ["8", "out_scored_shock"]),
                    ("count", "screen 8: 2026", ["8", "out_2026"])],
          "history_events": [("count", "screen 6: 2026", ["6", "epub_pdf_consolidated", "out_2026"]),
                             ("count", "screen 6: shock_window", ["6", "epub_pdf_consolidated", "out_shock_window"])],
          "nyt_headlines": [("count", "screen 6: shock_window", ["6", "nyt_data", "out_shock_window"])]}


class Stopped(Exception):
    pass


def held(shard: str, key) -> bool:
    return hashlib.sha256(f"0191:{shard}:{key}".encode()).hexdigest().startswith(HELD)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def _at(log: dict, path: list):
    v = log["screens"]
    for k in path:
        v = v[k]
    return v


def checks(shard: str, n: dict, log: dict) -> list[dict]:
    out = []
    for kind, what, path in CHECKS.get(shard, []):
        want = _at(log, path)
        got = A.drop_hash(n["drops"][what]) if kind == "hash" else n["out"].get(what, 0)
        out.append({"screen": path[0], "kind": kind, "of": what, "screens_log": want, "build": got, "ok": got == want})
    return out


def write(shard: str, out: Path, tk, log: dict, stop_gb: float, batch: int = 2000) -> dict:
    import numpy as np
    eos, n = tk.token_to_id("</s>"), {}
    tmp, tail, buf = out / f"{shard}.u32.tmp", [], []
    count = {"train_docs": 0, "train_tokens": 0}

    def flush(w, texts):
        if shutil.disk_usage(out).free / 1e9 < stop_gb:
            raise Stopped(f"under {stop_gb} GB free on the shards' drive")
        ids = []
        for enc in tk.encode_batch(texts, add_special_tokens=False):
            ids.extend(enc.ids)
            ids.append(eos)
        np.asarray(ids, dtype=np.uint32).tofile(w)
        return len(ids)

    try:
        with open(tmp, "wb") as w:
            for key, text in DOCS[shard](n):
                if held(shard, key):
                    tail.append(text)
                    continue
                buf.append(text)
                if len(buf) >= batch:
                    count["train_tokens"] += flush(w, buf)
                    count["train_docs"] += len(buf)
                    buf.clear()
            if buf:
                count["train_tokens"] += flush(w, buf)
                count["train_docs"] += len(buf)
            hold = sum(flush(w, tail[i:i + batch]) for i in range(0, len(tail), batch))
        ck = checks(shard, n, log)
        if not all(c["ok"] for c in ck):
            raise Stopped(f"a screen's drops differ from the screens log: {json.dumps(ck)}")
    except BaseException:
        tmp.unlink(missing_ok=True)                 # this build's own partial file, never a kept shard
        raise
    os.replace(tmp, out / f"{shard}.u32")
    src = SOURCE[shard]
    meta = {"order": "0191", "shard": shard, "source": src, "format": n["format"], "rows_in": n["rows_in"],
            "rows_out": dict(n["out"]), "rows_out_total": sum(n["out"].values()), "kept_as": n.get("kept_as", {}),
            **count, "held_out_docs": len(tail), "held_out_tokens": hold,
            "held_out_rule": f"SHA-256 of 0191:{shard}:<key> starts {HELD}", "checks": ck,
            "bytes": (out / f"{shard}.u32").stat().st_size, "sha256": sha256(out / f"{shard}.u32"),
            "passes": M.PASSES_OF.get(src, M.PASSES), "condition": M.CONDITIONS.get(src)}
    if n.get("not_for_upload"):
        meta["not_for_upload"] = n["not_for_upload"]
    (out / f"{shard}_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta


def recount(metas: dict) -> dict:
    """The second mix with the shards' training tokens: each share is passes x tokens / the budget, the 13 scaled."""
    mix = json.load(open(ROOT / "validation" / "builders" / "mix_0144.json", encoding="utf-8"))
    B = float(mix["budget_tokens_example"])
    rows = {m["source"]: {"shard": s, "tokens": m["train_tokens"], "passes": m["passes"],
                          "share": round(m["passes"] * m["train_tokens"] / B, 5)} for s, m in metas.items()}
    total = sum(m["passes"] * m["train_tokens"] / B for m in metas.values())
    thirteen = [s for s in mix["sources"] if s["group"].startswith("the 13")]
    t13 = sum(s["b"]["share"] for s in thirteen)
    f = (t13 - total) / t13
    return {"budget_tokens": B, "new": rows, "new_tokens": sum(m["train_tokens"] for m in metas.values()),
            "new_total_share": round(total, 5), "thirteen_share_b": round(t13, 5),
            "thirteen_share_v2": round(t13 - total, 5), "thirteen_factor": round(f, 5),
            "thirteen_v2": {s["name"]: round(s["b"]["share"] * f, 5) for s in thirteen}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("screens")
    ap.add_argument("--log", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--stop-under-gb", type=float, default=5.0)
    a = ap.parse_args(argv)
    os.environ.setdefault("RAYON_NUM_THREADS", "6")
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    tok = expand(r"$CUBBY_MODELS\base450m\grilly\tokenizer.json")
    tk, log = Tokenizer.from_file(tok), json.load(open(a.screens, encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prev = json.load(open(a.log, encoding="utf-8")) if Path(a.log).exists() else {}
    metas = prev.get("shards", {})
    for shard in (a.only.split(",") if a.only else list(DOCS)):
        try:
            metas[shard] = write(shard, out, tk, log, a.stop_under_gb)
        except Stopped as e:
            print(f"{shard}: stopped: {e}", flush=True)
            return 3
        m = metas[shard]
        print(f"{shard}: {m['rows_in']} rows in, {m['rows_out_total']} out, {m['train_tokens']:,} tokens, "
              f"tail {m['held_out_tokens']:,}, checks {all(c['ok'] for c in m['checks'])}", flush=True)
        res = {"order": "0191", "out": "$CUBBY_DATASETS/shards_0191", "tokenizer_sha256": sha256(Path(tok)),
               "shards": metas, "recount": recount(metas) if set(metas) == set(DOCS) else None}
        Path(a.log).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
