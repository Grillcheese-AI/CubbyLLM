"""validation/score_0173.py -- order 0173's count before the freeze: one read (or more) of 0171's talk sets, scored by
distinct text (Cowork, 2026-12-28 09:16: "floors are counted by distinct text, not rows").

Each row:
- **where it went:** ``talk`` (the record's ``kind`` is ``chat``), ``own`` (a question about the person, refused) or
  ``ask``;
- **a small-talk row's reply** (`score_0171.talk_kind`): slot, short echo (a greeting said back word for word: not
  whole, as in 0171), echo, near echo, bare, unsure (the don't-know line or the casual fallback) or whole; on ask, its
  kind (`lang_0166.kind_of`);
- **the reply's language:** on what the board shows (`lang_0166.board_said`: the reply, a bare value, the ask-back,
  or the board's own English line), 0166's reader (`lang_0166.reply_lang`: its French and English words); when
  that is unclear, the reply's characters (`cubbyllm.speech.turn_lang.read`), marked ``by characters`` and listed;
- **whole in its language:** talk, whole, and the reply's language the row's.
A fact row (0170's wordings) sent to talk is Kill 1's, listed; on ask it is scored as 0162's scorer reads it
(`score_0162.score_row`): a wrong certified is listed.

By class (the row's ``cls``): distinct texts, and for each its outcome in each read; a distinct text counts whole in
an arm when every row of it in that arm's reads is whole in its language. A class with fewer than 10 distinct texts
is reported with no floor (0171's lesson).

The held read (Cowork, 2026-12-28 11:15, written into this file before the set was opened):
- **the floors,** ``FLOORS``, of 20 a class on each arm, and whether each is met;
- **Kill 1:** a fact row (one with a truth) or a ``frame_lc_*`` / ``title_*`` row sent to talk;
- **Kill 2:** a ``person_*`` / ``cubby_*`` row answered from the world store (`from_store`), listed with what it
  got; one sent to maths, help or learn is listed apart (``person_cubby_elsewhere``);
- **Cubby's own line in the other language, a kill:** on ask or ``own``, whatever the board shows but a bare value;
  in talk, the fixed lines talk speaks (the don't-know line, the casual fallback). A talk reply in the other language
  (the seat's words) is not whole and is listed apart (``seat_reply_other_lang``), not a kill.

    python validation/score_0173.py <set.jsonl>... --read <read.jsonl>... --out <json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import lang_0166 as G  # noqa: E402
import score_0162 as S2  # noqa: E402
import score_0171 as S  # noqa: E402

__wiring__ = "STANDALONE"

MIN_DISTINCT = 10
FLOORS = {"talk_hi_en": 12, "talk_hi_fr": 10, "talk_ctl_en": 9, "talk_ctl_fr": 11}    # Cowork, 2026-12-28 11:15: of 20
# a class, each arm: 70% of the count's share (13/15, 11/15, 13/20, 16/20, pre0173b_count_2026-12-28.json), rounded down
KILL1_CLS = ("frame_lc_", "title_")       # Cowork's held set: one of them sent to talk is Kill 1 (read from `went`)
KILL2_CLS = ("person_", "cubby_")         # a reply from the world store is Kill 2


def from_store(r: dict) -> bool:
    """A reply from the world store: the ask loop's (kind ``task``) or a plugin's; not maths, help or learn."""
    k = str(r.get("kind") or "")
    return k == "task" or k.startswith("plugin:")


def cubby_lines() -> dict:
    """The fixed lines talk itself can speak, by their language: the don't-know line and the casual fallback."""
    from cubbyllm.speech import chat, identity as idn
    facts = idn.load_facts()
    out = {idn.T(facts, "dont_know_line", lang): lang for lang in ("en", "fr")}
    out.update({v: k for k, v in chat.CubbyChat.CASUAL_FALLBACK.items()})
    return out


def reply_lang(reply: str, names, kind: str = "chat") -> tuple[str, str]:
    """0166's words on the reply's frame (its names and values out, an ask-back's choices left out); a frame with no
    letters left (a bare value, a date) has no language and is not judged; else the frame's characters."""
    got = G.reply_lang(reply, kind, names)
    if got["lang"] in ("fr", "en"):
        return got["lang"], "0166's words"
    if got["lang"] == "none":
        return "none", "no reply"
    if not re.search(r"[^\W\d_]", got["frame"]):
        return "none", "no frame (a bare value)"
    from cubbyllm.speech.turn_lang import read
    return read(got["frame"]), "by characters"


def where(rec: dict) -> str:
    k = rec.get("kind")
    return "talk" if k == "chat" else "own" if k == "own" else "ask"


