"""Order 0118's chat read: 0104's development turns (40 conversations, 150 turns, no question of fact) as served
(`validation/sft/served_0104.py`, talk_v3a, ``--prompt today``, seed 0), with the talk mode set for the whole run.

  play      ``--mode unset`` runs served_0104 as it is; ``--mode direct`` sets the turn's mode first (``talk_mode``:
            every draft at most 32 tokens, cut to its first sentence). "Today" is the same run from a checkout of the
            commit before 0118 (its own served_0104.py, ``--out`` beside these).
  compare   unset against today, reply by reply (byte-identical or not), and how many of direct's replies are one
            sentence; counts only (``--log``).

  <grilly2's python> validation/talk_modes_chat_0118.py play --mode direct --adapter <talk_v3a> --out <pool>
  python validation/talk_modes_chat_0118.py compare --today <pool> --unset <pool> --direct <pool> --log <json>

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"


def play(mode: str, rest: list[str]) -> int:
    from cubbyllm.speech import talk_mode
    from validation.sft import served_0104
    if mode != "unset":
        talk_mode._NOW.set(mode)                       # the whole run in this mode (the server sets it per turn)
    return served_0104.main(rest)


def _turns(path: str) -> dict:
    out = {}
    for line in open(path, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            for i, t in enumerate(r["turns"]):
                out[(r["id"], i)] = t
    return out


def compare(today: str, unset: str, direct: str) -> dict:
    from cubbyllm.speech.talk_mode import first_sentence
    ta, tb, td = _turns(today), _turns(unset), _turns(direct)
    a, b, d = ({k: t.get("reply") for k, t in x.items()} for x in (ta, tb, td))
    keys = sorted(set(a) & set(b))
    one = [k for k in d if isinstance(d[k], str) and (first_sentence(d[k]) or d[k].strip()) == d[k].strip()]
    return {"turns_today": len(a), "turns_unset": len(b), "compared": len(keys),
            "unset_byte_identical": sum(1 for k in keys if a[k] == b[k]),
            "direct_turns": len(d), "direct_one_sentence": len(one),
            "direct_words_mean": round(sum(len(str(v).split()) for v in d.values()) / max(1, len(d)), 2),
            "unset_words_mean": round(sum(len(str(v).split()) for v in b.values()) / max(1, len(b)), 2),
            "safe_line": {"today": sum(1 for t in ta.values() if t.get("spoke_safe")),
                          "unset": sum(1 for t in tb.values() if t.get("spoke_safe")),
                          "direct": sum(1 for t in td.values() if t.get("spoke_safe"))}}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "play":
        ap = argparse.ArgumentParser()
        ap.add_argument("--mode", choices=("unset", "direct", "chatty"), required=True)
        a, rest = ap.parse_known_args(argv[1:])
        return play(a.mode, rest)
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("compare",))
    ap.add_argument("--today", required=True)
    ap.add_argument("--unset", required=True)
    ap.add_argument("--direct", required=True)
    ap.add_argument("--log", required=True)
    a = ap.parse_args(argv)
    res = compare(a.today, a.unset, a.direct)
    pathlib.Path(a.log).write_text(json.dumps({"order": "0118", "set": "0104 dev", **res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
