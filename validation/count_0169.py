"""validation/count_0169.py -- order 0169's item 0, from the logs only (no read, no card): every certified date answer in
every read since 0158, its source, the precision its source held, and the precision of the reply.

- **The answers:** each row of a read (``<read>.jsonl`` with a ``rec``) whose record is certified (``verified``) and
  whose answer is a date: a day ``YYYY-MM-DD``, a month ``YYYY-MM-00``, a year ``YYYY`` or ``N BC``, or a signed
  year ``-YYYY`` (the wiki world's BC year, ``-0645`` for its "c. 645 BC"; added after 4 such rows were seen).
- **The row's item:** the set row it was asked from (matched by id and text over every ``set.jsonl`` and
  ``claims.jsonl`` under the benches folder), its ``qid`` and ``pid``. A row with no ``qid`` is placed by the store's
  own name lookup (exact or folded), else by ``HAND`` (placed by hand after the row was seen; listed in the log).
- **The store's precision:** the item's statements of the property, from the Wikidata store's client (`op get`, the
  value nodes' ``wikibase:timePrecision``), deprecated ones left out. The answer is matched to the statement it says:
  the same day, or the same year (a BC year against the RDF dump's numbering, where ``-0271`` is 272 BC).
- **The source:** ``live facts`` (the fetch's sentence, ``wikidata.py``'s facts), ``id read`` (order 0157's read by
  id, ``rec.id_read``), the ``wiki world`` (a read with ``CB_WIKI_DATES`` or ``CB_WIKI_LOOSE_DATES`` whose answer is the
  set row's wiki value) or the ``boot store`` (anything else not fetched).
- **Finer:** the reply's precision (day 11, month 10, year 9) above the matched statement's.

    python validation/count_0169.py <reads folder> --out <count.json> [--since 2026-12-25]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

__wiring__ = "STANDALONE"

DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
YEAR = re.compile(r"^(?:\d{1,4}( BC)?|-\d{4})$")
NAME = {6: "millennium", 7: "century", 8: "decade", 9: "year", 10: "month", 11: "day"}
SKIP = re.compile(r"(booted|vault|history|wiki_rejected|rows|claims)\.jsonl$")
WIKI_FLAGS = ("CB_WIKI_DATES", "CB_WIKI_LOOSE_DATES")
# placed by hand after the row was seen (the store's name lookup does not find the set's spelling): order 0169's rule
HAND = {"Dobrodeia Of Kiev": "Q4163672", "DT Suzuki": "Q44847", "Robert1st Earl Of Gloucester": "Q462997",
        "Simon De Montfort6th Earl Of Leicester": "Q310092", "Mary Mc Carthy Author": "Q268147",
        "Harold Alexander1st Earl Alexander Of Tunis": "Q39168", "Ibrahim II Of Ifriqiya": "Q336991",
        "Matilda I Countess Of Boulogne": "Q229592"}


def reply_precision(a: str) -> int:
    return 9 if YEAR.match(a) else 10 if a.endswith("-00") else 11


def is_date(a: str) -> bool:
    return bool(DAY.match(a) or YEAR.match(a))


def year_said(a: str) -> int:
    return -int(a.split()[0]) if a.endswith("BC") else -int(a[1:5]) if a.startswith("-") else int(a[:4])


def year_held(t: str) -> int:
    """A store literal's year as said, BC negative: the RDF dump numbers BC years from 0 (``-0271`` is 272 BC)."""
    return -(int(t[1:5]) + 1) if t.startswith("-") else int(t.lstrip("+")[:4])


def matched(answer: str, held: list) -> list:
    if reply_precision(answer) == 9:
        return [s for s in held if year_held(s["time"]) == year_said(answer)]
    return [s for s in held if s["time"].lstrip("+")[:10] == answer]


def verdict(answer: str, held: list) -> tuple:
    """(verdict, the matched statements' best precision or None)."""
    m = matched(answer, held)
    if not m:
        return ("not in the store" if held else "the store holds no date"), None
    p = max(s["precision"] for s in m)
    return ("finer than the store" if reply_precision(answer) > p else "at its precision or coarser"), p


def source(rec: dict, answer: str, flags: list, wiki: list) -> str:
    if any(answer in t for t, _ in rec.get("fetched") or []):
        return "id read" if rec.get("id_read") else "live facts"
    key = answer[1:5].lstrip("0") if answer.startswith("-") else answer[:4]      # a signed year: its digits, "645"
    if any(f in flags for f in WIKI_FLAGS) and key in " ".join(map(str, wiki or [])):
        return "wiki world"
    return "boot store"


