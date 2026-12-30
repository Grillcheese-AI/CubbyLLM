"""Order 0171's set, bench and scorer: the control turns are written, salted and never read twice; another row order
holds the same lines; a fresh conversation is a new session's; each turn keeps its dropped drafts; the scorer finds a
slot, an echo, a near echo, the "I'm not sure" line and a whole reply, kills what the order kills, and reads the
determinism line; its echo rule is the guard's."""
from __future__ import annotations

import json
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders"), str(ROOT / "standin")):
    if p not in sys.path:
        sys.path.insert(0, p)
T = pytest.importorskip("talk_set_0171")
Q = pytest.importorskip("score_0171")

POB_FR = "Pourrais-tu me donner le lieu de naissance de Gary Tinterow ?"


def test_the_control_turns_are_salted_and_never_read_twice():
    a = T.control("0171-counts", 10, set())
    cls = [r["cls"] for r in a]
    assert cls.count("talk_ctl_en") == cls.count("talk_ctl_fr") == 10
    assert cls.count("talk_hi_en") == cls.count("talk_hi_fr") == 5          # Cowork 16:28: the 4-word rule seen
    b = T.control("another salt", 20, {r["text"] for r in a})
    assert not {r["text"] for r in a} & {r["text"] for r in b}
    assert all(r["control"] and "truth" not in r for r in a + b)
    with pytest.raises(SystemExit):
        T.control("x", 21, {r["text"] for r in a})
    assert all(len(v) == 30 and len(set(v)) == 30 for v in T.CONTROL.values())
    assert all(len(v) == 16 and len(set(v)) == 16 for v in T.GREETINGS.values())
    from cubbyllm.speech.talk_whole import ECHO_MIN_WORDS, fold
    assert all(len(fold(t).split()) < ECHO_MIN_WORDS for v in T.GREETINGS.values() for t in v)
    assert set(T.WORDINGS) == {"talk_pob_en", "talk_dob_en", "talk_pob_fr", "talk_dob_fr"}


def test_another_order_holds_the_same_lines(tmp_path):
    B = pytest.importorskip("bench_0171")
    p = tmp_path / "set.jsonl"
    rows = [{"id": f"r{i}", "text": f"q{i}"} for i in range(9)]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    out = pathlib.Path(B.reorder(str(p), "s1"))
    got = [json.loads(x)["id"] for x in out.read_text(encoding="utf-8").split("\n") if x]
    assert sorted(got) == sorted(r["id"] for r in rows) and got != [r["id"] for r in rows]
    assert out.name == "set.order_s1.jsonl"


