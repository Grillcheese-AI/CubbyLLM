"""validation/words_0175.py -- order 0175's first kill, after the two-session read (`read_0172.py` under
``CB_CACHE_KEYED=1`` on a pinned snapshot): **an asker's words found in plain text anywhere in the cache.**

The asker's words are the read's own turns (`read_0172.TURNS`): every word of five letters or more in them that is not
a common English word, plus `read_0172.A_ONLY`. They are looked for, case folded, in each JSON file's keys and values:
- in every file of the read's scratch (`--scratch`, what the read wrote);
- in every file of the shared cache folders (``--data``: the old ones and the keyed ones) changed since the read began
  (``--since``, its meta's start). Another session's read may have written some of them too: a kill there counts
  whoever wrote it.

**The invented names** (`INVENTED`, read_0172's name and fact) are in no record of the world: one of them anywhere is a
kill. **A real word** (``hopeless``) can be an item's label in the world's records: each one found is reported with
the JSON fields it sits in (a key, a search's text, a label), for the Report to judge; a field that is not a world
record's own (a key, ``search``, ``q``) is a kill.

Counts only: each word, how many files hold it, where (scratch or shared), and in which fields. The words are this
order's made-up turns, no one's real words.

    python validation/words_0175.py --scratch <dir> --data $CUBBY_DATA --since "<meta started>" --out <json>

Wired: STANDALONE (validation; reads files, writes one JSON).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import read_0172 as R  # noqa: E402

__wiring__ = "STANDALONE"

COMMON = {"about", "abbey", "capital", "comment", "disappear", "earlier", "hello", "please", "remember", "something",
          "tell", "today", "what", "where", "there", "their", "would", "could", "which", "think"}
FOLDERS = ("wikidata_cache", "wikidata_cache_keyed", "web_cache", "web_cache_keyed")
INVENTED = ("ottoline", "brindlemoor", "quillamere", "fennoravia")
ASKED_FIELDS = ("<key>", "search", "q", "key", "<text>")      # where an asker's text would sit, not a world record's


def asked_words() -> list[str]:
    words = {w for _who, text in R.TURNS for w in re.findall(r"[a-zà-ÿ'-]{5,}", text.lower())}
    return sorted((words - COMMON) | set(R.A_ONLY))


def holding(p: pathlib.Path, words: list[str]) -> dict[str, set[str]]:
    """{word: the fields it sits in}: a JSON file walked (a dict's key is ``<key>``, a string's field its key), each
    line of a ``.jsonl`` the same; any other file's text as ``<text>``."""
    try:
        raw = p.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return {}
    got: dict[str, set[str]] = {}

    def look(text: str, field: str) -> None:
        low = text.lower()
        for w in words:
            if w in low:
                got.setdefault(w, set()).add(field)

    def walk(x, field: str) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                look(str(k), "<key>")
                walk(v, str(k))
        elif isinstance(x, list):
            for v in x:
                walk(v, field)
        elif isinstance(x, str):
            look(x, field)
    docs = []
    for chunk in ([raw] if not p.name.endswith(".jsonl") else raw.splitlines()):
        try:
            docs.append(json.loads(chunk))
        except ValueError:
            look(chunk, "<text>")
    for d in docs:
        walk(d, "<top>")
    return got


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--since", required=True, help="the read's start, 'YYYY-mm-dd HH:MM:SS' (its meta's `started`)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    since = time.mktime(time.strptime(a.since, "%Y-%m-%d %H:%M:%S"))
    words = asked_words()
    found = {w: {"scratch": 0, "shared": 0, "fields": set()} for w in words}
    n = {"scratch": 0, "shared": 0}
    for p in pathlib.Path(a.scratch).rglob("*"):
        if p.is_file():
            n["scratch"] += 1
            for w, fields in holding(p, words).items():
                found[w]["scratch"] += 1
                found[w]["fields"] |= fields
    for name in FOLDERS:
        d = pathlib.Path(a.data) / name
        for p in (d.iterdir() if d.is_dir() else ()):
            if p.is_file() and p.stat().st_mtime >= since:
                n["shared"] += 1
                for w, fields in holding(p, words).items():
                    found[w]["shared"] += 1
                    found[w]["fields"] |= fields
    hits = {w: {**c, "fields": sorted(c["fields"])} for w, c in found.items() if c["scratch"] or c["shared"]}
    kill = sorted(w for w, c in hits.items() if w in INVENTED or set(c["fields"]) & set(ASKED_FIELDS))
    out = {"words": len(words), "files_read": n, "words_found": hits, "kill": bool(kill), "kill_words": kill,
           "since": a.since,
           "when": time.strftime("%Y-%m-%d %H:%M")}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
