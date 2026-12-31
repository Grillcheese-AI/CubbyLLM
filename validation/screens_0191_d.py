"""Order 0191, the screens before any shard: screens 6, 7 and 8, against 0134's held reads and the mix's books.

**0134's held reads, as 0134's own code defines them** (`history_1m_shocks`, `exp_history_0134_1m`): step 1m's shocks
(EM-DAT's storms, floods and droughts, HazEL's earthquakes and eruptions, above their floors), scored when they start
from 2020-01, or in a held-out country (sha256 of its ISO3 starts 0-3) from the B1 history's first usable month
(1979-07); and 2026, held whole. 1i's held units (Mitchell's country units, PAGES 2k's South America) are counted
beside, not dropped: those reads are of data series, and a ruling decides whether text about them counts.
6. **NYT and the history file against them:** a record dated 2026 goes out; so does one dated in a scored shock's
   B1 window (its month or the next) that names the shock's country and its kind. 1i's held units are counted.
7. **The history file against the mix's books:** each epub record's `source_filename` matched to the mix's files
   (`domains`, `verified_facts`) as `history_dups_0191` matches names; then its `source_text` against those files'
   text by 8-word runs. A record with half its runs or more in its book is the book again, and goes out.
8. **EM-DAT against them:** a record whose DisNo. is a scored shock's, or dated 2026, goes out (the shard's file is
   `public_emdat_incl_hist`). Counts only: EM-DAT is Nick's personal licence.

    python validation/screens_0191_d.py validation/logs/screens_0191_2026-12-31.json [--only 6,7,8]

Wired: STANDALONE (0191's screens; the shard build reads them).
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history_1m_shocks as K  # noqa: E402
import history_dups_0191 as HD  # noqa: E402
import screens_0191_a as A  # noqa: E402
import screens_0191_b as B  # noqa: E402

from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

TD = Path(A.value("CUBBY_TRAINING_DATA") or ".")
SCORE_FROM, B1_FROM = 2020 * 12, 1979 * 12 + 6
KIND_WORDS = {"earthquake": r"earthquake|quake|tremor|s[eé]isme", "eruption": r"erupt|volcan",
              "storm": r"storm|hurricane|typhoon|cyclone|tempête|ouragan", "flood": r"flood|inondation|deluge",
              "drought": r"drought|s[eé]cheresse|famine"}
HELD_UNITS = {"mitchell": (1845, r"\b(?:Austria|Austria-Hungary|Czechoslovakia|Hungary|France|Norway|Poland|Russia)\b",
                           r"harvest|famine|price|death|epidemic|trade|export|import"),
              "pages2k": (1800, r"\bSouth America\b", r"\bcold\b|frost|freez")}


def shocks():
    base = expand("$CUBBY_WORLDS")
    places, left = K.Places(f"{base}/cascades/events.sqlite"), Counter()
    sh = K.emdat(f"{base}/emdat/public_emdat_2026-12-21.xlsx", places, left) + K.hazel(base, places, left)
    scored = [s for s in sh if s.month >= SCORE_FROM or (s.month >= B1_FROM and K.held_out(places.key(s.fips)))]
    return sh, scored, places


def windows(scored, places) -> dict:
    """month -> [(country pattern, kind pattern)] for the months a scored shock's B1 window covers."""
    out = defaultdict(list)
    for s in scored:
        name = re.escape(places.at.get(s.fips, (s.fips,))[0])
        pat = (re.compile(rf"\b{name}\b", re.I), re.compile(KIND_WORDS[s.kind], re.I))
        for m in (s.month, s.month + 1):
            out[m].append(pat)
    return out


def held_unit_hits(text: str, year: int) -> list[str]:
    """The 1i held units the text names with their kind, after the unit's cut."""
    return [k for k, (cut, place, words) in HELD_UNITS.items()
            if year >= cut and re.search(place, text) and re.search(words, text, re.I)]


def _held_units(text: str, year: int, c: Counter) -> None:
    c.update(f"held_unit_{k}_counted" for k in held_unit_hits(text, year))


def in_window(text: str, months, win: dict) -> bool:
    return any(cp.search(text) and kp.search(text) for mm in months for cp, kp in win.get(mm, ()))


def nyt_records():
    """(pub_date, headline, abstract) of every record, the months in file order."""
    for p in sorted((TD / "temporal" / "nyt_data").glob("*_*.json")):
        d = json.load(open(p, encoding="utf-8"))
        for r in d if isinstance(d, list) else (d.get("response") or {}).get("docs", []):
            yield r.get("pub_date") or "", (r.get("headline") or {}).get("main") or "", r.get("abstract") or ""


def nyt_docs():
    for date, head, abstract in nyt_records():
        yield date, " ".join(filter(None, [head, abstract]))


def nyt_reason(date: str, text: str, win: dict) -> str | None:
    """Why a Times record goes out (screen 6 and Cowork's ruling of 03:14 on the held units), or None."""
    y, m = int(date[:4] or 0), int(date[5:7] or 1)
    if y >= 2026:
        return "2026"
    if in_window(text, (y * 12 + m - 1,), win):
        return "shock_window"
    h = held_unit_hits(text, y)
    return f"held_unit_{h[0]}" if h else None


def _yr(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def epub_records() -> list[dict]:
    d = json.load(open(TD / "temporal" / "historical" / "epub_pdf_consolidated.json", encoding="utf-8"))
    return d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))


