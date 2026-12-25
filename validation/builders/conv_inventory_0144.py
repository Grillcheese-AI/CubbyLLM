"""conv_inventory_0144 -- order 0144, item 6: the conversation text on disk, counted for step 4b's share.

    python validation/builders/conv_inventory_0144.py validation/logs/conv_inventory_0144_<date>.json <tokenizer.json>

For each set: its records, its tokens in the base's tokenizer, who wrote it, its licence (from its card, read
2026-12-25) and whether it goes in, by the order's rules (Nick, 2026-12-24: the open, share-alike and non-commercial
classes go in; a set with no licence found stays out; no held, test or spent set enters; a model's turns are the
model-written class). Tokens count every text field of a record (a turn's text and any short label beside it): an
upper bound on what a shard would hold. Only counts are written; no text leaves the files.

Wired: STANDALONE (an inventory; nothing imports it).
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

__wiring__ = "STANDALONE"

SKIP_KEYS = {"id", "conversation_id", "message_id", "parent_id", "user_id", "created_date", "lang", "language",
             "split", "role", "speaker", "emotion_type", "problem_type", "strategy", "label", "labels", "source",
             "config", "schema", "plan", "topic", "subtopic", "subsubtopic", "full_topic", "valence", "arousal"}
CLAIRE = {  # sub-folder: its licence, from the dataset card's table
    "CFPP": "CC BY-NC-SA 3.0", "CID": "CC BY-NC-SA 4.0", "CLAPI": "CC BY-NC-SA 4.0", "ESLO_assistance": "CC BY-NC-SA 4.0",
    "ESLO_free": "CC BY-NC-SA 4.0", "ESLO_interview": "CC BY-NC-SA 4.0", "LINAGORA_free": "CC BY-SA 4.0",
    "OFROM": "CC BY-NC-SA 3.0", "ORFEO_coralrom": "CC BY-NC-SA 4.0", "ORFEO_crfp": "CC BY-NC-SA 4.0",
    "ORFEO_valibel_interview": "CC BY-NC-SA 4.0", "OTG": "CC BY-SA 3.0, contact before usage",
    "PFC_free": "CC BY-NC-SA 4.0", "PFC_guided": "CC BY-NC-SA 4.0", "ParisStories": "CC BY-SA 4.0",
    "TCOF_adults": "CC BY-NC-SA 2.0"}


def texts(x, key=""):
    """Every string leaf of a record, but ids, labels and the 0079 drafting plan."""
    if isinstance(x, str):
        if key not in SKIP_KEYS:
            yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from texts(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from texts(v, key)


def records(path: str):
    if path.endswith(".parquet"):
        import pyarrow.parquet as pq
        for batch in pq.ParquetFile(path).iter_batches(batch_size=2000):
            yield from batch.to_pylist()
    elif path.endswith(".jsonl"):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                yield json.loads(line)
    elif path.endswith(".txt"):                       # Claire: a conversation a paragraph, a turn a line
        for block in re.split(r"\n\s*\n", open(path, encoding="utf-8").read()):
            if block.strip():
                yield block
    else:
        d = json.load(open(path, encoding="utf-8"))
        if isinstance(d, dict) and "turns" in d:      # one conversation a file (0079's drafted chats)
            yield d
        else:                                         # a list, or a dict of conversations by id (DiaBLa)
            yield from (d if isinstance(d, list) else d.values() if isinstance(d, dict) else [d])


def user_side(r) -> str:
    """chatbot_arena's people: the ``user:`` turns of its ``user: / assistant:`` text."""
    parts = re.split(r"(?m)^(user|assistant): ", r.get("text", "") if isinstance(r, dict) else "")
    return "\n".join(parts[i + 1] for i in range(1, len(parts) - 1, 2) if parts[i] == "user")


def messages_only(r) -> str:
    """everyday's chat is in ``messages``; its ``prompt`` and ``completion`` repeat it."""
    return "\n".join(m.get("content") or "" for m in r.get("messages") or [])


def oasst_en_fr(r) -> str:
    """OASST2's text in the base's two languages, the deleted messages left out (ids and labels are not text)."""
    return r.get("text") or "" if r.get("lang") in ("en", "fr") and not r.get("deleted") else ""


def count(tk, paths, keep=lambda r: True, side=None) -> dict:
    n = kept = toks = 0
    buf = []

    def flush():
        nonlocal toks, buf
        toks += sum(len(e.ids) for e in tk.encode_batch(buf, add_special_tokens=False))
        buf = []
    for p in paths:
        for r in records(p):
            n += 1
            if keep(r):
                kept += 1
                buf.append(side(r) if side else "\n".join(texts(r)))
                if len(buf) >= 2000:
                    flush()
    flush()
    return {"records": n, "kept": kept, "tokens": toks}


