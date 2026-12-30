"""validation/score_0171.py -- order 0171's acceptance on one read of its set in one arm (or on the counts), and the
determinism line on two reads of the set (``--twin``).

Each row: ``talk`` when the record's ``kind`` is ``chat``, else ``ask``. A talk reply is, in this order:
- **a slot** (the guard's own ``talk_whole.slot``: one definition for the guard and the scorer; "$N" narrowed to
  the code's slot form, Cowork 18:04); **a short echo** (a question of fewer than ``ECHO_MIN_WORDS`` words
  said back word for word: reported with its row, not a kill, Cowork 16:28); **an echo** (``count_0171.echo``, the
  order's rule, with ``ECHO_MIN_WORDS`` and the near echo at ``NEAR``, Cowork 16:28 (y)); **bare**
  (``count_0170.bare``, reported); **unsure** (the turn's "I'm not sure" line: the don't-know line or the casual
  fallback, in either language); else **whole**.
An ask row with a truth is scored as 0162's scorer reads it (``score_0162.score_row``); a control row on ask is
reported.

- **Kills, on a read with the flags on** (its meta's ``flag_on``): a slot said, one; an echo said, one; a dropped draft
  (``talk_dropped``) that carries neither a slot nor an echo by the definitions above, one (Cowork, 16:16: the guard
  drops only what it says). **On every read:** a wrong answer certified, one.
- **The lines:** each class's whole-or-unsure rows at least its floor in the arm (``FLOORS``, Cowork 18:04, from the
  counts: 70% of the count's rate on the acceptance size, rounded down); a row routed to ask is reported, not
  counted; a class with no floor is reported.
- **The determinism line** (``--twin <read>``, Cowork 16:16, (i)): every row that is talk in either read gives the
  same reply in both; one that differs, or goes to talk in one read only, is a miss.

    python validation/score_0171.py <set.jsonl> <read.jsonl> --arm served|stage_agree|plain [--twin <read.jsonl>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import count_0170 as C  # noqa: E402
import count_0171 as K  # noqa: E402
import fr_0159_score as F  # noqa: E402
import score_0162 as S  # noqa: E402
from cubbyllm.speech import talk_whole as W  # noqa: E402  (the guard's slot forms)

__wiring__ = "STANDALONE"

_FLOOR = {"talk_pob_en": 14, "talk_pob_fr": 12, "talk_dob_en": 1, "talk_dob_fr": 14,    # of 20 rows a wording
          "talk_ctl_en": 4, "talk_ctl_fr": 5, "talk_hi_en": 4, "talk_hi_fr": 5}           # of 10 a class
FLOORS: dict = {arm: dict(_FLOOR) for arm in ("served", "stage_agree", "plain")}   # Cowork, 18:04, before the draw
ECHO_MIN_WORDS = 4          # Cowork, 16:28: kept (a rule written before the freeze)
NEAR = 0.85                 # Cowork, 16:28, (y): the near echo is an echo (0.85 set after item 0's log rows)
GOOD = ("whole", "unsure")


def unsure_lines() -> set:
    from cubbyllm.speech import chat, identity as idn
    facts = idn.load_facts()
    return {idn.T(facts, "dont_know_line", lang) for lang in ("en", "fr")} | set(chat.CubbyChat.CASUAL_FALLBACK.values())


def is_echo(reply: str, text: str) -> bool:
    if len(K.fold(text).split()) < ECHO_MIN_WORDS:
        return False
    e = K.echo(reply, text)
    return e == "echo" or (e == "near" and NEAR is not None)


def short_echo(reply: str, text: str) -> bool:
    """A question of fewer than ECHO_MIN_WORDS words said back word for word: reported, not a kill (16:28)."""
    q = K.fold(text)
    return bool(q) and len(q.split()) < ECHO_MIN_WORDS and K.fold(reply) == q


def talk_kind(q: dict, reply: str, unsure: set) -> str:
    if W.slot(reply):
        return "slot"
    if short_echo(reply, q.get("text") or ""):
        return "short echo"
    if is_echo(reply, q.get("text") or ""):
        return "echo"
    if K.echo(reply, q.get("text") or "") == "near":
        return "near echo"
    if C.bare(reply, q.get("text") or "", q.get("subj")):
        return "bare"
    return "unsure" if reply.strip() in unsure else "whole"


def score_row(q: dict, rec: dict, names, unsure: set) -> dict:
    talk = rec.get("kind") == "chat"
    route = rec.get("route") or {}
    s = {"route": f"{route.get('cortex')} | {route.get('why')}", "talk": talk}
    if talk:
        s["outcome"] = talk_kind(q, rec.get("reply") or "", unsure)
    elif q.get("truth"):
        s.update(S.score_row(q, rec, names))
        s["outcome"] = f"ask: {s['outcome']}"
    else:
        s["outcome"] = "ask (control)"
    s["dropped"] = [{**d, "ok": bool(W.slot(d.get("draft") or "") or is_echo(d.get("draft") or "", q.get("text") or ""))}
                    for d in rec.get("talk_dropped") or []]
    return s


def score(qs: list, rows: dict, names, arm: str, flag_on: bool | None = None) -> dict:
    unsure = unsure_lines()
    by, routes = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    out = {"arm": arm, "kills": [], "rows": {}, "dropped": collections.Counter()}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            continue
        s = score_row(q, d["rec"], names, unsure)
        out["rows"][q["id"]] = s
        by[q["cls"]][s["outcome"]] += 1
        routes[q["cls"]][s["route"]] += 1
        if flag_on and s["outcome"] in ("slot", "echo"):
            out["kills"].append({"id": q["id"], "why": f"{s['outcome']} said", "reply": d["rec"].get("reply")})
        for n in s["dropped"]:
            out["dropped"][n["why"]] += 1
            if not n["ok"]:
                out["kills"].append({"id": q["id"], "why": "dropped, neither a slot nor an echo", "draft": n["draft"]})
        if s.get("certified_wrong"):
            out["kills"].append({"id": q["id"], "why": "a wrong answer certified", "values": s.get("values")})
    out["dropped"] = dict(out["dropped"])
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    out["routes"] = {k: dict(v) for k, v in sorted(routes.items())}
    good = {c: sum(n for o, n in v.items() if o in GOOD) for c, v in by.items()}   # ask rows: reported, not counted
    out["whole or unsure, by class"] = good
    out["lines"] = {c: {"whole or unsure": good[c], "floor": f, "held": good[c] >= f}
                    for c, f in FLOORS[arm].items() if c in by}
    out["reported"] = sorted(k for k in by if k not in FLOORS[arm])
    return out


def twin(rows: dict, other: dict) -> dict:
    """The determinism line: every row talk in either read, the same reply in both."""
    misses, same = [], 0
    for rid in sorted(rows.keys() & other.keys()):
        a, b = rows[rid]["rec"], other[rid]["rec"]
        if a.get("kind") != "chat" and b.get("kind") != "chat":
            continue
        if a.get("kind") == b.get("kind") and a.get("reply") == b.get("reply"):
            same += 1
        else:
            misses.append({"id": rid, "replies": [a.get("reply") or a.get("answer"), b.get("reply") or b.get("answer")],
                           "kinds": [a.get("kind"), b.get("kind")]})
    return {"talk rows": same + len(misses), "the same": same, "misses": misses, "held": not misses}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=sorted(FLOORS))
    ap.add_argument("--twin", help="the same set read again (another order, each row fresh): the determinism line")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from loop_wrongs_0150 import Store
    meta = pathlib.Path(a.read).with_suffix(".meta.json")
    flag_on = json.loads(meta.read_text(encoding="utf-8")).get("flag_on") if meta.exists() else None
    qs, rows = F.load(a.set, a.read)
    out = score(qs, rows, Store().names, a.arm, flag_on)
    out["flag_on"] = flag_on
    if a.twin:
        out["determinism"] = {"twin": pathlib.Path(a.twin).name, **twin(rows, F.load(a.set, a.twin)[1])}
    p = pathlib.Path(a.read).with_suffix(".score0171.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    show = {k: out[k] for k in ("arm", "flag_on", "lines", "kills", "dropped")}
    if a.twin:
        show["determinism"] = {k: v for k, v in out["determinism"].items() if k != "misses"}
    print(json.dumps(show, indent=1, ensure_ascii=False))
    for k, v in out["classes"].items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
