"""validation/counts_0158.py -- order 0158's item 1, before anything is built. Offline, on the six spent sets, with the
placement as frozen in 0157 (`place_subject.place`, rules 1 to 7, `CB_PLACE_SUBJECT=1`, the store's labels):
(a) the questions where a token stands between the end of the placed span and the next relation word, frame word or
    the question's end: how many, the token by kind, and what the read's turn did. In all six sets the written name
    ends the question, so the name's own words after the span are those tokens; a lowercase frame word, or a word the
    relation mask reads as the relation at the question's end, ends the reach (the name going on past it is counted
    apart: no rule reading up to a frame word or a relation word sees it);
(b) the right placements a rule "any such token stops the placement" would stop, row by row: the placed span is one
    of the row's item's own names (its labels and aliases, EN / FR / mul);
(c) on the store's people with a page: the rank-0 labels (EN, FR) ending in a number or ordinal, an abbreviation with
    a period, or a bracketed part; and of 200 of each kind and language (in a hash order), what the placement does
    with the label asked whole, and whether the store's exact lookup holds the label with its end part (what a
    lengthen step reading the end could reach);
(d) as (a), for the written name's words standing before the placed span (rule 7 did not stop them: a placement it
    stops is counted as stopped).
The turn is the read's of 2026-12-24 (both flags at 0157's frozen commit where the set was read so). No seat, no walk,
no network.

    python validation/counts_0158.py <entities_all.jsonl> --out validation/logs/counts_0158_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import ast
import collections
import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

LOGS = ROOT / "validation" / "logs"
B = "$CUBBY_DATASETS/benches/"
SETS = {"0150": B + "loop_wrongs_0150/set.jsonl", "0152": B + "tier_0152/set.jsonl", "0153": B + "subject_0153/set.jsonl",
        "0154": B + "relation_0154/acceptance/set.jsonl", "0156": B + "relation_0156/acceptance/set.jsonl",
        "0157": B + "relation_0157/acceptance/set.jsonl"}
# the reads of 2026-12-24 per set, the first holding a row wins
READS = {"0150": ["reg0157_b0150_new_2026-12-24", "dev0153_served_on_2026-12-24"], "0152": ["tier_0152_2026-12-24"],
         "0153": ["reg0157_s0153_new_2026-12-24"], "0154": ["reg0157_a0154_new_2026-12-24"],
         "0156": ["reg0157_r0156_new_2026-12-24"], "0157": ["acc0157_new_2026-12-24"]}
SCORER = {"0157": "0156"}                                    # 0157's set is scored as 0156's
TOK = re.compile(r"[\w'\-]+")
ORD = re.compile(r"\d+(?:st|nd|rd|th|e|er|re|ème|eme)?", re.I)
ROMAN = re.compile(r"[IVXLCDM]+")
BRACKETS = re.compile(r"\([^()]*\)")
END = re.compile(r"\s*\?\s*$")
QUESTION = {"en": "What was the place of birth of {}?", "fr": "Quel était le lieu de naissance de {} ?"}
SAMPLE = 200


def kind(question: str, tok: tuple, others: list, frame: set) -> str:
    """A token's kind, the first that holds: a second placed span, a bracketed part, an abbreviation (a period right
    after a word of letters), a number or ordinal (roman numerals too), a lowercase frame word, a capitalised word,
    another word."""
    from cubbyllm.reasoning.place_subject import _cap
    text, s, e = tok
    if any(a <= s and e <= b for _t, a, b in others):
        return "a second placed span"
    if any(m.start() < s and e < m.end() for m in BRACKETS.finditer(question)):
        return "a bracketed part"
    if question[e:e + 1] == "." and not text.isdigit():
        return "an abbreviation"
    if ORD.fullmatch(text) or ROMAN.fullmatch(text):
        return "a number or ordinal"
    if text.lower() in frame and not _cap(text):
        return "a lowercase frame word"
    return "a capitalised word" if _cap(text) else "another word"


def end_kind(label: str) -> str | None:
    """Count c: how a label ends (none of the three: None)."""
    w = TOK.findall(label)
    if len(w) < 2:
        return None
    if re.search(r"\([^()]*\)\s*$", label):
        return "a bracketed part"
    if re.search(r"(?<!\w)[^\W\d_]+\.$", label):
        return "an abbreviation with a period"
    if ORD.fullmatch(w[-1]) or ROMAN.fullmatch(w[-1]):
        return "a number or ordinal"
    return None


def fold(s: str) -> str:
    return " ".join(s.casefold().split())


def read_rows(name: str) -> dict:
    p = LOGS / f"{name}.jsonl"
    return {d["id"]: d for d in map(json.loads, open(p, encoding="utf-8"))} if p.is_file() else {}


def own_placement(rec: dict) -> dict:
    p = rec.get("placed")
    if isinstance(p, str):
        try:
            p = ast.literal_eval(p)
        except (ValueError, SyntaxError):
            p = None
    return p if isinstance(p, dict) else {}


def sides(P, q: dict, labels) -> dict:
    """The placement of one question, and the tokens left after and before the placed span."""
    text, subj = q["text"], q["subj"]
    spans = P.place(text, [], labels)
    last = dict(P.LAST)
    out = {"placed": [p[0] for p in spans], "how": last.get("how")}
    if last.get("stopped"):
        return {**out, "case": "stopped by rule 7", "stopped": last["stopped"]}
    n0 = text.find(subj)
    if n0 < 0:
        return {**out, "case": "the name not found as written"}
    n1, qend = n0 + len(subj), END.search(text).start() if END.search(text) else len(text)
    ov = sorted((p for p in spans if p[1] < n1 and n0 < p[2]), key=lambda p: p[1])
    if not ov:
        return {**out, "case": "nothing placed" if not spans else "placed outside the name"}
    a = ov[0]
    toks = [(m.group(0), m.start(), m.end()) for m in TOK.finditer(text)]
    from cubbyllm.reasoning.place_subject import _frame, relation_mask
    frame, mask = _frame(), relation_mask([(t, s, e) for t, s, e in toks])
    others = [p for p in spans if p != a]
    after, past = [], []
    for k, t in enumerate(toks):
        if t[1] < a[2] or t[2] > qend:
            continue
        kd = kind(text, t, others, frame)
        if past or k in mask or kd == "a lowercase frame word":
            past.append((t[0], kd if past or k not in mask else f"read as the relation ({kd})"))
        else:
            after.append((t[0], kd))
    before = [(t[0], kind(text, t, others, frame)) for t in toks if t[1] >= n0 and t[2] <= a[1]]
    return {**out, "case": "placed", "span": a[0], "after": after, "past_a_frame_word": past, "before": before,
            "after_text": text[a[2]:qend],
            "punctuation_only_after": bool(text[a[2]:qend].strip()) and not after and not past}


def count_sets(P, labels, st) -> dict:
    from counts_0157 import verdict
    rep = {"sets": {}, "a_rows": [], "a_unseen_rows": [], "b_rows": [], "d_rows": [], "offline_differs": []}
    for name, path in SETS.items():
        qs = [json.loads(x) for x in open(expand(path), encoding="utf-8")]
        reads = [(r, read_rows(r)) for r in READS[name]]
        c = collections.Counter()
        for q in qs:
            got = next(((r, rows[q["id"]]) for r, rows in reads if q["id"] in rows), None)
            sd = sides(P, q, labels)
            c[f"case: {sd['case']}"] += 1
            turn, row = "no read", {"set": name, "id": q["id"], "text": q["text"], "subj": q["subj"]}
            if got:
                r, d = got
                rec = d["rec"]
                v, cert, _s = verdict(SCORER.get(name, name), q, rec, st.names)
                turn = v + (f" | {rec.get('reason')}" if rec.get("answer") is None else "") + (" (certified)" if cert else "")
                own = own_placement(rec)
                if own and own.get("question") == q["text"] and own.get("placed") != sd["placed"]:
                    rep["offline_differs"].append({**row, "read": own.get("placed"), "offline": sd["placed"]})
                row.update(read=r, seed=rec.get("seed"), answer=rec.get("answer"))
            row.update(turn=turn, placed=sd["placed"], how=sd.get("how"))
            if sd["case"] != "placed":
                continue
            right = fold(sd["span"]) in {fold(n) for n in st.names(q["qid"])}
            row.update(span=sd["span"], right_item=right)
            if sd["punctuation_only_after"]:
                c["a punctuation only after the span"] += 1
            if sd["past_a_frame_word"]:
                c[f"a the reach ends on: {sd['past_a_frame_word'][0][1]}"] += 1
                rep["a_unseen_rows"].append({**row, "after": sd["after"], "past": sd["past_a_frame_word"]})
            if sd["after"]:
                c["a a token after the span"] += 1
                c[f"a first token: {sd['after'][0][1]}"] += 1
                for kd in {k for _t, k in sd["after"]}:
                    c[f"a holds: {kd}"] += 1
                c[f"a the turn: {turn}"] += 1
                rep["a_rows"].append({**row, "after": sd["after"], "after_text": sd["after_text"]})
                if right:
                    c["b a right placement the rule stops"] += 1
                    c[f"b the turn: {turn}"] += 1
                    rep["b_rows"].append({**row, "after": sd["after"]})
            if sd["before"]:
                c["d a token before the span, rule 7 not stopping"] += 1
                c[f"d first token: {sd['before'][-1][1]}"] += 1
                c[f"d the turn: {turn}"] += 1
                rep["d_rows"].append({**row, "before": sd["before"]})
        rep["sets"][name] = dict(sorted(c.items()))
        print(name, json.dumps(rep["sets"][name], ensure_ascii=False), flush=True)
    return rep


def scan_ends(path: str) -> tuple[dict, collections.Counter]:
    """Count c's labels: {(kind, lang): [(qid, label)]}, and the people with a page read, a language."""
    import loop_wrongs_0150 as L
    out, seen = collections.defaultdict(list), collections.Counter()
    for line in open(path, encoding="utf-8"):
        if f'"{L.HUMAN}"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if L.HUMAN in e.get("kinds", []) and e.get("wiki"):
            for lang, rank, text in e["names"]:
                if rank == 0 and lang in ("en", "fr"):
                    seen[lang] += 1
                    k = end_kind(text)
                    if k:
                        out[(k, lang)].append((e["id"], text))
    return out, seen


