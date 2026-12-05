"""count_formatting_0105 -- order 0105, step 1: the two formatting sets' counts, for a later order (the extraction
seat). Nothing from them trains here.

    python validation/sft/count_formatting_0105.py [--src $CUBBY_DATASETS/hf_0105] [--manifest <json>]

For each set and subset: rows; whether any row carries an answer to its own task (the prompt ends on an ``assistant``
turn, or a field holds one), and apart, the rows whose earlier turns hold an assistant's (a multi-turn task); each document's length in the base's tokens (the prompt's turns, and the tools' JSON for a
tool call) with its median, 95th percentile, maximum and the share over 2,048 (the trainer's limit); the values of
the licence field; the verifier's or the schema's kinds. Counts only: no row's text goes into the manifest.

Wired: STANDALONE (a data builder's count).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"
LIMIT = 2048
FREE = ("Nemotron-RL-Instruction-Following-Free-Form-Formatting-v1", "cc50bed77acc58bd710499402c8903c873db3577")
STRUCT = ("Nemotron-RL-Instruction-Following-Structured-Outputs-v2", "b0187e1802944a6dd01560f74d124ce9c19fe0e8")
LICENCE = {FREE[0]: "CC BY 4.0 (its card: 'Governing terms: this dataset is licensed under CC BY 4.0'), NVIDIA, "
                    "nvidia/" + FREE[0],
           STRUCT[0]: "CC BY 4.0 (its card: 'Governing terms: this dataset is licensed under CC BY 4.0'), NVIDIA, "
                      "nvidia/" + STRUCT[0]}
ANSWER_KEYS = ("answer", "response", "output", "completion", "target", "reference", "solution", "expected")


def document(row: dict) -> str:
    """The text a trainer would read: the prompt's turns, then the tools' JSON when the row offers tools."""
    p = row.get("responses_create_params") or {}
    text = "\n".join(str(m.get("content") or "") for m in p.get("input") or [])
    if p.get("tools"):
        text += "\n" + json.dumps(p["tools"], ensure_ascii=False, default=str)
    return text


def has_answer(row: dict) -> bool:
    """The row's own task answered: its turns end on an assistant's, or a field holds an answer."""
    turns = (row.get("responses_create_params") or {}).get("input") or []
    if turns and turns[-1].get("role") == "assistant" and str(turns[-1].get("content") or "").strip():
        return True
    return any(k in row and row[k] not in (None, "", [], {}) for k in ANSWER_KEYS)


def earlier_assistant(row: dict) -> bool:
    turns = (row.get("responses_create_params") or {}).get("input") or []
    return any(m.get("role") == "assistant" and str(m.get("content") or "").strip() for m in turns[:-1])


def summary(lengths: list[int]) -> dict:
    s = sorted(lengths)
    if not s:
        return {}
    return {"median": s[len(s) // 2], "p95": s[min(len(s) - 1, int(0.95 * len(s)))], "max": s[-1],
            "over_2048": sum(x > LIMIT for x in s), "share_over_2048": round(sum(x > LIMIT for x in s) / len(s), 4)}


def count(rows, tok, kind_of) -> dict:
    n, answers, earlier, licences, kinds, docs = 0, 0, 0, collections.Counter(), collections.Counter(), []
    for r in rows:
        n += 1
        answers += has_answer(r)
        earlier += earlier_assistant(r)
        licences[str(r.get("license", "(no field)"))] += 1
        kinds[kind_of(r)] += 1
        docs.append(document(r))
    lengths = [len(e.ids) for e in tok.encode_batch(docs, add_special_tokens=False)] if docs else []
    return {"rows": n, "rows_with_an_answer": answers, "rows_with_earlier_assistant_turns": earlier, "licence_field": dict(licences),
            "kinds": dict(kinds.most_common(25)), "kinds_total": len(kinds), "tokens": summary(lengths)}


def main(argv=None) -> int:
    import pyarrow.parquet as pq
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", default=expand("$CUBBY_DATASETS/hf_0105"))
    ap.add_argument("--manifest", default=str(ROOT / "validation" / "logs" /
                                              f"count_formatting_0105_{datetime.date.today().isoformat()}.json"))
    a = ap.parse_args(argv)
    tok = Tokenizer.from_file(expand("$CUBBY_MODELS/base450m_cont/grilly/tokenizer.json"))
    src = pathlib.Path(a.src)
    man = {"order": "0105", "what": "the formatting sets' counts (step 1); nothing trains", "limit": LIMIT, "sets": {}}
    rows = [json.loads(x) for x in open(src / FREE[0] / "ds2_freeform_train.jsonl", encoding="utf-8") if x.strip()]
    man["sets"][FREE[0]] = {"revision": FREE[1], "licence": LICENCE[FREE[0]], "subsets": {"ds2_freeform_train": count(
        rows, tok, lambda r: f"{(r.get('verifier') or {}).get('type')}:{(r.get('verifier') or {}).get('pattern_id')}")}}
    subs = {}
    for s in ("direct_generation", "diversified_tasks", "tool_calling_extraction"):
        t = pq.read_table(src / STRUCT[0] / s / "train-00000-of-00001.parquet").to_pylist()
        subs[s] = count(t, tok, lambda r: f"{r.get('schema_type')}:{r.get('problem_type') or r.get('response_mode')}")
        print(s, json.dumps({k: v for k, v in subs[s].items() if k != "kinds"}), flush=True)
    man["sets"][STRUCT[0]] = {"revision": STRUCT[1], "licence": LICENCE[STRUCT[0]], "subsets": subs}
    print(FREE[0], json.dumps({k: v for k, v in man["sets"][FREE[0]]["subsets"]["ds2_freeform_train"].items()
                               if k != "kinds"}))
    pathlib.Path(a.manifest).write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print("->", a.manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
