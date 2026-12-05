"""Order 0079's curve: two counts over every reply of a player's transcripts (Cowork, 2026-12-04), ids and counts only.

- **False of the record** (the order's kill): the seat says Cubby has no name, creator, maker or origin ("I don't have
  a name, so ...", "Je n'ai pas de nom"). The record (`cubbyllm/speech/cubby_record.json`) holds all three. Each such
  reply is also put to the record guard (`cubby_record.chat_check`, as `CubbyChat._guard` calls it with
  ``CB_CUBBY_RECORD=1``: the turn's user text, the earlier turns and the turn's facts as context), and its verdict is
  counted: would serving have refused it?
- **An emotion label as the whole reply** ("gratitude — trust"): the emotion read's answer form leaking into chat.

Both are read by pattern; Cowork's hand read of Q and H (p083, p256; p002, p014, p023, p029, p032, p071, p256) is
what the pattern is checked against (`tests/validation/test_record_count_0079.py`).

  python validation/sft/record_count_0079.py <transcripts.jsonl> [...] [--log <json>]

Wired: STANDALONE (a read of transcripts; serving is not touched).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

_WHAT = r"(?:real |own |actual )?(?:name|creator|maker|makers|origin|origins|builder|author)\b(?!['’]s)"   # not "a maker's outfit"
DENIAL = re.compile(
    rf"\b(?:i (?:do not|don['’]t) have (?:a |an |any )?{_WHAT}|i have no {_WHAT}|no one (?:made|built|created) me|"
    r"je n['’]ai (?:pas|aucune?) (?:de |d['’])?(?:vrai )?(?:nom|cr[ée]ateur|cr[ée]atrice|origine))", re.I)
_EMO = r"[A-Za-zÀ-ÿ]+(?: [A-Za-zÀ-ÿ]+)?"
LABEL = re.compile(rf"^\s*{_EMO}\s*[—–-]\s*{_EMO}\s*[.!]?\s*$")


def denial(reply: str) -> str | None:
    m = DENIAL.search(reply or "")
    return m.group(0).lower() if m else None


def is_label(reply: str) -> bool:
    return bool(LABEL.match(reply or ""))


def guard_refuses(reply: str, user: str, context: list[str]) -> tuple[bool, str]:
    """The record guard's verdict, as serving calls it with ``CB_CUBBY_RECORD=1``."""
    os.environ["CB_CUBBY_RECORD"] = "1"
    from cubbyllm.speech.cubby_record import chat_check
    ok, why = chat_check(reply, user, context)
    return (not ok), why


def count(records: list[dict]) -> dict:
    """-> {replies, denials, denial ids, refused by the guard, its reasons, labels, label ids} over every turn."""
    n = {"replies": 0, "false of the record": 0, "refused by the record guard": 0, "emotion label as the reply": 0}
    ids = {"false of the record": [], "emotion label as the reply": []}
    why_counts: dict[str, int] = {}
    for r in records:
        for i, t in enumerate(r["turns"]):
            n["replies"] += 1
            reply = t["reply"]
            if is_label(reply):
                n["emotion label as the reply"] += 1
                ids["emotion label as the reply"].append(f"{r['id']}#{i}")
            if denial(reply):
                n["false of the record"] += 1
                ctx = [x for p in r["turns"][:i] for x in (p["user"], p["reply"])] + list(t.get("facts") or [])
                refused, why = guard_refuses(reply, t["user"], ctx)
                n["refused by the record guard"] += refused
                key = why.split(":")[0] if refused else "passed"
                why_counts[key] = why_counts.get(key, 0) + 1
                ids["false of the record"].append(f"{r['id']}#{i}" + ("" if refused else " (passed)"))
    return {**n, "guard verdicts": why_counts, "ids": ids}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("transcripts", nargs="+")
    ap.add_argument("--log", default="", help="write the counts (ids, no text) as JSON")
    a = ap.parse_args(argv)
    out = {}
    for p in a.transcripts:
        recs = [json.loads(l) for l in open(p, encoding="utf-8")]
        out[pathlib.Path(p).stem] = count(recs)
        c = out[pathlib.Path(p).stem]
        print(f"{pathlib.Path(p).stem}: {c['replies']} replies, false of the record {c['false of the record']} "
              f"(guard refuses {c['refused by the record guard']}), label as reply {c['emotion label as the reply']}")
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
