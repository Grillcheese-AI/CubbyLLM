"""Order 0109 part 3: the entity lines -- a two-language who's-who from the hot Wikidata store, as the `entities` shard.

Input: `wdstore sitelinked` (one JSON line an entity with an English or French Wikipedia page: its EN / FR / `mul`
names, its kinds, its truthy dated statements with each value's precision and calendar). Per language where the
entity has a label (the language's own, else its `mul` label), one line:

    label — description · aka alias, alias · reality:<Era> · <years> · <facts>

- **description:** the language's own; none, left out. **aka:** the language's aliases then the `mul` ones, the
  store's order, the label and repeats dropped, at most five.
- **years** from the entity's own truthy dates, the first group it has: birth and death (P569, P570); inception and
  end (P571, P576); publication (P577); point in time (P585); start and end (P580, P582). Year precision or finer
  only (a decade or a century: not said); two values of one property in different years: not said (never a pick).
  The store keeps the dump's numbering (XSD 1.1, year 0 = 1 BC), so a literal year y <= 0 is year 1 - y BC.
- **era** by `cubbyllm.worlds.books.era_of_year` (the store's world ids); a span that ends in a later era carries both,
  the earlier first. No year: no era and no years, never a guess.
- **facts** (Nick, 0109: more coverage): the item-valued statements, named by label (`entity_facts_0109`).
- Input may be `wdstore sitelinked ... all`: entities without a page too (labelled, described, not a bulk kind).

The shard: each entity one document (its EN line, then its FR line, then `</s>`), in the order of SHA-256 of
`0109:entity:<Q-id>` (a shuffle that every run repeats); the held-out tail is every entity whose hash starts `00`
(whole entities, both languages, never in training). Written: `entities.u32`, `entities_meta.json` (counts, the tail's
length) and `entities_probe.jsonl` (1,000 held-out dated entities: the EN line up to `reality:` and the true era, for
the era probe).

  python validation/builders/entity_lines_0109.py <sitelinked.jsonl> <out dir> [--tokenizer <json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cubbyllm.worlds.books import era_of_year  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import entity_facts_0109 as F  # noqa: E402

LABELS: dict = {}          # Q-id -> (en, fr, mul) labels of the ids the facts name; main() fills it

__wiring__ = "STANDALONE"

GROUPS = ((569, 570), (571, 576), (577, None), (585, None), (580, 582))
ERAS = ("Prehistory", "AncientClassical", "MiddleAges", "EarlyModern", "Modern")
HELD = "00"
PROBE = 1000


def _year(lit: str, precision) -> int | None:
    """The literal's year, BC as negative (1 BC = -1), at year precision or finer; else None."""
    if precision is None or int(precision) < 9:
        return None
    body = lit.lstrip("+")
    neg = body.startswith("-")
    try:
        y = int(body.lstrip("-").split("-", 1)[0])
    except ValueError:
        return None
    if neg or y == 0:
        return -(1 + y) if neg else -1           # XSD 1.1: -0099 is 100 BC, 0000 is 1 BC
    return y


def one(times: list, pid: int) -> int | None:
    """The property's year when every truthy value of it gives the same one; else None."""
    ys = {_year(lit, prec) for p, lit, prec, _cal in times if p == pid}
    return ys.pop() if len(ys) == 1 and None not in ys else None


def span(times: list) -> tuple[int | None, int | None]:
    """(start, end) years from the first group the entity has a year in."""
    for a, b in GROUPS:
        s, e = one(times, a), (one(times, b) if b else None)
        if s is not None or e is not None:
            return s, e
    return None, None


def say(y: int) -> str:
    return f"{-y} BC" if y < 0 else str(y)


def when(times: list) -> str:
    """`reality:<Era> · <years>`, or '' with no year."""
    s, e = span(times)
    if s is None and e is None:
        return ""
    eras = [era_of_year(y) for y in (s, e) if y is not None]
    eras = [x for i, x in enumerate(eras) if x not in eras[:i]]
    if e is None or s == e:
        years = say(s)
    elif s is None:
        years = f"–{say(e)}"
    else:
        years = f"{say(s)}–{say(e)}"
    return " · ".join([*(f"reality:{x}" for x in eras), years])


