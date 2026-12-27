"""validation/count_0167.py -- order 0167's item 0: the 75 date-like values 0164's rule rejects, by class, before
anything is built. Logs and the store only: no set is read, nothing is sent to a card.

- **The values:** 0164's count file (`count_0164_<date>.json`, "every non-date", kind ``date-like``): a time
  relation's value that every reader refused and that holds a 3 or 4 digit run.
- **The classes** (Cowork's, in 0167's Why; rule-based, for the count only, not the reader item 1 builds):
  ``approximate`` ("c.", "ca.", "circa"); ``glued day`` (a word glued to eight digits, or to year, month and day
  joined by ``_``); ``glued month`` (a month's name glued to digits); ``alternatives and ranges`` (" or ", "/");
  ``uncertain digit`` ("?"); else ``no date``.
- **The store** (0164's way, `census_0163.Exact`): the items under the subject's name that hold the relation's
  property (one, several, none), and their dates as the store says them.
- **Spent:** a subject is spent when one of those items, or its name (case folded), is in any set already drawn: every
  ``.jsonl`` under the benches folder and the claim sets (``--spent`` folders and files).
- **What each form gives** (where each class's precision would come from, to be read by item 1's rules): the day the
  glued digits write and whether the calendar has it; each split of a glued month that gives a valid day and year;
  the approximate year (or month) and its era; the part every alternative shares; the decade of "191?". For a value
  whose subject the store holds once, whether the store's date falls inside what the form gives.

    python validation/count_0167.py --count validation/logs/count_0164_2026-12-26.json --spent <dir or file> ...
        --out validation/logs/count_0167_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import calendar
import collections
import glob
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))

__wiring__ = "STANDALONE"

MONTHS = [calendar.month_name[i] for i in range(1, 13)]
_MONTH = "|".join(MONTHS)
CLASSES = ("approximate", "glued day", "glued month", "alternatives and ranges", "uncertain digit", "no date")
WHERE = {
    "approximate": "the year after the mark (or its month and year), with its era (BC, BCE); precision year or month",
    "glued day": "the eight digits as year, month and day (or the three parts joined by _); precision day",
    "glued month": "the month's name, then the one split of the digits into a day and a year that the calendar has",
    "alternatives and ranges": "the part every alternative shares (its month, or its year); none if no year is shared",
    "uncertain digit": "the digits before the ?, as a decade",
    "no date": "none: four glued digits alone, or a run that is no day (item 1 leaves them rejected)",
}


def cls(v: str) -> str:
    s = v.strip()
    if re.match(r"(?i)^(c\.|ca\.|circa)\s*", s):
        return "approximate"
    if re.fullmatch(r"[A-Za-z]+(\d{8}|\d{1,4}_\d{1,2}_\d{1,2})", s):
        return "glued day"
    if re.fullmatch(rf"({_MONTH})\d+", s):
        return "glued month"
    if "?" in s:
        return "uncertain digit"
    if " or " in s or "/" in s:
        return "alternatives and ranges"
    return "no date"


def _day(y: int, m: int, d: int) -> str | None:
    return f"{y:04d}-{m:02d}-{d:02d}" if 1 <= m <= 12 and 1 <= d <= calendar.monthrange(max(y, 1), m)[1] else None


def _parts(s: str) -> list[str]:
    """Each alternative of an "or" / "/" value as an ISO prefix (year, year-month or day), the second filled from the
    first where it is shortened ("1740-04-08/09", "1692/93", "May 22 or 28, 1887")."""
    m = re.fullmatch(rf"({_MONTH}) (\d{{1,2}}) or (\d{{1,2}}), (\d{{3,4}})", s)
    if m:
        mo = MONTHS.index(m.group(1)) + 1
        return [f"{int(m.group(4)):04d}-{mo:02d}-{int(d):02d}" for d in (m.group(2), m.group(3))]
    a, b = re.split(r" or |/", s, maxsplit=1)
    if re.fullmatch(r"\d{1,2}", b) and re.fullmatch(r"\d{4}(-\d{2}){0,2}", a):
        b = a[: len(a) - len(b)] + b if "-" in a else a[:2] + b
    return [a, b]


def shared(parts: list[str]) -> str | None:
    if not all(re.fullmatch(r"\d{4}(-\d{2}){0,2}", p) for p in parts):
        return None
    common = parts[0].split("-")
    for p in parts[1:]:
        q = p.split("-")
        n = 0
        while n < min(len(common), len(q)) and common[n] == q[n]:
            n += 1
        common = common[:n]
    return "-".join(common) or None


def gives(v: str) -> dict:
    """What the form gives: the date (an ISO prefix) and its precision, or why not."""
    c, s = cls(v), v.strip()
    if c == "glued day":
        m = re.fullmatch(r"[A-Za-z]+(\d{4})(\d{2})(\d{2})", s) or re.fullmatch(r"[A-Za-z]+(\d{1,4})_(\d{1,2})_(\d{1,2})", s)
        d = _day(*(int(x) for x in m.groups()))
        return {"date": d, "precision": "day"} if d else {"not": "no such calendar day"}
    if c == "glued month":
        m = re.fullmatch(rf"({_MONTH})(\d+)", s)
        mo, digits = MONTHS.index(m.group(1)) + 1, m.group(2)
        cands = [(digits[:i], digits[i:]) for i in (1, 2) if len(digits) - i in (3, 4)]
        valid = [(y, _day(int(y), mo, int(d))) for d, y in cands]
        return {"splits": [x for _, x in valid if x], "precision": "day",
                "splits, no year with a leading 0": [x for y, x in valid if x and not y.startswith("0")]}
    if c == "approximate":
        m = re.match(rf"(?i)^(?:c\.|ca\.|circa)\s*(?:({_MONTH}) )?(\d{{1,4}})\s*(BCE|BC)?$", s)
        if not m:
            return {"not": "no year after the mark"}
        y = int(m.group(2)) * (-1 if m.group(3) else 1)
        mo = MONTHS.index(m.group(1)) + 1 if m.group(1) else None
        return {"year": y, "month": mo, "precision": "month" if mo else "year", "mark": "approximate"}
    if c == "alternatives and ranges":
        parts = _parts(s)
        sh = shared(parts)
        return {"alternatives": parts, "shared": sh, "mark": "uncertain",
                "precision": None if not sh else ("month" if sh.count("-") == 1 else "year" if "-" not in sh else "day")}
    if c == "uncertain digit":
        m = re.search(r"(\d{1,3})\?", s)
        return {"decade": f"{m.group(1)}0s" if m else None, "precision": "decade", "mark": "uncertain"}
    return {"not": "no date read"}


def iso(ymd: tuple) -> str:
    """A store date, (year, month or None, day or None) as `census_0163.said_date` gives it, as an ISO prefix."""
    y, m, d = ymd
    return ("-" if y < 0 else "") + f"{abs(y):04d}" + (f"-{m:02d}" if m else "") + (f"-{d:02d}" if m and d else "")


def inside(g: dict, store_date: str) -> bool | None:
    """Whether the store's date (an ISO prefix, at its precision) falls inside what the form gives."""
    if not store_date:
        return None
    if "date" in g:
        return store_date == g["date"] or g["date"].startswith(store_date)
    if g.get("splits"):
        return any(store_date == x for x in g["splits"])
    if "year" in g:
        neg = store_date.startswith("-")
        y = int(store_date.lstrip("-").split("-")[0]) * (-1 if neg else 1)
        return y == g["year"] and (g["month"] is None or store_date.split("-")[1:2] == [f"{g['month']:02d}"])
    if g.get("shared"):
        return store_date.startswith(g["shared"])
    if g.get("decade"):
        return store_date.startswith(g["decade"][:-2])
    return None


