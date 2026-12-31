"""Order 0191's shards, the documents (2 of 2): six sources as (key, text), the screens' drops applied (see the first
module for `n`). The drops come from the screens' own functions (`screens_0191_b`, `_c`, `_d`).

- **helpsteer3**: "User: <the user turns>\\nAssistant: <the preferred answer, or the annotator's edit>" (ruling 5);
  ties out; screen 4's rows out; an answer naming another model or its maker out (0109's rule, `shard_0109.OTHERS`).
- **chatbot_arena_users**: the people's turns of one conversation, "User: <turn>" lines; screens 4 and 5 out.
- **conversations_svc**: one conversation's user messages (its sentence rows joined), "User: <message>" lines;
  screen 5's rows out. Nick's turns only: the assistant's are model-written.
- **emdat** (`public_emdat_incl_hist`): one record as "field: value" lines, its bookkeeping (Admin Units, Entry
  Date, Last Update) left out; screen 8's out. Nick's licence: built here, never uploaded until he answers.
- **history_events** (epub_pdf_consolidated, Cowork 03:14): screen 6's out (2026, a scored shock's window, 1i's
  held units); then a record whose book is in the mix (screen 7) as title, date, entities and category lines, and
  every other record with its `source_text` too. No model's field, and no book name (sources are internal).
- **nyt_headlines**: one day: "<date>: <headline>. <abstract>" lines; screen 6's out (the held units too).

Wired: STANDALONE (`shard_0191.py`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "validation", ROOT / "validation" / "builders"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import screens_0191_b as B  # noqa: E402
import screens_0191_c as C  # noqa: E402
import screens_0191_d as D  # noqa: E402
from inventory_0191 import SPEAKER, text_of  # noqa: E402
from shard_0191_docs import _n  # noqa: E402
from shard_0109 import OTHERS  # noqa: E402

__wiring__ = "STANDALONE"

_HELD, _WIN = [], []


def _held():
    if not _HELD:
        _HELD.append(B.held_runs()[0])
    return _HELD[0]


def _win():
    if not _WIN:
        _, scored, places = D.shocks()
        _WIN.append((D.windows(scored, places), {s.src for s in scored if s.kind in ("storm", "flood", "drought")}))
    return _WIN[0]


def helpsteer3(n: dict):
    _n(n, "User: <user turns>\\nAssistant: <preferred answer or the edit>")
    held, sl = _held(), B.slice_out()
    rows = list(B.hs3_rows())
    drop = {rid for rid, prompt, _ in rows if rid in sl or B.hit(prompt, held)}
    n["drops"]["4"] = drop
    for rid, prompt, ans in rows:
        n["rows_in"] += 1
        if rid in drop:
            n["out"]["screen 4: a bench's 8 words, or 0105's slice and never-lists"] += 1
        elif ans is None:
            n["out"]["ruling 5: a tie, no preferred answer"] += 1
        elif OTHERS.search(ans):
            n["out"]["the answer names another model or its maker (0109's rule)"] += 1
        else:
            yield rid, f"User: {prompt.strip()}\nAssistant: {ans.strip()}"


def arena(n: dict):
    _n(n, "'User: <turn>' lines, the people's turns only")
    held = _held()
    recs = [json.loads(x) for x in open(B.ARENA, encoding="utf-8") if x.strip()]
    hit8 = {i for i, r in enumerate(recs) if B.hit(text_of(r, ["text@user"]), held)}
    pii, _ = C.arena_pii()
    n["drops"]["4"], n["drops"]["5"] = hit8, pii
    for i, r in enumerate(recs):
        n["rows_in"] += 1
        if i in hit8:
            n["out"]["screen 4: a bench's 8 words"] += 1
            continue
        if i in pii:
            n["out"]["screen 5: a person's detail"] += 1
            continue
        parts = SPEAKER.split(str(r.get("text", "")))
        turns = [parts[k + 1].strip() for k in range(1, len(parts) - 1, 2) if parts[k] == "user"]
        if any(turns):
            yield i, "\n".join(f"User: {t}" for t in turns if t)


def svc(n: dict):
    _n(n, "one conversation's user messages, 'User: <message>' lines")
    pii, _ = C.svc_pii()
    n["drops"]["5"] = pii
    convs = {}
    for line in open(C.SVC, encoding="utf-8"):
        r = json.loads(line) if line.strip() else {}
        if r.get("role") != "user":
            continue
        n["rows_in"] += 1
        if r["id"] in pii:
            n["out"]["screen 5: a person's detail"] += 1
            continue
        conv, m, s = r["id"].rsplit("_", 2)
        convs.setdefault(conv, {}).setdefault(int(m[1:]), []).append((int(s[1:]), r["text"].strip()))
    for conv, msgs in convs.items():
        lines = [" ".join(t for _, t in sorted(msgs[m])) for m in sorted(msgs)]
        yield conv, "\n".join(f"User: {x}" for x in lines if x)


SKIP = {"Admin Units", "Entry Date", "Last Update"}


def emdat(n: dict):
    from xlsx_rows import rows
    _n(n, "'<field>: <value>' lines, the bookkeeping fields left out")
    n["not_for_upload"] = "EM-DAT is Nick's personal licence: not uploaded until he answers (Cowork, 03:14)"
    _, ids = _win()
    for r in rows(D.expand(D.EMDAT)):
        n["rows_in"] += 1
        why = D.emdat_reason(r, ids)
        if why:
            n["out"][f"screen 8: {why}"] += 1
            continue
        yield r["DisNo."], "\n".join(f"{k}: {v}" for k, v in r.items() if k not in SKIP and v not in (None, ""))


def _date(r: dict) -> str:
    c = r.get("cleaned_dates") or []
    if c:
        return ", ".join(map(str, c))
    y0, y1 = D._yr(r.get("earliest_date_year")), D._yr(r.get("latest_date_year"))
    if y0:
        return str(y0) if y1 in (0, y0) else f"{y0} to {y1}"
    d = str(r.get("dates") or "").strip()
    return "" if d in ("", "[]") else d


def history(n: dict):
    _n(n, "'<title>\\nDate: ..\\nEntities: ..\\nCategory: ..', and the source text when its book is not in the mix")
    win, _ = _win()
    recs = D.epub_records()
    rep, _ = D.epub_repeats(recs)
    for k, r in enumerate(recs):
        n["rows_in"] += 1
        why = D.epub_reason(r, win)
        if why:
            n["out"][f"screen 6: {why}"] += 1
            continue
        lines = [str(r.get("title") or "").strip()]
        for label, v in (("Date", _date(r)), ("Entities", r.get("entities")), ("Category", r.get("category"))):
            v = str(v or "").strip()
            if v and v != "[]":
                lines.append(f"{label}: {v}")
        if k in rep:
            n.setdefault("kept_as", {}).setdefault("without source_text (screen 7: its book is in the mix)", 0)
            n["kept_as"]["without source_text (screen 7: its book is in the mix)"] += 1
        elif str(r.get("source_text") or "").strip():
            lines.append(str(r["source_text"]).strip())
        text = "\n".join(x for x in lines if x)
        if text:
            yield k, text


def _days(month: list):
    by = {}
    for d, line in month:
        by.setdefault(d, []).append(line)
    for d in sorted(by):
        yield d, "\n".join(by[d])


def nyt(n: dict):
    _n(n, "one day: '<date>: <headline>. <abstract>' lines")
    win, _ = _win()
    ym, month = None, []
    for date, head, abstract in D.nyt_records():
        n["rows_in"] += 1
        head, abstract = head.strip(), abstract.strip()
        if not (head or abstract):
            n["out"]["no headline and no abstract"] += 1
            continue
        why = D.nyt_reason(date, " ".join(filter(None, [head, abstract])), win)
        if why:
            n["out"][f"screen 6: {why}"] += 1
            continue
        d = date[:10]
        if d[:7] != ym and month:
            yield from _days(month)
            month = []
        ym = d[:7]
        sep = "" if head[-1:] in ".?!" else "."
        month.append((d, f"{d}: {head}{sep} {abstract}".rstrip() if head else f"{d}: {abstract}"))
    yield from _days(month)


DOCS = {"helpsteer3": helpsteer3, "chatbot_arena_users": arena, "conversations_svc": svc, "emdat": emdat,
        "history_events": history, "nyt_headlines": nyt}
