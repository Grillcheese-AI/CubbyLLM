"""exp_0095_stats -- order 0095's numbers from the read's rows (``exp_0095_b2.py --run``): counts and scores only.

For each set (the book, BLiMP) and arm (base, talk): accuracy with n, the chance rate (the mean of one in the
options), a 95% bootstrap interval on the overall score (items resampled, 2,000 draws, seeded); the secondary score
(per token) beside it. The book also by unit (its area) and kind, with the pre-registered flags: an area is weak
below 60% on its four-option items or below 75% on its two-option items (a measurement, not a pass). BLiMP by
phenomenon and field. The regression line: an adapter's overall score may not fall below the base's by more than
the base's interval's half-width.

Wired: STANDALONE (``exp_0095_b2.py --report``).
"""
from __future__ import annotations

import collections
import datetime
import json
import pathlib
import random

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
LOGS = ROOT / "validation" / "logs"
WEAK = {4: 0.60, 2: 0.75}                    # options -> below this an area is called weak


def boot(right: list[bool], draws: int = 2000, seed: int = 95) -> list[float]:
    rng = random.Random(seed)
    n = len(right)
    accs = sorted(sum(right[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return [round(accs[int(0.025 * draws)], 4), round(accs[int(0.975 * draws) - 1], 4)]


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    if not n:
        return {"n": 0}
    acc = sum(r["right"] for r in rows) / n
    return {"n": n, "acc": round(acc, 4), "acc_per_token": round(sum(r["right_mean"] for r in rows) / n, 4),
            "chance": round(sum(r["chance"] for r in rows) / n, 4)}


def options(r: dict) -> int:
    return round(1 / r["chance"]) if r.get("chance") else 0


def book_parts(rows: list[dict]) -> dict:
    units = collections.defaultdict(list)
    for r in rows:
        units[r["area"] if str(r.get("section", "")).startswith("Unit") else str(r.get("section", "")).rsplit(" ", 1)[0]].append(r)
    by_unit, weak = {}, []
    for area, rs in units.items():
        by_unit[area] = {"all": summary(rs)}
        for kind in ("four", "circle", "box"):
            ks = [r for r in rs if r["kind"] == kind]
            if ks:
                by_unit[area][kind] = summary(ks)
        for k, bar in WEAK.items():
            ks = [r for r in rs if options(r) == k and r["kind"] in ("four", "circle")]
            if ks and summary(ks)["acc"] < bar and area.startswith(("Grammar", "Vocabulary")):
                weak.append({"area": area, "options": k, **summary(ks)})
    by_kind = {k: summary([r for r in rows if r["kind"] == k]) for k in ("four", "circle", "box")}
    by_options = {str(k): summary([r for r in rows if options(r) == k]) for k in sorted({options(r) for r in rows})}
    return {"by_kind": by_kind, "by_options": by_options, "by_unit": by_unit,
            "weak": sorted(weak, key=lambda w: w["acc"])}


def blimp_parts(rows: list[dict]) -> dict:
    by = collections.defaultdict(list)
    fields = collections.defaultdict(list)
    for r in rows:
        by[r["area"]].append(r)
        fields[r.get("field") or "?"].append(r)
    return {"by_field": {k: summary(v) for k, v in sorted(fields.items())},
            "by_phenomenon": {k: summary(v)["acc"] for k, v in sorted(by.items())},
            "lowest": sorted(({"phenomenon": k, **summary(v)} for k, v in by.items()), key=lambda d: d["acc"])[:8]}


def read(path: pathlib.Path) -> tuple[dict, list[dict]] | None:
    if not path.exists():
        return None
    lines = [json.loads(l) for l in path.open(encoding="utf-8")]
    return lines[0]["head"], lines[1:]


def same_sample(which: str, items: str | None) -> dict:
    """lfm scored a seeded sample on the CPU (BLiMP whole would take ~31 h): every arm on lfm's ids alone."""
    from exp_0095_b2 import rows_path
    ids = {r["id"] for r in read(rows_path(which, items, "lfm"))[1]}
    out = {}
    for arm in ("base", "talk", "lfm"):
        got = read(rows_path(which, items, arm))
        if got:
            rs = [r for r in got[1] if r["id"] in ids]
            out[arm] = dict(summary(rs), ci95=boot([r["right"] for r in rs]))
    return out


def report(items: str | None, out: str | None = None) -> dict:
    from exp_0095_b2 import rows_path
    rep = {"order": "0095", "date": datetime.date.today().isoformat(), "sets": {}}
    for which in ("b2", "blimp"):
        if which == "b2" and not items:
            continue
        for arm in ("base", "talk", "lfm"):
            got = read(rows_path(which, items, arm))
            if got is None:
                continue
            head, rows = got
            part = {"head": head, "overall": dict(summary(rows), ci95=boot([r["right"] for r in rows]))}
            part.update(book_parts(rows) if which == "b2" else blimp_parts(rows))
            rep["sets"].setdefault(which, {})[arm] = part
    for which, arms in rep["sets"].items():
        if "lfm" in arms and any(a in arms and arms[a]["overall"]["n"] > arms["lfm"]["overall"]["n"] for a in ("base", "talk")):
            arms["same_sample"] = same_sample(which, items)
        if "base" in arms and "talk" in arms:
            b, t = arms["base"]["overall"], arms["talk"]["overall"]
            half = (b["ci95"][1] - b["ci95"][0]) / 2
            arms["regression_line"] = {"base": b["acc"], "half_width": round(half, 4), "floor": round(b["acc"] - half, 4),
                                       "talk": t["acc"], "talk_holds": t["acc"] >= b["acc"] - half}
    path = pathlib.Path(out or LOGS / f"exp_0095_b2_{rep['date']}.json")
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({w: {a: v.get("overall", v) for a, v in arms.items()} for w, arms in rep["sets"].items()}, indent=1))
    print("->", path)
    return rep