def line(ent: dict, lang: str) -> str | None:
    """The entity's line in ``lang`` ('en' or 'fr'), or None when it has no label there (nor a `mul` one)."""
    names = ent.get("names") or []
    lab = next((t for l, k, t in names if l == lang and k == 0), None) or next((t for l, k, t in names if l == "mul" and k == 0), None)
    if not lab:
        return None
    desc = next((t for l, k, t in names if l == lang and k == 2), None)
    aka = []
    for src in (lang, "mul"):
        for l, k, t in names:
            if l == src and k == 1 and t != lab and t not in aka:
                aka.append(t)
    parts = [f"{lab} — {desc}" if desc else lab]
    if aka:
        parts.append("aka " + ", ".join(aka[:5]))
    w = when(ent.get("times") or [])
    if w:
        parts.append(w)
    fx = F.say_facts(ent.get("facts") or [], LABELS, lang)
    if fx:
        parts.append(fx)
    return " · ".join(p.replace("\n", " ") for p in parts)


def doc(ent: dict) -> str:
    return "\n".join(x for x in (line(ent, "en"), line(ent, "fr")) if x)


def key(qid: str) -> str:
    return hashlib.sha256(f"0109:entity:{qid}".encode()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--batch", type=int, default=20000)
    a = ap.parse_args(argv)
    os.environ.setdefault("RAYON_NUM_THREADS", "6")
    import numpy as np
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    tk = Tokenizer.from_file(a.tokenizer or expand(r"$CUBBY_MODELS\base450m\grilly\tokenizer.json"))
    eos = tk.token_to_id("</s>")
    LABELS.update(F.labels(a.src, F.wanted(a.src)))
    print(f"  {len(LABELS):,} labels for the facts", flush=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "_buckets"
    tmp.mkdir(exist_ok=True)
    files = {f"{i:02x}": open(tmp / f"{i:02x}.jsonl", "w", encoding="utf-8") for i in range(256)}
    n = {"entities": 0, "with_a_line": 0, "lines_en": 0, "lines_fr": 0, "dated": 0}
    for raw in open(a.src, encoding="utf-8"):
        ent = json.loads(raw)
        n["entities"] += 1
        d = doc(ent)
        if not d:
            continue
        n["with_a_line"] += 1
        n["lines_en"] += line(ent, "en") is not None
        n["lines_fr"] += line(ent, "fr") is not None
        w = when(ent.get("times") or [])
        n["dated"] += bool(w)
        h = key(ent["id"])
        files[h[:2]].write(json.dumps({"h": h, "id": ent["id"], "doc": d, "era": w.split(" · ")[0][8:] if w else ""},
                                      ensure_ascii=False) + "\n")
    for f in files.values():
        f.close()
    order = [f"{i:02x}" for i in range(1, 256)] + [HELD]
    tokens, held_tokens, held_ents, probe = 0, 0, 0, []
    with open(out / "entities.u32.tmp", "wb") as w:
        for b in order:
            rows = sorted((json.loads(l) for l in open(tmp / f"{b}.jsonl", encoding="utf-8")), key=lambda r: r["h"])
            rows = [r for i, r in enumerate(rows) if i == 0 or r["h"] != rows[i - 1]["h"]]   # a resumed pass: an entity once
            for i in range(0, len(rows), a.batch):
                chunk = rows[i:i + a.batch]
                ids = []
                for enc in tk.encode_batch([r["doc"] for r in chunk], add_special_tokens=False):
                    ids.extend(enc.ids)
                    ids.append(eos)
                np.asarray(ids, dtype=np.uint32).tofile(w)
                tokens += len(ids)
                if b == HELD:
                    held_tokens += len(ids)
            if b == HELD:
                held_ents = len(rows)
                for r in rows:
                    first = r["doc"].split("\n")[0]
                    if r["era"] and "reality:" in first and len(probe) < PROBE:
                        probe.append({"id": r["id"], "prefix": first[:first.index("reality:") + len("reality:")],
                                      "era": r["era"]})
    os.replace(out / "entities.u32.tmp", out / "entities.u32")
    with open(out / "entities_probe.jsonl", "w", encoding="utf-8") as f:
        for p in probe:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    meta = {"order": "0109", **n, "tokens": tokens, "held_out_tokens": held_tokens, "held_out_entities": held_ents,
            "probe": len(probe), "held_out_rule": "SHA-256 of 0109:entity:<Q-id> starts 00", "eos": eos}
    (out / "entities_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
