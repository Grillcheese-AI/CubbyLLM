"""validation/count_0166.py -- order 0166 item 0, the count: on every read since 0158's first (no new read), each
turn's question language against its reply's, by reply kind.

The readers are `lang_0166.py`'s:
- the question's language is the host's `guess_lang` with the names taken out (the subject's, and the claim's value);
- the reply's is read on its frame, its names and values taken out, an ask-back's choices left out.

A bench read is every `validation/logs/<read>.jsonl` beside a `.meta.json` started at or after 0158's first read. Its
set is found by the meta's `set_sha256` among the sets under `--benches`, and gives each row's subject and built
language. A claim read is 0147's `claims_0147_*_<date>.jsonl` dated on or after that day; its rows carry their own.

The count is given three ways: by read; over all turns; and over the unique turns (question, reply). The rows whose
reply is in the other language are listed once each, with the language the full question reads as (the host's reader
today), so a name that flips it shows.

    python validation/count_0166.py --out validation/logs/count_0166_<date>.json

Wired: STANDALONE (order 0166's count; reads logs only, no card, no network).
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import pathlib
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), str(pathlib.Path(__file__).resolve().parents[1])]
import lang_0166 as L  # noqa: E402

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOGS = ROOT / "validation" / "logs"
SINCE = "2026-12-25 00:51:57"          # 0158's first read (`dev0158_r0157_new_2026-12-25`, its meta's `started`)
SINCE_DAY = SINCE[:10]


def sets_by_sha(benches: str) -> dict:
    out = {}
    for f in sorted(glob.glob(os.path.join(benches, "**", "*.jsonl"), recursive=True)):
        out.setdefault(hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest(), f)
    return out


def bench_reads(benches: str) -> list[tuple[str, str]]:
    """(read, its set file) for every bench read started since 0158's first."""
    sets, out = sets_by_sha(benches), []
    for m in sorted(LOGS.glob("*.meta.json")):
        read = LOGS / (m.name[:-len(".meta.json")] + ".jsonl")
        try:
            meta = json.loads(m.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if not read.exists() or str(meta.get("started") or "") < SINCE:
            continue
        out.append((read.name, sets.get(str(meta.get("set_sha256") or ""))))
    return out


def claim_reads() -> list[str]:
    return sorted(p.name for p in LOGS.glob("claims_0147_*_*.jsonl")
                  if p.name.rsplit("_", 1)[-1][:10] >= SINCE_DAY and ".booted" not in p.name)


def turns_of_bench(read: str, set_file: str | None) -> list[dict]:
    rows = {}
    if set_file:
        for x in open(set_file, encoding="utf-8"):
            r = json.loads(x)
            rows[r.get("id")] = r
    out = []
    for x in open(LOGS / read, encoding="utf-8"):
        r = json.loads(x)
        rec, s = r.get("rec") or {}, rows.get(r.get("id")) or {}
        subj = s.get("subj") or (rec.get("worlds_agree") or {}).get("subject")
        shown, src = L.board_said(rec)
        out.append({"read": read, "id": r.get("id"), "text": r.get("text") or s.get("text") or "",
                    "set_lang": s.get("lang"), "subj": subj, "reply": shown, "from": src,
                    "kind": L.kind_of(rec, shown), "reason": rec.get("reason"),
                    "q_names": [subj] if subj else [], "r_names": ([subj] if subj else []) + L.shown_names(rec)})
    return out


def turns_of_claims(read: str) -> list[dict]:
    out = []
    for x in open(LOGS / read, encoding="utf-8"):
        r = json.loads(x)
        names = [n for n in (r.get("want_subj"), r.get("want_x"), r.get("read_x"), r.get("held_value")) if n]
        out.append({"read": read, "id": r.get("claim"), "text": r.get("text") or "", "set_lang": r.get("lang"),
                    "subj": r.get("want_subj"), "reply": r.get("reply") or "", "from": "the claim's reply",
                    "kind": L.kind_of({}, r.get("reply") or "", r.get("why")), "reason": r.get("why"),
                    "q_names": names, "r_names": names})
    return out


def read_turn(t: dict) -> dict:
    from cubbyllm.speech.identity import guess_lang
    t = dict(t)
    t["q_lang"] = L.question_lang(t["text"], t["q_names"])
    t["q_lang_full"] = guess_lang(t["text"])
    got = L.reply_lang(t["reply"], t["kind"], t["r_names"])
    t.update(r_lang=got["lang"], mixed=got["mixed"], frame=got["frame"], fr_words=got["fr"], en_words=got["en"])
    if t["kind"] == "ask-back" and ":" in t["reply"]:
        t["choices_lang"] = L.reply_lang(L.drop_names(t["reply"].split(":", 1)[1], t["r_names"]), "x", [])["lang"]
    t["match"] = ("same" if t["r_lang"] == t["q_lang"] else "value only" if t["from"] == "the bare value"
                  else t["r_lang"] if t["r_lang"] in ("unclear", "none") else "other")
    return t


def table(turns: list[dict]) -> dict:
    """{kind: {question language: {same, other, value only, unclear, none, mixed, from ...}}}."""
    out = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for t in turns:
        c = out[t["kind"]][t["q_lang"]]
        c[t["match"]] += 1
        c[f"from {t['from']}"] += 1
        c["mixed"] += int(t["mixed"])
        if "choices_lang" in t:
            c[f"choices {t['choices_lang']}"] += 1
    return {k: {q: dict(sorted(c.items())) for q, c in sorted(v.items())} for k, v in sorted(out.items())}


def listed(turns: list[dict]) -> list[dict]:
    keep, seen = [], set()
    for t in turns:
        if t["match"] in ("same", "value only") and not t["mixed"] and t["q_lang"] == (t["set_lang"] or t["q_lang"]):
            continue
        key = (t["text"], t["reply"])
        if key in seen:
            continue
        seen.add(key)
        keep.append({k: t[k] for k in ("read", "id", "kind", "reason", "from", "text", "set_lang", "q_lang", "q_lang_full",
                                       "r_lang", "mixed", "frame", "fr_words", "en_words", "reply", "subj")
                     } | ({"choices_lang": t["choices_lang"]} if "choices_lang" in t else {}))
    return keep


def count(benches: str) -> dict:
    reads = [(r, s) for r, s in bench_reads(benches)]
    turns, by_read = [], {}
    for r, s in reads:
        got = [read_turn(t) for t in turns_of_bench(r, s)]
        by_read[r] = {"set": os.path.relpath(s, benches).replace(os.sep, "/") if s else None, "turns": len(got),
                      "table": table(got)}
        turns += got
    for r in claim_reads():
        got = [read_turn(t) for t in turns_of_claims(r)]
        by_read[r] = {"set": "its own rows", "turns": len(got), "table": table(got)}
        turns += got
    uniq = list({(t["text"], t["reply"]): t for t in turns}.values())
    q_vs_set = collections.Counter((t["set_lang"], t["q_lang"]) for t in uniq if t["set_lang"])
    full_vs = collections.Counter((t["q_lang_full"], t["q_lang"]) for t in uniq)
    return {"since": SINCE, "reads": len(by_read), "turns": len(turns), "unique turns": len(uniq),
            "no set found": sorted(r for r, s in reads if not s),
            "all turns": table(turns), "unique": table(uniq),
            "question: the set's language, read without names": {f"{a} -> {b}": n for (a, b), n in sorted(q_vs_set.items())},
            "question: read whole, read without names": {f"{a} -> {b}": n for (a, b), n in sorted(full_vs.items())},
            "listed": listed(uniq), "by read": by_read}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--benches", default=expand("$CUBBY_DATASETS/benches"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    got = count(a.benches)
    pathlib.Path(a.out).write_text(json.dumps(got, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: got[k] for k in ("reads", "turns", "unique turns", "no set found", "unique",
                                          "question: the set's language, read without names",
                                          "question: read whole, read without names")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
