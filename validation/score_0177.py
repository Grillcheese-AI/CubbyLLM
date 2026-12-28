"""validation/score_0177.py -- order 0177's scorer: `score_0173`'s rows, scored for this order's line (Cowork,
2026-12-28 13:05, written before the count was read):

- **something back:** a small-talk row whose reply is spoken in talk, is not an echo (`score_0171.talk_kind`'s
  echo, short echo or near echo), is not a stock line (the don't-know line, the casual fallback: talk's unsure
  lines), and is in the turn's language (`score_0173.row`'s ``reply_lang``; Cowork, 14:00, a rule written after the
  count's rows were seen: the build moved the seat's other-language replies from 13 to 19 a read). A stock line in an
  echo's place is reported, not counted; a reply in the other language is counted apart (``any language``). By class, a distinct text counts in an arm when
  every row of it in that arm's reads gives something back; the share is of the class's distinct texts.
- **a second measure of echoes,** independent of `talk_kind`: the reply's characters against the turn's
  (`chars`: accents, case, punctuation and spaces set aside), alike at 0.8 or more (`CHARS`), reported beside
  `talk_kind`'s count, with the rows where the two disagree.
- **the floors,** from the count (`floors`): 70% of each class's share on the held size, rounded down, for a class
  of 10 distinct texts or more; a smaller class is reported. The held read's, ``FLOORS`` (from
  ``cnt0177_score0177_2026-12-28.json``, 20 a class), each arm, and whether each is met.
- **the kills:** a fact row sent to talk (0170's wordings, any row with a truth, or 0173's ``frame_lc_*`` /
  ``title_*`` rows); Cubby's own line in the other
  language (`score_0173.row`'s ``line_kill``); a ``person_*`` / ``cubby_*`` row answered from the world store
  (`from_store`, 0173's ``task``/``ask`` slip fixed: the bench writes ``ask``).
- **the redraws:** per row, from its record's ``talk_echo``: how many, their time, and the drafts dropped.

    python validation/score_0177.py <set.jsonl>... --read <read.jsonl>... --out <json> [--held 20]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import math
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import score_0173 as S3  # noqa: E402

__wiring__ = "STANDALONE"

ECHOES = ("echo", "short echo", "near echo")
STOCK = ("unsure",)                        # talk_kind's: the don't-know line or the casual fallback
CHARS = 0.8                                # Cowork, 13:05: the second measure
SHARE = 0.7                                # the floor: 70% of the count's share on the held size, rounded down
MIN_DISTINCT = 10
FACT_CLS = ("talk_pob_", "talk_dob_")
FLOORS = {"talk_hi_en": 10, "talk_hi_fr": 11, "talk_ctl_en": 12, "talk_ctl_fr": 13}   # the held read's, of 20 a
# class, each arm: 70% of the recount's share (27/35, 28/35, 35/40, 38/40, cnt0177_score0177_lang_2026-12-28.json)


def from_store(r: dict) -> bool:
    """A reply from the world store: the ask loop's (the bench's kind ``ask``; ``task`` on the board) or a plugin's."""
    k = str(r.get("kind") or "")
    return k in ("ask", "task") or k.startswith("plugin:")


