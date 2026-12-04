"""build_b2_test -- order 0095: the B2 book's keyed exercises as a test scored with no generation.

Reads the book's text (``--src``; the book is on the rights tracker as to buy: nothing of it enters the repository or a
corpus), parses its exercises and key (``b2_book``), builds the scoreable items (``b2_items``: four options, circle the
correct word, a gap-fill from a word box) and writes, beside the source in ``_b2_test/``:

  items.jsonl        one item a line: id, section, exercise, number, kind, area, sentences (the keyed one first), chance
  hand_sample.md     30 items drawn (seeded) with the source's item text and key beside the sentences built from them,
                     for the hand check (the acceptance: 28 of 30 right, or the order stops before the read)

and the counts only (no item text) to ``validation/logs/build_b2_test_<date>.json``: sections, exercises, items, the
key's join, the scoreable items by kind, the drops by reason (a lost gap among them), the not-scored exercises by task.

  python validation/builders/build_b2_test.py --src "<the book's .txt>"

Wired: STANDALONE (order 0095; ``validation/exp_0095_b2.py`` reads ``items.jsonl``).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import random
import re
import sys

__wiring__ = "STANDALONE"
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE)]
import b2_book as B  # noqa: E402
import b2_items as I  # noqa: E402

MARK = re.compile(r"\((\d{1,2})\)")


def kind_of(d: dict) -> str | None:
    """The exercise's scoreable kind, or None (not scored)."""
    task = d["task"].lower()
    items = list(d["items"].values())
    if re.search(r"\bform\b|rewrite|extra word in|the extra word|incorrect|necessary|in bold", task) \
            or task.startswith(("match", "write", "correct", "find")):
        return None                                  # a changed form, a rewrite, an error hunt: not a choice
    if items and sum(bool(I.OPTS.search(x)) for x in items) >= len(items) / 2:
        return "four"
    if task.startswith(("circle", "choose", "underline")) and (
            (items and sum("/" in x for x in items) >= len(items) / 2)
            or (not items and passage(d) and "/" in passage(d))):
        return "circle"
    if d["box"] and ("box" in task or "complete" in task):
        return "box"
    return None


def passage(d: dict) -> str | None:
    """The passage the gaps are in, its title lines (no lower-case letter) left out."""
    body = " ".join(x for x in d["body"] if re.search(r"[a-z]", x))
    return body if len(MARK.findall(body)) >= 2 else None


def fills(d: dict, kind: str, keys: dict) -> dict:
    """The keyed word of each gap in a passage ({n: text}), to fill the gaps beside the one scored."""
    out = {}
    for n, ans in keys.items():
        if kind == "four":
            m = I.OPTS.search(d["items"].get(n, ""))
            k = ans.strip()[:1]
            if m and k in "ABCD" and k:
                out[n] = m.groups()["ABCD".index(k)].strip()
        else:
            out[n] = ans.split("/")[0].strip()
    return out


def build(L: list[str]) -> tuple[list[dict], dict]:
    book, key, area = B.book(L), B.key(L), B.area(L)
    items, drops, not_scored = [], collections.Counter(), collections.Counter()
    by_kind, n_items, joined = collections.Counter(), 0, 0
    for sec, exs in book.items():
        for ex, d in exs.items():
            keys = key.get(sec, {}).get(ex, {})
            n_items += len(d["items"]) or len(MARK.findall(" ".join(d["body"])))
            joined += sum(n in keys for n in d["items"])
            kind = kind_of(d)
            body = passage(d)
            if kind in ("box", "circle") and body and not d["items"]:
                d = dict(d, items={int(n): "" for n in dict.fromkeys(MARK.findall(body))})
            if kind is None:
                not_scored[d["task"].split()[0]] += max(len(d["items"]), len(MARK.findall(" ".join(d["body"]))))
                continue
            fill = fills(d, kind, keys) if body else {}
            for n, text in d["items"].items():
                ans = keys.get(n)
                if ans is None:
                    drops["no key"] += 1
                    continue
                if body and kind == "circle":
                    got = I.passage_circle(body, n, keys)
                    if isinstance(got, str):
                        drops[got] += 1
                        continue
                    got = [got]
                elif body and (kind == "box" or not I.GAP.search(text)):
                    carrier = I.passage_sentence(body, n, fill)
                    if carrier is None:
                        drops["passage gap not found"] += 1
                        continue
                    text = f"{carrier} {text}".strip() if kind == "four" else carrier
                if not (body and kind == "circle"):
                    got = I.four(text, ans) if kind == "four" else I.box(text, ans, d["box"]) if kind == "box" \
                        else I.circle(text, ans)
                if isinstance(got, str):
                    drops[got] += 1
                    continue
                for c, sents in enumerate(got if kind == "circle" else [got]):
                    rid = f"{sec}/{ex}/{n}" + (chr(97 + c) if kind == "circle" and len(got) > 1 else "")
                    items.append({"id": rid, "section": sec, "exercise": ex, "n": n, "kind": kind,
                                  "area": area.get(sec, sec.rsplit(" ", 1)[0]), "sentences": sents,
                                  "chance": round(1 / len(sents), 4), "passage": bool(body)})
                    by_kind[kind] += 1
    counts = {"sections": len(book), "exercises": sum(len(v) for v in book.values()), "items": n_items,
              "items_with_a_key": joined, "key_answers": sum(len(e) for v in key.values() for e in v.values()),
              "scoreable": dict(by_kind), "scoreable_total": sum(by_kind.values()),
              "by_options": dict(collections.Counter(len(r["sentences"]) for r in items)),
              "dropped": dict(drops), "not_scored_by_task": dict(not_scored.most_common())}
    return items, counts


def sample(items: list[dict], book: dict, key: dict, n: int, seed: int) -> str:
    rng = random.Random(seed)
    pick = rng.sample(items, min(n, len(items)))
    out = ["# Order 0095: the hand sample (off-repo; the book's text)", "",
           "Each: the item as parsed from the book, its key, and the sentences built (the keyed one first).", ""]
    for i, r in enumerate(pick, 1):
        d = book[r["section"]][r["exercise"]]
        out += [f"## {i}. {r['id']} ({r['kind']}, {r['area']})", f"- task: {d['task']}",
                f"- box: {' • '.join(d['box'])}" if d["box"] else "- box: none",
                f"- item: {d['items'].get(r['n'], '(in the passage)')}",
                f"- key: {key[r['section']][r['exercise']].get(r['n'])}"]
        out += [f"  {'+' if j == 0 else '-'} {s}" for j, s in enumerate(r["sentences"])] + [""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--seed", type=int, default=95)
    a = ap.parse_args()
    src = pathlib.Path(a.src)
    raw = src.read_bytes()
    L = B.lines(raw.decode("utf-8", errors="replace"))
    items, counts = build(L)
    out = src.parent / "_b2_test"
    out.mkdir(exist_ok=True)
    with (out / "items.jsonl").open("w", encoding="utf-8") as f:
        for r in items:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "hand_sample.md").write_text(sample(items, B.book(L), B.key(L), 30, a.seed), encoding="utf-8")
    counts.update(source_sha256=hashlib.sha256(raw).hexdigest(), date=datetime.date.today().isoformat())
    log = ROOT / "validation" / "logs" / f"build_b2_test_{counts['date']}.json"
    log.write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=1), "\n->", out, "\n->", log)


if __name__ == "__main__":
    main()
