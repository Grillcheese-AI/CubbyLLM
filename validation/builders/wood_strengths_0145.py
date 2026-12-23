"""validation/builders/wood_strengths_0145.py -- order 0145: the clear-wood bending strengths as store facts.

    python validation/builders/wood_strengths_0145.py <wood handbook text> <out.json>

The text is ``pdftotext -layout`` of the USDA Forest Products Laboratory's Wood Handbook, 2021 edition
(FPL-GTR-282; a US government work). Its Table 5-3a ("Strength properties of some commercially important woods
grown in the United States (metric)") gives each species' modulus of rupture in static bending (kPa), green and at
12% moisture. Each row becomes a fact ``bending:wood:<species>`` = (Pa, "Wood Handbook FPL-GTR-282 (2021), Table 5-3a,
p. <page>, <moisture>"), the value as printed, never adjusted; the green value is kept apart from the 12% one, since
green wood is weaker. No value is written here: each is read from the table, and a row that does not read (a
missing modulus of rupture) is left out and counted. The out file goes beside the worlds store, never in the repo.

Wired: STANDALONE (a data builder; order 0145's facts).
"""
from __future__ import annotations

import json
import re
import sys

__wiring__ = "STANDALONE"

_MOIST = re.compile(r"^(?P<name>.*?)\s*\b(?P<m>Green|12%)\s+(?P<rest>.*)$")
_NUM = re.compile(r"(?<![\w,])\d{1,3}(?:,\d{3})+|\b\d+\.\d+\b|(?<![\w,])\d+(?![\w,])")


def _numbers(s: str) -> list[float]:
    return [float(x.replace(",", "")) for x in _NUM.findall(s)]


def _page(text: str, at: int) -> str:
    """The printed page label (e.g. 5-12) after ``at``: the next line that is only "5<dash>NN"."""
    m = re.search(r"^\s*(5\W\d{1,2})\s*$", text[at:], re.M)
    return m.group(1).replace("\u2011", "-").replace("\ufffd", "-") if m else "?"


_TOK = re.compile(r"(?<![\w,.])(?:\d{1,3}(?:,\d{3})+|\d+\.\d+|\d+|--)(?![\w,])")


def _mor(rest: str, nxt: str) -> float | None:
    """The modulus of rupture of one row. After the specific gravity a row holds 9 values (modulus of
    rupture, modulus of elasticity, work to maximum load, impact bending, compression parallel and
    perpendicular, shear, tension perpendicular, hardness; "--" for none). A row that shows only the
    last 6 has its first 3 on the next line. Any other count does not read (None)."""
    toks = _TOK.findall(rest)
    if not toks or "." not in toks[0]:
        return None
    after = toks[1:]
    if len(after) == 9:
        first = after[0]
    elif len(after) == 6 and not re.search(r"\b(Green|12%)\b", nxt):
        nx = _TOK.findall(nxt)
        if len(nx) != 3:
            return None
        first = nx[0]
    else:
        return None
    return None if first == "--" else float(first.replace(",", ""))


def read(text: str) -> tuple[list[dict], int]:
    """Rows of (species, moisture, modulus of rupture in kPa, page). A name line without numbers opens a
    group ("Ash"); a one-word name under it is a kind of it ("Black" -> "black ash"); a name with a comma
    ("Alder, red") stands alone and closes the group."""
    rows, skipped = [], 0
    for b in [m.start() for m in re.finditer(r"Table 5\W3a\. Strength properties", text)]:
        end = text.find("Table 5", b + 10)
        lines, page = text[b:end if end > 0 else len(text)].splitlines()[1:], _page(text, b)
        group = species = None
        for i, line in enumerate(lines):
            m = _MOIST.match(line)
            name = re.split(r"\s{2,}", (m.group("name") if m else line).strip())[0]
            words_only = bool(name) and not re.search(r"[\d%(]", name) and len(name) < 40
            if m is None:
                if words_only and not _numbers(line) and name not in ("Hardwoods", "Softwoods"):
                    group, species = name, None
                continue
            if words_only and name not in ("Hardwoods", "Softwoods"):
                if "," in name or group is None:
                    species, group = name, None
                elif len(name.split()) == 1:
                    species = f"{name} {group}"
                else:
                    species, group = name, None
            mor = _mor(m.group("rest"), lines[i + 1] if i + 1 < len(lines) else "")
            if mor is None or species is None:
                skipped += 1
                continue
            rows.append({"species": species.lower().replace(", ", "_").replace(" ", "_"),
                         "moisture": m.group("m"), "mor_kpa": mor, "page": page})
    return rows, skipped


def main() -> None:
    text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    rows, skipped = read(text)
    facts, clash = {}, set()
    for r in rows:                      # a name read twice with two values is left out: a name, not a guess
        key = f"bending:wood:{r['species']}:{'green' if r['moisture'] == 'Green' else '12pct'}"
        val = [r["mor_kpa"] * 1000.0, f"Wood Handbook FPL-GTR-282 (2021), Table 5-3a, p. {r['page']}, {r['moisture']}"]
        if key in facts and facts[key][0] != val[0]:
            clash.add(key)
        facts.setdefault(key, val)
    for key in clash:
        del facts[key]
    json.dump({"facts": facts, "rows": len(rows), "skipped": skipped, "names_read_twice": sorted(clash)}, open(sys.argv[2], "w", encoding="utf-8"),
              indent=1)
    print(json.dumps({"rows": len(rows), "skipped": skipped, "facts": len(facts), "names_read_twice": len(clash)}))


if __name__ == "__main__":
    main()
