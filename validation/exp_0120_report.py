"""exp_0120_report -- order 0120's numbers from the read's rows (`exp_0120_read.py`): per arm right / spoken wrong /
refused, overall and per item; the added time against T, turn by turn; what think mode did (rescues, rejected
routes, fallbacks to the thalamus, the proposer's time); the route read per held set; then the order's line and kill,
as pre-registered:
- line: P+R right at least T's + 5 points, P+R spoken wrong not above T's, P+R's median added time at most 300 ms;
- kill: P+R spoken wrong above T's, or P+R right not above T's.

Wired: STANDALONE (order 0120's read).
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict

__wiring__ = "STANDALONE"
OUTCOMES = ("right", "wrong", "refused", "other")


def _share(c: Counter, n: int) -> dict:
    return {**{k: c[k] for k in OUTCOMES}, "n": n, **{f"{k}_share": round(c[k] / n, 4) if n else None
                                                     for k in ("right", "wrong")}}


def arms(rows: list[dict]) -> dict:
    by: dict = defaultdict(list)
    for r in rows:
        by[r["arm"]].append(r)
    out = {}
    for arm, rs in by.items():
        items: dict = defaultdict(Counter)
        for r in rs:
            items[r["item"]][r["outcome"]] += 1
        out[arm] = {"all": _share(Counter(r["outcome"] for r in rs), len(rs)),
                    "items": {k: _share(c, sum(c.values())) for k, c in sorted(items.items())},
                    "ms_median": statistics.median(r["ms"] for r in rs) if rs else None}
        thoughts = [r["think"] for r in rs if r.get("think")]
        if thoughts:
            out[arm]["think"] = {
                "turns": len(thoughts),
                "rescued": sum(1 for t in thoughts if t.get("rescued")),
                "rejected_routes": sum(len(t.get("rejected") or []) for t in thoughts),
                "rejected_items": dict(Counter(x for t in thoughts for x in t.get("rejected") or [])),
                "fallback_to_thalamus": sum(1 for t in thoughts if t.get("fallback")),
                "routes_run": dict(Counter(len([a for a in t.get("attempts", []) if "frame" in a]) for t in thoughts)),
                "first_items": dict(Counter((t.get("items") or [None])[0] for t in thoughts)),
                "proposer_ms_median": statistics.median([t["ms"] for t in thoughts if t.get("ms") is not None] or [0]),
            }
    return out


def added_ms(rows: list[dict], arm: str, base: str = "T") -> float | None:
    """The median over turns of (the arm's time - T's time on the same turn)."""
    t = {r["i"]: r["ms"] for r in rows if r["arm"] == base}
    d = [r["ms"] - t[r["i"]] for r in rows if r["arm"] == arm and r["i"] in t]
    return statistics.median(d) if d else None


def route_read(route_rows: list[dict]) -> dict:
    out: dict = {}
    for arm in ("T", "P"):
        per: dict = {}
        for item in sorted({r["item"] for r in route_rows}):
            rs = [r for r in route_rows if r["item"] == item and arm in r]
            if rs:
                per[item] = {"n": len(rs), "right_share": round(sum(r[arm] == item for r in rs) / len(rs), 4),
                             "sent_to": dict(Counter(r[arm] for r in rs).most_common())}
        if per:
            out[arm] = per
    return out


def line(by_arm: dict, rows: list[dict]) -> dict | None:
    if "T" not in by_arm or "PR" not in by_arm:
        return None
    t, pr = by_arm["T"]["all"], by_arm["PR"]["all"]
    if t["n"] != pr["n"]:
        return {"incomplete": {"T": t["n"], "PR": pr["n"]}}
    add = added_ms(rows, "PR")
    checks = {"right_at_least_T_plus_5_points": pr["right_share"] >= t["right_share"] + 0.05,
              "wrong_not_above_T": pr["wrong"] <= t["wrong"],
              "median_added_ms_at_most_300": add is not None and add <= 300}
    kill = pr["wrong"] > t["wrong"] or pr["right"] <= t["right"]
    return {"T": {"right": t["right"], "wrong": t["wrong"], "n": t["n"]},
            "PR": {"right": pr["right"], "wrong": pr["wrong"], "n": pr["n"]},
            "median_added_ms": {"P": added_ms(rows, "P"), "PR": add}, "checks": checks,
            "line_met": all(checks.values()), "kill": kill}


def summarize(rows: list[dict], route_rows: list[dict]) -> dict:
    by_arm = arms(rows)
    return {"order": "0120", "arms": by_arm, "route_read": route_read(route_rows), "line": line(by_arm, rows)}
