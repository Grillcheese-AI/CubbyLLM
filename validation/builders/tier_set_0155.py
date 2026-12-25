"""Order 0155: the fresh set for the stage, 0152's sampler (`tier_set_0152`) with a new salt and Cowork's option 2
(2026-12-25, 05:36), from the store only.

- **The line classes keep a subject only when its label names one item** (`Store.items(label) == {qid}`).
- **Every spent pair is left out:** a (Q-id, property) any of the seven spent sets asked (0150, 0152, 0153, 0154,
  0156, 0157, 0158), their made names' sources (`base_qid`) too. A spent item is asked again on another relation.
- **b_current takes every pair the rule gives** (capital, currency, official language); h_current the first 40
  of its pairs in the salted order (head of state, head of government). A pair is asked once, in the language
  whose label names one item, English and French in turn where both do. b_current is the same rows whatever the
  salt; the salt orders them and draws every other class.
- **The ended classes** as 0152 drew them: b_ended_statements 25, b_ended_state 25, h_ended_statements 10,
  h_ended_state 10, a state once in a part. A class that can't fill is read on what it has; its size is printed.
- **Palau's shape** is marked on the current rows (`palau`): another value of the relation carries an end and no
  start. The scorer reports them; there is no class of their own, since the current classes hold every such pair.
- **s_shared (30, no line):** labels several items share. 20 current, 10 ended (5 by statements, 5 by the
  state's end), the five relations in turn. Each row records its namesakes and how many of them carry the relation.
- **r_birth (20, no line, the kill reads it):** 10 "Where was X born?" and 10 "Où est né X ?" / "Où est née X ?"
  (P21), two-word human labels that name one item, the place of birth the store's one best value.
- 0155's ruling 2 holds through `b_kind`: an end stated as none is no end.

    python -I validation/builders/tier_set_0155.py <entities_all.jsonl> <out dir> --salt <salt> --spent <7 sets>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop_wrongs_0150 as L  # noqa: E402
from loop_wrongs_0150 import END, Store, b_fits, b_kind, scan_states, value_of  # noqa: E402
from relation_set_0158 import sex  # noqa: E402
from tier_set_0152 import ASK  # noqa: E402

__wiring__ = "STANDALONE"

START = 580
BIRTH_ASK = {"en": "Where was {s} born?", "fr": "Où est né {s} ?", "fr_f": "Où est née {s} ?"}
B_PIDS, H_PIDS, ALL_PIDS = (36, 38, 37), (35, 6), (36, 38, 37, 35, 6)


def order(salt: str, cls: str, key: str) -> str:
    return hashlib.sha256(f"{salt}:{cls}:{key}".encode()).hexdigest()


def one_item(st: Store, qid: str, lang: str) -> str | None:
    lab = st.label(qid, lang)
    return lab if lab and st.items(lab) == {qid} else None


def palau(k: dict) -> bool:
    """Another value of the relation carries an end and no start (Palau's shape: Koror, ended, never started)."""
    def has(s, p):
        return any(q[0] == p and q[1] != "novalue" for q in s.get("hot_qualifiers") or [])
    return any(has(s, END) and not has(s, START) for s in k["ss"] if s not in k["now"])


def truth_of(st: Store, qid: str, k: dict, kind: str):
    if kind == "b_current":
        return value_of(st, qid, k["now"][0]), {"ended_also": k["ended_any"], "palau": palau(k)}
    vals = [value_of(st, qid, s) for s in k["ss"]]
    return ({"ended": vals} if all(vals) else None), {"dissolved": k["dissolved"], "all_ended": k["all_ended"]}


def row(prefix: str, n: int, cls: str, kind: str, lang: str, qid: str, subj: str, pid: int, truth, extra: dict,
        st: Store) -> dict:
    return {"id": f"{prefix}_{n:03d}", "part": "B", "cls": cls, "kind": kind, "lang": lang, "qid": qid, "subj": subj,
            "pid": f"P{pid}", "truth": truth, **extra, "namesakes": len(st.items(subj)),
            "text": ASK[(lang, f"P{pid}")].format(s=subj)}


def every_current(st: Store, states: list, cls: str, pids: tuple, spent: set, salt: str) -> list:
    """Every unspent current pair whose label names one item, in the salted order."""
    out, turn = [], 0
    for qid, pid in sorted(((q, p) for q in states for p in pids), key=lambda x: order(salt, cls, f"{x[0]}:P{x[1]}")):
        if (qid, f"P{pid}") in spent:
            continue
        k = b_kind(st, qid, pid)
        if not b_fits("b_current", k):
            continue
        langs = [lang for lang in ("en", "fr") if one_item(st, qid, lang)]
        if not langs:
            continue
        lang = langs[0] if len(langs) == 1 else ("en", "fr")[turn % 2]
        turn += len(langs) == 2
        truth, extra = truth_of(st, qid, k, "b_current")
        if truth:
            out.append(row(cls, len(out), cls, "b_current", lang, qid, st.label(qid, lang), pid, truth, extra, st))
    return out


def drawn(st: Store, ids: list, cls: str, kind: str, pids: tuple, n: int, spent: set, salt: str, shared: bool,
          used: set) -> list:
    """0152's draw: `n` rows of `kind`, the relations in turn, English and French in turn, a state once; the label
    names one item (shared False) or several (shared True). A (relation, language) with no candidate left hands its
    turn to the other language, then to the next relation (0152 handed it on per relation: under the one-item rule
    English runs out first, and that took the relation away in French too)."""
    out, dead, j = [], set(), 0
    ranked = sorted(ids, key=lambda q: order(salt, cls, q))
    while len(out) < n and len(dead) < 2 * len(pids):
        pid = pids[j % len(pids)]
        j += 1
        first = ("en", "fr")[len(out) % 2]
        for lang in (first, "fr" if first == "en" else "en"):
            if (pid, lang) in dead:
                continue
            got = _first(st, ranked, kind, pid, lang, spent, shared, used)
            if got is None:
                dead.add((pid, lang))
                continue
            qid, subj, truth, extra = got
            used.add(qid)
            if shared:
                extra["carry"] = sum(bool(st.truthy(x, pid)) for x in st.items(subj))
            out.append(row(f"s_shared_{cls}" if shared else cls, len(out), "s_shared" if shared else cls, kind,
                           lang, qid, subj, pid, truth, extra, st))
            break
    print(f"{'s_shared ' if shared else ''}{cls}: {len(out)} of {n}",
          dict(collections.Counter(f"{r['pid']} {r['lang']}" for r in out)), flush=True)
    return out


def _first(st: Store, ranked: list, kind: str, pid: int, lang: str, spent: set, shared: bool, used: set):
    for qid in ranked:
        subj = st.label(qid, lang)
        if qid in used or (qid, f"P{pid}") in spent or not subj or (len(st.items(subj)) > 1) != shared:
            continue
        k = b_kind(st, qid, pid)
        if b_fits(kind, k):
            truth, extra = truth_of(st, qid, k, kind)
            if truth:
                return qid, subj, truth, extra
    return None


def humans(path: str) -> dict:
    """{lang: [(qid, label)]}: humans with a sitelink whose first label is two plain words (0150's two_word form)."""
    out = {"en": [], "fr": []}
    for line in open(path, encoding="utf-8"):
        if f'"{L.HUMAN}"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if L.HUMAN in e.get("kinds", []) and e.get("wiki"):
            for lang, rank, text in e["names"]:
                if rank == 0 and lang in out and L.a_class(text) == "two_word":
                    out[lang].append((e["id"], text))
    return out


def births(st: Store, cand: dict, spent: set, salt: str) -> list:
    out, used = [], set()
    pools = {lang: iter(sorted(cand[lang], key=lambda c: order(salt, "r_birth", c[0]))) for lang in ("en", "fr")}
    for j in range(20):
        lang = ("en", "fr")[j % 2]
        for qid, label in pools[lang]:
            if qid in used or (qid, "P19") in spent:
                continue
            form = lang if lang == "en" else sex(st, qid)
            truth = form and L.a_fits(st, "r_birth", qid, label, 19)
            if truth:
                used.add(qid)
                out.append({"id": f"r_birth_{j:03d}", "part": "A", "cls": "r_birth", "kind": "r_birth", "lang": lang,
                            "qid": qid, "subj": label, "pid": "P19", "truth": truth, "namesakes": 1, "form": form,
                            "text": BIRTH_ASK[form].format(s=label)})
                break
        else:
            print(f"r_birth: the candidates ran out at {j}", flush=True)
            break
    return out


def spent_pairs(paths: list) -> set:
    out = set()
    for p in paths:
        for q in map(json.loads, open(p, encoding="utf-8")):
            for k in ("qid", "base_qid"):
                if q.get(k) and q.get("pid"):
                    out.add((q[k], q["pid"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="the seven spent sets: their pairs are out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    spent = spent_pairs(a.spent)
    states, former = scan_states(a.src_all)
    print(len(states), "states", len(former), "former;", len(spent), "spent pairs", flush=True)
    st = Store()
    rows = every_current(st, states, "b_current", B_PIDS, spent, a.salt)
    rows += every_current(st, states, "h_current", H_PIDS, spent, a.salt)[:40]   # the head relations stay 40 (05:36)
    print("b_current", sum(r["cls"] == "b_current" for r in rows), "h_current", sum(r["cls"] == "h_current" for r in rows),
          "palau", sum(bool(r.get("palau")) for r in rows), flush=True)
    used_b, used_h, used_s = set(), set(), set()
    for cls, kind, pids, n, used in (("b_ended_statements", "b_ended_statements", (37, 36, 38), 25, used_b),
                                     ("b_ended_state", "b_ended_state", B_PIDS, 25, used_b),
                                     ("h_ended_statements", "b_ended_statements", H_PIDS, 10, used_h),
                                     ("h_ended_state", "b_ended_state", H_PIDS, 10, used_h)):
        rows += drawn(st, former, cls, kind, pids, n, spent, a.salt, False, used)
    for cls, kind, ids, n in (("current", "b_current", states, 20), ("ended_statements", "b_ended_statements", former, 5),
                              ("ended_state", "b_ended_state", former, 5)):
        rows += drawn(st, ids, cls, kind, ALL_PIDS, n, spent, a.salt, True, used_s)
    rows += births(st, humans(a.src_all), spent, a.salt)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions", dict(collections.Counter(r["cls"] for r in rows)), p,
          "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