def reads(folder: str, since: str) -> list:
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        b = os.path.basename(p)
        m = re.search(r"_(\d{4}-\d{2}-\d{2})", b)
        if b.startswith("_") or SKIP.search(b) or not m or m.group(1) < since:
            continue
        with open(p, encoding="utf-8") as f:
            if '"rec"' in f.readline():
                out.append(p)
    return out


def set_rows(benches: str) -> dict:
    idx = {}
    for p in glob.glob(os.path.join(benches, "**", "*.jsonl"), recursive=True):
        for line in open(p, encoding="utf-8"):
            try:
                q = json.loads(line)
            except ValueError:
                continue
            if isinstance(q, dict) and q.get("text"):
                idx.setdefault((q.get("id"), q["text"]), q)
    return idx


def store_lookup():
    from cubby_serve.board.store_client import StoreClient
    from cubbyllm.local_paths import value
    c, kept = StoreClient(value("CUBBY_WDSTORE_EXE"), value("CUBBY_WD_STORE")), {}

    def held(qid: str, pid: str) -> list:
        if (qid, pid) not in kept:
            got, out = c.ask({"op": "get", "id": qid, "nodes": True}) or {}, []
            for st in got.get("statements") or []:
                v = st.get("value") or {}
                if str(st.get("pid")) == pid[1:] and st.get("rank") != 0 and "typed" in v \
                        and v["typed"][1:] == ["xsd:dateTime"]:
                    node = (got.get("nodes") or {}).get(st.get("value_node") or "") or {}
                    ts = v["typed"][0] if v["typed"][0][:1] in "+-" else "+" + v["typed"][0]
                    out.append({"time": ts, "precision": int(node.get("wikibase:timePrecision") or 11)})
            kept[(qid, pid)] = out
        return kept[(qid, pid)]

    def place(name: str) -> list:
        hits = c.ask({"op": "name", "text": name}).get("hits") or []
        return sorted({h["id"] for h in hits if h.get("how") in ("exact", "folded") and h.get("id")})
    return held, place


def count(folder: str, benches: str, since: str, held, place) -> dict:
    idx, rows, by, placed = set_rows(benches), [], collections.Counter(), {}
    for p in reads(folder, since):
        meta = pathlib.Path(p[:-6] + ".meta.json")
        flags = sorted((json.loads(meta.read_text(encoding="utf-8")).get("flags") or {})) if meta.exists() else []
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            rec, q = d.get("rec") or {}, idx.get((d.get("id"), d.get("text"))) or {}
            a = str(rec.get("answer") or "").strip()
            if not (rec.get("verified") and is_date(a) and q.get("pid")):
                continue
            subj = q.get("subj")
            qids = [q["qid"]] if q.get("qid") else placed.setdefault(subj, place(subj) or ([HAND[subj]] if subj in HAND else []))
            h = [s for x in qids for s in held(x, q["pid"])]
            v, sp = verdict(a, h)
            row = {"read": os.path.basename(p), "id": d["id"], "subject": subj, "qid": qids, "pid": q["pid"], "said": a,
                   "reply": NAME[reply_precision(a)], "held": NAME.get(sp), "verdict": v,
                   "source": source(rec, a, flags, q.get("wiki")), "store": [(s["time"][:11], s["precision"]) for s in h],
                   "by hand": bool(not q.get("qid") and subj in HAND and not place(subj))}
            rows.append(row)
            by[(row["source"], v, row["held"], row["reply"])] += 1
    finer = [r for r in rows if r["verdict"] == "finer than the store"]
    return {"reads": len(reads(folder, since)), "answers": len(rows), "finer": len(finer),
            "by": [{"source": k[0], "verdict": k[1], "held": k[2], "reply": k[3], "n": n} for k, n in sorted(by.items(), key=str)],
            "finer rows": finer, "unchecked rows": [r for r in rows if r["verdict"] in ("not in the store", "the store holds no date")],
            "year rows": [r for r in rows if r["reply"] == "year"],
            "placed by hand": sorted({r["subject"] for r in rows if r["by hand"]})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("reads")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="2026-12-25", help="the first read's date (0158's reads: 2026-12-25)")
    ap.add_argument("--benches", default=None, help="default: $CUBBY_DATASETS/benches")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    benches = a.benches or os.path.join(value("CUBBY_DATASETS"), "benches")
    held, place = store_lookup()
    out = count(a.reads, benches, a.since, held, place)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(out["reads"], "reads,", out["answers"], "certified date answers,", out["finer"], "finer than the store")
    for b in out["by"]:
        print(f"  {b['n']:5d}  {b['source']:11s} {b['verdict']:28s} held {b['held']}, said as {b['reply']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
