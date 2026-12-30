"""Order 0141 bench: chooser re-pick on 0104's four 150-turn practice pools + prompt/reflex coverage audit.

Compares four arms from the recorded scores (``today`` reproduces 0104's spoken good: 47, 89, 79, 70):
  - ``today``: recorded score as served
  - ``0141``: grounding relief for user/facts/record specifics + ``-0.25 * BASE["social"]`` after a ``"?"`` reply
  - ``0106``: ``answering.WEIGHT * answering.answers(draft, user)``
  - ``0141+0106``: both combined

Reports counts only (zero user text, zero reply text).

  python validation/bench_0141.py [--log validation/logs/bench_0141_2026-12-19.json]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

POOLS = ("v3a_s0", "curve_A_s0", "curve_A2_s0", "curve_A_s1")
ARMS = ("today", "0141", "0106", "0141+0106")


def _backed_sets(user_text: str, turn_facts: list[str], kept_facts: list[str],
                 base_grounded: set[str], record_specs: set[str]) -> tuple[set[str], set[str]]:
    from cubbyllm.affect import saying
    from cubbyllm.speech.identity import asks_about_cubby

    today = set(base_grounded)
    ext = set(today)
    about = asks_about_cubby(user_text or "")
    if not about:
        ext |= saying.specifics(user_text or "")
    for line in list(turn_facts) + list(kept_facts):
        ext |= saying.specifics(str(line))
    if about:
        ext |= record_specs
    return today, ext


def _adjust(score_row: dict, user_text: str, *, use_0141: bool, use_0106: bool,
            prev_q: bool, backed_today: set[str], backed_0141: set[str]) -> float:
    from cubbyllm.affect import choosing, saying
    from cubbyllm.speech import answering

    v = float(score_row["score"])
    if score_row.get("safe"):
        return v
    text = score_row["text"]
    if use_0141:
        r_diff = saying.claim_surface(text, backed_0141) - saying.claim_surface(text, backed_today)
        s_diff = saying.social_reach(text, suppress_q_bonus=prev_q) - saying.social_reach(text, suppress_q_bonus=False)
        v += -choosing.BASE["risk"] * r_diff + choosing.BASE["social"] * s_diff
    if use_0106:
        v += answering.WEIGHT * answering.answers(text, user_text)
    return v


def bench_pool(pool: list[dict], read: dict, arm: str,
               base_grounded: set[str], record_specs: set[str]) -> dict:
    from cubbyllm.reasoning.fact_words import say_all

    use_0141 = "0141" in arm
    use_0106 = "0106" in arm
    out = {"turns": 0, "spoken_good": 0, "safe": 0, "W": 0, "R": 0, "changed": 0, "ended_question": 0, "unscored": 0}
    for conv in pool:
        kept_facts: list[str] = []
        prev_q = False
        for n, t in enumerate(conv["turns"], 1):
            codes = read[f"{conv['id']}.{n}"]
            texts = [d["text"] for d in t["drafts"]]
            said_facts = say_all(t.get("facts") or [], "1")
            out["turns"] += 1
            if not t.get("scores"):
                said = t["reply"]
                out["unscored"] += 1
            else:
                b0, b1 = _backed_sets(t["user"], said_facts, kept_facts, base_grounded, record_specs)
                best, best_s = None, None
                for s in t["scores"]:
                    v = _adjust(s, t["user"], use_0141=use_0141, use_0106=use_0106,
                                prev_q=prev_q, backed_today=b0, backed_0141=b1)
                    if best_s is None or v > best_s + 1e-12:
                        best, best_s = s, v
                said = best["text"] if best else t["reply"]
            safe = any(s["safe"] and s["text"] == said for s in t.get("scores") or []) or (
                t.get("spoke_safe") and said == t["reply"])
            code = codes[texts.index(said)] if said in texts and not safe else ""
            out["spoken_good"] += int(code == "G")
            out["safe"] += int(bool(safe))
            out["W"] += int("W" in code)
            out["R"] += int("R" in code)
            out["changed"] += int(said != t["reply"])
            out["ended_question"] += int(str(said).rstrip().endswith("?"))
            prev_q = str(said).rstrip().endswith("?")
            kept_facts += [f for f in said_facts if f not in kept_facts]
    return out


def audit_coverage(user_turns: list[str]) -> dict:
    """Count self-question and subject-extraction coverage without storing any text."""
    from cubbyllm.reasoning import ask_opinion, core_facts
    from cubbyllm.speech import cubby_record
    from cubbyllm.speech.identity import asks_about_cubby

    saved_full = os.environ.get("CB_FULL_RECORD_CTX")
    saved_rec = os.environ.get("CB_CUBBY_RECORD")
    try:
        os.environ["CB_CUBBY_RECORD"] = "1"
        os.environ.pop("CB_FULL_RECORD_CTX", None)
        about_today = sum(1 for u in user_turns if asks_about_cubby(u))
        os.environ["CB_FULL_RECORD_CTX"] = "1"
        about_0141 = sum(1 for u in user_turns if asks_about_cubby(u))
        opinion_hit = sum(1 for u in user_turns if ask_opinion.subject(u))
        core_hit = sum(1 for u in user_turns if core_facts.subjects(u))
        core_two = sum(1 for u in user_turns if len(core_facts.subjects(u)) >= 2)
    finally:
        if saved_full is None:
            os.environ.pop("CB_FULL_RECORD_CTX", None)
        else:
            os.environ["CB_FULL_RECORD_CTX"] = saved_full
        if saved_rec is None:
            os.environ.pop("CB_CUBBY_RECORD", None)
        else:
            os.environ["CB_CUBBY_RECORD"] = saved_rec

    return {
        "turns": len(user_turns),
        "about_cubby_today": about_today,
        "about_cubby_0141": about_0141,
        "self_record_tuples_en": {"block": len(cubby_record.block("en")), "full_block": len(cubby_record.full_block("en"))},
        "self_record_tuples_fr": {"block": len(cubby_record.block("fr")), "full_block": len(cubby_record.full_block("fr"))},
        "opinion_subject_turns": opinion_hit,
        "core_facts_subject_turns": core_hit,
        "core_facts_2_subjects": core_two,
    }


def _load_short_turns(path: pathlib.Path) -> list[str]:
    out: list[str] = []
    if not path.exists():
        return out
    for raw in open(path, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        row = json.loads(raw)
        for t in sorted(row.get("turns") or [], key=lambda x: x.get("n", 0)):
            out.append(str(t.get("text") or ""))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pools", nargs="+", default=list(POOLS))
    ap.add_argument("--dir", default="")
    ap.add_argument("--short", default="")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)

    from cubbyllm.affect import saying
    from cubbyllm.local_paths import data_dir
    from cubbyllm.speech import cubby_record
    from cubbyllm.speech.chat_talk import _self_grounding
    from cubbyllm.speech.identity import load_facts

    os.environ["CB_CUBBY_RECORD"] = "1"
    base_grounded = _self_grounding(load_facts())
    record_specs: set[str] = set()
    for line in cubby_record.lines():
        record_specs |= saying.specifics(line)

    pool_dir = pathlib.Path(a.dir or data_dir("chat_0104_pools"))
    res: dict = {"order": "0141", "pools": {}, "coverage": {}}
    practice_users: list[str] = []

    for p in a.pools:
        pool = [json.loads(line) for line in open(pool_dir / f"pool_{p}.jsonl", encoding="utf-8")]
        read = json.load(open(pool_dir / "_cowork" / f"cowork_read_0104_{p}.json", encoding="utf-8"))["turns"]
        if not practice_users:
            practice_users = [t["user"] for conv in pool for t in conv["turns"]]
        res["pools"][p] = {arm: bench_pool(pool, read, arm, base_grounded, record_specs) for arm in ARMS}
        summary = " | ".join(
            f"{arm}: good {v['spoken_good']} safe {v['safe']} W {v['W']} R {v['R']} q {v['ended_question']} ch {v['changed']}"
            for arm, v in res["pools"][p].items()
        )
        print(f"{p:12s} {summary}")

    res["coverage"]["practice_150"] = audit_coverage(practice_users)
    short_path = pathlib.Path(a.short or data_dir("chat_0106_short/short_set.jsonl"))
    short_users = _load_short_turns(short_path)
    if short_users:
        res["coverage"]["short_150"] = audit_coverage(short_users)
    print("coverage:", json.dumps(res["coverage"]))

    if a.log:
        out = pathlib.Path(a.log)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
