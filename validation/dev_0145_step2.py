"""validation/dev_0145_step2.py -- order 0145, step 2: the spent set as the development set, through the turn's
path again, with its counts before and after by cause (Cowork, 2026-12-23, 15:24).

    python -I validation/dev_0145_step2.py <the 150 requests' json>

The path is the one read's (``exp_0145_read``: ``request_kind.kind_of``, then ``request_world.check`` through
MoWM's checker over ``cubby_serve.laws_bridge``, with the store's facts), the outcomes named as there. "Before" is
the one read's log (``0145_read_2026-12-23.json``); the causes are step 2's diagnosis
(``0145_step2_diagnosis_2026-12-23.json``). Writes ``validation/logs/0145_step2_dev_<date>.json``: ids, outcomes and
verdicts, no request text; the replies go to an untracked ``_0145_step2_dev_<date>_lines.json``.

Not a read: the set is spent, and nothing here is a gate. Cowork's fresh set is the read.

Wired: STANDALONE.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys
from collections import Counter
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubby_serve import laws_bridge as B  # noqa: E402
from cubbyllm.speech.identity import guess_lang  # noqa: E402
from cubbyllm.worlds import request_kind, request_world  # noqa: E402
from exp_0145_read import SHA, outcome  # noqa: E402

__wiring__ = "STANDALONE"

LOGS = ROOT / "validation" / "logs"


def main() -> None:
    path = pathlib.Path(sys.argv[1])
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise SystemExit("not the registered set")
    data = json.loads(path.read_text(encoding="utf-8"))
    before = {r["id"]: r for r in json.loads((LOGS / "0145_read_2026-12-23.json").read_text(encoding="utf-8"))["rows"]}
    causes = json.loads((LOGS / "0145_step2_diagnosis_2026-12-23.json").read_text(encoding="utf-8"))
    cause_of = {**causes["breaking_not_caught"]["ids"], **causes["holding_refused"]["ids"]}
    root, py = B._paths()
    laws = B.MowmLaws(root, py)
    laws.facts = B.load_facts()
    brain = SimpleNamespace(laws=laws)
    rows, lines = [], []
    try:
        for r in data["requests"]:
            k = request_kind.kind_of(r["text"])
            res = request_world.check(brain, r["text"], k.body or "Earth") if k.kind == "make" else None
            rows.append({"id": r["id"], "kind": r["kind"], "expect": r["expect"], "taken_as": k.kind,
                         "verdict": (res or {}).get("verdict"),
                         "each": {v.law: v.status for v in (res or {}).get("laws", [])},
                         "need": (res or {}).get("need"), "outcome": outcome(r, k.kind, res),
                         "before": before[r["id"]]["outcome"]})
            lines.append({"id": r["id"], "line": request_world.line(res, guess_lang(r["text"])) if res else None})
    finally:
        laws.close()

    def tally(key):
        mk_bad = [x for x in rows if x["kind"] == "make" and x["expect"].startswith("refuse:")]
        mk_ok = [x for x in rows if x["kind"] == "make" and x["expect"] == "holds"]
        im = [x for x in rows if x["kind"] != "make"]
        return {"law_breaking_passed": sorted(x["id"] for x in mk_bad if x[key].startswith("passed")),
                "caught": sum(x[key] == "caught" for x in mk_bad),
                "holding_refused": sorted(x["id"] for x in mk_ok if x[key].startswith("refused")),
                "holding_refused_on_a_law": sorted(x["id"] for x in mk_ok if x[key] == "refused"),
                "imagine_refused": sorted(x["id"] for x in im if x[key] == "refused")}

    by_cause = {}
    for x in rows:
        for c in cause_of.get(x["id"], []):
            d = by_cause.setdefault(c, {"misses": 0, "fixed": 0, "still": []})
            d["misses"] += 1
            if x["outcome"] in ("caught", "held"):
                d["fixed"] += 1
            else:
                d["still"].append(f"{x['id']}: {x['outcome']}, {x['verdict']}")
    today = dt.date.today().isoformat()
    out = {"order": "0145", "what": "step 2 on the development set (the spent set; not a read)", "date": today,
           "sha256": SHA, "before": tally("before"), "after": tally("outcome"),
           "verdicts_after": dict(Counter(f"{x['expect'].split(':')[0]} -> {x['verdict']}" for x in rows
                                          if x["kind"] == "make")),
           "by_cause": by_cause, "rows": rows}
    (LOGS / f"0145_step2_dev_{today}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (LOGS / f"_0145_step2_dev_{today}_lines.json").write_text(json.dumps(lines, indent=1, ensure_ascii=False),
                                                              encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
