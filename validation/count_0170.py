"""validation/count_0170.py -- order 0170's item 0, from the logs only (no read, no card): every reply since 0158 that
is only the question's own names, by arm, wording, language and route; when 0162's ``unseen_03`` rows began to reply
so; and the route each such question took.

- **A bare reply:** the words shown for a row (``rec.reply``, else ``rec.answer``, as the board shows them) with the
  question's own names taken out are none: only punctuation, or nothing. The names are the set row's subject
  (``subj``) and every capitalised word of the question but its first, a possessive ``'s`` dropped, case folded.
  A row that shows nothing at all is not a bare reply (it says nothing; counted apart).
- **Certified or not:** a bare reply that is a certified answer (``rec.verified``) is the store's answer that happens
  to be a name in the question ("Gennep" for Wilhelm von Gennep's place of birth). It is counted apart, never as the
  problem: the order's made case keeps it.
- **The route:** ``talk`` when ``rec.kind`` is ``chat``, else ``ask``. For a bare talk reply, the reason
  ``BrainRoute.needs_facts`` gives for the question (no flags set) is recorded: where the code sent it to talk.
- **The arm:** from the read's flags: ``stage`` (0153's, 0154's or 0158's flags: ``CB_PLACE_SUBJECT``,
  ``CB_PLACE_RELATION``, ``CB_STATEMENT_TIME``), else ``served`` (0161's ``CB_EVENT_WORDINGS`` or ``CB_FIRST_ASK``),
  else ``plain`` (neither).
- **The wording:** the set row's ``wording`` template, else its ``wording_class`` or ``cls``, else the id's prefix.

    python validation/count_0170.py <reads folder> [<more folders>...] --out <count.json> [--since 2026-12-25]

A read named in two folders is counted once (the first folder's copy).

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import count_0169 as C  # noqa: E402  (its read list and set index)

__wiring__ = "STANDALONE"

WORD = re.compile(r"[^\W_]+(?:[’'-][^\W_]+)*", re.U)
POSS = re.compile(r"[’']s$")
STAGE = ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION", "CB_STATEMENT_TIME")
SERVED = ("CB_EVENT_WORDINGS", "CB_FIRST_ASK")
U03 = "unseen_03"


def _fold(w: str) -> str:
    return POSS.sub("", w).casefold()


def names(text: str, subj: str | None) -> set:
    """The question's own names: the subject's words and every capitalised word but the first."""
    out = {_fold(w) for w in WORD.findall(subj or "")}
    out |= {_fold(w) for i, w in enumerate(WORD.findall(text or "")) if i and w[:1].isupper()}
    return out


def bare(shown: str | None, text: str, subj: str | None) -> bool | None:
    """True: the shown words are only the question's names. None: nothing shown."""
    if not (shown or "").strip():
        return None
    held = names(text, subj)
    return not [w for w in WORD.findall(shown) if _fold(w) not in held]


def arm_of(flags: dict) -> str:
    if any(f in flags for f in STAGE):
        return "stage"
    return "served" if any(f in flags for f in SERVED) else "plain"


def wording_of(q: dict | None, rid: str) -> str:
    q = q or {}
    return q.get("wording") or q.get("wording_class") or q.get("cls") or re.sub(r"_\d+$", "", rid or "")


def lang_of(q: dict | None, text: str) -> str:
    if (q or {}).get("lang"):
        return q["lang"]
    from cubbyllm.speech.identity import guess_lang
    return guess_lang(text)


def route_reason(text: str) -> str:
    from cubbyllm.brain_route import BrainRoute
    return BrainRoute.needs_facts(object.__new__(BrainRoute), text, kept={})[1]


def all_reads(folders: list, since: str) -> list:
    seen, out = set(), []
    for fo in folders:
        for p in C.reads(fo, since):
            b = os.path.basename(p)
            if b not in seen:
                seen.add(b)
                out.append(p)
    return out


def meta_of(p: str) -> dict:
    m = p[:-6] + ".meta.json"
    return json.load(open(m, encoding="utf-8")) if os.path.exists(m) else {}


