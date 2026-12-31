"""Order 0191, the screens before any shard: screen 4, and HelpSteer3 recounted after Cowork's ruling 5.

4. **HelpSteer3 and chatbot_arena against the benches:** each prompt (HelpSteer3's user turns in `context`;
   chatbot_arena's people's turns, `text@user`) against every string of every record in `benches/`, `premise_0135`
   (0135's) and `wiki_new_0100`, by 8-word runs (words lowercased, `\\w+`). One shared run puts the row out. 0105's
   HelpSteer3 slice (`hf_0105/slice/hs3_*_0105.jsonl`, ids `hs3:<part>:<line>`) and its never-lists go out too.
**HelpSteer3, ruling 5:** of each pair, only the answer the annotators preferred: `preference`'s response1 when
`overall_preference` < 0, response2 when > 0, neither on a tie; `edit`'s `edited_response` (the annotator's edit of
the model's answer). Tokens are counted with the base's tokenizer over the kept rows (prompt and answer, and the
answer alone).
The held runs are kept as 64-bit hashes (a numpy array, sorted), never written. The log holds counts and each drop
list's SHA-256.

    python validation/screens_0191_b.py validation/logs/screens_0191_2026-12-31.json <tokenizer.json> [--only 4,hs3]

Wired: STANDALONE (0191's screens; the shard build reads them).
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screens_0191_a as A  # noqa: E402
from inventory_0191 import leaves, text_of  # noqa: E402

__wiring__ = "STANDALONE"

DS = A.DS
HS3 = DS / "hf_0105" / "HelpSteer3"
ARENA = DS / "domains" / "conversation" / "chatbot_arena.jsonl"
HELD_ROOTS = [DS / "benches", DS / "premise_0135", DS / "wiki_new_0100"]
_W = re.compile(r"\w+")
M64 = (1 << 64) - 1


def runs(text: str, n: int = 8) -> list[int]:
    w = _W.findall((text or "").lower())
    return [hash(" ".join(w[i:i + n])) & M64 for i in range(len(w) - n + 1)]


def held_runs() -> tuple[np.ndarray, dict]:
    hs, files, recs = [], 0, 0
    for root in HELD_ROOTS:
        for p in sorted(root.rglob("*.jsonl")):
            if "_discard" in p.parts:
                continue
            files += 1
            for line in open(p, encoding="utf-8", errors="replace"):
                if line.strip():
                    recs += 1
                    try:
                        hs.extend(runs("\n".join(leaves(json.loads(line)))))
                    except ValueError:
                        hs.extend(runs(line))
    arr = np.unique(np.array(hs, dtype=np.uint64))
    return arr, {"held_files": files, "held_records": recs, "held_8word_runs": int(arr.size)}


def hit(text: str, held: np.ndarray) -> bool:
    q = np.array(runs(text), dtype=np.uint64)
    if not q.size:
        return False
    i = np.searchsorted(held, q).clip(max=held.size - 1)
    return bool((held[i] == q).any())


def hs3_rows():
    """(id, prompt, preferred answer or None) over both files, in the ids 0105 used (`hs3:<part>:<line>`)."""
    for part, f in (("human", "edit"), ("generated", "preference")):
        with gzip.open(HS3 / f / "train.jsonl.gz", "rt", encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                r = json.loads(line)
                prompt = "\n".join(t.get("content", "") for t in r.get("context", []) if t.get("role") == "user")
                if part == "human":
                    ans = r.get("edited_response")
                else:
                    p = int(r.get("overall_preference", 0))
                    ans = r.get("response1") if p < 0 else r.get("response2") if p > 0 else None
                yield f"hs3:{part}:{i}", prompt, ans


def slice_out() -> set[str]:
    out = set()
    for p in (DS / "hf_0105" / "slice").glob("hs3_*_0105*"):
        if p.suffix == ".jsonl":
            out |= {json.loads(x)["id"] for x in open(p, encoding="utf-8") if x.strip()}
        elif p.name.endswith(".never.txt"):
            out |= {x.strip() for x in open(p, encoding="utf-8") if x.strip()}
    return out


def screen4() -> dict:
    held, info = held_runs()
    sl, c, drop = slice_out(), Counter(), set()
    for rid, prompt, _ in hs3_rows():
        c["hs3_rows"] += 1
        if rid in sl:
            c["hs3_out_slice_or_never"] += 1
            drop.add(rid)
        elif hit(prompt, held):
            c["hs3_out_8words"] += 1
            drop.add(rid)
    ar, ar_drop = 0, set()
    for i, line in enumerate(open(ARENA, encoding="utf-8")):
        if line.strip():
            ar += 1
            if hit(text_of(json.loads(line), ["text@user"]), held):
                ar_drop.add(i)
    return {**info, "HelpSteer3": {**c, "out": len(drop), "slice_ids": len(sl), "drop_sha256": A.drop_hash(drop)},
            "chatbot_arena": {"records": ar, "out_8words": len(ar_drop), "kept": ar - len(ar_drop),
                              "drop_sha256": A.drop_hash(ar_drop)}}


def hs3_recount(tok_path: str) -> dict:
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(tok_path)
    held, _ = held_runs()
    sl, c = slice_out(), Counter()
    for rid, prompt, ans in hs3_rows():
        part = rid.split(":")[1]
        c[f"{part}_rows"] += 1
        if ans is None:
            c[f"{part}_tie_no_answer"] += 1
            continue
        if rid in sl or hit(prompt, held):
            c[f"{part}_screened_out"] += 1
            continue
        a, p = len(tok.encode(ans).ids), len(tok.encode(prompt).ids)
        c[f"{part}_kept"] += 1
        c[f"{part}_answer_tokens"] += a
        c[f"{part}_prompt_and_answer_tokens"] += a + p
    c["kept_tokens"] = c["human_prompt_and_answer_tokens"] + c["generated_prompt_and_answer_tokens"]
    return dict(c)


if __name__ == "__main__":
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else ["4", "hs3"]
    A.run(args[0], only, {"4": screen4, "hs3": lambda: hs3_recount(args[1])})
