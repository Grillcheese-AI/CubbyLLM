"""validation/epidemics_lexicon_0134.py -- order 0134, step 1h, beside only and never a line (Cowork, 2026-12-23,
05:25 and 06:01): epidemics placed through the hand-made place table, from three sources. No model reads a passage.

    python validation/epidemics_lexicon_0134.py [--log <path>] [--workers 6]

- **The books:** the same files, word list, figurative blanks and dated-year rule as ``books_epidemics_0134``. A
  sentence is placed by ``data/cascades/places_1h.csv``: whole words, case-sensitive, a name preceded by its
  ``not_after`` word ("New Mexico") not counted. A sentence naming places in two regions is left unplaced.
- **Nick's events file** (``$CUBBY_DATASETS/domains/temporal_timelines_events/epub_pdf_consolidated.json``): only
  ``source_text``, the rule-parsed ``earliest_date_year`` and the GPE/LOC ``entities``. A record counts if its
  ``source_text`` holds a word from the list; its year is kept only if that year is written in its ``source_text``;
  its place is its GPE/LOC entities through the same table. A record whose text was already counted as a books
  mention (same letters, case and spacing aside, either inside the other) is dropped.
- **Chrystal's table** (``data/cascades/epidemics_chrystal_1h.csv``): its kept rows, every year from year_from to
  year_to.
- **Beside the line:** each source's (and their union's) era onset rates among polity-years whose region has a dated
  placed epidemic in that year, against those that have none (``history_1h_score.matched``, 1h's panel).
- **The log** holds counts only: placed shares, hits per name (so no one name can carry the read), by region. No
  passage, sentence or title is kept. The books are internal research only (Nick, 2026-12-23).
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import multiprocessing as mp
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

import books_epidemics_0134 as B  # noqa: E402

__wiring__ = "STANDALONE"

PLACES = ROOT / "data" / "cascades" / "places_1h.csv"
CHRYSTAL = ROOT / "data" / "cascades" / "epidemics_chrystal_1h.csv"
EVENTS = ("domains", "temporal_timelines_events", "epub_pdf_consolidated.json")


def lexicon(path: pathlib.Path = PLACES) -> list[tuple[str, str, str]]:
    """(name, region, not_after), longest names first."""
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return sorted(((r["name"], r["seshat_region"], r["not_after"]) for r in rows), key=lambda t: -len(t[0]))


def place(text: str, lex) -> tuple[str | None, list[str]]:
    """(region or None, names hit). Whole words, case-sensitive; two regions named means no place."""
    names, regions = [], set()
    for name, region, not_after in lex:
        for m in re.finditer(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text):
            if not_after and text[:m.start()].rstrip().endswith(not_after):
                continue
            names.append(name)
            regions.add(region)
            break
    return (next(iter(regions)) if len(regions) == 1 else None), names


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def sentences(text: str, lex) -> list[tuple[str, int, str | None, list[str], str]]:
    """(word, year, region, names, normalised sentence) for each dated epidemic sentence."""
    out = []
    for s in B._SENT.split(text):
        if len(s) > 2000:
            continue
        s1 = B.FIGURATIVE.sub(" ", s)
        m = B._WORD.search(s1)
        y = B.YEAR.search(s1) if m else None
        if not y:
            continue
        word = next(B._KEYS[i] for i in range(len(B._KEYS)) if m.group(f"w{i}"))
        region, names = place(s1, lex)
        out.append((word, int(y.group(1)), region, names, norm(s1)))
    return out


def _one(job):
    path, lex = job
    try:
        return sentences(pathlib.Path(path).read_text(encoding="utf-8", errors="replace"), lex)
    except OSError:
        return []


def events(records: list[dict], lex, seen: list[str]) -> tuple[list[tuple[int, str | None, list[str]]], dict]:
    """(year, region, names) for each epidemic record, with the counts of what was dropped and why."""
    out, why = [], collections.Counter()
    for r in records:
        text = r.get("source_text") or ""
        s1 = B.FIGURATIVE.sub(" ", text)
        if not B._WORD.search(s1):
            continue
        why["epidemic_word"] += 1
        y = r.get("earliest_date_year")
        if y is None or not 900 <= int(y) <= 1999:
            why["no_year_900_1999"] += 1
            continue
        if not re.search(rf"(?<!\d){int(y)}(?!\d)", text):
            why["year_not_in_text"] += 1
            continue
        n = norm(text)
        if any(len(x) > 20 and (x in n or n in x) for x in seen):
            why["already_counted"] += 1
            continue
        try:
            ents = json.loads(r.get("entities") or "{}")
        except ValueError:
            ents = {}
        joined = " ; ".join(ents.get("GPE", []) + ents.get("LOC", []))
        region, names = place(joined, lex)
        out.append((int(y), region, names))
    return out, dict(why)


def chrystal(path: pathlib.Path = CHRYSTAL) -> list[tuple[int, str]]:
    out = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["status"] == "kept":
            out += [(y, r["seshat_region"]) for y in range(int(r["year_from"]), int(r["year_to"]) + 1)]
    return out


def main() -> None:
    import exp_history_0134_1h as R
    import history_1h_data as D
    import history_1h_score as S
    from cubbyllm import local_paths
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--log")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    log = pathlib.Path(a.log or ROOT / "validation" / "logs" / f"epidemics_lexicon_0134_1h_{dt.date.today()}.json")
    if log.exists():
        raise SystemExit(f"{log.name} exists: read once")
    ds = pathlib.Path(local_paths.value("CUBBY_DATASETS"))
    books_env = local_paths.value("CUBBY_BOOKS")
    first = pathlib.Path(books_env.split(";")[0].split("|")[0]) if books_env else ds / B.BOOKS_DIR
    lex = lexicon()
    files, dup = B.books([first, ds / "domains" / "history"])
    found = []
    with mp.Pool(a.workers) as pool:
        for ms in pool.imap_unordered(_one, [(f, lex) for f, _ in files], chunksize=8):
            found += ms
    ev, why = events(json.load(open(ds.joinpath(*EVENTS), encoding="utf-8")), lex, [f[4] for f in found])
    ch = chrystal()
    srcs = {"books": [(f[1], f[2]) for f in found if f[2]], "events": [(y, g) for y, g, _ in ev if g],
            "chrystal": ch}
    srcs["union"] = sorted(set(srcs["books"]) | set(srcs["events"]) | set(ch))
    base = D.root()
    allpol, crises = D.polities(base), D.crises(base)
    with_crisis = {c["polity"] for c in crises}
    pol = {k: v for k, v in allpol.items() if k in with_crisis}
    onsets = R.onsets_of(crises)
    reads = {}
    for name, pairs in srcs.items():
        dated = collections.defaultdict(set)
        for y, g in pairs:
            dated[g].add(y)
        shocks = {k: dated.get(v["region"], set()) for k, v in pol.items()}
        panel, info = S.build(pol, onsets, shocks, {k: v["region"] for k, v in pol.items()})
        reads[name] = {"placed_years": len(set(pairs)), "by_region": dict(collections.Counter(
            g for _, g in set(pairs)).most_common()), "matched": S.matched(panel), "panel": info}
    hits = collections.Counter(n for f in found if f[2] for n in f[3])
    ehits = collections.Counter(n for _, g, ns in ev if g for n in ns)
    out = {"order": "0134", "step": "1h, beside only (lexicon)", "date": str(dt.date.today()),
           "books": len(files), "duplicates_dropped": dup, "book_mentions": len(found),
           "book_placed": sum(1 for f in found if f[2]),
           "book_two_regions": sum(1 for f in found if not f[2] and f[3]),
           "book_hits_per_name": dict(hits.most_common()), "events_counts": why, "events_kept": len(ev),
           "events_placed": sum(1 for _, g, _ in ev if g), "events_hits_per_name": dict(ehits.most_common()),
           "chrystal_years": len(ch), "reads": reads}
    log.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("book_mentions", "book_placed", "events_kept", "events_placed")}),
          "log", log)


if __name__ == "__main__":
    main()
