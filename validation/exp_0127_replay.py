"""Order 0127's replay: 0054's arm-C records in their order (SimpleQA, NQ, WebQuestions, AA-Omniscience; CLUTRR's C
does not read the worlds and is not a turn of the ask), through the chemistry as a turn senses them, with the outcome
frames off and on (``cubbyllm/affect/outcomes.py``), and a control (``idle``): the
same frames with no outcome in them, so what the outcomes do is read apart from the time their frames take. On the
surprised refusals, the change from the control (hormones, scales, names) is read apart, as Nick asked that a surprise
be excitement and push dopamine (2026-12-11).

Each record is one turn: the question is sensed as served (``ChatState.nudge``: the appraisal, the afferent transfer,
the ODE), then, on, the turn's outcome frame from the host's striatum (a fresh ``Striatum``, its served defaults):
- certified: the gate's ``right``, or an ``unmatched`` answer the 2026-11-10 read did not call wrong (right,
  debatable, or not read);
- wrong: an ``unmatched`` answer the read called wrong (an audited answer);
- refused: every refusal.

On every turn, from the state after the sense, each of the three outcomes is applied to a copy with the delta the
striatum would give it there, and the invariants are checked: a refusal raises neither pain nor threat (its frame
carries none and pain does not rise); the ODE's valence after wrong < after refused <= after certified. The hormonal
valence (Hartmann's weight, DA/(DA+C)) is reported beside it, not gated.

Reported: the eight scales' mean and spread on and off; the share of turns whose dominant emotion (the first name
``mood.named`` gives) differs on from off, and changes from the turn before in each arm; the ten keys with the most
salience against the ten with the most refusals (0049's signature, fine grain: one key per relation chain; 0126's form
keys were killed), and the same by the striatum's question shape.

    python validation/exp_0127_replay.py --runs <run_0054 folder> --out validation/logs/mood_outcomes_replay_0127_<date>.json

Wired: STANDALONE (order 0127's read).
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubbyllm.affect import mood, outcomes as O  # noqa: E402
from cubbyllm.affect.afferent import Afferent  # noqa: E402
from cubbyllm.affect.neurochem import Neurochemistry  # noqa: E402
from cubbyllm.reasoning.striatum import REWARD, Striatum, question_shape  # noqa: E402
from cubbyllm.selfimprove.ledger import Ledger  # noqa: E402
from cubbyllm.selfimprove.signature import Signature  # noqa: E402
from cubbyllm.speech.chat_state import ChatState  # noqa: E402

__wiring__ = "STANDALONE"
BENCHES = ("simpleqa", "nq", "webq", "aa")


class Host(ChatState):
    """The chat's sensing state alone: the ODE, the afferent transfer, no model."""

    def __init__(self):
        self.chem, self.afferent, self.appraiser, self._seen_vocab, self.state = Neurochemistry(), Afferent(), None, set(), {}


def outcome_of(r: dict, reads: dict) -> str:
    if r["verdict"] == "right":
        return "certified"
    if r["verdict"] == "unmatched":
        return "wrong" if reads.get((r["bench"], r["question"], r["said"])) == "wrong" else "certified"
    return "refused"


def key_of(r: dict) -> str:
    plan = tuple(str(p).lower() for p in (r.get("plan") or []))
    return Signature("wd", plan, "en", len(plan), 0, "-", False).key()


def weight(c) -> float:
    return c.dopamine / (c.dopamine + c.cortisol)


def check(chem, st: Striatum, question: str, who: str) -> dict:
    """The invariants from this state, each outcome on a copy with the delta it would get here."""
    v = st.value(who, question_shape(question))
    after = {}
    for o in O.OUTCOMES:
        x = copy.deepcopy(chem)
        O.feel(x, o, REWARD[o] - v)
        after[o] = x
    f = O.frame("refused", REWARD["refused"] - v)
    return {"no_pain": after["refused"].pain <= chem.pain and "pain" not in f and "threat" not in f,
            "valence": after["wrong"].valence < after["refused"].valence <= after["certified"].valence,
            "weight": weight(after["wrong"]) < weight(after["refused"]) <= weight(after["certified"]),
            "weight_wrong_below_refused": weight(after["wrong"]) < weight(after["refused"]),
            "weight_refused_at_most_certified": weight(after["refused"]) <= weight(after["certified"])}


def first(sc: dict) -> str:
    return (mood.named(sc) or ["calm"])[0]


def stats(rows: list[dict]) -> dict:
    return {p: {"mean": round(statistics.fmean(r[p] for r in rows), 3), "sd": round(statistics.pstdev(r[p] for r in rows), 3)}
            for p in mood.ORDER}


def surprise_read(xs: list) -> dict:
    """On surprised refusals: the mean change on - idle (hormones as levels, the eight scales) and the names."""
    if not xs:
        return {"n": 0}
    keys = list(xs[0][1])
    return {"n": len(xs), "mean_surprise": round(statistics.fmean(x[0] for x in xs), 4),
            "on_minus_idle": {k: round(statistics.fmean(x[1][k] for x in xs), 3) for k in keys},
            "names_on": collections.Counter(x[2] for x in xs).most_common(5),
            "names_idle": collections.Counter(x[3] for x in xs).most_common(5)}