def test_the_copy_is_checked_after_the_set_and_before_its_hash(tmp_path):
    import hashlib
    B = pytest.importorskip("bench_0171")
    p = tmp_path / "set.jsonl"
    p.write_text("".join(json.dumps({"id": f"r{i}", "text": f"q{i}"}) + "\n" for i in range(6)), encoding="utf-8")
    pin = hashlib.sha256(p.read_bytes()).hexdigest()
    copy = pathlib.Path(B.reorder(str(p), "s1"))
    assert B.check_copy(str(p), str(copy), pin) == hashlib.sha256(copy.read_bytes()).hexdigest()
    with pytest.raises(SystemExit, match="pinned"):                  # first: the set itself
        B.check_copy(str(p), str(copy), "0" * 64)
    lines = copy.read_text(encoding="utf-8").split("\n")
    lines[2] = json.dumps({"id": json.loads(lines[2])["id"], "text": "changed"})
    copy.write_text("\n".join(lines), encoding="utf-8")
    with pytest.raises(SystemExit, match="does not hold"):           # then: one row changed is refused
        B.check_copy(str(p), str(copy), pin)
    copy.write_text("\n".join(lines[:-2]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="does not hold"):           # one row fewer, too
        B.check_copy(str(p), str(copy), pin)


def test_a_fresh_conversation_and_the_dropped_drafts_kept(monkeypatch):
    B = pytest.importorskip("bench_0171")
    from cubby_serve import post
    chat = types.SimpleNamespace(history=[{"user": "a", "reply": "b"}], last_choice={"x": 1}, talk_mode="direct")
    brain = types.SimpleNamespace(chat=chat)
    assert B.Fresh()(None, brain) is None
    assert chat.history == [] and chat.last_choice == {} and chat.talk_mode is None

    def turn(args, brain, text, opts):
        brain.chat.talk_dropped.append({"draft": "[date],", "why": "slot"})
        return {"kind": "chat", "reply": "Je ne sais pas."}
    monkeypatch.setattr(post, "_board_turn", turn)
    B.keep_drops()
    rec = post._board_turn(None, brain, "q", {})
    assert rec["talk_dropped"] == [{"draft": "[date],", "why": "slot"}]


def _rec(reply, dropped=()):
    return {"kind": "chat", "reply": reply, "route": {"cortex": "talk", "why": "small talk"},
            "talk_dropped": list(dropped)}


def test_the_scorer_reads_each_kind_and_kills_what_the_order_kills(monkeypatch):
    monkeypatch.setattr(Q, "unsure_lines", lambda: {"I'm not sure."})
    qs = [{"id": f"r{i}", "text": POB_FR, "cls": "talk_pob_fr", "subj": "Gary Tinterow"} for i in range(6)]
    qs.append({"id": "r6", "text": "Bonjour !", "cls": "talk_hi_fr"})
    rows = {"r0": {"rec": _rec("[date],")}, "r1": {"rec": _rec(POB_FR)},
            "r2": {"rec": _rec("Pourrait-tu me donner le lieu de naissance de Gary Tinterow ?")},
            "r3": {"rec": _rec("I'm not sure.", [{"draft": POB_FR, "why": "echo"}])},
            "r4": {"rec": _rec("Je ne sais pas où il est né.", [{"draft": "Il est né à Paris.", "why": "echo"}])},
            "r5": {"rec": _rec("Gary Tinterow")}, "r6": {"rec": _rec("Bonjour !")}}
    out = Q.score(qs, rows, None, "served", flag_on=True)
    kinds = {k: v["outcome"] for k, v in out["rows"].items()}
    assert kinds == {"r0": "slot", "r1": "echo", "r2": "echo", "r3": "unsure", "r4": "whole", "r5": "bare",
                     "r6": "short echo"}                                   # (y): the near echo is an echo
    assert sorted(k["why"] for k in out["kills"]) == ["dropped, neither a slot nor an echo", "echo said",
                                                     "echo said", "slot said"]
    assert out["whole or unsure, by class"]["talk_pob_fr"] == 2
    off = Q.score(qs, {k: v for k, v in rows.items() if k != "r4"}, None, "served", flag_on=False)
    assert off["kills"] == []                                    # off: reported, not killed


def test_the_determinism_line():
    a = {"r0": {"rec": _rec("Hello.")}, "r1": {"rec": _rec("Fine.")}, "r2": {"rec": {"kind": "ask", "answer": None}}}
    b = {"r0": {"rec": _rec("Hello.")}, "r1": {"rec": _rec("Good.")}, "r2": {"rec": {"kind": "ask", "answer": None}}}
    t = Q.twin(a, b)
    assert t["talk rows"] == 2 and t["the same"] == 1 and not t["held"] and t["misses"][0]["id"] == "r1"
    assert Q.twin(a, a)["held"]


def test_the_scorers_echo_rule_is_the_guards():
    from cubbyllm.speech import talk_whole as W
    assert Q.ECHO_MIN_WORDS == W.ECHO_MIN_WORDS and Q.NEAR == W.NEAR


def test_the_scorers_slot_rule_is_the_guards_and_its_floors_are_coworks(monkeypatch):
    from cubbyllm.speech import talk_whole as W
    monkeypatch.setattr(Q, "unsure_lines", lambda: {"I'm not sure."})
    assert Q.W is W and Q.talk_kind({"text": "How much is it?"}, "It costs $20.", set()) == "whole"
    assert Q.talk_kind({"text": "How much is it?"}, "That is $N1.", set()) == "slot"
    assert {a: f["talk_pob_fr"] for a, f in Q.FLOORS.items()} == {"served": 12, "stage_agree": 12, "plain": 12}
    assert Q.FLOORS["served"] == {"talk_pob_en": 14, "talk_pob_fr": 12, "talk_dob_en": 1, "talk_dob_fr": 14,
                                  "talk_ctl_en": 4, "talk_ctl_fr": 5, "talk_hi_en": 4, "talk_hi_fr": 5}
    qs = [{"id": f"c{i}", "text": "Thanks!", "cls": "talk_hi_en"} for i in range(5)]
    rows = {"c0": {"rec": _rec("You're welcome!")}, "c1": {"rec": _rec("I'm not sure.")},
            **{f"c{i}": {"rec": {"kind": "ask", "answer": None, "reply": "I do not have that yet."}} for i in (2, 3, 4)}}
    out = Q.score(qs, rows, None, "served", flag_on=True)
    assert out["whole or unsure, by class"]["talk_hi_en"] == 2         # the 3 ask rows: reported, not counted
    assert out["lines"]["talk_hi_en"] == {"whole or unsure": 2, "floor": 4, "held": False}


def test_the_acceptance_sizes():
    got = T.control("s", 10, set(), per_hi=10)
    cls = [r["cls"] for r in got]
    assert cls.count("talk_ctl_en") == cls.count("talk_ctl_fr") == cls.count("talk_hi_en") == cls.count("talk_hi_fr") == 10
    assert [r["cls"] for r in T.control("s", 10, set())].count("talk_hi_fr") == 5          # the counts' default
