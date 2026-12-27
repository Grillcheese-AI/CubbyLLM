"""validation/reask_0165.py -- 0165 probe (c): way (i), the host asks the seat again under the lookup family's head.

Probe (b) found the seat writing a sum (``create s0 : quantity; assign s0 = $E1; add|sub|mul s0, $N1;``) for a date
or place question whose table holds no number. Way (i): when the seat's program is that family and the table holds no
``$N``, the host asks again with ``prefix`` = the head the seat itself writes for a lookup (``HEAD``, up to the seed's
role, before its literal: the tokenizer merges the opening quote with a slot, ``Ġ"$``, so a head ending on the
quote makes the seat write a word, as the first read of this probe showed); the seat writes the seed slot and the
relation. Here it is a wrapper put on the served seat after boot,
not a flag in ``cubbyllm/`` (the order builds that after Cowork's ruling on this probe).

The 69 questions that ended in the slot, each with its own bench row (the qid and the store's truth: the sets under
``$CUBBY_DATASETS/benches``), go through the board's path as Code C's reads do (``bench_loop_wrongs_0150.run``: the
served preset, the Wikidata store mounted, a fresh chat store, under the card's lock, ``PAUSE-CARD`` at master's
root between turns). ``--flag first_ask`` sets ``CB_FIRST_ASK=1``; ``off`` sets no span flag. Each turn is scored by
the read's own ``score_one`` (truth only from the store): the item the loop seeded (right, wrong, asked back, none)
and the answer (right, wrong, refused), and a certified wrong. A seed bound to another person and certified is the
kill this order guards against; it is counted first.

    <brain python> validation/reask_0165.py --questions <slot_rows.local.json> --flag off|first_ask \
        --out <read.local.jsonl> --code <the freeze's worktree>
    python validation/reask_0165.py --read <read.local.jsonl> [<read2> ...] --summary <log>     (CPU, no card)
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"
HEAD = ('use vsa;\n\nprogram CotPlan implements ISolve {\n    public function solve(mention: str): str {\n'
        '        create frame: number;\n        bind frame, SEED,')     # not the quote: bbpe writes ` "$` as one token
FLAGS = {"off": {}, "first_ask": {"CB_FIRST_ASK": "1"}}


def family(raw: str) -> str:
    from seat_programs_0165 import family as f
    return f(raw or "")


def slotted_of(brain):
    """The served `SlotEmitter` behind the ask loop's emitter (a `ContextualEmitter`'s programs seat, a wrapper's inner)."""
    from cubbyllm.reasoning.slots import SlotEmitter
    e = brain.ask_loop.emitter
    for _ in range(6):
        if isinstance(e, SlotEmitter):
            return e
        e = getattr(e, "adapters", {}).get("programs") if hasattr(e, "adapters") else getattr(e, "inner", None)
    raise RuntimeError("no SlotEmitter behind the ask loop")


def install(slotted, log: list) -> None:
    """Way (i) on ``slotted``: a sum over a table without ``$N`` is asked again under ``HEAD``; ``log`` gets each emit."""
    from cubbyllm.reasoning.slots import SlotRefused
    first_emit = slotted.emit

    def emit(prompt, max_new_tokens=768, system=None, **kw):
        out, err = None, None
        try:
            out = first_emit(prompt, max_new_tokens=max_new_tokens, system=system, **kw)
        except SlotRefused as e:
            err = e
        last = dict(slotted.last)
        table, raw = last["table"], last["raw"]
        rec = {"prompt": prompt, "first": raw, "first_reason": last["verdict"].reason, "family": family(raw),
               "has_n": any(s.kind == "N" for s in table.spans), "e_spans": sum(s.kind == "E" for s in table.spans),
               "spans": [[s.id, s.text] for s in table.spans]}
        log.append(rec)
        if rec["family"] != "arithmetic" or rec["has_n"]:
            if err is not None:
                raise err
            return out
        kw.pop("allowed", None)                          # the trie (CB_EMIT_TRIE) is off in this probe
        raw2 = slotted.inner.emit(table.annotate(), max_new_tokens=max_new_tokens, prefix=HEAD)
        v2 = table.check(raw2)
        rec.update(reasked=True, second=raw2, second_reason=v2.reason, second_family=family(raw2))
        slotted.last = {"table": table, "verdict": v2, "raw": raw2}
        if not v2.ok:
            raise SlotRefused(v2.reason)
        return table.fill(raw2)

    slotted.emit = emit


def seed_bound(e: dict, q: dict) -> str:
    """What the re-asked program's seed names: ``the whole subject`` (its span is the bench row's subject),
    ``a fragment`` (another span), ``a word`` (a literal, no slot) or ``nothing``."""
    import re
    from cubbyllm.reasoning.planner import normalize
    m = re.search(r'bind frame, SEED, "([^"]*)"', e.get("second") or "")
    if not m:
        return "nothing"
    span = dict((sid, text) for sid, text in e["spans"]).get(m.group(1))
    if span is None:
        return "a word"
    return "the whole subject" if normalize(span) == normalize(q.get("subj") or "") else "a fragment"


def no_truth(q: dict, rec: dict) -> dict:
    """A bench row with no truth (``made``, ``rejected_alone``: the store holds no value under the name): a refusal is
    right, anything said is wrong, and certified when verified."""
    said = rec.get("answer") is not None
    return {"item": "no item", "answer": "wrong" if said else "refused", "certified_wrong": said and bool(rec.get("verified"))}


