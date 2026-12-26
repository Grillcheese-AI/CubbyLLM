"""dev_facts_write_0144 -- writes 0144's development facts: the shard, the questions, the counts (``dev_facts_0144``).

``labels(rows, n_ent)`` gives the article counter (``articles_0144.py --labels``) the first ``n_ent`` entities' labels,
so the dev table is counted the way the pilot's was. ``run(args)`` builds (``dev_facts_0144.build``), tokenizes
the documents in batches into ``<work>/dev_facts.u32.tmp``, runs the checks on the text it wrote, and only then
renames the shard and writes ``dev_facts_questions.local.jsonl``, ``dev_facts_meta.json``, and each line's place
(``dev_facts_lines.npz``: its token span in the shard, its document, its fact by index into
``dev_facts_facts.json``, its language). ``exposures_0144`` counts what a run drew from those spans. A failed check
leaves no shard. The meta holds counts only (no label, no sentence), so a copy can go to ``validation/logs/``.

Wired: STANDALONE (``dev_facts_0144 build`` calls it; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import collections
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dev_facts_fill_0144 as G  # noqa: E402

__wiring__ = "STANDALONE"

BATCH = 4096


def labels(rows, n_ent: int) -> dict:
    seen, out = set(), {"en": set(), "fr": set()}
    for r in rows:
        if r["q"] not in seen:
            if len(seen) >= n_ent:
                break
            seen.add(r["q"])
        for lang in ("en", "fr"):
            for k in (f"subject_{lang}", f"value_{lang}"):
                if r.get(k):
                    out[lang].add(r[k])
    return {lang: sorted(v) for lang, v in out.items()}


def counts(built: dict, tokens: int, docs: int, lines: collections.Counter) -> dict:
    plan, by, qs = built["plan"], built["by"], built["questions"]
    ent = collections.Counter((t, "+".join(l)) for t, l in plan.values())
    facts = collections.Counter((t, "+".join(l)) for q, (t, l) in plan.items() for _f in by[q])
    mentions = sum(lines.values())
    qc = collections.Counter(("shown" if q["shown"] else "never", q["lang"],
                              "cross" if q["shown"] and q["lang"] not in q["shown"] else "same") for q in qs)
    return {"entities": len(plan), "by_tier_languages": {f"{t}/{l or 'never'}": n for (t, l), n in sorted(
                ent.items(), key=str)},
            "facts_by_tier_languages": {f"{t}/{l or 'never'}": n for (t, l), n in sorted(facts.items(), key=str)},
            "facts": sum(facts.values()), "documents": docs, "mentions": mentions, "tokens": tokens,
            "tokens_a_mention": round(tokens / max(1, mentions), 2), "distinct_lines": len(lines),
            "questions": len(qs), "questions_by": {"/".join(k): n for k, n in sorted(qc.items())},
            "left_out": dict(built["counts"])}


DT = {"start": np.uint32, "end": np.uint32, "doc": np.uint32, "fact": np.int32, "lang": np.uint8}


def span(out: dict, pairs, enc, at: int, doc: int, fid: dict, lang: str) -> None:
    """Each line's tokens in the shard: from the token holding the newline before it (a merged one too) to the next
    line's, so a document's lines tile it; ``at`` is the document's first token in the shard."""
    off = np.fromiter((o[0] for o in enc.offsets), dtype=np.int64, count=len(enc.offsets))
    c, first = 0, []
    for j, (line, _k) in enumerate(pairs):
        first.append(int(np.searchsorted(off, max(c - 1, 0) if j else 0, side="left")))
        c += len(line) + 1
    for j, (_line, key) in enumerate(pairs):
        out["start"].append(at + first[j])
        out["end"].append(at + (first[j + 1] if j + 1 < len(first) else len(off)))
        out["doc"].append(doc)
        out["fact"].append(fid[key])
        out["lang"].append(0 if lang == "en" else 1)


def tail_of(w, built: dict, tk, eos: int, tokens: int, docs: int, val=None) -> tuple:
    """Write the held-out tail after the tier documents until ``G.enough``; its lines, tokens and documents."""
    import dev_facts_0144 as D
    from world_lines_0144 import line_ids
    n_line, lines, t_tok, t_docs = len(line_ids(tk, "reality")), collections.Counter(), 0, 0
    gen = G.tail_units(built["tail"], D.SEED)
    while not G.enough(t_tok, tokens + t_tok, docs + t_docs, n_line, val or G.VAL_TOKENS):
        u = next(gen, None)
        if u is None:
            raise SystemExit("no tail entities: the facts file needs entities past --n-ent")
        text = D.document(built["tail"], *u)
        ids = tk.encode(text, add_special_tokens=False).ids + [eos]
        np.asarray(ids, dtype=np.uint32).tofile(w)
        lines.update(text.split("\n"))
        t_tok, t_docs = t_tok + len(ids), t_docs + 1
    return lines, t_tok, t_docs


