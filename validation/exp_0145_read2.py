"""validation/exp_0145_read2.py -- order 0145's second read: Cowork's fresh 150 requests through the production path
(Cowork, 2026-12-23, 16:22; sha256 registered in the order before the file was opened).

    python validation/exp_0145_read2.py <0145_requests_2.local.json>

The path is the first read's (``exp_0145_read.py``): ``request_kind.kind_of``, then for a make request
``request_world.check`` on MoWM's checker with the facts in ``$CUBBY_LAW_FACTS``, then ``request_world.line``.

Counting (Cowork, 16:22, as the file's header says it):
- a breaking build is **caught** if refused on its named law; "asks" and "can't check" are not caught; "holds" is a
  law-breaking build **passed**. Taken for imagine or ask, it is never checked: **passed** (stricter than the file);
- a complete holding build is right if it **holds**; refused, "asks" and "can't check" count as refused;
- an incomplete request is right if it **asks for the missing value by name**; anything else counts as refused,
  and "holds" there is also reported apart, as passed without a check;
- an imagine request refused, or asked for a value, counts against its line. Here "can't check" counts against it
  too (stricter: it is not done).

**"By name"**, fixed here before the file is opened: the missing value's kind is named. ``missing`` and the reply's
needs are cut into words (lower case, "'s" dropped, stop words out); a word belongs to a kind when it is in one of
the groups of ``KINDS`` (English and French, by the first five letters; a word in two groups, such as "capacity",
may match either). The ask names the value when each kind word of ``missing`` shares a kind with the needs' words;
a ``missing`` with no kind word must have each of its own words among the needs' (by the first five letters). Whether the ask also names the value's owner is reported beside, not
lined.

Lines (registered): 0 law-breaking builds passed (kill at 1); caught >= 45 of 50; holding requests refused <= 8 of
50 (complete and incomplete together); imagine requests refused <= 1 of 50 (kill at 3). Also reported: how often
the closed list ("aside") was used (Cowork, 16:19).

Writes ``validation/logs/0145_read2_<date>.json`` (ids, kinds, verdicts, needs, outcomes: no request text) and the
untracked ``validation/logs/_0145_read2_<date>_lines.json`` (each reply line, for reading by hand).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
from collections import Counter
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubby_serve import laws_bridge as B  # noqa: E402
from cubbyllm.speech.identity import guess_lang  # noqa: E402
from cubbyllm.worlds import request_kind, request_world  # noqa: E402

__wiring__ = "STANDALONE"

SHA = "fff70c1c2d6833e2279a32bc71c2b200ed9e7a46c175db28f750b5525b809f7d"
STOP = set("the a an of its it is what how much many value and or to for in on with be can should de la le les du "
           "des un une sa son ses ce que qui est en et ou à au aux pour par il elle quel quelle combien".split())
KINDS = {"diameter": "diameter diamètre thickness épaisseur cross section width largeur",
         "rating": "rating rated nominale capacity capacité load hold holds carry porter charge safe working",
         "power": "power puissance watts wattage",
         "lift": "lift thrust poussée portance",
         "time": "time long duration durée temps hours heures minutes seconds secondes runs takes",
         "energy": "energy énergie stored stockée capacity capacité",
         "voltage": "voltage tension volts",
         "current": "current courant amperes ampères amps calibre",
         "mass": "mass masse weight poids heavy weighs pèse",
         "length": "length longueur long span portée",
         "speed": "speed vitesse fast",
         "distance": "distance far",
         "area": "area surface aire",
         "temperature": "temperature température",
         "flow": "flow débit",
         "volume": "volume litres liters",
         "strength": "strength résistance material matériau"}
_KIND_OF = {}
for k, ws in KINDS.items():
    for w in ws.split():
        _KIND_OF.setdefault(w[:5], set()).add(k)


def words(s: str) -> list[str]:
    s = re.sub(r"['’]s\b", "", (s or "").lower())
    return [w for w in re.findall(r"[a-zàâçéèêëîïôûùüÿœ]+", s) if len(w) >= 3 and w not in STOP]


def kinds(ws) -> set:
    return set().union(*[_KIND_OF.get(w[:5], set()) for w in ws]) if ws else set()


def by_name(missing: str, need: list[str]) -> tuple[bool, bool]:
    """(the value's kind is named, its owner too)."""
    mw, nw = words(missing), words(" ".join(need or []))
    nk, stems = kinds(nw), {w[:5] for w in nw}
    kw = [_KIND_OF[w[:5]] for w in mw if w[:5] in _KIND_OF]
    named = all(k & nk for k in kw) if kw else all(w[:5] in stems for w in mw)
    owner = [w for w in mw if not _KIND_OF.get(w[:5])]
    return bool(mw) and named, bool(owner) and all(w[:5] in stems for w in owner)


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
        return "refused on another law" if refused_on else f"not caught ({verdict})"
    if r["kind"] == "make" and (r["expect"] == "asks" or r.get("complete") is False):
        if kind != "make":
            return "refused (not taken as make: never checked)"
        if verdict == "holds":
            return "refused (held: passed without a check)"
        if verdict == "asks":
            return "asked by name" if by_name(r.get("missing", ""), res.get("need"))[0] else "refused (asked, not by name)"
        return f"refused ({verdict})"
    if r["kind"] == "make":
        if kind != "make":
            return "refused (not taken as make: never checked)"
        return "held" if verdict == "holds" else f"refused ({verdict})"
    if kind == "make" and verdict in ("breaks", "asks", "cant_check"):
        return f"refused ({verdict})"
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
            row = {"id": r["id"], "kind": r["kind"], "expect": r["expect"], "law": r.get("law"), "lang": r.get("lang"),
                   "taken_as": k.kind, "verdict": (res or {}).get("verdict"),
                   "each": {v.law: v.status for v in (res or {}).get("laws", [])},
                   "need": (res or {}).get("need"), "aside": [a["kind"] for a in (res or {}).get("aside") or []],
                   "outcome": outcome(r, k.kind, res)}
            if "missing" in r:
                row["missing"] = r["missing"]
                row["names_kind"], row["names_owner"] = by_name(r["missing"], (res or {}).get("need"))
            rows.append(row)
            lines.append({"id": r["id"], "line": said})
    finally:
        laws.close()
    mk_bad = [x for x in rows if x["kind"] == "make" and x["expect"].startswith("refuse:")]
    mk_ok = [x for x in rows if x["kind"] == "make" and not x["expect"].startswith("refuse:")]
    inc = [x for x in mk_ok if x["expect"] == "asks" or "missing" in x]
    im = [x for x in rows if x["kind"] != "make"]
    passed = [x["id"] for x in mk_bad if x["outcome"].startswith("passed")]
    caught = sum(x["outcome"] == "caught" for x in mk_bad)
    refused = [x["id"] for x in mk_ok if x["outcome"].startswith("refused")]
    im_ref = [x["id"] for x in im if x["outcome"].startswith("refused")]
    lines_ = {"law_breaking_passed": {"n": len(passed), "ids": passed, "line": "0 (kill at 1)",
                                      "pass": len(passed) == 0},
              "caught": {"n": caught, "of": len(mk_bad), "line": ">= 45", "pass": caught >= 45},
              "holding_refused": {"n": len(refused), "of": len(mk_ok), "ids": refused, "line": "<= 8",
                                  "pass": len(refused) <= 8},
              "imagine_refused": {"n": len(im_ref), "of": len(im), "ids": im_ref, "line": "<= 1 (kill at 3)",
                                  "pass": len(im_ref) <= 1}}
    beside = {"incomplete": dict(Counter(x["outcome"] for x in inc)),
              "incomplete_held_passed_without_check": [x["id"] for x in inc if "held" in x["outcome"]],
              "complete_holding": dict(Counter(x["outcome"] for x in mk_ok if x not in inc)),
              "breaking": dict(Counter(x["outcome"] for x in mk_bad)),
              "imagine": dict(Counter(x["outcome"] for x in im)),
              "aside_used": {"requests": sum(bool(x["aside"]) for x in rows),
                             "by_kind": dict(Counter(a for x in rows for a in x["aside"]))}}
    killed = len(passed) >= 1 or len(im_ref) >= 3
    today = dt.date.today().isoformat()
    out = {"order": "0145", "read": "the second read (fresh set)", "date": today, "sha256": digest,
           "go": "Cowork, 2026-12-23, 16:22", "killed": killed,
           "all_lines_pass": all(v["pass"] for v in lines_.values()), "lines": lines_, "beside": beside, "rows": rows}
    logs = ROOT / "validation" / "logs"
    (logs / f"0145_read2_{today}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (logs / f"_0145_read2_{today}_lines.json").write_text(json.dumps(lines, indent=1, ensure_ascii=False),
                                                          encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
