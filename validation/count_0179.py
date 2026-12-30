"""validation/count_0179.py -- order 0179's item 0: every committed reply since 0158 that went through
`ask_words.grounded_prose`, checked as it is (a token held when it occurs anywhere in the joined facts) and as it would
be with whole-word holding, and every reply whose verdict changes (no read, no card; git only).

- **The reads:** `count_0177.reads` (each ``validation/logs/*.jsonl`` of an order 0158 or later in any ``--ref``, with
  its meta from the same ref; vaults, histories and boot files are never committed and never read).
- **Which replies went through it:** a talk row (kind ``chat``, the benches' form or the doors') of a read with
  ``CB_CUBBY_RECORD=1``: `cubby_record.chat_check` ran on it. The ask loop's other callers are counted apart, by what
  the rows show of them: a profile's paraphrase (reason ``profile``), the web report (``CB_WEB_REPORT=1``) and the
  monologue (``CB_MONOLOGUE=1``).
- **The read's flags:** the preset's (``meta["preset"]["env"]``, where the served ``CB_CUBBY_RECORD=1`` sits), then
  ``flags``, then ``env``.
- **Each reply's own facts:** the record at the read's commit (``git show <commit>:cubbyllm/speech/cubby_record.json``),
  the user's turn, and the last four talk exchanges of its conversation (the served ``--chat-history 4``); the read's
  check flags set as the read had them. An opinion's looked-up facts (0079) are not in the reads: a reply that leaned
  on them is counted as it stands.
- **Whole-word holding** (`whole`, written for this count, not the build): a number is held when its `_num_key` is one
  of the facts' number tokens or a whole date word; a capitalised word when it is a whole token of the facts, the
  entity or the date words, case aside; the reply's possessive rule kept; `category_claims` unchanged.
- **The second count** (Cowork, 2026-12-28 18:52; both rules written after the first count's rows were seen): the
  possessive stripped on both sides, and a leading elided article (d', l', j', m', n', s', t', c', qu', jusqu', lorsqu',
  puisqu') dropped on both sides. ``between the counts`` lists every reply whose verdict differs from the first count.
- **A changed verdict:** `chat_check` passes the reply as it is and refuses it with whole-word holding. Each is listed:
  the token, its class, the line that held it inside a longer word, and the reply.

    python validation/count_0179.py --ref <ref> [...] --out <json>

Wired: STANDALONE (validation; reads git only).
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import functools
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import count_0177 as C  # noqa: E402

__wiring__ = "STANDALONE"

CHECK_FLAGS = ("CB_CUBBY_RECORD", "CB_FACT_KINDS", "CB_CHAT_ABILITIES", "CB_OPENER_VIEW", "CB_ASK_SELF")
WINDOW = 4
_STRIP = "'’-.,:"
_ELIDED = re.compile(r"^(?:d|l|j|m|n|s|t|c|qu|jusqu|lorsqu|puisqu)['’]", re.I)   # Cowork 18:52: dropped, both sides


def _norm(tok: str) -> str:
    low = tok.lower().strip(_STRIP)
    return low[:-2] if low.endswith(("'s", "’s")) else low


def whole(text: str, facts: list, entity: str, elide: bool = False) -> tuple:
    """`grounded_prose` with whole-word holding (this count's reading of the order, not the build). ``elide`` (the second
    count, Cowork 18:52): a leading elided article is dropped before the test on both sides, so "d'Igor" holds "Igor"
    and a reply's "d'Ivan" is tested as "Ivan", a capitalised word."""
    from cubbyllm.reasoning.ask_words import _SMALL, _TOKEN, _num_key, category_claims, date_words
    dates = date_words(facts)
    hay = " ".join(facts + [entity] + dates).lower()
    toks = _TOKEN.findall(" ".join(facts + [entity] + dates))
    words = {_norm(t) for t in toks} | ({_norm(_ELIDED.sub("", t)) for t in toks} if elide else set())   # possessive, both sides
    nums = {_num_key(t) for t in _TOKEN.findall(" ".join(facts + [entity])) if t[:1].isdigit()}
    bad = []
    for tok in _TOKEN.findall(text):
        core = _ELIDED.sub("", tok) if elide else tok
        low = _norm(core)
        if not low or low in _SMALL:
            continue
        is_name, is_num = tok[0].isupper() or core[:1].isupper(), tok[0].isdigit()
        if is_num and (_num_key(low) in nums or low in {d.lower() for d in dates}):
            continue
        if is_name and low in words:
            continue
        if is_name or is_num:
            bad.append(tok.strip(_STRIP))
    bad += [c for c in category_claims(text) if c not in hay]
    return (not bad), bad


