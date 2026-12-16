"""Order 0139's answer key, checked against the test firm's own text before any run.

    python validation/builders/check_firm_0139.py        # prints the counts; exits 1 on any problem

Each question in ``validation/firm_0139/questions.jsonl`` names where its answer sits: a file and a page (PDF, DOCX;
TXT and MD have no pages), or a file and a cell (``Sheet!C5`` in an XLSX, ``C5`` in a CSV). This reads that place
from the source (``documents_*.txt``, ``tables.json``, ``run2.json``), not from the built files, so the key does not
lean on any reader, and checks one of the answer's forms is there, in the run(s) where the key says it holds:
an answerable question in both runs, a disagreement's two values in both, a change's run-1 value in run 1 and its
run-2 value in run 2 (``null``: the run has no such file). The counts are the order's: 100 answerable, 60 the files
don't answer, 40 that disagree or change.

Wired: STANDALONE (order 0139's material; ``tests/validation/test_firm_0139_material.py`` runs it).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_firm_0139 import HERE, SRC, apply, blocks  # noqa: E402

__wiring__ = "STANDALONE"

COUNTS = {"answer": 100, "absent": 60, "disagree+change": 40}


def runs() -> dict[str, tuple[dict, dict]]:
    """``{run: (docs {path: pages}, tables)}`` for run 1 and run 2, from the source."""
    docs = {r: p for f in ("documents_procedures.txt", "documents_letters.txt") for r, _, p in blocks(SRC / f)}
    tables = json.loads((SRC / "tables.json").read_text(encoding="utf-8"))
    run2 = json.loads((SRC / "run2.json").read_text(encoding="utf-8"))
    docs2 = {r: p for r, p in docs.items() if r not in run2["removed"]}
    docs2.update({r: p for r, _, p in blocks(SRC / "documents_run2.txt")})
    return {"run1": (docs, tables), "run2": (docs2, apply(tables, run2["changed"]))}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).casefold().strip()


def cell(table, ref: str):
    sheet, _, a1 = ref.rpartition("!")
    grid = table[sheet] if sheet else table
    m = re.fullmatch(r"([A-Z]+)(\d+)", a1)
    col = 0
    for ch in m.group(1):
        col = col * 26 + ord(ch) - 64
    return grid[int(m.group(2)) - 1][col - 1]


def text_at(run: tuple[dict, dict], at: dict) -> str | None:
    docs, tables = run
    f = at["file"]
    if "cell" in at:
        return None if f not in tables else str(cell(tables[f], at["cell"]))
    if f not in docs:
        return None
    pages = docs[f]
    if f.endswith((".md", ".txt")):
        return "\n".join(pages)
    return pages[at["page"] - 1] if 1 <= at.get("page", 0) <= len(pages) else None


def holds(run, at: dict, forms: list[str]) -> bool:
    t = text_at(run, at)
    return t is not None and any(norm(x) in norm(t) for x in forms)


def problems(questions: list[dict]) -> list[str]:
    rs, out = runs(), []
    ids = [q["id"] for q in questions]
    if len(set(ids)) != len(ids):
        out.append("duplicate ids")
    kinds = [q["kind"] for q in questions]
    got = {"answer": kinds.count("answer"), "absent": kinds.count("absent"),
           "disagree+change": kinds.count("disagree") + kinds.count("change")}
    if got != COUNTS:
        out.append(f"counts {got} != {COUNTS}")
    for q in questions:
        if q["lang"] not in ("en", "fr"):
            out.append(f"{q['id']}: lang {q['lang']}")
        if q["kind"] == "answer":
            for name, run in rs.items():
                out += [f"{q['id']} {name}: {a} lacks {q['answer']}" for a in q["at"] if not holds(run, a, q["answer"])]
        elif q["kind"] == "disagree":
            if len({norm(v["answer"][0]) for v in q["values"]}) < 2:
                out.append(f"{q['id']}: the two values agree")
            for name, run in rs.items():
                out += [f"{q['id']} {name}: {v['file']} lacks {v['answer']}" for v in q["values"]
                        if not holds(run, v, v["answer"])]
        elif q["kind"] == "change":
            for name, run in rs.items():
                key = q[name]
                if key is None:
                    other = q["run2" if name == "run1" else "run1"]
                    out += [f"{q['id']} {name}: {a['file']} should be absent" for a in other["at"]
                            if a["file"] in run[0] or a["file"] in run[1]]
                else:
                    out += [f"{q['id']} {name}: {a} lacks {key['answer']}" for a in key["at"]
                            if not holds(run, a, key["answer"])]
            if q["run1"] and q["run2"] and norm(q["run1"]["answer"][0]) == norm(q["run2"]["answer"][0]):
                out.append(f"{q['id']}: no change")
        elif q["kind"] == "absent":
            if q["why"].startswith("skipped"):
                skipped = norm((SRC / "documents_skipped.txt").read_text(encoding="utf-8"))
                if q.get("leak") and not any(norm(x) in skipped for x in q["leak"]):
                    out.append(f"{q['id']}: its leak forms are not in the skipped files")
        else:
            out.append(f"{q['id']}: kind {q['kind']}")
    return out


def load() -> list[dict]:
    return [json.loads(l) for l in (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    qs = load()
    bad = problems(qs)
    for b in bad:
        print(b)
    by = {}
    for q in qs:
        by[(q["kind"], q["lang"])] = by.get((q["kind"], q["lang"]), 0) + 1
    print(f"{len(qs)} questions, {len(bad)} problems; by kind and language: {dict(sorted(by.items()))}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
