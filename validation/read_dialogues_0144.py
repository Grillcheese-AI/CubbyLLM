"""read_dialogues_0144 -- order 0144, item 5's second read: 50 scripted six-turn dialogues, scored without a judge.

The dialogues are `validation/builders/dialogues_0144.py`'s (``{id, turns: [6], slot, rule}``); the replies are
``{id, replies: [6]}`` a line, from any path (this file's `seat_replies` for the 450M, the 1B's read after its run).
- **recall:** reply 6 holds the turn-1 slot exactly (case and accents folded; a number's digits with any thousands
  separator), by slot kind.
- **repeats:** the share of word 4-grams in the six replies that already came earlier in the same dialogue (within a
  reply or in an earlier one): (4-grams - distinct) / 4-grams over the dialogue, then the mean over dialogues.
- **rule kept:** replies 2 to 6 by `exp_if_follow.check` (one sentence, a word not used, French), by rule kind: the
  share of the 250 replies, and the share of dialogues that keep it in all five.

Two rows on the 450M (Cowork, 2026-12-26 01:19), both under the served preset's flags (read at run time from
cubby-stack's built-in ``cubby`` preset by `served_preset.record`, its hash in the log), on the talk seat the preset
serves (``Cubby450mTalk`` on
``Cubby450mTrunk``, grilly2):
- **the seat** (``--row seat``, the baseline): `seat_replies`, greedy, one draft a turn; every earlier exchange goes in
  ``context["turns"]`` and `talk.talk_prompt` renders them, as the 1B will be read. ``--span N`` keeps the last N.
- **as served** (``--row served``, reported with no line): `served_replies`, each turn through ``CubbyChat.turn`` as
  `validation/sft/served_0104.py` plays it (no VM: the first offered is spoken; four drafts at 0.7, fixed seeds;
  the guards, the record and the sheet's checks), with the chat's own ``history_turns`` (1) and no facts looked up.

  python validation/read_dialogues_0144.py --set <set.jsonl> --replies <replies.jsonl> [--out <log.json>]
  <grilly2's python> validation/read_dialogues_0144.py --set <set.jsonl> --row seat|served --export <450M export>
      --adapter <talk adapter> [--tokenizer <tokenizer.json>] [--span N] --replies-out <replies.jsonl> [--first N]
      [--out <log>]      # resumes: dialogues already in --replies-out are skipped; --first N plays N more at most
-> a log of counts and rates only (no reply text): validation/logs/dialogues_0144_<tag>_<date>.json

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import json
import os
import re
import sys
import unicodedata

__wiring__ = "STANDALONE"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exp_if_follow as IF                                                    # noqa: E402  (the rule checkers)



def preset_env() -> tuple[dict, str]:
    """The served preset's flags and its hash, from cubby-stack (`served_preset`, the one place for them)."""
    import served_preset
    rec = served_preset.record()
    return dict(rec["env"]), rec["sha"]

DIGITS = re.compile(r"\d(?:[\d,.\u00a0\u202f ]*\d)?")


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()


def recalled(slot: dict, reply: str) -> bool:
    """Does `reply` hold the slot's value exactly?"""
    v = str(slot["value"])
    if slot["kind"] == "number":
        return any(re.sub(r"\D", "", m) == v for m in DIGITS.findall(reply or ""))
    return re.search(r"(?<!\w)" + re.escape(fold(v)) + r"(?!\w)", fold(reply)) is not None


def repeats(replies: list[str]) -> tuple[int, int]:
    """(4-grams, of which already seen earlier in the dialogue)."""
    seen, n, again = set(), 0, 0
    for r in replies:
        ws = [w.lower() for w in IF.words_of(r or "")]
        for i in range(len(ws) - 3):
            g = tuple(ws[i:i + 4])
            n += 1
            again += g in seen
            seen.add(g)
    return n, again


def score(rows: list[dict], replies: dict) -> dict:
    """The three scores over the dialogues that have six replies; the rest are counted as missing."""
    rec, kept, rep = collections.defaultdict(list), collections.defaultdict(list), []
    whole, missing = collections.defaultdict(list), 0
    for d in rows:
        got = replies.get(d["id"])
        if not got or len(got) != 6:
            missing += 1
            continue
        rec[d["slot"]["kind"]].append(recalled(d["slot"], got[5]))
        k = [IF.check(d["rule"]["check"], r) for r in got[1:]]
        kept[d["rule"]["kind"]] += k
        whole[d["rule"]["kind"]].append(all(k))
        n, again = repeats(got)
        rep.append(again / n if n else 0.0)

    def rate(v):
        return round(sum(v) / len(v), 4) if v else None
    every = [x for v in rec.values() for x in v]
    return {"dialogues": len(rows) - missing, "missing": missing,
            "recall": {"all": rate(every), "n": len(every), **{k: rate(v) for k, v in sorted(rec.items())}},
            "repeated_4grams": {"mean": rate(rep), "n": len(rep)},
            "rule_kept": {"replies": rate([x for v in kept.values() for x in v]),
                          "dialogues_all_five": rate([x for v in whole.values() for x in v]),
                          **{k: {"replies": rate(v), "dialogues_all_five": rate(whole[k])} for k, v in sorted(kept.items())}}}