def bench_rows(texts: set) -> list:
    """Each question's first bench row (sets in name order), its id made unique and its set kept."""
    from cubbyllm.local_paths import expand
    got = {}
    for f in sorted(glob.glob(os.path.join(expand("$CUBBY_DATASETS"), "benches", "**", "set.jsonl"), recursive=True)):
        if "_draft" in f:
            continue
        where = "/".join(pathlib.Path(f).parts[-3:-1])
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("text") in texts and r["text"] not in got:
                got[r["text"]] = {**r, "id": f"{where}:{r['id']}", "set": where}
    return [got[t] for t in sorted(got)]


def score_rows(rows: list, reads: list) -> dict:
    """``reads`` scored against the bench rows: by flag, by kind (numbered / plain), by what way (i) did."""
    from loop_wrongs_0150_score import score_one
    from loop_wrongs_0150 import Store
    from slot_tables_0165 import kind
    qs, st, out = {r["id"]: r for r in rows}, Store(), {}
    for read in reads:
        flag = json.loads(pathlib.Path(read).with_suffix(".meta.json").read_text(encoding="utf-8")).get("probe_flag")
        emits = {}
        for line in open(pathlib.Path(read).with_suffix(".emits.jsonl"), encoding="utf-8"):
            e = json.loads(line)
            emits.setdefault(e["id"], []).append(e)
        c = collections.defaultdict(collections.Counter)
        for line in open(read, encoding="utf-8"):
            d = json.loads(line)
            q, es = qs[d["id"]], emits.get(d["id"], [])
            s = no_truth(q, d["rec"]) if q.get("truth") is None else score_one(q, d["rec"], st.names)
            way = "not reached" if not es else "re-asked" if any(e.get("reasked") for e in es) else "as before"
            two = [e.get("second_family") for e in es if e.get("reasked")]
            for k in (kind(q["text"]), "all"):
                b = c[k]
                b["n"] += 1
                b[f"way:{way}"] += 1
                b[f"{way}:item:{s['item']}"] += 1
                b[f"{way}:answer:{s.get('answer', s.get('value'))}"] += 1
                b["certified_wrong"] += bool(s.get("certified_wrong"))
                b["certified_wrong_on_another_item"] += bool(s.get("certified_wrong")) and s["item"] == "wrong"
                b["slot_in_reason"] += "unknown slot" in str(d["rec"].get("reason") or "")
                b[f"{way}:reason:{d['rec'].get('reason') or 'answered'}"] += 1
                if s.get("certified_wrong"):
                    b[f"certified_wrong:{q['cls']}:{way}"] += 1
                for f2 in two:
                    b[f"re-asked program:{f2}"] += 1
                if way == "re-asked":
                    b[f"re-asked:seed bound to {seed_bound(es[-1], q)}"] += 1
        out[flag] = {k: dict(sorted(v.items())) for k, v in c.items()}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions")
    ap.add_argument("--flag", choices=tuple(FLAGS))
    ap.add_argument("--out")
    ap.add_argument("--code")
    ap.add_argument("--read", nargs="*")
    ap.add_argument("--summary")
    a = ap.parse_args(argv)
    code = pathlib.Path(a.code).resolve() if a.code else ROOT
    sys.path[:0] = [str(code), str(code / "validation"), str(code / "validation" / "builders")]
    texts = set(json.load(open(a.questions, encoding="utf-8"))["by_question"]) if a.questions else set()
    if a.read:
        rows = bench_rows({json.loads(x)["text"] for r in a.read for x in open(r, encoding="utf-8")})
        rep = {"what": "order 0165 probe (c): way (i) on the 69 questions that ended in the slot, scored against the store",
               "questions": len(rows), "by_flag": score_rows(rows, a.read)}
        pathlib.Path(a.summary).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0
    os.environ["CB_0150_DRY"] = "1"                      # the read's own set check is 0150's pinned set: not this one
    for k in ("CB_FIRST_ASK", "CB_PLACE_SUBJECT", "CB_EMIT_TRIE"):
        os.environ.pop(k, None)
    os.environ.update(FLAGS[a.flag])
    rows = bench_rows(texts)
    set_path = pathlib.Path(a.out).with_suffix(".set.jsonl")
    set_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    import bench_loop_wrongs_0150 as B
    log, state = [], {"slotted": None}
    emits = open(pathlib.Path(a.out).with_suffix(".emits.jsonl"), "a", encoding="utf-8")

    def before(r, brain):
        if state["slotted"] is None:
            state["slotted"] = slotted_of(brain)
            install(state["slotted"], log)
        for e in log:                                    # the emits of the turn before this one
            emits.write(json.dumps({"id": state.get("id"), **e}, ensure_ascii=False) + "\n")
        log.clear()
        emits.flush()
        state["id"] = r["id"]
        return None

    import inspect
    named = {"holder": f"code-a: 0165 probe (c), way (i), {a.flag}"} \
        if "holder" in inspect.signature(B.run).parameters else {}   # a freeze from before 0164 has no holder
    B.run(str(set_path), a.out, "store", before_row=before, meta_extra={"probe_flag": a.flag, "order": "0165 (c)"},
          **named)
    for e in log:
        emits.write(json.dumps({"id": state.get("id"), **e}, ensure_ascii=False) + "\n")
    emits.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