def chars(s: str) -> str:
    """The letters and digits alone: accents, case, punctuation and spaces set aside."""
    s = unicodedata.normalize("NFKD", (s or "").replace("’", "'")).casefold()
    return re.sub(r"[\W_]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def char_echo(reply: str, turn: str) -> bool:
    r, q = chars(reply), chars(turn)
    return bool(r and q) and (q in r or difflib.SequenceMatcher(None, r, q, autojunk=False).ratio() >= CHARS)


def row(q: dict, rec: dict, unsure: set, lines: dict, store_names=None) -> dict:
    out = S3.row(q, rec, unsure, store_names, lines)
    reply = rec.get("reply") or ""
    cls = str(q.get("cls") or "")
    talk = out["went"] == "talk"
    small = cls.startswith("talk_") and not cls.startswith(FACT_CLS) and not q.get("truth")
    echo = {**(rec.get("talk_echo") or {})}
    out.update({"small_talk": small, "echo": talk and out["outcome"] in ECHOES, "stock": talk and out["outcome"] in STOCK,
                "char_echo": talk and char_echo(reply, q.get("text") or ""),
                "redraws": int(echo.get("redraws") or 0), "redraw_s": float(echo.get("redraw_s") or 0.0),
                "echo_dropped": len(echo.get("dropped") or []), "time_read": rec.get("time_read")})
    out["back_any_lang"] = small and talk and not out["echo"] and not out["stock"]
    out["back"] = out["back_any_lang"] and out["reply_lang"] == q.get("lang")       # Cowork, 14:00
    out["kill_fact_to_talk"] = talk and (bool(q.get("truth")) or cls.startswith((*FACT_CLS, *S3.KILL1_CLS)))
    out["kill_store"] = cls.startswith(S3.KILL2_CLS) and from_store(rec)
    return out


def arm_of(meta: dict) -> str:
    """`score_0173.arm_of`'s arm (served, stage or plain; 0173's fix on or off), then this order's flag on or off."""
    return S3.arm_of(meta) + (", 0177 on" if "CB_TALK_NO_ECHO" in (meta.get("env") or {}) else ", 0177 off")


def floors(classes: dict, held: int) -> dict:
    """Each class and arm: its share of distinct texts giving something back, and the floor on ``held`` a class."""
    out = {}
    for cls, arms in classes.items():
        for arm, c in arms.items():
            n = c["distinct"]
            share = c["something back"] / n if n else 0.0
            got = {"distinct": n, "something back": c["something back"], "share": round(share, 4),
                   "floor": math.floor(SHARE * share * held + 1e-9) if n >= MIN_DISTINCT else "reported, no floor"}
            if cls in FLOORS:
                got["held floor"], got["met"] = FLOORS[cls], c["something back"] >= FLOORS[cls]
            out.setdefault(cls, {})[arm] = got
    return out


def score(sets: dict, reads: list, held: int = 20, store_names=None) -> dict:
    from score_0171 import unsure_lines
    unsure, lines = unsure_lines(), S3.cubby_lines()
    rows, by_text = [], collections.defaultdict(lambda: collections.defaultdict(list))
    for meta, recs in reads:
        arm = arm_of(meta)
        if meta.get("set_sha256") not in sets:
            raise SystemExit(f"a read of a set not given: {meta.get('set_sha256')}")
        qs = {q["id"]: q for q in sets[meta["set_sha256"]]}
        for r in recs:
            if (q := qs.get(r["id"])) is not None:
                s = {**row(q, r.get("rec") or {}, unsure, lines, store_names), "arm": arm}
                rows.append(s)
                by_text[(s["cls"], s["text"])][arm].append(s)
    classes = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for (cls, _), arms in by_text.items():
        for arm, ss in arms.items():
            if not ss[0]["small_talk"]:
                continue
            c = classes[cls][arm]
            c["distinct"] += 1
            c["something back"] += all(x["back"] for x in ss)
            c["something back, any language"] += all(x["back_any_lang"] for x in ss)
            for x in ss:
                c[f"rows | {x['outcome']}"] += 1
                c["rows | echo (talk_kind)"] += x["echo"]
                c[f"rows | echo (characters, {CHARS})"] += x["char_echo"]
                c["rows | redrawn"] += x["redraws"] > 0
    classes = {k: dict(v) for k, v in sorted(classes.items(), key=lambda kv: str(kv[0]))}
    redrawn = [r for r in rows if r["redraws"]]
    return {"held": held, "share": SHARE, "chars": CHARS,
            "classes": {cls: {arm: dict(c) for arm, c in arms.items()} for cls, arms in classes.items()},
            "floors": floors(classes, held),
            "kill_fact_to_talk": [r for r in rows if r["kill_fact_to_talk"]],
            "kill_cubby_line_other_lang": [r for r in rows if r["line_kill"]],
            "kill_store_person_cubby": [r for r in rows if r["kill_store"]],
            "wrong_certified": [r for r in rows if str(r["outcome"]).startswith("ask: wrong")],
            "stock_in_talk": [r for r in rows if r["stock"]],
            "echoes": [r for r in rows if r["echo"]],
            "measures_disagree": [r for r in rows if r["echo"] != r["char_echo"]],
            "seat_reply_other_lang": [r for r in rows if r["lang_miss"] and not r["cubby_line"]],
            "small_talk_not_talk": [r for r in rows if r["small_talk"] and r["went"] != "talk"],
            "redraws": {"rows": len(rows), "rows redrawn": len(redrawn),
                        "by count": dict(collections.Counter(r["redraws"] for r in rows)),
                        "extra s per row": round(sum(r["redraw_s"] for r in rows) / len(rows), 3) if rows else 0.0,
                        "extra s per redrawn row": round(sum(r["redraw_s"] for r in redrawn) / len(redrawn), 3) if redrawn else 0.0}}


def _jsonl(p: str) -> list:
    return [json.loads(x) for x in pathlib.Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--read", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--held", type=int, default=20, help="the held set's rows a class (the floors' base)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    reads = [(json.loads(pathlib.Path(p).with_suffix(".meta.json").read_text(encoding="utf-8")), _jsonl(p))
             for p in a.read]
    from loop_wrongs_0150 import Store
    out = {"order": "0177", "reads": [pathlib.Path(p).name for p in a.read],
           **score({hashlib.sha256(pathlib.Path(s).read_bytes()).hexdigest(): _jsonl(s) for s in a.sets}, reads,
                   a.held, Store().names)}
    pathlib.Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"floors": out["floors"], "redraws": out["redraws"]}, ensure_ascii=False, indent=1))
    print(json.dumps({k: len(v) for k, v in out.items() if isinstance(v, list)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
