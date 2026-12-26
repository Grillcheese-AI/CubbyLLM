"""validation/counts_0155f.py -- order 0155's item 2c, widened (Cowork, 2026-12-25 04:35): every shape the everyday
restate reads, on every spent set, before anything is built.

- **The shapes:** each question of the seven spent sets is read as the ask loop reads it
  (`everyday.EverydayForms`, the question's spacing collapsed). Counted by set, relation and form.
- **The restate placed, offline,** as 2c would run it under both flags:
  - the subject placed on the question as written (0153 to 0158's rules): stopped, one span, several or none;
  - the relation placed on the restate's own wording, "What is the <relation> of <the name>?", with the placed name
    where there is one span, else the restate's seed (0154's rules, the store confirming);
  - where both are placed, the item's statements of the property by id: the live cache first, with each statement's
    rank, its end and the item's end (`statement_time.read`), else the store's.
- **Beside today's answer** (each set's latest read with both flags): the same value, another value, an answer
  where today refused, a refusal where today answered (stopped, several values at the best rank, no statement), or
  unchanged (not placed: the restate walks its own seed as today).

    python validation/counts_0155f.py --histories <folder> [...] --out validation/logs/counts_0155f_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

B = "$CUBBY_DATASETS/benches/"
SETS = {"0150": B + "loop_wrongs_0150/set.jsonl", "0152": B + "tier_0152/set.jsonl", "0153": B + "subject_0153/set.jsonl",
        "0154": B + "relation_0154/acceptance/set.jsonl", "0156": B + "relation_0156/acceptance/set.jsonl",
        "0157": B + "relation_0157/acceptance/set.jsonl", "0158": B + "relation_0158/acceptance/set.jsonl"}
# each set's latest read with both place flags (0150's A and 0152's set have none: their latest read, as named)
READS = {"0150": ["reg0158_b0150_new_2026-12-25", "dev0153_served_on_2026-12-24"], "0152": ["tier_0152_2026-12-24"],
         "0153": ["reg0158_s0153_new_2026-12-25"], "0154": ["reg0158_a0154_new_2026-12-25"],
         "0156": ["reg0158_r0156_new_2026-12-25"], "0157": ["reg0158_r0157_new_2026-12-25"],
         "0158": ["acc0158_new_2026-12-25"]}
SCORER = {"0157": "0156", "0158": "0156"}


def id_values(src, st, qid: str, pid: str) -> tuple[str, list]:
    """(the source read, [{id or date, names, rank, tier}]) at the best rank: the live cache's statements, else the
    store's (which keeps the best rank only, undated)."""
    from cubbyllm.reasoning import statement_time as T
    claims = src._claims(qid)
    if claims:
        end, out = T.item_end(claims), []
        for s in claims.get(pid, []):
            dv = (s.get("mainsnak") or {}).get("datavalue") or {}
            if s.get("rank") == "deprecated" or not dv:
                continue
            when = T.read(s, src._qual_times(s), end)
            tier = "standing" if T.standing(when) else "ended" if T.ended(when) else "dated"
            if dv.get("type") == "wikibase-entityid":
                v = {"id": dv["value"]["id"], "names": st.names(dv["value"]["id"])}
            elif dv.get("type") == "time":
                v = {"date": dv["value"]["time"].lstrip("+")[:10]}
            else:
                continue
            out.append({**v, "rank": s.get("rank"), "tier": tier})
        best = "preferred" if any(x["rank"] == "preferred" for x in out) else "normal"
        return "live cache", [x for x in out if x["rank"] == best]
    from loop_wrongs_0150 import value_of
    vals = [v for v in (value_of(st, qid, s) for s in st.truthy(qid, int(pid[1:]))) if v]
    return "store", [{**v, "tier": "undated"} for v in vals]


def distinct(vals: list) -> list:
    seen, out = set(), []
    for v in vals:
        k = v.get("id") or v.get("date")
        if k not in seen:
            seen.add(k); out.append(v)
    return out


def against(ans, vals: list, value_right) -> str:
    one = distinct(vals)
    same = [v for v in one if ans is not None and value_right(ans, v)]
    if not one:
        return "no statement" + ("; today refused" if ans is None else "; today answered")
    if ans is None:
        return "an answer where today refused" if len(one) == 1 else "several values; today refused"
    if same:
        return "the same value" if len(one) == 1 else "the same value, among several"
    return "another value"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--histories", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    from counts_0157 import read_rows, verdict
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_relation as PR, place_subject as P
    from cubbyllm.reasoning.everyday import EverydayForms
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store
    from loop_wrongs_0150_score import value_right
    labels, store, table, st = labels_fn(), relation_store(), PR.load(), Store()
    src, ev = WikidataSource(cache_dir=CACHE, offline=True), EverydayForms()
    rep = {"sets": {}, "shapes": {}, "rows": []}
    shapes = collections.Counter()
    for name, path in SETS.items():
        reads = [read_rows(r, a.histories)[0] for r in READS[name]]
        c = collections.Counter()
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            c["questions"] += 1
            text = " ".join(q["text"].split())
            m = ev._match(text)
            ed = ev.restate(text) if m else None
            if not ed:
                continue
            restated, rel, seed = ed
            c["restated"] += 1
            c[f"relation: {rel}"] += 1
            shapes[(rel, m[3])] += 1
            d = next((r[q["id"]] for r in reads if q["id"] in r), None)
            rec = d["rec"] if d else {}
            v, cert, _s = verdict(SCORER.get(name, name), q, rec, st.names) if d else ("no read", False, {})
            ans = rec.get("answer")
            spans = P.place(text, [], labels)
            stop = P.LAST.get("stopped")
            subj = "stopped" if stop else "one span" if len(spans) == 1 else "several spans" if spans else "none"
            row = {"set": name, "id": q["id"], "cls": q.get("cls"), "lang": q.get("lang"), "text": text, "relation": rel,
                   "form": m[3], "restate_seed": seed, "today": {"answer": ans, "verdict": v, "certified": cert},
                   "subject": subj, "placed": [s[0] for s in spans]}
            c[f"subject: {subj}"] += 1
            if stop:
                row["beside_today"] = "a refusal (placement_stopped)" + ("" if ans is None else "; today answered")
            else:
                name_ = spans[0][0] if len(spans) == 1 else seed
                off = PR.place(f"What is the {rel} of {name_}?", name_, store, table)
                row.update(seed=name_, relation_case=off["case"])
                c[f"relation: {off['case']}"] += 1
                if off["case"] == "placed":
                    how, vals = id_values(src, st, off["qid"], off["pid"])
                    row.update(qid=off["qid"], pid=off["pid"], id_read=how, values=vals,
                               beside_today=against(ans, vals, value_right))
                else:
                    row["beside_today"] = "unchanged (the restate's own walk)"
            c[f"beside today: {row['beside_today']}"] += 1
            rep["rows"].append(row)
        rep["sets"][name] = dict(sorted(c.items()))
        print(name, json.dumps(rep["sets"][name], ensure_ascii=False), flush=True)
    rep["shapes"] = [{"relation": r, "form": f, "n": n} for (r, f), n in shapes.most_common()]
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
