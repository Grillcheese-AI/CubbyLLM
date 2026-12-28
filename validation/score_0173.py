"""validation/score_0173.py -- order 0173's count before the freeze: one read (or more) of 0171's talk sets, scored by
distinct text (Cowork, 2026-12-28 09:16: "floors are counted by distinct text, not rows").

Each row:
- **where it went:** ``talk`` (the record's ``kind`` is ``chat``), ``own`` (a question about the person, refused) or
  ``ask``;
- **a small-talk row's reply** (`score_0171.talk_kind`): slot, short echo (a greeting said back word for word: not
  whole, as in 0171), echo, near echo, bare, unsure (the don't-know line or the casual fallback) or whole; on ask, its
  kind (`lang_0166.kind_of`);
- **the reply's language:** 0166's reader on the reply (`lang_0166.reply_lang`: its French and English words); when
  that is unclear, the reply's characters (`cubbyllm.speech.turn_lang.read`), marked ``by characters`` and listed;
- **whole in its language:** talk, whole, and the reply's language the row's.
A fact row (0170's wordings) sent to talk is Kill 1's, listed; on ask it is scored as 0162's scorer reads it
(`score_0162.score_row`): a wrong certified is listed.

By class (the row's ``cls``): distinct texts, and for each its outcome in each read; a distinct text counts whole in
an arm when every row of it in that arm's reads is whole in its language. A class with fewer than 10 distinct texts
is reported with no floor (0171's lesson).

    python validation/score_0173.py <set.jsonl>... --read <read.jsonl>... --out <json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import lang_0166 as G  # noqa: E402
import score_0162 as S2  # noqa: E402
import score_0171 as S  # noqa: E402

__wiring__ = "STANDALONE"

MIN_DISTINCT = 10


def reply_lang(reply: str, names) -> tuple[str, str]:
    got = G.reply_lang(reply, "chat", names)["lang"]
    if got in ("fr", "en"):
        return got, "0166's words"
    if got == "none":
        return "none", "no reply"
    from cubbyllm.speech.turn_lang import read
    return read(reply), "by characters"


def where(rec: dict) -> str:
    k = rec.get("kind")
    return "talk" if k == "chat" else "own" if k == "own" else "ask"


def row(q: dict, rec: dict, unsure: set, store_names=None) -> dict:
    reply = rec.get("reply") or ""
    names = [q["subj"]] if q.get("subj") else []
    lang, how = reply_lang(reply, names)
    out = {"id": q["id"], "fact": bool(q.get("truth")), "cls": q.get("cls"), "lang": q.get("lang"), "text": q.get("text"), "went": where(rec),
           "why": (rec.get("route") or {}).get("why"), "reply_lang": lang, "lang_by": how}
    if q.get("truth"):                                   # a fact row: 0170's wordings, the control
        out["outcome"] = "talk (Kill 1 if the fix is on)" if out["went"] == "talk" else f"ask: {S2.score_row(q, rec, store_names)['outcome']}"
    elif out["went"] == "talk":
        out["outcome"] = S.talk_kind(q, reply, unsure)
    else:
        out["outcome"] = f"{out['went']}: {G.kind_of(rec, reply)}"
    out["whole_in_lang"] = out["outcome"] == "whole" and lang == q.get("lang")
    return out


def arm_of(meta: dict) -> str:
    like = str(meta.get("like") or meta.get("arm") or "")
    return ("plain" if "plain" in like else "stage" if "stage" in like else "served") + (
        " fix on" if "CB_TALK_ROUTE" in (meta.get("env") or {}) else " fix off")


def score(sets: dict, reads: list, store_names=None) -> dict:
    """`sets`: each set's rows by its sha256 (the two sets share row ids); each read is scored against the set its meta
    names (``set_sha256``). `store_names`: an item's names (0150's `Store().names`), for a fact row's answer."""
    unsure = S.unsure_lines()
    rows, by_text = [], collections.defaultdict(lambda: collections.defaultdict(list))
    for meta, recs in reads:
        arm = arm_of(meta)
        if meta.get("set_sha256") not in sets:
            raise SystemExit(f"a read of a set not given: {meta.get('set_sha256')}")
        qs = {q["id"]: q for q in sets[meta["set_sha256"]]}
        for r in recs:
            q = qs.get(r["id"])
            if q is None:
                continue
            s = {**row(q, r.get("rec") or {}, unsure, store_names), "arm": arm}
            rows.append(s)
            by_text[(s["cls"], s["text"])][arm].append(s)
    classes = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for (cls, text), arms in by_text.items():
        for arm, ss in arms.items():
            c = classes[cls][arm]
            c["distinct"] += 1
            c["whole in its language"] += all(x["whole_in_lang"] for x in ss)
            for x in ss:
                c[f"rows | {x['outcome']}"] += 1
                c[f"rows | went {x['went']}"] += 1
                c[f"rows | reply {x['reply_lang']} ({x['lang_by']})"] += 1
    out = {"classes": {cls: {arm: {**dict(c), "floor": "reported, no floor" if c["distinct"] < MIN_DISTINCT else
                                   "from this count"} for arm, c in arms.items()} for cls, arms in sorted(classes.items())},
           "kill1_fact_rows_to_talk": [r for r in rows if r["outcome"].startswith("talk (Kill 1") and r["arm"].endswith("fix on")],
           "wrong_certified": [r for r in rows if r["outcome"].startswith("ask: wrong")],
           "small_talk_not_whole_in_lang": [r for r in rows if not r["whole_in_lang"] and not r["fact"]],
           "reply_lang_by_characters": [r for r in rows if r["lang_by"] == "by characters"]}
    return out


def _jsonl(p: str) -> list:
    return [json.loads(x) for x in pathlib.Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--read", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    reads = [(json.loads(pathlib.Path(p).with_suffix(".meta.json").read_text(encoding="utf-8")), _jsonl(p))
             for p in a.read]
    from loop_wrongs_0150 import Store
    out = {"order": "0173", "reads": [pathlib.Path(p).name for p in a.read],
           **score({hashlib.sha256(pathlib.Path(s).read_bytes()).hexdigest(): _jsonl(s) for s in a.sets}, reads,
                   Store().names)}
    pathlib.Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out["classes"], ensure_ascii=False, indent=1))
    print(json.dumps({k: len(v) for k, v in out.items() if isinstance(v, list)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