def load_seat(export: str, tokenizer: str, adapter: str):
    sys.path.insert(0, os.path.dirname(HERE))
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import Cubby450mTalk
    return Cubby450mTalk(Cubby450mTrunk(export, tokenizer, {"talk": adapter}), "talk")


def seat_replies(rows: list[dict], seat, span: int | None = None, max_new: int = 160) -> dict:
    """Six turns a dialogue through the talk seat, greedy; the earlier exchanges (the last `span`, else all) in the
    context the server's chat gives `talk_prompt`."""
    out = {}
    for d in rows:
        said: list[tuple[str, str]] = []
        for turn in d["turns"]:
            before = said if span is None else said[-2 * span:] if span > 0 else []
            reply = seat.emit(turn, max_new_tokens=max_new, temperature=0.0,
                              context={"turns": before + [("user", turn)]})
            said += [("user", turn), ("assistant", reply)]
        out[d["id"]] = [t for role, t in said if role == "assistant"]
    return out


def served_replies(rows: list[dict], seat, seed: int = 0) -> dict:
    """Six turns a dialogue through ``CubbyChat.turn`` (a new chat a dialogue, its own history_turns), the reply
    spoken carried on."""
    sys.path.insert(0, os.path.dirname(HERE))
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.speech import chat
    from cubbyllm.speech.identity import load_facts
    facts, out = load_facts(), {}
    for d in rows:
        c = chat.CubbyChat(seat, facts)
        c.appraiser = ModelAppraiser(seat, facts)
        c._turns = int(seed) * 100_000                   # the draws' seeds, as served_0104 fixes them
        got = []
        for text in d["turns"]:
            c.nudge(text)
            got.append(c.turn(text, mediate=False)["reply"])
        out[d["id"]] = got
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", required=True)
    ap.add_argument("--replies", default=None, help="score these replies; else drive the seat")
    ap.add_argument("--export", default=None)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--tokenizer", default=None, help="default: the export's tokenizer.json")
    ap.add_argument("--span", type=int, default=None, help="earlier exchanges shown (default: all)")
    ap.add_argument("--row", choices=["seat", "served"], default="seat")
    ap.add_argument("--seed", type=int, default=0, help="--row served: the draws' seeds")
    ap.add_argument("--max-new", type=int, default=160)
    ap.add_argument("--replies-out", default=None)
    ap.add_argument("--first", type=int, default=0, help="play at most N more dialogues (chunks on the home card)")
    ap.add_argument("--tag", default="450m")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [json.loads(t) for t in open(a.set, encoding="utf-8") if t.strip()]
    if a.replies:
        reps = {r["id"]: r["replies"] for r in map(json.loads, open(a.replies, encoding="utf-8")) if r}
    else:
        if not (a.export and a.adapter and a.replies_out):
            ap.error("without --replies: --export, --adapter and --replies-out")
        flags, preset_sha = preset_env()
        os.environ.update(flags)
        reps = ({r["id"]: r["replies"] for r in map(json.loads, open(a.replies_out, encoding="utf-8")) if r}
                if os.path.exists(a.replies_out) else {})
        todo = [d for d in rows if d["id"] not in reps][: a.first or None]
        seat = load_seat(a.export, a.tokenizer or os.path.join(a.export, "tokenizer.json"), a.adapter) if todo else None
        for d in todo:                                   # one dialogue at a time, written as it ends
            got = seat_replies([d], seat, a.span, a.max_new) if a.row == "seat" else served_replies([d], seat, a.seed)
            with open(a.replies_out, "a", encoding="utf-8") as f:
                f.writelines(json.dumps({"id": k, "replies": v}, ensure_ascii=False) + "\n" for k, v in got.items())
            reps.update(got)
            print(f"{d['id']} done ({len(reps)} of {len(rows)})", flush=True)
    res = {"set": os.path.basename(a.set), "tag": a.tag, "row": None if a.replies else a.row,
           "preset_sha": None if a.replies else preset_sha,
           "span": a.span if a.row == "seat" else "history_turns", "seed": a.seed if a.row == "served" else None,
           "seat": {"export": os.path.basename(os.path.normpath(a.export)) if a.export else None,
                    "adapter": os.path.basename(os.path.normpath(a.adapter)) if a.adapter else None},
           **score(rows, reps)}
    out = a.out or os.path.join(HERE, "logs", f"dialogues_0144_{a.tag}_{_dt.date.today().isoformat()}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("dialogues", "recall", "repeated_4grams", "rule_kept")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
