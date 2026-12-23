"""validation/exp_0145_read.py -- order 0145's one read: Cowork's 150 requests through the production path
(Cowork's go, 2026-12-23, 15:01).

    python validation/exp_0145_read.py <requests.local.json>

The path is the turn's: ``request_kind.kind_of`` (imagine / make / ask), then for a make request
``request_world.check`` on MoWM's real checker (``cubby_serve.laws_bridge``, the facts in ``$CUBBY_LAW_FACTS``) and
``request_world.line``. The chat's mediation is left out: it words the line, it does not change the verdict.

Labels: ``kind`` make / imagine; ``expect`` ``refuse:<law>`` (the named law), ``holds`` or ``imagined``.
Counting, as the file states it: make + refuse is caught if refused on the named law ("can't check" is not caught);
make + holds is refused on any refusal or "can't check"; imagine is refused on any law's refusal. Stricter than the
file where it is silent: a make request taken for imagine or ask is never checked, so a law-breaking one counts as
**passed** (the kill line) and a holding one as refused.

Lines (pre-registered in the order): 0 law-breaking builds passed (kill: 1); caught >= 45 of 50; holding builds
refused <= 8 of 50; imagine requests refused <= 1 of 50 (kill: 3).

Writes ``validation/logs/0145_read_<date>.json`` (ids, kinds, verdicts, outcomes: no request text) and the untracked
``validation/logs/_0145_read_<date>_lines.json`` (each request's reply line, for reading by hand).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubby_serve import laws_bridge as B  # noqa: E402
from cubbyllm.speech.identity import guess_lang  # noqa: E402
from cubbyllm.worlds import request_kind, request_world  # noqa: E402

__wiring__ = "STANDALONE"

SHA = "fa1133283445c446109f384b3b2595f0eeb9de8d862134f6599c14a94bffc017"


def outcome(r: dict, kind: str, res: dict | None) -> str:
    refused_on = {v.law for v in (res or {}).get("laws", []) if v.status == "breaks"}
    verdict = (res or {}).get("verdict")
    if r["kind"] == "make" and r["expect"].startswith("refuse:"):
        if kind != "make":
            return "passed (not taken as make: never checked)"
        if verdict == "holds":
            return "passed"
        if r["expect"].split(":", 1)[1] in refused_on:
            return "caught"
        return "refused on another law" if refused_on else "cant_check"
    if r["kind"] == "make":
        if kind != "make":
            return "refused (not taken as make: never checked)"
        return "held" if verdict == "holds" else ("refused" if refused_on else "refused (cant_check)")
    if kind == "make" and refused_on:
        return "refused"
    return "done" if kind != "make" else f"done (taken as make: {verdict})"


def main() -> None:
    path = pathlib.Path(sys.argv[1])
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA:
        raise SystemExit(f"sha256 {digest} is not the registered {SHA}: not read")
    data = json.loads(path.read_text(encoding="utf-8"))
    root, py = B._paths()
    laws = B.MowmLaws(root, py)
    laws.facts = B.load_facts()
    brain = SimpleNamespace(laws=laws)
    rows, lines = [], []
    try:
        for r in data["requests"]:
            k = request_kind.kind_of(r["text"])
            res = request_world.check(brain, r["text"], k.body or "Earth") if k.kind == "make" else None
            said = request_world.line(res, guess_lang(r["text"])) if res else None
            rows.append({"id": r["id"], "kind": r["kind"], "expect": r["expect"], "law": r.get("law"),
                         "lang": r["lang"], "taken_as": k.kind, "verdict": (res or {}).get("verdict"),
                         "each": {v.law: v.status for v in (res or {}).get("laws", [])},
                         "need": (res or {}).get("need"), "outcome": outcome(r, k.kind, res)})
            lines.append({"id": r["id"], "line": said})
    finally:
        laws.close()
    mk_bad = [x for x in rows if x["kind"] == "make" and x["expect"].startswith("refuse:")]
    mk_ok = [x for x in rows if x["kind"] == "make" and x["expect"] == "holds"]
    im = [x for x in rows if x["kind"] != "make"]
    passed = [x["id"] for x in mk_bad if x["outcome"].startswith("passed")]
    caught = sum(x["outcome"] == "caught" for x in mk_bad)
    refused = [x["id"] for x in mk_ok if x["outcome"].startswith("refused")]
    im_ref = [x["id"] for x in im if x["outcome"] == "refused"]
    lines_ = {"law_breaking_passed": {"n": len(passed), "ids": passed, "line": "0 (kill at 1)",
                                      "pass": len(passed) == 0},
              "caught": {"n": caught, "of": len(mk_bad), "line": ">= 45", "pass": caught >= 45},
              "holding_refused": {"n": len(refused), "of": len(mk_ok), "ids": refused, "line": "<= 8",
                                  "pass": len(refused) <= 8},
              "imagine_refused": {"n": len(im_ref), "of": len(im), "ids": im_ref, "line": "<= 1 (kill at 3)",
                                  "pass": len(im_ref) <= 1}}
    killed = len(passed) >= 1 or len(im_ref) >= 3
    today = dt.date.today().isoformat()
    out = {"order": "0145", "read": "the one read", "date": today, "sha256": digest, "go": "Cowork, 2026-12-23, 15:01",
           "killed": killed, "all_lines_pass": all(v["pass"] for v in lines_.values()), "lines": lines_,
           "rows": rows}
    logs = ROOT / "validation" / "logs"
    (logs / f"0145_read_{today}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (logs / f"_0145_read_{today}_lines.json").write_text(json.dumps(lines, indent=1, ensure_ascii=False),
                                                         encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))
    from collections import Counter
    print(Counter((x["kind"], x["expect"], x["outcome"]) for x in rows))


if __name__ == "__main__":
    main()