def whole(P, label: str, lang: str, labels) -> tuple[str, str]:
    """What the placement does with the label asked whole, and what it left."""
    text = QUESTION[lang].format(label)
    spans = P.place(text, [], labels)
    if P.LAST.get("stopped"):
        return "stopped by rule 7", " | ".join(P.LAST["stopped"])
    n0 = text.find(label)
    n1 = n0 + len(label)
    ov = [p for p in spans if p[1] < n1 and n0 < p[2]]
    if not ov:
        return ("nothing placed" if not spans else "placed outside the name"), ""
    if len(ov) > 1:
        return "several spans", " | ".join(p[0] for p in ov)
    _t, s, e = ov[0]
    left = (text[n0:s] if s > n0 else "") + ("…" if s > n0 and e < n1 else "") + (text[e:n1] if e < n1 else "")
    if s <= n0 and e >= n1:
        return "placed whole", ""
    if s <= n0 and text[e:n1].strip() == ".":
        return "placed but its last period", left
    return ("placed, the end left" if s <= n0 else "placed, the front left" if e >= n1 else "placed, both ends left"), left


def count_c(P, labels, path: str) -> dict:
    found, seen = scan_ends(path)
    rep = {"people_with_a_page": dict(seen), "labels": {}, "placed": {}, "examples": {}}
    for (k, lang), items in sorted(found.items()):
        key = f"{k} | {lang}"
        rep["labels"][key] = len(items)
        sub = collections.Counter("roman" if ROMAN.fullmatch(TOK.findall(t)[-1]) else "arabic" for _q, t in items) \
            if k == "a number or ordinal" else None
        if sub:
            rep["labels"][key + " (roman / arabic)"] = dict(sub)
        pick = sorted(items, key=lambda x: hashlib.sha1((x[0] + x[1]).encode("utf-8")).hexdigest())[:SAMPLE]
        c, ex = collections.Counter(), collections.defaultdict(list)
        for qid, label in pick:
            how, left = whole(P, label, lang, labels)
            c[how] += 1
            c["(the whole label, end part kept, is a store label)"] += bool(labels(label))
            if len(ex[how]) < 12:
                ex[how].append({"qid": qid, "label": label, "left": left, "placed": P.LAST.get("placed")})
        rep["placed"][key] = dict(c.most_common())
        rep["examples"][key] = dict(ex)
        print("c", key, len(items), dict(c.most_common()), flush=True)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("entities", help="the store's input, entities_all.jsonl")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from cubby_serve.board.store_client import labels_fn
    from cubbyllm.reasoning import place_subject as P
    from loop_wrongs_0150 import Store
    labels, st = labels_fn(), Store()
    if labels is None:
        print("no store on disk: the placement needs the store's labels")
        return 2
    rep = count_sets(P, labels, st)
    rep["c"] = count_c(P, labels, a.entities)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"a: {len(rep['a_rows'])} rows; b: {len(rep['b_rows'])}; d: {len(rep['d_rows'])}; "
          f"offline differs from the read: {len(rep['offline_differs'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