def sets(hf: str, out0079: str, conv: str, emo: str) -> list:
    """(name, files, who wrote it, licence, verdict, options for count)."""
    tc = f"{hf}/topical_chat"
    rows = [
        ("topical_chat train", [f"{tc}/train.jsonl"], "people", "CDLA-Sharing-1.0 (its LICENSE)", "in: share-alike", {}),
        ("topical_chat valid and test", [f"{tc}/{s}.jsonl" for s in ("valid_freq", "valid_rare", "test_freq", "test_rare")],
         "people", "CDLA-Sharing-1.0", "out: the held pool's source (0010, 0079)", {}),
        ("diabla", [f"{hf}/diabla/all-dialogues.json"], "people (EN-FR chats, each side machine-translated)",
         "CC BY-SA 4.0 (its card, 0097)", "in: share-alike, less 0097's held turns", {}),
        ("esconv", [os.path.join(emo, "esconv", "ESConv.json")], "people (crowd)", "CC BY-NC 4.0 (its LICENSE)",
         "in: non-commercial", {}),
        ("mentos (all splits)", sorted(glob.glob(os.path.join(emo, "mentos", "extracted", "MENTOS_*.jsonl"))),
         "people (ESConv's supporter turns with their context) plus annotations", "CC BY-NC 4.0 (ESConv's)",
         "out: its text is ESConv's, counted above", {}),
        ("0079 drafted chats (done)", sorted(glob.glob(f"{out0079}/*.json")), "models, through the step tool; each "
         "Cubby turn passed the host's checks", "model-written (the drafting models' terms: the lawyer's list)",
         "in already: 0109's convs shard (its held one in twenty out)", {"keep": lambda r: bool(r.get("done"))}),
        ("quebec (QFrCoRE, QFrCoRT)", sorted(glob.glob(f"{hf}/quebec/*.jsonl")), "people", "CC BY-NC 4.0 (its README)",
         "out: test sets", {}),
        ("oasst2 train", [f"{hf}/oasst2_train.parquet"], "people (prompts and replies)", "Apache-2.0",
         "in: open (English and French), less 0077's test_real (OASST1) and 0097's held turns, by text",
         {"side": oasst_en_fr}),
        ("everyday conversations", [f"{hf}/everyday_train.parquet"], "a model (Llama-3.1-70B-Instruct)",
         "Apache-2.0 (HuggingFaceTB/everyday-conversations-llama3.1-2k)", "in: model-written",
         {"side": messages_only}),
        ("systemchats", [f"{hf}/systemchats_train.parquet"], "models (SystemChat-2.0, via SmolTalk's systemchats-30k)",
         "Apache-2.0 (QuixiAI/SystemChat-2.0; SmolTalk points to it)", "in: model-written", {}),
        ("french_alpaca", [f"{hf}/french_alpaca_train.parquet"], "a model (GPT-3.5-turbo)",
         "Apache-2.0 (jpacifico/French-Alpaca-dataset-Instruct-110K)", "in: model-written (instructions, not chat)",
         {}),
        ("chatbot_arena, the people's turns", [os.path.join(conv, "chatbot_arena.jsonl")], "people (13k users)",
         "CC, no version given (lmsys/chatbot_arena_conversations)", "Cowork's call: a CC licence of no stated kind",
         {"side": user_side}),
        ("chatbot_arena, whole", [os.path.join(conv, "chatbot_arena.jsonl")], "people and 20 models",
         "CC; the models' turns under each model's terms (its card)", "out: the models' turns", {}),
        ("Nick's affect sets (0019)", [os.path.join(conv, f) for f in ("affect_from_convos.jsonl", "amygdala_affect.jsonl",
                                                                       "ei_11.jsonl")],
         "Nick's chats' own lines (affect_from_convos), and model-written sentences", "Nick's own",
         "out: affect_from_convos is his chats (the conversations_svc rule); the rest are not conversations", {}),
    ]
    for sub, lic in CLAIRE.items():
        ok = "contact" not in lic
        rows.append((f"claire {sub}", [f"{hf}/claire/FR/{sub}/train.txt"], "people (transcribed speech)", lic,
                     ("in: " + ("non-commercial" if "NC" in lic else "share-alike")) if ok else "out: contact before usage",
                     {}))
    rows.append(("claire test splits", sorted(glob.glob(f"{hf}/claire/FR/*/test.txt")), "people", "per subset",
                 "out: test splits", {}))
    return rows


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from cubbyllm.local_paths import value
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        raise SystemExit("usage: conv_inventory_0144.py <out.json> <grillcheese_bbpe128k.json>")
    tk = Tokenizer.from_file(args[1])
    ds = value("CUBBY_DATASETS") or ""
    rows = sets("standin/data/hf", "standin/data/out/chat_0079_final/convs", os.path.join(ds, "domains", "conversation"),
                os.path.join(ds, "emotion"))
    out = {"tokenizer": "grillcheese_bbpe128k", "note": __doc__.split("\n\n")[1].replace("\n", " "), "sets": []}
    for name, paths, who, lic, verdict, opts in rows:
        paths = [p for p in paths if os.path.isfile(p)]
        row = {"set": name, "files": len(paths), "written_by": who, "licence": lic, "verdict": verdict}
        row.update(count(tk, paths, **opts) if paths else {"records": 0, "kept": 0, "tokens": 0, "missing": True})
        out["sets"].append(row)
        print(f"{name:36s} {row['kept']:>9,} kept {row['tokens']:>12,} tokens  {verdict[:60]}", flush=True)
    ins = [r for r in out["sets"] if r["verdict"].startswith("in:")]
    out["in_tokens"] = sum(r["tokens"] for r in ins)
    out["in_by_class"] = {}
    for r in ins:
        k = r["verdict"][4:].split(",")[0].split(" (")[0]
        out["in_by_class"][k] = out["in_by_class"].get(k, 0) + r["tokens"]
    print("in:", f"{out['in_tokens']:,}", out["in_by_class"])
    json.dump(out, open(args[0], "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
