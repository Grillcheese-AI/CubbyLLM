"""read_0146_lines -- order 0146's lines from one run's per-mention read (``read_0146.py``).

**The groups:**
- The **line** is the mentions of items that are a target in some train mention (seen), whose text names one item.
- The rest are counted apart with no line: **shared** (a text several pool items are named by; there the head has to
  pick the item from the context) and **unseen** (a seeded code can't be guessed, so chance is expected).
- Each group is reported by language: English kinds and French kinds.

**The lines (pre-registered in the order):**
- **Concept:** on the line's mentions where the token head writes the label right, top-1 by cleanup. The gate is
  0.8, the kill under 0.5. With fewer than 200 such mentions it isn't read, and Cowork rules.
- **Reported beside:** top-1 on all the line's mentions, the token head's rate, and the mean block agreement (chance
  1/128).
- **Confidence:** the AUROC of the confidence, top-1 right against wrong, on the line's mentions. The gate is 0.75,
  the kill under 0.6. With fewer than 200 right or fewer than 200 wrong picks it isn't read, and Cowork rules.
- **Arm U:** the mean block agreement, and the mean phasor's norm a block over the line's mentions. A norm of 0.35 or
  more reads as collapsed.
- **Token loss** (``token_line``): held-out bpc against the control of the same seed (``read_0146_bpc.py``). The gate
  is within +0.01, the kill worse than +0.02. The two controls' difference is reported beside it.

**By seed** (``by_seed``, the order's "Amended 2026-12-25"): an arm meets a line when both seeds meet its gate, and is
killed on it when both are under its kill. Anything else is between, and Cowork rules with the numbers.

Wired: STANDALONE (``validation/read_0146.py``).
"""
from __future__ import annotations

import numpy as np

__wiring__ = "STANDALONE"
GATE, KILL, FLOOR, AUC_GATE, AUC_KILL, COLLAPSE = 0.8, 0.5, 200, 0.75, 0.6, 0.35
BPC_GATE, BPC_KILL = 0.01, 0.02


