"""validation/inventory_0191_licence.py -- order 0191: a row's licence, quoted from its card (inventory_0191's split).

Wired: STANDALONE (imported by validation/inventory_0191.py only).
"""
from __future__ import annotations

import json
import os
import re

__wiring__ = "STANDALONE"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIC = re.compile(r"licen[cs]e|cc[- ]?by|cc0|apache|\bmit\b|odc|gpl|non-?commercial|terms of use|public domain", re.I)


def leaves_dicts(v) -> list[dict]:
    """Every dict inside `v` (a log's records)."""
    if isinstance(v, dict):
        return [v] + [d for x in v.values() for d in leaves_dicts(x)]
    if isinstance(v, list):
        return [d for x in v for d in leaves_dicts(x)]
    return []


def licence(path: str, n: int = 3) -> list[str]:
    """The first `n` lines of a card that name a licence, trimmed to 200 characters."""
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [ln.strip() for _, ln in zip(range(600), f)]
    return [ln[:200] for ln in lines if LIC.search(ln)][:n]


CARD = re.compile(r"licen[cs]e|readme|copying|notice|terms|card|metadata", re.I)


def licence_of(row: dict, root: str, repo: str = ROOT) -> dict:
    """The row's licence, quoted: from its named card (`lic`, a repo file when `repo:`; a log's records by `lic_grep`),
    else from the files named like a card in its folder (and its first level, for a folder of its own); a counts-only
    set's files are never read for it. "none found" says where it looked; `lic_note` (or, for our generators' rows,
    the order that made them) is added as said by whom."""
    note = row.get("lic_note") or (f"ours: made by the lab's generator ({row['of']})" if row.get("cls") == "own" else None)
    if row.get("lic"):
        card = os.path.join(repo, row["lic"][5:]) if row["lic"].startswith("repo:") else os.path.join(root, row["lic"])
        if card.endswith(".json") and row.get("lic_grep"):     # a log's records: each matching set's licence
            sets = [r for r in leaves_dicts(json.load(open(card, encoding="utf-8")))
                    if "licence" in r and re.search(row["lic_grep"], str(r.get("set", "")), re.I)]
            lines = [f"{r['set']}: {r['licence']}"[:200] for r in sets]
        else:
            lines = licence(card, 40)
            if row.get("lic_grep"):
                lines = [ln for ln in lines if re.search(row["lic_grep"], ln, re.I)]
        out = {"file": row["lic"], "lines": lines[:20]} if lines else \
            {"file": row["lic"], "lines": [], "none_found": "no line names a licence in that file"}
    elif row.get("special") == "counts_only":
        out = {"none_quoted": "counts and file names only (the order): no file of theirs is read for a licence"}
    else:
        base = root if os.path.isdir(root) else os.path.dirname(root)
        deep = row.get("whole", True) and os.path.isdir(root)
        cands = [os.path.join(base, f) for f in sorted(os.listdir(base))] if base and os.path.isdir(base) else []
        if deep:
            cands += [os.path.join(d, f) for d in cands if os.path.isdir(d) for f in sorted(os.listdir(d))]
        cards = [c for c in cands if os.path.isfile(c) and CARD.search(os.path.basename(c)) and
                 os.path.getsize(c) < (5 << 20)]
        lines = [(os.path.relpath(c, base).replace("\\", "/"), ln) for c in cards for ln in licence(c, 10)]
        out = {"files": sorted({f for f, _ in lines}), "lines": [ln for _, ln in lines][:20]} if lines else \
            {"none_found": f"no line names a licence in {len(cards)} file(s) named like a card ({CARD.pattern}) in "
                           f"{row['root']}" + (" and its first level" if deep else "")}
    if note:
        out["note"] = note
    return out
