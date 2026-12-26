"""The schema-planning bench, row 2's generation (order 0144; Cowork 2026-12-23 18:39): the seat as mounted, asked
to plan over a handed schema. Its answers are written raw; ``bench_schema_plan_0144.py --row seat`` parses and
certifies them.

    <the brain's Python> validation/seat_plan_0144.py <export dir> <adapter dir> --set <test.jsonl> --sha256 <hex>
        --out validation/logs/schema_plan_0144_seat_answers_<date>.jsonl

The seat: the cubby preset's base export and its adapter (``Cubby450mTrunk``), in the talk role's own prompt shape
(``emit.talk.talk_prompt``, the instruction as the question, as 0145's probe asks it), greedy, 48 new tokens,
under the card's lock. Stops between samples if ``PAUSE-CARD`` exists at master's root.

The schema in the prompt: every table's file, its key column, its headers with their kinds, and one row (the
asked row is not singled out). The answer asked for: ``file | key | column``, or ``refuse: <reason>``.

Wired: STANDALONE (a validation script).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
__wiring__ = "STANDALONE"

ASK = ("Here are a firm's tables.\n{schema}\nQuestion: {q}\nWhich cell answers it? Reply with one line: file | key | "
       "column. If no single cell answers it, reply: refuse: no_thing, no_attribute, two_things, two_attributes or "
       "kind_not_asked.")


def render(schema: dict) -> str:
    lines = []
    for t in schema["tables"]:
        heads = ", ".join(f"{h['name']} ({h['kind']})" for h in t["headers"])
        row = " ; ".join(str(v) for v in t["rows"][0]) if t["rows"] else ""
        lines.append(f"- {t['file']}: key {t['key']}; columns {heads}; e.g. {row}")
    return "\n".join(lines)


def main(argv=None) -> int:
    from cubbyllm import card_lock
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import talk_answer, talk_prompt
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("adapter")
    ap.add_argument("--set", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--pause", default=str(__import__("cubbyllm.card_lock", fromlist=["pause_path"]).pause_path(ROOT)), help="master's PAUSE-CARD (found from a worktree too)")
    a = ap.parse_args(argv)
    raw = pathlib.Path(a.set).read_bytes()
    if hashlib.sha256(raw).hexdigest() != a.sha256:
        raise SystemExit("the set's sha256 is not the one given")
    samples = [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()][: a.limit]
    out, t0 = pathlib.Path(a.out), time.time()
    done = {json.loads(x)["id"] for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    with card_lock.hold("seat_plan_0144"):
        trunk = Cubby450mTrunk(a.export, str(pathlib.Path(a.export) / "tokenizer.json"), {"talk": a.adapter})
        with out.open("a", encoding="utf-8") as f:
            for n, s in enumerate(samples):
                if s["id"] in done:
                    continue
                if pathlib.Path(a.pause).exists():
                    print("PAUSE-CARD: stopped at", n, flush=True)
                    return 2
                ids = trunk.tokenizer.encode(talk_prompt(ASK.format(schema=render(s["schema"]), q=s["question"]))).ids
                ans = talk_answer(trunk.tokenizer.decode(trunk.generate("talk", [ids], 48)[0]))
                f.write(json.dumps({"id": s["id"], "answer": ans, "prompt_tokens": len(ids)}, ensure_ascii=False) + "\n")
                f.flush()
                if n % 50 == 0:
                    print(n, round(time.time() - t0), len(ids), "|", ans[:100].replace("\n", " "), flush=True)
    print("done", len(samples), round(time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