def spent_paths(roots: list[str]) -> list[str]:
    out = []
    for r in roots:
        out += [r] if os.path.isfile(r) else sorted(glob.glob(os.path.join(r, "**", "*.jsonl"), recursive=True))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", required=True, help="0164's count file")
    ap.add_argument("--spent", nargs="+", default=[], help="folders and files of the sets already drawn")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from census_0163 import Exact, store_values
    from lang_set_0166 import spent_of
    from loop_wrongs_0150 import Store
    rows = [x for x in json.load(open(a.count, encoding="utf-8"))["every non-date"] if x["kind"] == "date-like"]
    paths = spent_paths(a.spent)
    items, labels = spent_of(paths)
    st = Exact(Store())
    out, by = [], collections.defaultdict(collections.Counter)
    for x in rows:
        pid = int(x["pid"][1:])
        held = sorted(q for q in st.items(x["subject"]) if st.truthy(q, pid))
        dates = {q: [iso(v["date"]) for v in store_values(st, q, pid, "time")] for q in held}
        g, c = gives(x["value"]), cls(x["value"])
        spent = bool(set(held) & items) or x["subject"].lower() in labels
        one = dates[held[0]] if len(held) == 1 else []
        row = {**x, "class": c, "gives": g, "store items": held, "store dates": dates, "spent": spent,
               "store's date inside": (any(inside(g, d) for d in one) if one else None)}
        out.append(row)
        b = by[c]
        b["values"] += 1
        b[f"relation {x['relation']}"] += 1
        b[f"store: {'none' if not held else 'one' if len(held) == 1 else 'several'}"] += 1
        b["not spent"] += int(not spent)
        b["not spent, the store holds one"] += int(not spent and len(held) == 1)
        ins = row["store's date inside"]
        if ins is not None:
            b[f"one item: the store's date inside: {ins}"] += 1
    res = {"source": pathlib.Path(a.count).name, "spent sets": len(paths), "spent items": len(items),
           "spent labels": len(labels), "values": len(out),
           "by class": {c: {**dict(sorted(by[c].items())), "precision from": WHERE[c]} for c in CLASSES if c in by},
           "every value": sorted(out, key=lambda r: (CLASSES.index(r["class"]), r["value"]))}
    pathlib.Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("values", "spent sets", "spent items", "spent labels")}))
    for c, b in res["by class"].items():
        print(c, {k: v for k, v in b.items() if k != "precision from"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
