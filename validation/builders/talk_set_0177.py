"""validation/builders/talk_set_0177.py -- order 0177's count before the freeze (Cowork, 2026-12-28 13:05): every
distinct small-talk turn of 0171's two talk sets and 0173's spent held set, one conversation in the sets' order.

A small-talk row is a ``talk_*`` row that is not one of 0170's fact wordings (``talk_pob_*``, ``talk_dob_*``): the
greetings, remarks, thanks and named turns. A turn is distinct by its text (0173: floors are counted by distinct
text); its first row is kept, in the order the sets are given (0171's acceptance set, its counts set, 0173's held
set), each set in its own order. A row's id is its source's place and its own id (``s1_talk_hi_en_000``: 0171's
two sets share ids).

    python validation/builders/talk_set_0177.py <set.jsonl>... --out <dir>/set.jsonl

Writes the set and ``set.meta.json`` beside it (each source's name and hash, the rows by class, the set's hash).

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib

__wiring__ = "STANDALONE"

FACT = ("talk_pob_", "talk_dob_")


def small_talk(row: dict) -> bool:
    cls = str(row.get("cls") or "")
    return cls.startswith("talk_") and not cls.startswith(FACT) and not row.get("truth")


def combine(sources: list) -> list:
    """``sources``: each set's rows, in order. Every small-talk row whose text is new, in that order."""
    seen, out = set(), []
    for i, rows in enumerate(sources, 1):
        for r in rows:
            text = " ".join(str(r.get("text") or "").split())
            if small_talk(r) and text and text not in seen:
                seen.add(text)
                out.append({"id": f"s{i}_{r['id']}", **{k: r[k] for k in ("cls", "lang", "text") if k in r}})
    ids = [r["id"] for r in out]
    if len(set(ids)) != len(ids):
        raise SystemExit("two sources share a row id")
    return out


def _rows(p: str) -> list:
    return [json.loads(x) for x in pathlib.Path(p).read_bytes().decode("utf-8").split("\n") if x.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = combine([_rows(p) for p in a.sets])
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")
    out.write_bytes(body)
    meta = {"order": "0177", "what": "every distinct small-talk turn, one conversation in the sets' order",
            "sources": [{"set": "/".join(pathlib.Path(p).parts[-3:]), "sha256": hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()}
                        for p in a.sets],
            "rows": len(rows), "by_class": dict(sorted(collections.Counter(r["cls"] for r in rows).items())),
            "set_sha256": hashlib.sha256(body).hexdigest()}
    out.with_name("set.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                              newline="\n")
    print(json.dumps(meta, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
