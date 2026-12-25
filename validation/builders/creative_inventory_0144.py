"""creative_inventory_0144 -- order 0144, step 3: the public-domain fiction, plays and poems on disk, counted.

    python validation/builders/creative_inventory_0144.py validation/logs/creative_inventory_0144_<date>.json \
        <grillcheese_bbpe128k.json>

The order's rule: public-domain fiction, plays and poems only, published before 1929, tagged ``world: fiction``.
No file on disk carries a publication year, so each Gutenberg text is classed by the people named on it (authors,
translators, editors: from its ``<id>_metadata.json``, else from Gutenberg's catalog, ``$CUBBY_WORLDS/_catalog``):
- ``before_1929``: Gutenberg marks it free of copyright and every named person died before 1929, so it was published
  before 1929;
- ``pg_us_public``: Gutenberg marks it free of US copyright, but someone named on it died in 1929 or later, or has no
  death year: published before 1929 or not renewed, which the disk cannot tell apart;
- ``not_gutenberg``: no Gutenberg id or no catalog row (a book of the collections, or a screenplay): out (held, not
  cleared).
A text is creative when its folder is fiction, poetry or drama, or (in the unclassified folder) when its subjects or
shelves name fiction, drama, poetry, plays, stories or tales. A Gutenberg id in two folders counts once. Tokens are
the whole files' in the base's tokenizer. Only counts are written.

Wired: STANDALONE (an inventory; nothing imports it).
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

__wiring__ = "STANDALONE"

FOLDERS = [("domains/fiction", True), ("domains/poetry", True), ("domains/drama", True),
           ("domains/gutemberg_books_unclassified", None), ("gutenberg_plays_modern", True), ("gutenberg_extra", True)]
CREATIVE_WORDS = re.compile(r"fiction|drama|poetry|poems|plays|stories|tales|novel", re.I)
YEARS = re.compile(r"(?:(\d{3,4})\??|\?)\s*-\s*(\d{3,4})\??|\bd\. (\d{3,4})|-(\d{3,4})\b")


def people_died(names: str) -> list:
    """The death years in a catalog ``Authors`` field (``Austen, Jane, 1775-1817; ...``); None for a person
    whose death year is not given."""
    out = []
    for person in filter(None, (p.strip() for p in names.split(";"))):
        m = YEARS.search(person)
        died = next((g for g in (m.groups()[1:] if m else ()) if g), None)
        out.append(int(died) if died else None)
    return out


def catalog(path: str) -> dict:
    rows = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("Text#", "").isdigit():
                rows[int(r["Text#"])] = r
    return rows


def describe(folder_creative, path: str, cat: dict) -> dict:
    stem = os.path.splitext(os.path.basename(path))[0]
    meta_path = os.path.join(os.path.dirname(path), f"{stem}_metadata.json")
    gid = int(stem) if stem.isdigit() else None
    d = {"id": gid, "bytes": os.path.getsize(path)}
    if gid is None or (gid not in cat and not os.path.isfile(meta_path)):
        return dict(d, tier="not_gutenberg", creative=bool(folder_creative), lang="?")
    if os.path.isfile(meta_path):
        m = json.load(open(meta_path, encoding="utf-8"))
        died = []
        for people in (m.get("authors"), m.get("translators")):       # Gutendex's records, or a catalog string
            if isinstance(people, str):
                died += people_died(people)
            else:
                died += [a.get("death_year") if isinstance(a, dict) else None for a in people or []]
        free = m.get("copyright") is False or str(m.get("licence", "")).startswith("Public domain")
        langs = m.get("languages") or (cat.get(gid, {}).get("Language") or "en").split(";")
        lang = langs[0] if isinstance(langs, list) else str(langs)
        words = " ".join(m.get("subjects") or []) + " " + " ".join(m.get("bookshelves") or [])
    else:
        r = cat[gid]
        died, free, lang = people_died(r.get("Authors", "")), True, (r.get("Language") or "?").split(";")[0]
        words = f"{r.get('Subjects', '')} {r.get('Bookshelves', '')}"
    if not free:
        tier = "copyright"
    elif died and all(y is not None and y < 1929 for y in died):
        tier = "before_1929"
    else:
        tier = "pg_us_public"
    creative = folder_creative if folder_creative is not None else bool(CREATIVE_WORDS.search(words))
    return dict(d, tier=tier, creative=creative, lang=lang)


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from cubbyllm.local_paths import value
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        raise SystemExit("usage: creative_inventory_0144.py <out.json> <grillcheese_bbpe128k.json>")
    tk = Tokenizer.from_file(args[1])
    ds, worlds = value("CUBBY_DATASETS") or "", value("CUBBY_WORLDS") or ""
    cat = catalog(os.path.join(worlds, "_catalog", "pg_catalog.csv"))
    seen, groups, dup = set(), {}, 0
    for rel, folder_creative in FOLDERS:
        root = os.path.join(ds, *rel.split("/"))
        files = sorted(f for f in os.listdir(root) if f.endswith(".txt")) if os.path.isdir(root) else []
        for i in range(0, len(files), 32):
            batch = [describe(folder_creative, os.path.join(root, f), cat) for f in files[i:i + 32]]
            texts = [open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in files[i:i + 32]]
            lens = [len(e.ids) for e in tk.encode_batch(texts, add_special_tokens=False)]
            for d, n in zip(batch, lens):
                if d["id"] is not None and d["id"] in seen:
                    dup += 1
                    continue
                if d["id"] is not None:
                    seen.add(d["id"])
                lang = d["lang"] if d["lang"] in ("en", "fr") else "other"
                key = f"{rel}|{d['tier']}|{'creative' if d['creative'] else 'not creative'}|{lang}"
                g = groups.setdefault(key, {"files": 0, "bytes": 0, "tokens": 0})
                g["files"], g["bytes"], g["tokens"] = g["files"] + 1, g["bytes"] + d["bytes"], g["tokens"] + n
        print(f"{rel}: {len(files)} files", flush=True)
    total = {}
    for key, g in groups.items():
        _rel, tier, kind, lang = key.split("|")
        t = total.setdefault(f"{tier}|{kind}|{lang}", {"files": 0, "tokens": 0})
        t["files"], t["tokens"] = t["files"] + g["files"], t["tokens"] + g["tokens"]
    out = {"tokenizer": "grillcheese_bbpe128k", "rule": __doc__.split("\n\n")[1].replace("\n", " "),
           "duplicate_ids_skipped": dup, "groups": dict(sorted(groups.items())), "by_tier_kind_lang": dict(sorted(total.items()))}
    json.dump(out, open(args[0], "w", encoding="utf-8"), indent=1)
    for k, t in sorted(total.items()):
        print(f"{k:45s} {t['files']:>6,} files {t['tokens'] / 1e6:>9.1f}M tokens")
    print("duplicate ids skipped:", dup)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
