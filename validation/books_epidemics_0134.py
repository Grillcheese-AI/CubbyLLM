"""validation/books_epidemics_0134.py -- order 0134, step 1h, beside only and never a line (Cowork, 2026-12-23,
05:00): epidemics as the history books mention them, read by a fixed word list. No model reads a passage.

    python validation/books_epidemics_0134.py [--log <path>] [--workers 6]

The roots are ``$CUBBY_BOOKS``'s first folder (else ``$CUBBY_DATASETS/`` + ``BOOKS_DIR``) and ``$CUBBY_DATASETS/domains/history``. Every ``.txt`` is read once:
a file whose bytes hash the same as one already read is dropped. ``historical_facts.jsonl`` is never read.

- **A mention** is a sentence that holds a word from ``WORDS`` and a year from 900 to 1999 introduced by a
  preposition or "year" (``YEAR``), so that page numbers and counts are not taken as years. The first such year is
  the mention's date. Figurative uses (``FIGURATIVE``) are blanked before the words are looked for.
- **Its place** is a Seshat region named verbatim in the same sentence, else none. Most mentions have none, and the
  log says how many.
- **Beside the line:** each era's onset rate among polity-years whose region has a dated mention in that year, and
  among those that have none (``history_1h_score.matched``, the same panel as 1h).
- **The log** holds counts only: by word, century, top folder and region. No passage, sentence or title is kept.
  The books are internal research only (Nick, 2026-12-23).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import multiprocessing as mp
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

__wiring__ = "STANDALONE"

BOOKS_DIR = "HUGE_ENTITIES_HISTORICAL_VERIFIED_FACTS"   # $CUBBY_BOOKS's first folder, when it is not set

WORDS = {
    "plague": r"plague", "pestilence": r"pestilences?", "epidemic": r"epidemics?", "pandemic": r"pandemics?",
    "smallpox": r"small-?pox", "cholera": r"cholera", "typhus": r"typhus", "measles": r"measles",
    "influenza": r"influenza", "black death": r"black death", "sweating sickness": r"sweating sickness",
    "yellow fever": r"yellow fever", "bubonic": r"bubonic",
    "peste": r"peste", "épidémie": r"[ée]pid[ée]mies?", "pandémie": r"pand[ée]mies?", "variole": r"variole",
    "choléra": r"chol[ée]ra", "rougeole": r"rougeole", "grippe": r"grippe", "fièvre jaune": r"fi[èe]vre jaune",
    "mort noire": r"mort noire", "petite vérole": r"petite v[ée]role",
}
FIGURATIVE = re.compile(r"\b(?:plagued|plaguing|plagues|plaguy|an? plague (?:of|on|upon)|plague (?:on|upon) "
                        r"(?:you|him|her|it|them|thee)|peste soit)\b", re.I)
_WORD = re.compile(r"\b(" + "|".join(f"(?P<w{i}>{p})" for i, p in enumerate(WORDS.values())) + r")\b", re.I)
_KEYS = list(WORDS)
YEAR = re.compile(r"\b(?:in|of|from|to|until|till|by|during|after|before|since|circa|c\.|year|en|dès|depuis|vers|"
                  r"l'an|an)\s+(?:the\s+year\s+)?(9\d\d|1\d\d\d)\b(?![,.]?\d)", re.I)
_SENT = re.compile(r"(?<=[.!?])\s+|\n\s*\n")


def mentions(text: str, regions: list[str]) -> list[tuple[str, int, str | None]]:
    """(word, year, region or None) for each sentence that holds a word and a dated year."""
    out = []
    for s in _SENT.split(text):
        if len(s) > 2000:
            continue
        s1 = FIGURATIVE.sub(" ", s)
        m = _WORD.search(s1)
        if not m:
            continue
        y = YEAR.search(s1)
        if not y:
            continue
        word = next(_KEYS[i] for i in range(len(_KEYS)) if m.group(f"w{i}"))
        place = next((r for r in regions if re.search(r"\b" + re.escape(r) + r"\b", s1)), None)
        out.append((word, int(y.group(1)), place))
    return out


def _one(job):
    path, top, regions = job
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return top, None
    return top, mentions(text, regions)


def books(roots: list[pathlib.Path]) -> tuple[list[tuple[str, str]], int]:
    seen, out, dup = set(), [], 0
    for r in roots:
        for p in sorted(r.rglob("*.txt")):
            h = hashlib.sha1(p.read_bytes()).hexdigest()
            if h in seen:
                dup += 1
                continue
            seen.add(h)
            rel = p.relative_to(r).parts
            out.append((str(p), f"{r.name}/{rel[0] if len(rel) > 1 else '.'}"))
    return out, dup


def main() -> None:
    import exp_history_0134_1h as R
    import history_1h_data as D
    import history_1h_score as S
    from cubbyllm import local_paths
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--log")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    log = pathlib.Path(a.log or ROOT / "validation" / "logs" / f"books_epidemics_0134_1h_{dt.date.today()}.json")
    if log.exists():
        raise SystemExit(f"{log.name} exists: read once")
    ds = pathlib.Path(local_paths.value("CUBBY_DATASETS"))
    books_env = local_paths.value("CUBBY_BOOKS")
    first = pathlib.Path(books_env.split(";")[0].split("|")[0]) if books_env else ds / BOOKS_DIR
    roots = [first, ds / "domains" / "history"]
    base = D.root()
    allpol, crises = D.polities(base), D.crises(base)
    regions = sorted({p["region"] for p in allpol.values()}, key=len, reverse=True)
    files, dup = books(roots)
    found = []
    with mp.Pool(a.workers) as pool:
        for top, ms in pool.imap_unordered(_one, [(f, t, regions) for f, t in files], chunksize=8):
            for m in ms or []:
                found.append((top,) + m)
    by = lambda i: dict(collections.Counter(f[i] for f in found).most_common())
    dated = collections.defaultdict(set)
    for _, _, y, reg in found:
        if reg:
            dated[reg].add(y)
    with_crisis = {c["polity"] for c in crises}
    pol = {k: v for k, v in allpol.items() if k in with_crisis}
    shocks = {k: dated.get(v["region"], set()) for k, v in pol.items()}
    panel, info = S.build(pol, R.onsets_of(crises), shocks, {k: v["region"] for k, v in pol.items()})
    out = {"order": "0134", "step": "1h, beside only", "date": str(dt.date.today()), "roots": [r.name for r in roots],
           "books": len(files), "duplicates_dropped": dup, "mentions": len(found),
           "with_region": sum(1 for f in found if f[3]), "by_word": by(1),
           "by_century": dict(sorted(collections.Counter(f[2] // 100 * 100 for f in found).items())),
           "by_folder": by(0), "by_region": by(3), "matched": S.matched(panel), "panel": info}
    log.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("books", "duplicates_dropped", "mentions", "with_region")}), "log", log)


if __name__ == "__main__":
    main()