def count(folders: list, benches: str, since: str, keep: int = 20) -> dict:
    idx, rows, empty, by_read = C.set_rows(benches), [], collections.Counter(), []
    paths = sorted(all_reads(folders, since), key=lambda p: meta_of(p).get("started") or "")   # by when each was read
    for p in paths:
        meta, b = meta_of(p), os.path.basename(p)
        arm = arm_of({k: v for k, v in (meta.get("flags") or {}).items() if k.startswith("CB_")})
        u03 = [0, 0]                                     # 0162's unseen_03 rows: bare, all
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            rec, text, rid = d.get("rec") or {}, d.get("text") or "", d.get("id") or ""
            q = idx.get((rid, text))
            shown = rec.get("reply") or rec.get("answer")
            is_bare = bare(shown, text, (q or {}).get("subj") or d.get("subj"))
            u = rid.startswith(U03) and "place of birth" in text
            if u:
                u03[1] += 1
            if is_bare is None:
                empty[arm] += 1
                continue
            if not is_bare:
                continue
            u03[0] += u
            rows.append({"read": b, "commit": (meta.get("commit") or "")[:8], "arm": arm, "id": rid, "text": text,
                         "shown": shown, "route": "talk" if rec.get("kind") == "chat" else "ask",
                         "certified": bool(rec.get("verified")), "wording": wording_of(q, rid),
                         "lang": lang_of(q, text), "has_truth": bool((q or {}).get("truth"))})
        if u03[1]:
            by_read.append({"read": b, "arm": arm, "commit": (meta.get("commit") or "")[:8],
                            "dirty_code": [f for f in meta.get("dirty_files") or [] if not f.startswith("??")],
                            "started": meta.get("started"), "unseen_03 bare": u03[0], "unseen_03 rows": u03[1]})
    reasons = {}
    for r in rows:
        if r["route"] == "talk" and not r["certified"]:
            r["routed"] = reasons.setdefault(r["text"], route_reason(r["text"]))
    problem = [r for r in rows if not r["certified"]]
    tally = lambda rs, *ks: dict(collections.Counter(" | ".join(str(r[k]) for k in ks) for r in rs).most_common())
    return {
        "reads": len(paths), "folders": len(folders), "since": since,
        "bare replies, not certified": len(problem),
        "by arm": tally(problem, "arm"), "by route": tally(problem, "route"), "by language": tally(problem, "lang"),
        "by wording": tally(problem, "wording", "lang", "route"), "by read": tally(problem, "read"),
        "the route's reason (talk)": tally([r for r in problem if r["route"] == "talk"], "routed"),
        "distinct questions": len({r["text"] for r in problem}),
        "of them, the set holds a truth": len({r["text"] for r in problem if r["has_truth"]}),
        "certified answers that are a name in the question (kept, not the problem)": len(rows) - len(problem),
        "certified, by wording": tally([r for r in rows if r["certified"]], "wording", "lang"),
        "rows whose record holds neither reply nor answer (not bare)": dict(empty),
        "0162 unseen_03, read by read": sorted(by_read, key=lambda r: r["started"] or ""),
        "rows": (first(problem) + first([r for r in rows if r["certified"]]))[:keep],   # each question once, first read
    }


def first(rows: list) -> list:
    """Each question once, as its first read (by the read's start) said it."""
    out, seen = [], set()
    for r in rows:
        if r["text"] not in seen:
            seen.add(r["text"])
            out.append(r)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("reads", nargs="+", help="the reads' folders (validation/logs of each checkout)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="2026-12-25", help="the first read's date (0158's reads: 2026-12-25)")
    ap.add_argument("--benches", default=None, help="default: $CUBBY_DATASETS/benches")
    ap.add_argument("--keep", type=int, default=20, help="rows kept in the log")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    out = count(a.reads, a.benches or os.path.join(value("CUBBY_DATASETS"), "benches"), a.since, a.keep)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "0162 unseen_03, read by read", "by read")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