def epub_text(r: dict) -> str:
    return " ".join(map(str, [r.get("title"), r.get("source_text"), r.get("entities")]))


def epub_months(r: dict) -> set:
    y0, y1 = _yr(r.get("earliest_date_year")), _yr(r.get("latest_date_year"))
    return {mm for y in range(max(y0, 1979), min(y1, 2025) + 1) for mm in range(y * 12, y * 12 + 12)}


def epub_reason(r: dict, win: dict) -> str | None:
    """Why a history record goes out (screen 6 and the ruling of 03:14), or None."""
    text, y0 = epub_text(r), _yr(r.get("earliest_date_year"))
    if _yr(r.get("latest_date_year")) >= 2026:
        return "2026"
    if in_window(text, epub_months(r), win):
        return "shock_window"
    h = held_unit_hits(text, y0)
    return f"held_unit_{h[0]}" if h else None


def screen6() -> dict:
    _, scored, places = shocks()
    win, out = windows(scored, places), {}
    c = Counter()
    for date, text in nyt_docs():
        c["records"] += 1
        y, m = int(date[:4] or 0), int(date[5:7] or 1)
        if y >= 2026:
            c["out_2026"] += 1
            continue
        if in_window(text, (y * 12 + m - 1,), win):
            c["out_shock_window"] += 1
        _held_units(text, y, c)
    out["nyt_data"] = dict(c)
    e = Counter()
    for r in epub_records():
        e["records"] += 1
        text, y0 = epub_text(r), _yr(r.get("earliest_date_year"))
        if _yr(r.get("latest_date_year")) >= 2026:
            e["out_2026"] += 1
            continue
        if in_window(text, epub_months(r), win):
            e["out_shock_window"] += 1
        _held_units(text, y0, e)
    out["epub_pdf_consolidated"] = dict(e)
    out["scored_shocks"] = len(scored)
    return out


def _files_by_name(root: str, skip: str | None = None) -> dict:
    out = defaultdict(list)
    for d, _, fs in os.walk(root):
        if skip and os.path.abspath(d).startswith(os.path.abspath(skip)):
            continue
        for f in fs:
            if not f.startswith("_") and f.lower().endswith(".txt"):
                out[HD.norm(f)].append(os.path.join(d, f))
    return out


def epub_repeats(records: list[dict]) -> tuple[set, Counter]:
    """The records (by position) with half or more of their 8-word runs in the book they name, and the counts."""
    dom = expand("$CUBBY_DATASETS/domains")
    names = _files_by_name(dom)
    words = defaultdict(set)
    for n in names:
        for w in n:
            words[w].add(n)
    cache, c, rep = {}, Counter(), set()

    def book_runs(n):
        if n not in cache:
            paths = names.get(n) or [p for m in set.intersection(*(words.get(w, set()) for w in n)) for p in names[m]]
            hs = [h for p in paths[:8] for h in B.runs(open(p, encoding="utf-8", errors="replace").read())]
            cache[n] = np.unique(np.array(hs, dtype=np.uint64))
        return cache[n]
    for k, r in enumerate(records):
        c["records"] += 1
        n = HD.norm(r.get("source_filename") or "")
        if not n or not (n in names or (len(n) >= 3 and set.intersection(*(words.get(w, set()) for w in n)))):
            continue
        c["book_matched_by_name"] += 1
        q = np.array(B.runs(str(r.get("source_text") or "")), dtype=np.uint64)
        br = book_runs(n)
        if not q.size or not br.size:
            continue
        i = np.searchsorted(br, q).clip(max=br.size - 1)
        f = float((br[i] == q).mean())
        c["any_run_in_its_book"] += f > 0
        c["out_half_in_its_book"] += f >= 0.5
        if f >= 0.5:
            rep.add(k)
    c["books_read"] = len(cache)
    return rep, c


def screen7() -> dict:
    _, c = epub_repeats(epub_records())
    return {**c, "kept": c["records"] - c["out_half_in_its_book"]}


EMDAT = "$CUBBY_WORLDS/emdat/public_emdat_incl_hist_2026-12-21.xlsx"


def emdat_reason(r: dict, ids: set) -> str | None:
    """Why an EM-DAT record goes out (screen 8): one of 1m's scored shocks, or dated 2026; else None."""
    if r.get("DisNo.") in ids:
        return "scored_shock"
    return "2026" if (K._int(r.get("Start Year")) or 0) >= 2026 else None


def screen8() -> dict:
    from xlsx_rows import rows
    _, scored, places = shocks()
    ids = {s.src for s in scored if s.kind in ("storm", "flood", "drought")}
    c = Counter()
    for r in rows(expand(EMDAT)):
        c["records"] += 1
        y, why = K._int(r.get("Start Year")) or 0, emdat_reason(r, ids)
        if why:
            c[f"out_{why}"] += 1
        elif y >= 2020 or K.held_out(str(r.get("ISO"))):
            c["beside_held_country_or_scored_years_not_a_shock"] += 1
    c["out"] = c["out_scored_shock"] + c["out_2026"]
    return {**c, "scored_emdat_shocks": len(ids), "kept": c["records"] - c["out"]}


if __name__ == "__main__":
    args = sys.argv[1:]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else ["6", "7", "8"]
    A.run(args[0], only, {"6": screen6, "7": screen7, "8": screen8})
