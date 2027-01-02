"""validation/count_0186_roads.py -- order 0186, item 1's note: the two roads on the served arm's cut seeds, from the
same committed logs as item 0 (no read, no card; Cowork, 2026-12-31 11:29: "add what `CB_PLACE_SUBJECT` alone would
have done to the 88 served cuts, from the same logs, so the sets can weigh the two roads").

For each served row item 0 counted as cut (`count0186_item0_<date>.json`, `seed_not_subject`, class `cut`, arm
served, served off or the regression's served off):

1. **The placement alone, offline:** `place_subject.place` on the row's question with `CB_PLACE_SUBJECT=1` and the
   rest of the served arm's flags as its meta had them (`CB_FIRST_ASK=1`), with no store: the logs keep neither the
   index's spans nor the store's label lookup, so rule 6 (lengthened to the store's label), the joins and the
   index's fallback can't run here. What it places is compared with the subject, folded as item 0 folds: `whole`,
   `cut`, `longer`, `other`; `stopped` when rule 7 or rule 2 stopped it (nothing offered); `none` when nothing was
   placed (then the index's spans would be offered, which the logs don't keep).
2. **The stage arm on the same row:** the stage log of the same order and wording family, same set row id and
   question, when one was read: its seed against the subject, and for a certified row its frozen outcome
   (the score file beside the stage log). Stage reads ran
   `CB_PLACE_SUBJECT=1` with `CB_PLACE_RELATION`, `CB_STATEMENT_TIME`, `CB_WIKI_DATES`, `CB_WIKI_LOOSE_DATES` and
   `CB_WORLDS_AGREE` on, so it is the placement with the store, not the placement alone.
3. **Item 1's two flags on the same question:** `whole_seed.cut` (`CB_CUT_SEED_REFUSES=1` refuses when it names a
   whole name) and the served runs `CB_WHOLE_SEED=1` reads (`slots.NameIndex`, no index), against the subject. A
   check on the rows the rule was drawn from, not a read.

    python validation/count_0186_roads.py --count validation/logs/count0186_item0_2026-12-31.json \
        --out validation/logs/count0186_roads_2026-12-31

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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))
from count_0186 import fold, scores, seed_class  # noqa: E402


def _rows(log: str) -> dict:
    out = {}
    for line in open(ROOT / "validation" / "logs" / log, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            out[(r.get("id"), fold(r.get("text") or ""))] = r
    return out


def stage_log(log: str) -> pathlib.Path | None:
    """The stage read beside a served one: the same name with the arm's word swapped, when it is committed."""
    for a, b in (("served_off", "stage_off"), ("served", "stage"), ("served", "stage_agree")):
        if a in log:
            p = ROOT / "validation" / "logs" / log.replace(a, b)
            if p.is_file():
                return p
    return None


def placed_alone(question: str) -> tuple:
    from cubbyllm.reasoning import place_subject
    got = place_subject.place(question, [], None)
    return [t for t, _, _ in got], place_subject.LAST.get("how", "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for f, v in (("CB_PLACE_SUBJECT", "1"), ("CB_FIRST_ASK", "1"), ("CB_STATEMENT_TIME", "0"), ("CB_WHOLE_SEED", "1")):
        os.environ[f] = v
    from cubbyllm.reasoning import whole_seed
    from cubbyllm.reasoning.slots import NameIndex
    d = json.load(open(a.count, encoding="utf-8"))
    cuts = [r for r in d["seed_not_subject"] if r["class"] == "cut" and "served" in r["arm"]]
    cache: dict = {}
    rows, t = [], collections.defaultdict(collections.Counter)
    for c in cuts:
        log = cache.setdefault(c["log"], _rows(c["log"]))
        r = next((x for (i, _), x in log.items() if i == c["id"]), None)
        q = r["text"]
        names, how = placed_alone(q)
        alone = "stopped" if "stopped" in how else "none" if not names else \
            "whole" if any(seed_class(n, c["subj"]) == "whole" for n in names) else seed_class(names[0], c["subj"])
        sp = stage_log(c["log"])
        st = _rows(str(sp.relative_to(ROOT / "validation" / "logs"))).get((c["id"], fold(q))) if sp else None
        srec = (st or {}).get("rec") or {}
        out = (scores(str(sp.relative_to(ROOT))).get(c["id"]) or {}).get("outcome") if st is not None else None
        stage = "no stage row" if st is None else seed_class(srec.get("seed"), c["subj"]) + \
            (f", certified ({out or 'no frozen score'})" if srec.get("verified") else f", refused {srec.get('reason')}")
        whole = whole_seed.cut(q, c["seed"])
        os.environ["CB_PLACE_SUBJECT"] = "0"
        served = [x for x, _, _ in NameIndex([]).spans(q)]
        os.environ["CB_PLACE_SUBJECT"] = "1"
        wseed = "whole" if any(seed_class(x, c["subj"]) == "whole" for x in served) else "not whole"
        row = {"log": c["log"], "id": c["id"], "order": c["order"], "kind": c["kind"], "certified": c["certified"],
               "alone": alone, "alone_how": how, "stage": stage, "refused_by_cut_rule": whole is not None,
               "whole_seed_run": wseed}
        rows.append(row)
        for k in ("alone", "stage", "refused_by_cut_rule", "whole_seed_run"):
            t[k][str(row[k]) if k != "stage" else row[k].split(", refused")[0]] += 1
    by_kind = collections.defaultdict(collections.Counter)
    for row in rows:
        by_kind[row["kind"]][row["alone"]] += 1
    json.dump({"n": len(rows), "totals": {k: dict(v) for k, v in t.items()},
               "alone_by_kind": {k: dict(v) for k, v in by_kind.items()}, "rows": rows},
              open(a.out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = [f"# 0186 item 1: the two roads on the served arm's {len(rows)} cut seeds (from `{pathlib.Path(a.count).name}`)", "",
             "Made by `validation/count_0186_roads.py` (its note says what each column can and can't see). Counts only.", ""]
    for k, v in t.items():
        lines.append(f"- **{k}:** " + ", ".join(f"{x} {n}" for x, n in v.most_common()))
    lines += ["", "**The placement alone, by kind:**", ""]
    for k, v in sorted(by_kind.items()):
        lines.append(f"- {k}: " + ", ".join(f"{x} {n}" for x, n in v.most_common()))
    open(a.out + ".md", "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
