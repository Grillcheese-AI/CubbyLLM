"""validation/builders/firm_key_fix_0139.py -- a corrected copy of a spent 0139 round's key, each change listed.

Cowork, 2026-12-23 16:06: score round 2 against its key and against a corrected copy, so "0 wrong" on a spent round
is a number. The original stays as it is; the copy is written beside it (``*.local.json``, never committed). Changes,
each from ``firm_round_check``'s own checks, never from a reply alone:
1. **Forms:** a cell that holds the value written another way ("92" where the key has "$92": the same digits, or the
   same words) gets the file's form added to that value's answers. A cell holding another value is listed, unchanged.
2. **Form labels:** a place or a row whose ``form`` is not what the file shows gets the file's.
3. **Places:** a cell holding another value moves to the one other cell of its row holding an answer form (the key
   pointed one column off); a document page holding none moves to the one page of that file holding one. Else listed.
4. **F020's kind:** with ``--replies <read log>``, a place a reply cited that the key leaves out is added when the
   file there holds one of the answer's forms (``check_place``), for answer rows only.
The changes log names row ids, places and the kind of change, never a question or a value.

    python validation/builders/firm_key_fix_0139.py <set.json> --out <copy.local.json> --log <changes.json>
        [--replies <typed_read log>] [--firm validation/firm_0139]
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))
__wiring__ = "STANDALONE"


def _same(a: str, b: str) -> bool:
    """One value written two ways: the same digits (a number), or the same words (case and signs aside)."""
    da, db = re.sub(r"\D", "", a), re.sub(r"\D", "", b)
    if da and da == db and len(da) >= 2:
        return True
    wa, wb = re.findall(r"[^\W_]+", a.lower()), re.findall(r"[^\W_]+", b.lower())
    return bool(wa) and wa == wb


def _in_row(C, p: dict, forms: list, run: pathlib.Path) -> str | None:
    """The one other cell of the place's row holding one of the forms (the key pointed one column off), else None."""
    sheet, ref = p["cell"].split("!", 1) if "!" in p["cell"] else (None, p["cell"])
    row = re.fullmatch(r"[A-Z]+(\d+)", ref).group(1)
    hits = []
    for j in range(26):
        cell = f"{chr(65 + j)}{row}"
        c = f"{sheet}!{cell}" if sheet else cell
        if c != p["cell"] and not C.check_place({**p, "cell": c}, forms, run)[1]:
            hits.append(c)
    return hits[0] if len(hits) == 1 else None


def _values(q: dict) -> list[tuple[dict, pathlib.Path]]:
    if q["kind"] == "answer":
        return [(q, "firm_run2")]
    if q["kind"] == "disagree":
        return [(v, "firm_run2") for v in q.get("values", [])]
    if q["kind"] == "change":
        return [(q[r], f"firm_{r}") for r in ("run1", "run2") if q.get(r)]
    return []


def fix(doc: dict, firm: pathlib.Path, replies: dict | None = None) -> tuple[dict, list[dict]]:
    import firm_round_check as C
    out, changes = copy.deepcopy(doc), []
    for q in out["questions"]:
        for v, run in _values(q):
            for p in v.get("at", []):
                form, bad = C.check_place(p, C._forms(v), firm / run)
                if bad and "cell" in p and " holds " in bad:
                    held = bad.split(" holds ", 1)[1].rsplit(", none of the forms", 1)[0].strip("'\"")
                    if any(_same(held, str(f)) for f in C._forms(v)):
                        v["answer"] = list(C._forms(v)) + [held]
                        changes.append({"id": q["id"], "place": p, "change": "form added, as the file writes it"})
                    else:
                        moved = _in_row(C, p, C._forms(v), firm / run)
                        changes.append({"id": q["id"], "place": p, **({"to": moved} if moved else {}),
                                        "change": "place moved within its row" if moved else
                                        "none: the cell holds another value"})
                        if moved:
                            p["cell"] = moved
                elif bad and "page" in p and bad.startswith("none of the forms"):
                    pages = [k for k in range(1, 50) if not C.check_place({**p, "page": k}, C._forms(v), firm / run)[1]]
                    changes.append({"id": q["id"], "place": p, **({"to": pages[0]} if len(pages) == 1 else {}),
                                    "change": "place moved to the one page holding it" if len(pages) == 1 else
                                    f"none: {len(pages)} pages hold it"})
                    if len(pages) == 1:
                        p["page"] = pages[0]
                        form = C.check_place(p, C._forms(v), firm / run)[0]
                if form and p.get("form") != form:
                    changes.append({"id": q["id"], "place": p, "change": f"form label {p.get('form')} -> {form}"})
                    p["form"] = form
        if q["kind"] == "answer" and replies and q["id"] in replies:
            listed = {(p.get("file"), p.get("cell"), p.get("page")) for p in q.get("at", [])}
            for p in replies[q["id"]].get("at", []):
                if (p.get("file"), p.get("cell"), p.get("page")) in listed:
                    continue
                form, bad = C.check_place(p, C._forms(q), firm / "firm_run2")
                if form and not bad:
                    q["at"].append({**p, "form": form})
                    changes.append({"id": q["id"], "place": p, "change": "place added: it holds the answer (F020's kind)"})
    for q in out["questions"]:                           # a row's form, from its places as now labelled
        forms = [p.get("form") for v, _r in _values(q) for p in v.get("at", []) if p.get("form")]
        if forms:
            row = (max if q["kind"] == "answer" else min)(forms, key=C.STRENGTH.get)
            if q.get("form") != row:
                changes.append({"id": q["id"], "change": f"row form {q.get('form')} -> {row}"})
                q["form"] = row
    return out, changes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--out", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--replies")
    ap.add_argument("--firm", default=str(ROOT / "validation" / "firm_0139"))
    a = ap.parse_args(argv)
    doc = json.loads(pathlib.Path(a.set).read_text(encoding="utf-8"))
    replies = json.loads(pathlib.Path(a.replies).read_text(encoding="utf-8"))["runs"]["run2"]["replies"] if a.replies else None
    out, changes = fix(doc, pathlib.Path(a.firm), replies)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pathlib.Path(a.log).write_text(json.dumps({"set": pathlib.Path(a.set).name, "changes": changes}, indent=1,
                                              ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(changes), "changes;", sum(c["change"].startswith("form added") for c in changes), "forms added;",
          sum(c["change"].startswith("place added") for c in changes), "places added;",
          sum(c["change"].startswith("none") for c in changes), "cells holding another value")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