def tables(paths) -> list:
    return [paths] if isinstance(paths, str) else list(paths or [])


def merged(paths) -> dict | None:
    """The counted tables as one (each language's labels; a label in two keeps the first table's row)."""
    out = None
    for p in tables(paths):
        t = json.load(open(p, encoding="utf-8"))
        out = out or {"en": {}, "fr": {}}
        for lang in ("en", "fr"):
            for k, v in (t.get(lang) or {}).items():
                out[lang].setdefault(k, v)
    return out


def run(a) -> int:
    from tokenizers import Tokenizer

    import dev_facts_0144 as D
    import dev_facts_checks_0144 as C
    from shard_0109 import OTHERS
    rows = [json.loads(t) for t in open(a.facts, encoding="utf-8") if t.strip()]
    arts = merged(a.articles)
    named = C.names(list(a.eval))                     # each file's shortest unique ending: no local path
    grams = {named[p]: g for p, g in C.held_grams(list(a.eval)).items()}
    every = set().union(*grams.values()) if grams else set()
    built = D.build(rows, arts, OTHERS, getattr(a, "n_ent", D.N_ENT), getattr(a, "n_shown", D.N_SHOWN),
                    banned=(lambda s: bool(C.grams_of(s, line=True) & every)) if every else None,
                    drop=frozenset(t.strip() for t in open(a.drop, encoding="utf-8") if t.strip())
                    if getattr(a, "drop", None) else frozenset())
    tk = Tokenizer.from_file(a.tokenizer)
    eos = tk.token_to_id("</s>")
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    lines, tokens, docs = collections.Counter(), 0, 0
    fid = {k: i for i, k in enumerate(sorted({k for k, _lang in built["expo"]}))}
    spans = {k: [] for k in ("start", "end", "doc", "fact", "lang")}
    tmp = work / "dev_facts.u32.tmp"
    with open(tmp, "wb") as w:
        us = built["units"]
        for i in range(0, len(us), BATCH):
            pairs = [D.lines_keys(built["per"], *u) for u in us[i:i + BATCH]]
            texts = ["\n".join(t for t, _k in p) for p in pairs]
            ids = []
            for d, (p, text, enc) in enumerate(zip(pairs, texts, tk.encode_batch(texts, add_special_tokens=False))):
                lines.update(text.split("\n"))
                span(spans, p, enc, tokens + len(ids), docs + d, fid, us[i + d][1])
                ids.extend(enc.ids)
                ids.append(eos)
            np.asarray(ids, dtype=np.uint32).tofile(w)
            tokens += len(ids)
            docs += len(texts)
        tail, tail_tokens, tail_docs = tail_of(w, built, tk, eos, tokens, docs, getattr(a, "val_tokens", None))
    fail = C.check(lines, built, grams, OTHERS, tail)
    meta = {"order": "0144", "what": "the small session's development facts (step 2; Cowork 2026-12-25 22:43)",
            "checks": fail or "passed", "held_sets_checked": [named[p] for p in a.eval],
            "articles": [os.path.basename(p) for p in tables(a.articles)] or None,
            "default_article": built.get("default_article"),
            "held_out_tail": {"documents": tail_docs, "tokens": tail_tokens, "distinct_lines": len(tail),
                              "covers": "min(val_tokens, 5% of the shard with its world lines)",
                              "val_tokens": getattr(a, "val_tokens", None) or G.VAL_TOKENS},
            "shard": {"tokens": tokens + tail_tokens, "documents": docs + tail_docs},
            **counts(built, tokens, docs, lines)}
    (work / "dev_facts_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    if fail:
        print(json.dumps({"failed": fail}))
        return 1
    os.replace(tmp, work / "dev_facts.u32")
    np.savez(work / "dev_facts_lines.npz", **{k: np.asarray(v, dtype=DT[k]) for k, v in spans.items()})
    (work / "dev_facts_facts.json").write_text(json.dumps(sorted(fid, key=fid.get)) + "\n", encoding="utf-8")
    with open(work / "dev_facts_questions.local.jsonl", "w", encoding="utf-8") as f:
        for q in built["questions"]:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(json.dumps({k: meta[k] for k in ("entities", "facts", "documents", "tokens", "questions", "checks")}))
    return 0


__all__ = ["labels", "run"]