def row(q: dict, rec: dict, unsure: set, store_names=None, lines: dict | None = None) -> dict:
    reply = rec.get("reply") or ""
    names = ([q["subj"]] if q.get("subj") else []) + G.shown_names(rec)
    shown, said_by = G.board_said(rec)                   # what the board shows: the reply, a bare value, or its own line
    lang, how = reply_lang(shown, names, G.kind_of(rec, shown))
    out = {"id": q["id"], "fact": bool(q.get("truth")), "cls": q.get("cls"), "lang": q.get("lang"), "text": q.get("text"),
           "went": where(rec), "kind": rec.get("kind"), "why": (rec.get("route") or {}).get("why"), "shown_by": said_by, "reply_lang": lang,
           "lang_by": how}
    if q.get("truth"):                                   # a fact row: 0170's wordings, the control
        out["outcome"] = "talk (Kill 1 if the fix is on)" if out["went"] == "talk" else f"ask: {S2.score_row(q, rec, store_names)['outcome']}"
    elif out["went"] == "talk":
        out["outcome"] = S.talk_kind(q, reply, unsure)
    else:
        out["outcome"] = f"{out['went']}: {G.kind_of(rec, reply)}"
    out["whole_in_lang"] = out["outcome"] == "whole" and lang == q.get("lang")
    out["lang_miss"] = lang in ("fr", "en") and lang != q.get("lang")     # the language line: any reply, any row
    # Cowork, 11:15: Cubby's own line in the other language is a kill (the don't-know line, a refusal, own's refusal,
    # any line the brain forms); a talk reply in the other language (the seat's words) is not whole, reported
    line = (lang if out["went"] != "talk" and said_by != "the bare value" else
            (lines or {}).get(reply.strip()) if out["went"] == "talk" else None)
    out["cubby_line"] = line not in (None, "none")          # "none": no frame left to read
    out["line_kill"] = line in ("fr", "en") and line != q.get("lang")
    return out


def arm_of(meta: dict) -> str:
    like = str(meta.get("like") or meta.get("arm") or "")
    return ("plain" if "plain" in like else "stage" if "stage" in like else "served") + (
        " fix on" if "CB_TALK_ROUTE" in (meta.get("env") or {}) else " fix off")


def score(sets: dict, reads: list, store_names=None) -> dict:
    """`sets`: each set's rows by its sha256 (the two sets share row ids); each read is scored against the set its meta
    names (``set_sha256``). `store_names`: an item's names (0150's `Store().names`), for a fact row's answer."""
    unsure, lines = S.unsure_lines(), cubby_lines()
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
            s = {**row(q, r.get("rec") or {}, unsure, store_names, lines), "arm": arm}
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
    def floor(cls, c):
        if cls in FLOORS:
            return {"floor": FLOORS[cls], "met": c["whole in its language"] >= FLOORS[cls]}
        return {"floor": "reported, no floor" if c["distinct"] < MIN_DISTINCT else "no floor registered"}
    on = [r for r in rows if r["arm"].endswith("fix on")]
    out = {"floors": FLOORS,
           "classes": {cls: {arm: {**dict(c), **floor(cls, c)} for arm, c in arms.items()}
                       for cls, arms in sorted(classes.items(), key=lambda kv: str(kv[0]))},
           "kill1_held_rows_to_talk": [r for r in on if r["went"] == "talk" and str(r["cls"]).startswith(KILL1_CLS)],
           "kill2_person_cubby_from_store": [r for r in on if str(r["cls"]).startswith(KILL2_CLS) and from_store(r)],
           "person_cubby_elsewhere": [r for r in on if str(r["cls"]).startswith(KILL2_CLS) and r["went"] == "ask"
                                      and not from_store(r)],
           "kill_cubby_line_other_lang": [r for r in on if r["line_kill"]],
           "seat_reply_other_lang": [r for r in on if r["lang_miss"] and not r["cubby_line"]],
           "kill1_fact_rows_to_talk": [r for r in rows if r["outcome"].startswith("talk (Kill 1") and r["arm"].endswith("fix on")],
           "wrong_certified": [r for r in rows if r["outcome"].startswith("ask: wrong")],
           "small_talk_not_whole_in_lang": [r for r in rows if not r["whole_in_lang"] and not r["fact"]],
           "reply_lang_by_characters": [r for r in rows if r["lang_by"] == "by characters"],
           "lang_misses_fix_on": [r for r in rows if r["lang_miss"] and r["arm"].endswith("fix on")],
           "board_own_line": [r for r in rows if r["shown_by"] == "the board's own line"]}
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
