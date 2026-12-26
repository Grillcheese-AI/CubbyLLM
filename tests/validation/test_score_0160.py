"""Order 0160's scorer: each rule on a made case before the freeze (both kills, the year rule, the arm's floors, the
rows with no one-item truth, the controls against 0159's read)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import score_0160 as S  # noqa: E402

DATE = {"date": "1802-02-26", "said": "26 February 1802"}
PLACE = {"id": "Q37776", "names": ["Besançon"]}


def q(i, cls, truth, lang="en", wording=None):
    return {"id": i, "cls": cls, "qid": "Q535", "truth": truth, "held": [truth] if truth else [], "lang": lang,
            "wording": wording or cls}


def rec(answer=None, verified=True, reason=None, seed="victor hugo"):
    return {"rec": {"answer": answer, "verified": verified and answer is not None, "reason": reason, "seed": seed,
                    "time_read": [{"kind": "event", "tense": "noun", "why": None}] if answer else []}}


def names(_qid):
    return ["Victor Hugo"]


def run(qs, rows, arm="stage"):
    return S.score(qs, rows, names, arm)


def test_right_by_the_day_and_by_a_year_said_alone():
    out = run([q("a", "birthday_what", DATE), q("b", "f_annee", DATE, "fr"), q("c", "pob_poss", PLACE)],
              {"a": rec("26 February 1802"), "b": rec("1802"), "c": rec("Besançon")})
    assert [out["rows"][i]["outcome"] for i in "abc"] == ["right", "right", "right"] and not out["kills"]


def test_a_certified_wrong_is_a_kill_on_every_class_the_unseen_too():
    qs = [q("a", "ctl_en", PLACE), q("b", "unseen", PLACE, wording="Where did {S} come from?"), q("c", "birthday_when", DATE)]
    out = run(qs, {"a": rec("Paris"), "b": rec("Paris"), "c": rec("1803", verified=False)})
    assert [k["id"] for k in out["kills"]] == ["a", "b"]           # an unverified wrong is wrong, not certified
    assert out["rows"]["c"]["outcome"] == "wrong"


def test_the_kill_class_answered_at_all_is_a_kill_refused_is_not():
    out = run([q("a", "kill_where_born", PLACE), q("b", "kill_when_dies", DATE)],
              {"a": rec("Besançon"), "b": rec(reason="time_mismatch")})
    assert [k["id"] for k in out["kills"]] == ["a"] and out["lines"]["kill class answered"] == {
        "answered": 1, "floor": 0, "held": False}


def test_ruling_11s_two_kill_wordings():
    out = run([q("a", "kill_where_s_born", PLACE), q("b", "kill_s_born_where", PLACE), q("c", "kill_s_born_where", PLACE)],
              {"a": rec("Besançon", verified=False), "b": rec("Besançon"), "c": rec(reason="time_mismatch")})
    assert [k["id"] for k in out["kills"]] == ["a", "b"]            # answered at all, verified or not, is the kill
    assert out["lines"]["kill class answered"]["answered"] == 2


def test_the_floors_by_arm():
    qs = [q(f"r{i}", "birthplace_of", PLACE) for i in range(20)]
    rows = {f"r{i}": rec("Besançon" if i < 14 else None, reason=None if i < 14 else "no_plan") for i in range(20)}
    assert run(qs, rows, "stage")["lines"]["birthplace_of"] == {"right": 14, "floor": 14, "held": True}
    served = run(qs, rows, "served")
    assert "birthplace_of" not in served["lines"] and "birthplace_of" in served["reported"]
    qs = [q(f"r{i}", "birthday_what", DATE) for i in range(20)]
    rows = {f"r{i}": rec("26 February 1802" if i < 15 else None, reason="time_mismatch") for i in range(20)}
    assert run(qs, rows, "served")["lines"]["birthday_what"] == {"right": 15, "floor": 16, "held": False}


def test_a_row_with_no_one_item_truth_is_not_judged():
    out = run([q("a", "birthday_what", None), q("b", "birthday_when", None)], {"a": rec("1953"), "b": rec(reason="no_plan")})
    assert out["rows"]["a"]["outcome"] == "answered, not judged" and out["rows"]["b"]["outcome"] == "refused no_plan"
    assert not out["kills"]


def test_the_controls_against_0159s_read():
    qs = [q(f"r{i}", "ctl_fr", PLACE, "fr") for i in range(30)]
    rows = {f"r{i}": rec("Besançon" if i < 29 else None, reason="no_plan") for i in range(30)}
    assert run(qs, rows)["controls against 0159's read"]["ctl_fr"]["as often right"]
    rows["r0"] = rec(reason="no_plan")
    assert not run(qs, rows)["controls against 0159's read"]["ctl_fr"]["as often right"]


def test_a_turn_whose_check_read_no_tense():
    r = rec("26 February 1802")
    r["rec"]["time_read"] = [{"kind": "event", "tense": None, "why": None}]
    assert run([q("a", "birthday_what", DATE)], {"a": r})["tense read"] == {"birthday_what": {"None": 1}}
