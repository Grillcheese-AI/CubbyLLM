"""validation/inventory_0191_special.py -- order 0191's measures for the entries a generic count can't serve, each
keeping counts, labels, months and field names only (the order's constraints):

- `counts_only`: EM-DAT and Mitchell's book. Each file's name, bytes and rows; the tokens of a sample of rows
  rendered as "field: value" lines in memory (nothing of a row is written anywhere).
- `svc_labels`: `conversations_svc`. Each file's rows and its speakers' labels (the `role` and `source` fields, or a
  line's "Label:" opening where a file holds text only). A label that is neither Nick's side, the lab's nor a model's
  stops the file: it is listed and nothing more of it is read (his rule: no client data).
- `epub_fields`: the history file parsed from books. Its records, its fields, which are rule-parsed and which are a
  model's, and the tokens of each kind on a sample.
- `nyt_months`: the Times' files. The months held and missing, the records a month, the fields a record carries, the
  tokens of each text field on a sample, and their languages. No headline or text of theirs is kept.

Wired: STANDALONE (read by `inventory_0191.py`).
"""
from __future__ import annotations

import collections
import json
import os
import re

from inventory_0191 import K, count, records, tokens_and_langs

__wiring__ = "STANDALONE"
OURS = {"user", "assistant", "system", "human", "ai", "nick", "cubby", "bot", "model", "gpt", "claude", "none",
        "conversation", "instruct", "svc"}
LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z _-]{0,20}):", re.M)
MODEL_FIELDS = re.compile(r"summary|precursor|^llm_|reason|analysis|explanation", re.I)


def _render(r: dict) -> str:
    return "\n".join(f"{k}: {v}" for k, v in r.items() if v not in (None, ""))


def counts_only(tk, root: str, files: list[str]) -> dict:
    out, texts = [], []
    for p in files:
        row = {"file": os.path.relpath(p, root).replace("\\", "/"), "bytes": os.path.getsize(p)}
        if p.lower().endswith((".xlsx", ".csv")):
            row.update(count(p))
            step = max(1, row["rows"] // K)
            texts += [_render(r) for i, r in enumerate(records(p)) if i % step == step // 2 and isinstance(r, dict)]
        out.append(row)
    rows = sum(r.get("rows", 0) for r in out)
    s = tokens_and_langs(tk, texts)
    return {"files": out, "rows_tabular": rows, "sample": s,
            "tokens_est": round(s["tokens"] / s["records"] * rows) if s["records"] else 0,
            "method": "rows rendered as 'field: value' lines, in memory"}


def svc_labels(tk, root: str, files: list[str]) -> dict:
    out = []
    for p in files:
        roles, sources, said, n = collections.Counter(), collections.Counter(), collections.Counter(), 0
        for r in records(p):
            n += 1
            if "role" in r or "source" in r:
                roles[str(r.get("role"))] += 1
                sources[str(r.get("source"))] += 1
            else:
                said.update(m.lower().strip() for m in LABEL.findall(r.get("text") or ""))
        labels = set(roles) | set(said.keys())
        third = sorted(x for x in labels if x.lower().split()[0] not in OURS) if labels else []
        row = {"file": os.path.basename(p), "rows": n, "roles": dict(roles), "sources": dict(sources),
               "line_labels": dict(said.most_common(12)), "third_speaker_labels": third[:20]}
        if third:
            row["stopped"] = "a label that is neither Nick's, the lab's nor a model's: nothing more read"
        else:
            step = max(1, n // K)
            for side in sorted(roles) or ["all"]:
                texts = [r.get("text") or "" for i, r in enumerate(records(p))
                         if i % step == step // 2 and (side == "all" or str(r.get("role")) == side)]
                row.setdefault("sample", {})[side] = tokens_and_langs(tk, texts)
        out.append(row)
    return {"files": out}


def epub_fields(tk, root: str, files: list[str]) -> dict:
    p = files[0]
    d = json.load(open(p, encoding="utf-8"))
    recs = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
    fields = collections.Counter(k for r in recs for k in r)
    model = sorted(k for k in fields if MODEL_FIELDS.search(k))
    step = max(1, len(recs) // K)
    picks = recs[step // 2::step][:K]
    def side(r, keep_model):
        return "\n".join(str(v) for k, v in r.items() if bool(MODEL_FIELDS.search(k)) == keep_model and v)
    rule, mod = tokens_and_langs(tk, [side(r, False) for r in picks]), tokens_and_langs(tk, [side(r, True) for r in picks])
    est = lambda s: round(s["tokens"] / s["records"] * len(recs)) if s["records"] else 0
    return {"records": len(recs), "fields": dict(fields.most_common()), "model_fields": model,
            "sample_rule_parsed": rule, "sample_model_fields": mod,
            "tokens_est_rule_parsed": est(rule), "tokens_est_model_fields": est(mod)}


def nyt_months(tk, root: str, files: list[str], first=(1851, 9), last=(2024, 12)) -> dict:
    held, per, empty, fields, head = {}, [], [], collections.Counter(), collections.Counter()
    for p in files:
        m = re.match(r"(\d{4})_(\d{1,2})\.json$", os.path.basename(p))
        if not m:
            continue
        y, mo = int(m.group(1)), int(m.group(2))
        docs = json.load(open(p, encoding="utf-8"))
        docs = docs if isinstance(docs, list) else (docs.get("response") or {}).get("docs", [])
        held[(y, mo)] = len(docs)
        if not docs:
            empty.append(f"{y}-{mo:02d}")
        for r in docs[:: max(1, len(docs) // 50)][:50]:
            fields.update(r.keys())
            head.update((r.get("headline") or {}).keys())
        per.append((y, mo, p, len(docs)))
    months = [(y, m) for y in range(first[0], last[0] + 1) for m in range(1, 13) if first <= (y, m) <= last]
    missing = [f"{y}-{m:02d}" for y, m in months if (y, m) not in held]
    full = sorted(per)[:: max(1, len(per) // 24)][:24]           # 24 months drawn evenly, 50 records each
    tf = {"headline.main": [], "abstract": [], "lead_paragraph": [], "snippet": []}
    for y, mo, p, n in full:
        docs = json.load(open(p, encoding="utf-8"))
        for r in docs[:: max(1, n // 50)][:50]:
            tf["headline.main"].append((r.get("headline") or {}).get("main") or "")
            for k in ("abstract", "lead_paragraph", "snippet"):
                tf[k].append(r.get(k) or "")
    sample = {k: tokens_and_langs(tk, v) for k, v in tf.items()}
    n_rec = sum(held.values())
    years = sorted({y for y, _ in held})
    return {"files": len(per), "months_held": len(held) - len(empty), "empty_files": empty,
            "years_held": len(years), "first": min(held) and f"{min(held)[0]}-{min(held)[1]:02d}",
            "last": f"{max(held)[0]}-{max(held)[1]:02d}", "months_in_range": len(months),
            "months_missing": len(missing), "records": n_rec, "record_fields": dict(fields.most_common()),
            "headline_fields": dict(head.most_common()), "sample_months": len(full), "sample": sample,
            "tokens_est": {k: round(s["tokens"] / s["records"] * n_rec) if s["records"] else 0
                           for k, s in sample.items()}}