def kind_of(tok: str, lines: list) -> tuple:
    """(class, the line that held it) for a token held only inside a longer word."""
    from cubbyllm.reasoning.ask_words import _TOKEN
    if _ELIDED.match(tok):
        return "a name after an elision, tested now (the check never tested it)", "", ""
    low = _norm(tok)
    for line in lines:
        if low in line.lower():
            near = [t for t in _TOKEN.findall(line) if low in t.lower()]
            t = near[0].lower().strip(_STRIP) if near else ""
            if tok[:1].isdigit():
                return "a number held only inside a longer number", line, t
            if _ELIDED.sub("", t) == low:
                return "a name held in another form: a French elision (d'Igor)", line, t
            if t in (low + "s", low + "es"):
                return "a name held in another form: a plural", line, t
            if len(low) == 1:
                return "a single capital letter (an initial) held inside a word", line, t
            return "a name held only inside a longer word", line, t
    return "held by no line (a date word or the entity)", "", ""


@contextlib.contextmanager
def setting(env: dict, record: dict | None, rule):
    import os
    from cubbyllm.reasoning import ask_words as W
    from cubbyllm.speech import cubby_record as R
    old_env = {k: os.environ.get(k) for k in CHECK_FLAGS}
    old_load, old_rule = R.load, W.grounded_prose
    try:
        for k in CHECK_FLAGS:
            os.environ.pop(k, None)
            if env.get(k) == "1":
                os.environ[k] = "1"
        if record is not None:
            R.load = lambda: json.loads(json.dumps(record))
        W.grounded_prose = rule
        yield R
    finally:
        R.load, W.grounded_prose = old_load, old_rule
        for k, v in old_env.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v


def record_at(commit: str | None, cache: dict) -> dict | None:
    if not commit:
        return None
    if commit not in cache:
        try:
            cache[commit] = json.loads(C._git("show", f"{commit}:cubbyllm/speech/cubby_record.json").decode("utf-8"))
        except Exception:                                        # noqa: BLE001 -- a commit not in this clone
            cache[commit] = None
    return cache[commit]


def talk_rows(lines: list) -> list:
    """(conversation, turn, reply, said_from) of each talk row, in the read's order."""
    out = []
    for x in lines:
        try:
            r = json.loads(x)
        except ValueError:
            continue
        if isinstance(r.get("rec"), dict):
            if r["rec"].get("kind") == "chat":
                out.append(("bench", r.get("text") or "", r["rec"].get("reply") or "", None))
        elif r.get("kind") == "chat" and (r.get("said") or r.get("reply")):
            out.append((r.get("door") or "door", r.get("text") or "", r.get("said") or r.get("reply") or "", r.get("said_from")))
    return out