def top(c: collections.Counter, n: int = 10) -> list:
    return [[k, round(v, 3)] for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="0054's run folder (c_<bench>.jsonl)")
    ap.add_argument("--read", default=str(ROOT / "validation" / "logs" / "system_eval_after_2026-11-10.json"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    reads = {(x["bench"], x["question"], x["said"]): x["read"]
             for x in json.load(open(a.read, encoding="utf-8"))["unmatched_read"]}
    off, on, idle, st = Host(), Host(), Host(), Striatum()
    led_sig, led_shape = Ledger(window=10 ** 6), Ledger(window=10 ** 6)
    rows, broken, counts = [], collections.Counter(), collections.Counter()
    surprised = []                                     # (surprise, on - idle) on each surprised refusal
    for b in BENCHES:
        for line in open(pathlib.Path(a.runs) / f"c_{b}.jsonl", encoding="utf-8"):
            r = json.loads(line)
            q, o = r["question"], outcome_of(r, reads)
            who = r.get("proposer") or "host"
            off.nudge(q)
            on.nudge(q)
            idle.nudge(q)
            inv = check(on.chem, st, q, who)
            for k, ok in inv.items():
                broken[k] += not ok
            delta = st.reward(q, who, o, source="audit" if o == "wrong" else "gate")
            got = O.feel(on.chem, o, delta)
            sc_off = mood.scales(off.chem)
            for _ in range(O.FRAMES):                                         # the control: the frames' time, no outcome
                idle.chem.update()
            sc_idle = mood.scales(idle.chem)
            if got["surprise"] > 0:
                d = {p: got["scales"][p] - sc_idle[p] for p in mood.ORDER}
                d.update(DA=on.chem.dopamine - idle.chem.dopamine, HT=on.chem.serotonin - idle.chem.serotonin,
                         NE=on.chem.noradrenaline - idle.chem.noradrenaline)
                surprised.append((got["surprise"], d, first(got["scales"]), first(sc_idle)))
            counts[o] += 1
            verdict = "refused" if o == "refused" else "right"
            for led, k in ((led_sig, key_of(r)), (led_shape, question_shape(q))):
                led.add(k, verdict, None if o == "refused" else o == "certified", request=r["id"],
                        mood=got["scales"], surprise=got["surprise"])
            rows.append({"on": got["scales"], "off": sc_off, "idle": sc_idle, "name_on": first(got["scales"]),
                         "name_off": first(sc_off), "name_idle": first(sc_idle),
                         "emo_on": on.chem.dominant_emotion, "emo_off": off.chem.dominant_emotion})
    n = len(rows)

    def share(f):
        return round(sum(map(f, range(n))) / n, 4)

    ref_sig = collections.Counter(e.key for e in led_sig.entries if e.verdict == "refused")
    ref_shape = collections.Counter(e.key for e in led_shape.entries if e.verdict == "refused")
    sal_sig, sal_shape = led_sig.salience(), led_shape.salience()
    rep = {"order": "0127", "turns": n, "outcomes": dict(counts),
           "invariants_broken": {k: broken[k] for k in ("no_pain", "valence", "weight", "weight_wrong_below_refused",
                                                         "weight_refused_at_most_certified")},
           "kill": bool(broken["no_pain"] or broken["valence"]),
           "scales": {arm: stats([r | r[arm] for r in rows]) for arm in ("off", "idle", "on")},
           "dominant_differs_on_from_off": share(lambda i: rows[i]["name_on"] != rows[i]["name_off"]),
           "dominant_differs_on_from_idle": share(lambda i: rows[i]["name_on"] != rows[i]["name_idle"]),
           "dominant_changes_turn_to_turn": {
               arm: round(sum(rows[i][f"name_{arm}"] != rows[i - 1][f"name_{arm}"] for i in range(1, n)) / (n - 1), 4)
               for arm in ("off", "idle", "on")},
           "lovheim_differs_on_from_off": share(lambda i: rows[i]["emo_on"] != rows[i]["emo_off"]),
           "names_on": collections.Counter(r["name_on"] for r in rows).most_common(8),
           "names_off": collections.Counter(r["name_off"] for r in rows).most_common(8),
           "names_idle": collections.Counter(r["name_idle"] for r in rows).most_common(8),
           "keys": {"signature": {"salience": top(sal_sig), "refusals": top(ref_sig),
                                  "overlap": len({k for k, _ in top(sal_sig)} & {k for k, _ in top(ref_sig)})},
                    "shape": {"salience": top(sal_shape), "refusals": top(ref_shape),
                              "overlap": len({k for k, _ in top(sal_shape)} & {k for k, _ in top(ref_shape)})}},
           "striatum": {"values": len(st.expected), "tonic": round(st.tonic, 4)},
           "surprised_refusals": {name: surprise_read([x for x in surprised if x[0] >= lo])
                                  for name, lo in (("all", 0.0), ("surprise_0.3_up", 0.3))}}
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("turns", "outcomes", "invariants_broken", "kill",
                                         "dominant_differs_on_from_off", "dominant_differs_on_from_idle",
                                         "dominant_changes_turn_to_turn")}, indent=1))
    return rep


if __name__ == "__main__":
    main()