def auroc(score: np.ndarray, right: np.ndarray) -> float | None:
    """P(a right pick's score > a wrong one's), ties counted half (Mann-Whitney); None without both kinds."""
    right = right.astype(bool)
    n1, n0 = int(right.sum()), int((~right).sum())
    if not n1 or not n0:
        return None
    order = np.argsort(score, kind="stable")
    ranks = np.empty(len(score))
    s = score[order]
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return float((ranks[right].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _rate(v) -> float | None:
    return round(float(np.mean(v)), 4) if len(v) else None


def verdict(rate, n, gate, kill, floor=0) -> str:
    if rate is None or n < floor:
        return "not read: Cowork rules" if floor else "not read"
    return "gate met" if rate >= gate else ("killed" if rate < kill else "between the gate and the kill")


COUNT_BINS = ((1, 1), (2, 3), (4, 7), (8, 31), (32, 255), (256, None))
TOP = 1000                                         # the run's most counted items, read apart (Cowork, 07:24)


def lines(sel, tg, seen, pool, got, picks, meta, by_count: bool = False) -> dict:
    """The groups, the concept line, the confidence line and arm U's numbers. ``seen`` is one number an item, a count
    or a 0/1. ``by_count`` adds the line's shares beside it, with no line of their own: its ``TOP`` most counted items'
    mentions apart, the rest by the run's count of the item (1, 2-3, 4-7, 8-31, 32-255, 256+), each by kind."""
    m_all = np.arange(len(sel))
    item = np.asarray(tg["item"])[sel]
    lang = np.where(np.asarray(tg["kind"])[sel] % 2 == 0, "en", "fr")
    shared = np.asarray(tg["shared"])[sel].astype(bool)
    unseen = seen[item] == 0
    line = ~shared & ~unseen
    tok = np.array([got["token_right"].get(m, False) for m in m_all])
    has_head = bool(got["bins"])
    top1 = np.array([picks.get(m, (-1, 0))[0] == item[m] for m in m_all]) if has_head else np.zeros(len(sel), bool)
    agree = (np.array([float(np.mean(got["bins"][m] == pool[item[m]])) for m in m_all]) if has_head
             else np.zeros(len(sel)))
    conf = np.array([got["conf"].get(m, np.nan) for m in m_all])
    out = {"arm": (meta.get("qfhrr") or {}).get("arm") or "control", "by_group": {}}
    for g, mask in (("line", line), ("shared", shared), ("unseen", unseen)):
        for lg in ("en", "fr", "all"):
            k = mask & ((lang == lg) if lg != "all" else True)
            out["by_group"][f"{g}/{lg}"] = {"mentions": int(k.sum()), "token_right": _rate(tok[k]),
                                            "top1": _rate(top1[k]) if has_head else None,
                                            "block_agreement": _rate(agree[k]) if has_head else None}
    if by_count:
        out["by_count"] = _by_count(np.asarray(seen), item, np.asarray(tg["kind"])[sel], line, tok, top1, has_head)
    if not has_head:
        return out
    gate_set = line & tok
    rate = _rate(top1[gate_set])
    out["concept"] = {"mentions": int(gate_set.sum()), "top1": rate,
                      "verdict": verdict(rate, int(gate_set.sum()), GATE, KILL, FLOOR)}
    auc = auroc(conf[line], top1[line])
    n_right, n_wrong = int(top1[line].sum()), int((~top1[line]).sum())
    out["confidence"] = {"auroc": None if auc is None else round(auc, 4), "right": n_right, "wrong": n_wrong,
                         "verdict": verdict(auc, min(n_right, n_wrong), AUC_GATE, AUC_KILL, FLOOR)}
    if got.get("conf_len"):
        out["confidence"]["auroc_paste_length"] = auroc(np.array([got["conf_len"].get(m, np.nan) for m in m_all])[line],
                                                        top1[line])
    norm = None
    if got.get("phasor") and line.any():
        ph = np.stack([got["phasor"][m] for m in m_all[line]])            # (n, 80, 2)
        norm = round(float(np.linalg.norm(ph.mean(0), axis=-1).mean()), 4)
    out["arm_u"] = {"block_agreement": _rate(agree[line]), "mean_phasor_norm": norm,
                    "collapsed": None if norm is None else norm >= COLLAPSE}
    return out


def _by_count(count, item, kind, line, tok, top1, has_head) -> dict:
    from cubbyllm.model.heads.qfhrr_codes import KINDS
    top = np.zeros(len(count), bool)
    top[np.argsort(-count.astype(np.int64), kind="stable")[:TOP]] = True
    top &= count > 0
    c, is_top = count[item], top[item]
    groups = {f"top_{TOP}": line & is_top}
    for lo, hi in COUNT_BINS:
        name = str(lo) if hi == lo else f"{lo}+" if hi is None else f"{lo}-{hi}"
        groups[name] = line & ~is_top & (c >= lo) & ((c <= hi) if hi is not None else True)
    out = {"top_min_count": int(count[top].min()) if top.any() else None}
    for g, mask in groups.items():
        out[g] = {}
        for kn, k in [(n, kind == j) for j, n in enumerate(KINDS)] + [("all", np.ones(len(kind), bool))]:
            m = mask & k
            out[g][kn] = {"mentions": int(m.sum()), "token_right": _rate(tok[m]),
                          "top1": _rate(top1[m]) if has_head else None,
                          "top1_where_token_right": _rate(top1[m & tok]) if has_head else None}
    return out


def token_line(run: dict, ctl: dict, other_ctl: dict | None = None) -> dict:
    """A run's held-out bpc (``read_0146_bpc``'s record) against its seed's control; the controls' spread beside."""
    d = round(run["bpc"] - ctl["bpc"], 5)
    out = {"delta": d, "verdict": "gate met" if d <= BPC_GATE else "killed" if d > BPC_KILL else
           "between the gate and the kill"}
    if other_ctl is not None:
        out["controls_spread"] = round(other_ctl["bpc"] - ctl["bpc"], 5)
    return out


def by_seed(v0: str, v1: str) -> str:
    """Two seeds' verdicts on one line, as the order reads them."""
    if v0 == v1 == "gate met":
        return "met"
    if v0 == v1 == "killed":
        return "killed"
    return "between: Cowork rules"


__all__ = ["COUNT_BINS", "TOP", "auroc", "by_seed", "lines", "token_line", "verdict"]