def count(refs: list) -> dict:
    from cubbyllm.reasoning.ask_words import grounded_prose
    from score_0171 import unsure_lines
    unsure = set(unsure_lines())
    reads, cache = C.reads(refs), {}
    n = collections.Counter()
    other = collections.Counter()
    changed, drift, profiles, between = [], [], [], []
    for path, (blob, ref, mblob) in sorted(reads.items()):
        meta = json.loads(C._git("cat-file", "-p", mblob).decode("utf-8")) if mblob else {}
        env = {**((meta.get("preset") or {}).get("env") or {}), **(meta.get("flags") or {}), **(meta.get("env") or {})}
        for k in ("CB_WEB_REPORT", "CB_MONOLOGUE"):
            if env.get(k) == "1":
                other[f"reads with {k}=1"] += 1
        lines = C._git("cat-file", "-p", blob).decode("utf-8").splitlines()
        for x in lines:
            if '"reason": "profile"' in x:
                other["ask rows with reason profile"] += 1
                r = json.loads(x)
                profiles.append({"read": path.rsplit("/", 1)[-1], "text": r.get("text"), "answer": (r.get("rec") or {}).get("answer"),
                                 "reply": (r.get("rec") or {}).get("reply"), "verified": (r.get("rec") or {}).get("verified")})
        rows = talk_rows(lines)
        if not rows:
            continue
        n["reads with talk rows"] += 1
        if env.get("CB_CUBBY_RECORD") != "1":
            n["talk rows, chat_check off in the read"] += len(rows)
            continue
        record = record_at(meta.get("commit"), cache)
        hist: dict = collections.defaultdict(list)
        for conv, turn, reply, said_from in rows:
            ctx = [s for u, r in hist[conv][-WINDOW:] for s in (u, r) if s]
            hist[conv].append((turn, reply))
            n["talk rows checked"] += 1
            fixed = reply in unsure
            with setting(env, record, grounded_prose) as R:
                ok_old, why_old = R.chat_check(reply, turn, ctx)
                facts = R.lines() + [turn] + ctx
            if not ok_old:
                n["refused by chat_check as it is now (not spoken by it: drift, or a fixed line)"] += 1
                drift.append({"read": path.rsplit("/", 1)[-1], "reply": reply[:160], "why": why_old, "fixed": fixed})
                continue
            with setting(env, record, whole) as R:
                ok_first, why_first = R.chat_check(reply, turn, ctx)
            with setting(env, record, functools.partial(whole, elide=True)) as R:
                ok_new, why_new = R.chat_check(reply, turn, ctx)
            if ok_first != ok_new:
                between.append({"read": path.rsplit("/", 1)[-1], "turn": turn, "reply": reply,
                                "first count": "held" if ok_first else "refused", "second count": "held" if ok_new else "refused",
                                "why first": why_first, "why second": why_new})
            if ok_new:
                n["passed both ways"] += 1
                continue
            from cubbyllm.reasoning.opener_view import opener_view
            _, bad = whole(opener_view(reply), facts, "Cubby", elide=True)
            for tok in bad:
                cls, line, held_in = kind_of(tok, facts)
                changed.append({"read": path.rsplit("/", 1)[-1], "ref": ref, "commit": (meta.get("commit") or "")[:8],
                                "turn": turn, "reply": reply, "token": tok, "class": cls, "held inside": held_in,
                                "the line": line[:200], "fixed line": fixed, "said_from": said_from, "why now": why_new})
    distinct = {(c["token"], c["reply"]) for c in changed}
    by = collections.Counter(c["class"] for c in changed)
    by_distinct = collections.Counter(cls for _, _, cls in {(c["token"], c["reply"], c["class"]) for c in changed})
    return {"order": "0179", "item": 0, "refs": refs, "reads": len(reads), "counts": dict(n), "other callers": dict(other),
            "changed rows": len(changed), "changed, distinct (token, reply)": len(distinct),
            "by class (rows)": dict(by), "by class (distinct)": dict(by_distinct),
            "between the counts (rows)": len(between), "between the counts (distinct replies)": len({b["reply"] for b in between}),
            "changed": changed, "between the counts": between, "drift": drift[:200], "drift rows": len(drift), "profile rows": profiles}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out = count(a.ref)
    pathlib.Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("changed", "drift", "profile rows", "between the counts")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
