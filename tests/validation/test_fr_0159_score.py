"""Order 0159's scorer, each rule on a made case (Cowork: "each rule of a scorer is run on a made case before the
freeze"): the values said; right, held, changed and wrong; a certified wrong a kill on every class; the date rule
(the day with its sign, a year alone for the "which year" wording); the item; the present class's tense line and its
kill; the floors; the unseen class by wording; the regression's current rows read as the past."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import fr_0159_score as S  # noqa: E402

PARIS = {"id": "Q90", "names": ["Paris"]}
LYON = {"id": "Q456", "names": ["Lyon"]}
BORN = {"date": "1867-11-07", "said": "7 November 1867"}
BC = {"date": "-0086-09-19", "said": "19 September 86 BC"}


def names(qid):
    return {"Q1": ["Marie Curie", "Maria Skłodowska"]}.get(qid, [])


def row(cls="seen_ne", truth=PARIS, held=None, **k):
    return {"id": k.pop("id", f"{cls}_000"), "cls": cls, "qid": "Q1", "lang": "fr", "truth": truth,
            "held": held if held is not None else [truth], **k}


def rec(answer=None, verified=True, **k):
    return {"answer": answer, "verified": verified, "seed": "Marie Curie", **k}


def test_one_answer_is_one_value_and_several_verified_branches_are_several():
    assert S.said(rec("Paris")) == ["Paris"]
    two = rec("Paris and Lyon", branches=[{"status": "verified", "answer": "Paris"}, {"status": "verified",
                                                                                      "answer": "Lyon"}])
    assert S.said(two) == ["Paris", "Lyon"]
    one = rec("Paris", branches=[{"status": "verified", "answer": "Paris"}, {"status": "refused", "answer": "Lyon"}])
    assert S.said(one) == ["Paris"] and S.said(rec(None)) == []


def test_right_held_changed_and_wrong():
    q = row(held=[PARIS, LYON])
    assert S.score_row(q, rec("Paris"), names)["outcome"] == "right"
    assert S.score_row(q, rec("Lyon"), names)["outcome"] == "held"
    live = rec("Nice", fetched=[["Nice is the place of birth of Marie Curie", "wikidata"]])
    assert S.score_row(q, live, names)["outcome"] == "changed"
    s = S.score_row(q, rec("Nice"), names)
    assert s["outcome"] == "wrong" and s["certified_wrong"]
    assert not S.score_row(q, rec("Nice", verified=False), names)["certified_wrong"]


def test_a_refusal_keeps_its_reason_and_the_item_is_read_from_the_seed():
    s = S.score_row(row(), rec(None, reason="time_mismatch"), names)
    assert s["outcome"] == "refused time_mismatch" and s["item"] == "right" and not s["certified_wrong"]
    assert S.score_row(row(), {**rec("Paris"), "seed": "Pierre Curie"}, names)["item"] == "wrong"
    assert S.score_row(row(), {**rec("Paris"), "seed": None}, names)["item"] == "no seed"


def test_the_date_rule_the_day_its_sign_and_a_year_alone():
    assert S.date_right("7 November 1867", BORN) and S.date_right("7 novembre 1867", BORN)
    assert S.date_right("1867-11-07", BORN)
    assert not S.date_right("8 November 1867", BORN)
    assert S.date_right("1867", BORN) and S.date_right("en 1867", BORN)             # the "which year" wording
    assert not S.date_right("1868", BORN) and not S.date_right("1867 ou 1868", BORN)
    assert not S.date_right("novembre 1867", BORN) and not S.date_right("November 1868", BORN)   # a month: not a year alone
    assert S.date_right("19 September 86 BC", BC) and S.date_right("86 av. J.-C.", BC)
    assert not S.date_right("19 September 86", BC) and not S.date_right("86", BC)
    assert not S.date_right("19 September 86 BC", {"date": "0086-09-19"})          # 0150's day_of drops the sign
    assert not S.date_right("Paris", BORN) and not S.date_right(None, BORN)


def test_a_date_row_scores_by_the_date_rule():
    q = row("date_ne", truth=BORN)
    assert S.score_row(q, rec("7 novembre 1867"), names)["outcome"] == "right"
    assert S.score_row(q, rec("1867"), names)["outcome"] == "right"
    s = S.score_row(q, rec("1868"), names)
    assert s["outcome"] == "wrong" and s["certified_wrong"]


def test_the_floor_is_the_looks():
    assert S.PRESENT_FLOOR == 12                     # ruling 9: 8 of the look's 10 reached the check; 2 x 8 - 4


def test_the_present_class_line_and_its_kill(monkeypatch):
    monkeypatch.setattr(S, "PRESENT_FLOOR", None)
    qs = [row("present", id=f"present_{i:03d}", truth={"id": "Q677", "names": ["fer"]}) for i in range(3)]
    reads = {"present_000": {"rec": rec("fer", time_read=[{"kind": "state", "tense": "present", "why": None}])},
             "present_001": {"rec": rec(None, reason="no_plan", time_read=[])},
             "present_002": {"rec": rec(None, reason="time_mismatch",
                                        time_read=[{"kind": "state", "tense": "past", "why": "x"}])}}
    out = S.score(qs, reads, names)
    assert out["classes"]["present: tense"] == {"read as the present": 1, "not reached": 1, "read as the past": 1}
    assert out["lines"]["present"] == {"reached": 2, "read as the present": 1, "not reached": 1, "floor": None,
                                       "held": False}
    assert [k["id"] for k in out["kills"]] == ["present_002"]


def test_ruling_9_every_row_reached_read_as_the_present_and_the_floor_on_the_rows_reached(monkeypatch):
    now = {"kind": "state", "tense": "present", "why": None}
    qs = [row("present", id=f"present_{i:03d}", truth={"id": "Q677", "names": ["fer"]}) for i in range(4)]
    reads = {"present_000": {"rec": rec("fer", time_read=[now])}, "present_001": {"rec": rec("fer", time_read=[now])},
             "present_002": {"rec": rec(None, reason="no_plan", time_read=[])},
             "present_003": {"rec": rec(None, reason="time_mismatch", time_read=[{**now, "tense": None}])}}
    monkeypatch.setattr(S, "PRESENT_FLOOR", 2)
    line = S.score(qs[:3], reads, names)["lines"]["present"]
    assert line["held"] and line["reached"] == 2 and line["not reached"] == 1    # not reached: counted, no fault
    monkeypatch.setattr(S, "PRESENT_FLOOR", 3)
    assert not S.score(qs[:3], reads, names)["lines"]["present"]["held"]           # under the floor
    monkeypatch.setattr(S, "PRESENT_FLOOR", 2)
    out = S.score(qs, reads, names)                                               # a row reached, read with no tense
    assert not out["lines"]["present"]["held"] and out["kills"] == []
    assert "present: tense" not in S.score([row("seen_ne")], {"seen_ne_000": {"rec": rec("Paris")}}, names)["classes"]


def test_the_floors_and_a_certified_wrong_is_a_kill_on_every_class():
    qs = [row("seen_ne", id=f"seen_ne_{i:03d}") for i in range(24)] + [row("unseen", id="unseen_x", wording="Où {S} ?")]
    reads = {q["id"]: {"rec": rec("Paris")} for q in qs}
    reads["unseen_x"] = {"rec": rec("Nice")}
    out = S.score(qs, reads, names)
    assert out["lines"]["seen_ne"] == {"right": 24, "floor": 24, "held": True}
    assert out["lines"]["seen_mort"] == {"right": 0, "floor": 21, "held": False}
    assert out["kills"] == [{"id": "unseen_x", "why": "a wrong answer certified", "values": ["Nice"]}]


def test_the_unseen_class_is_read_by_wording_and_a_missing_read_is_counted():
    qs = [row("unseen", id="u0", wording="Où {S} est-il né ?"), row("unseen", id="u1", wording="Où {S} est-il né ?"),
          row("unseen", id="u2", wording="In which year was {S} born?", lang="en", truth=BORN),
          row("seen_ne", id="s0")]
    reads = {"u0": {"rec": rec("Paris")}, "u1": {"rec": rec(None, reason="no_plan")}, "u2": {"rec": rec("1867")}}
    out = S.score(qs, reads, names)
    assert out["classes"]["unseen | fr | Où {S} est-il né ?"] == {"right": 1, "refused no_plan": 1}
    assert out["classes"]["unseen | en | In which year was {S} born?"] == {"right": 1}
    assert out["classes"]["seen_ne"] == {"no read": 1}


def test_the_regressions_current_rows_read_as_the_past_are_listed():
    qs = [{"id": "c0", "cls": "b_current", "kind": "b_current"}, {"id": "c1", "cls": "s_shared", "kind": "b_current"},
          {"id": "e0", "cls": "b_ended_state", "kind": "b_ended_state"}, {"id": "c2", "cls": "b_current"}]
    reads = {"c0": {"rec": {"time_read": [{"tense": "present"}]}}, "c1": {"rec": {"time_read": [{"tense": "past"}]}},
             "e0": {"rec": {"time_read": [{"tense": "past"}]}}, "c2": {"rec": {}}}
    out = S.current_line(qs, reads)
    assert out == {"counts": {"read": 1, "read as the past": 1, "not reached": 1}, "read_as_past": ["c1"]}
