"""validation/builders/articles_0144.py -- order 0144: a counted article table for the facts' labels (Cowork, 2026-12-24).

Wikidata's labels carry no article ("Roman Empire", "Arménie"), so a frame says "Byzantine Empire's country was Roman
Empire". This counts, in the Wikipedia text already on disk, what stands just before each label inside a sentence:
"the" or nothing in English; le, la, l', les or nothing in French (du and au count as le, des and aux as les, "de la"
and "à la" as la, "de l'" and "à l'" as l'). "en" is not counted (it drops the article: "en France"), nor are a, an, un and une (they say a
label is a common noun, not which definite article it takes; they count for the gender). A label keeps an
article when one form has at least ``MAJORITY`` of its counts and at least ``MIN_COUNT`` in all; else it is
**uncovered**, and the frames say it only where no article is needed. Gender (for "un"/"une") is counted the same way
from le / un / du / au against la / une.

Only counts are kept (``articles_0144.local.json``: label -> counts and the decision); no Wikipedia text is copied.

    python validation/builders/articles_0144.py --labels <labels.json> --text <wiki_en.txt> --text-fr <wiki_fr.txt>
        [--gb 2] [--out validation/builders/articles_0144.local.json]

Wired: STANDALONE (``frames_0144.say`` reads the table it writes).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import time

__wiring__ = "STANDALONE"

MAJORITY, MIN_COUNT = 2 / 3, 5
WORD = re.compile(r"\w+", re.U)
FR_BEFORE = {"le": "le", "du": "le", "au": "le", "la": "la", "les": "les", "des": "les", "aux": "les"}
FR_GENDER = {"le": "m", "du": "m", "au": "m", "un": "m", "la": "f", "une": "f"}
SKIP_BEFORE = {"en": {"a", "an"}, "fr": {"en", "un", "une"}}   # "en France" drops the article; "a"/"un" say the
#   label is a common noun (they count for the gender), not which definite article it takes: neither is evidence


def bare(label: str, lang: str) -> str:
    """The label without a leading article of its own ("The Buddha" -> "Buddha"); the table supplies one."""
    m = re.match(r"(?i)^(the) (.+)$" if lang == "en" else r"(?i)^(le|la|les) (.+)$|^([lL]['’])(.+)$", label)
    if not m:
        return label
    return m.group(2) if lang == "en" else (m.group(2) or m.group(4))


def index(labels) -> dict:
    """First word -> the labels it starts (longest first), for a scan of each line's words."""
    by: dict = collections.defaultdict(list)
    for lab in labels:
        w = WORD.match(lab)
        if w and w.start() == 0:
            by[w.group(0)].append(lab)
    for v in by.values():
        v.sort(key=len, reverse=True)
    return by


def _before(line: str, start: int, lang: str) -> str | None:
    """What stands just before the label: an article, "none", or None (a sentence start, or not evidence)."""
    head = line[:start]
    if not head.strip() or re.search(r"[.!?]\s*$", head):
        return None
    if lang == "fr" and re.search(r"(?:^|[\s(])[lL]['’]$", head):
        return "l'"
    if lang == "fr" and re.search(r"(?:^|[\s(])[dD]['’]$", head):
        return "none"
    words = head.split()
    w = words[-1].lower() if words else ""
    if w in SKIP_BEFORE[lang]:
        return None
    if lang == "en":
        return "the" if w == "the" else "none"
    if w == "la" and len(words) > 1 and words[-2].lower() in ("de", "à"):
        return "la"
    return FR_BEFORE.get(w, "none")


def count(lines, labels, lang: str, art: dict | None = None, gender: dict | None = None):
    """Add each label's counts from ``lines`` into ``art`` (label -> Counter of forms) and ``gender``."""
    art = art if art is not None else collections.defaultdict(collections.Counter)
    gender = gender if gender is not None else collections.defaultdict(collections.Counter)
    by = index(labels)
    for line in lines:
        for m in WORD.finditer(line):
            cands = by.get(m.group(0))
            if not cands:
                continue
            s = m.start()
            for lab in cands:
                e = s + len(lab)
                if line.startswith(lab, s) and (e == len(line) or not line[e].isalnum()):
                    got = _before(line, s, lang)
                    if got is not None:
                        art[lab][got] += 1
                    if lang == "fr":
                        prev = line[:s].split()[-1:] or [""]
                        g = FR_GENDER.get(prev[0].lower())
                        if g:
                            gender[lab][g] += 1
                    break
    return art, gender


def decide(c: collections.Counter) -> str | None:
    """The article a label takes ("the", "le", "la", "l'", "les" or "none"), or None: uncovered."""
    n = sum(c.values())
    if n < MIN_COUNT:
        return None
    form, k = c.most_common(1)[0]
    return form if k >= MAJORITY * n else None


def _lines(path: str, gb: float):
    cap, read = gb * 1e9, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            read += len(line)
            if read > cap:
                return
            yield line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True, help='{"en": [...], "fr": [...]}')
    ap.add_argument("--text", required=True)
    ap.add_argument("--text-fr", required=True)
    ap.add_argument("--gb", type=float, default=2.0)
    ap.add_argument("--langs", default="en,fr", help="the languages to count (one a process: run them side by side)")
    ap.add_argument("--out", default=str(pathlib.Path(__file__).with_name("articles_0144.local.json")))
    a = ap.parse_args(argv)
    labels = json.loads(pathlib.Path(a.labels).read_text(encoding="utf-8"))
    table, rep = {}, {}
    for lang, path in (("en", a.text), ("fr", a.text_fr)):
        if lang not in a.langs.split(","):
            continue
        t0 = time.time()
        bares = sorted({bare(x, lang) for x in labels[lang] if x})
        art, gender = count(_lines(path, a.gb), bares, lang)
        got = {b: {"article": decide(art.get(b, collections.Counter())), "counts": dict(art.get(b, {})),
                   "gender": decide(gender.get(b, collections.Counter())) if lang == "fr" else None} for b in bares}
        table[lang] = got
        covered = sum(v["article"] is not None for v in got.values())
        rep[lang] = {"labels": len(bares), "covered": covered, "coverage": round(covered / max(1, len(bares)), 4),
                     "by_article": dict(collections.Counter(v["article"] for v in got.values())),
                     "gb_read": a.gb, "seconds": round(time.time() - t0, 1)}
        print(lang, json.dumps(rep[lang]))
    pathlib.Path(a.out).write_text(json.dumps(table, ensure_ascii=False) + "\n", encoding="utf-8")
    pathlib.Path(a.out).with_suffix(".report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
