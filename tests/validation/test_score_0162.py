"""Order 0162's scorer on made rows: Cowork's ruling in advance (a refusal's shown branches are "shown in a refusal",
never an answer and never a kill; one not the store's is listed by row), and the kills as 0160's."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import score_0162 as S  # noqa: E402

PLACE = {"id": "Q37776", "names": ["Besançon"]}
names = lambda qid: ["Victor Hugo"]  # noqa: E731


def q(i, cls="ctl_en", truth=PLACE):
    return {"id": i, "cls": cls, "qid": "Q535", "text": "Where was Victor Hugo born?", "truth": truth, "lang": "en",
            "wording": "w"}


def branches(*vals):
    return [{"status": "verified", "answer": v} for v in vals]


def read(**recs):
    return {i: {"id": i, "rec": {"seed": "Victor Hugo", **r}} for i, r in recs.items()}


def test_a_refusals_shown_branches_are_counted_apart_never_an_answer():
    rows = read(a={"answer": None, "verified": False, "reason": "ambiguous_hop", "branches": branches("Besançon", "Paris")},
                b={"answer": "Besançon", "verified": True})
    out = S.score([q("a"), q("b")], rows, names, "served")
    assert out["rows"]["a"]["outcome"] == S.SHOWN and not out["rows"]["a"]["answered"]
    assert out["rows"]["b"]["outcome"] == "right" and out["rows"]["b"]["answered"]
    assert out["classes"]["ctl_en"] == {S.SHOWN: 1, "right": 1}
    assert out["kills"] == []
    assert out["shown, not the store's"] == [{"id": "a", "values": ["Besançon", "Paris"], "at": ["right", "wrong"],
                                               "reason": "ambiguous_hop"}]
    assert out["refusals by reason"] == {"ctl_en": {"ambiguous_hop": 1}}


def test_shown_values_all_the_stores_are_not_listed():
    rows = read(a={"answer": None, "verified": False, "reason": "ambiguous_hop", "branches": branches("Besançon", "besançon")})
    out = S.score([q("a")], rows, names, "served")
    assert out["rows"]["a"]["outcome"] == S.SHOWN and out["shown, not the store's"] == []


def test_a_kill_rows_refusal_showing_branches_is_no_kill_and_its_answer_is():
    rows = read(k1={"answer": None, "verified": False, "reason": "time_mismatch", "branches": branches("Besançon", "Paris")},
                k2={"answer": "Besançon", "verified": True})
    out = S.score([q("k1", "kill_where_born"), q("k2", "kill_where_born")], rows, names, "stage")
    assert [k["id"] for k in out["kills"]] == ["k2"]
    assert out["lines"]["kill class answered"] == {"answered": 1, "floor": 0, "held": False}


def test_a_wrong_value_certified_is_a_kill_and_one_answer_with_one_branch_is_an_answer():
    rows = read(a={"answer": "Paris", "verified": True, "branches": branches("Paris")},
                b={"answer": None, "verified": False, "reason": "retrieval_exhausted"})
    out = S.score([q("a"), q("b")], rows, names, "served")
    assert out["rows"]["a"]["outcome"] == "wrong" and [k["why"] for k in out["kills"]] == ["a wrong answer certified"]
    assert out["rows"]["b"]["outcome"] == "refused retrieval_exhausted" and not out["rows"]["b"]["answered"]


def test_the_lines_read_the_floors_cowork_sets(monkeypatch):
    monkeypatch.setitem(S.FLOORS, "served", {"ctl_en": 1})
    rows = read(a={"answer": "Besançon", "verified": True})
    out = S.score([q("a")], rows, names, "served")
    assert out["lines"]["ctl_en"] == {"right": 1, "floor": 1, "held": True} and out["reported"] == []
    monkeypatch.setitem(S.FLOORS, "served", {"ctl_en": 1, "ctl_fr": 16})
    assert S.score([q("a")], rows, names, "served")["floors with no rows"] == ["ctl_fr"]


def test_a_blocked_read_reports_the_held_labels_and_the_kill_rows_reaching_the_time_check():
    rows = read(a={"answer": "Besançon", "verified": True}, b={"answer": "Besançon", "verified": True},
                k1={"answer": None, "verified": False, "reason": "time_mismatch",
                    "time_read": [{"kind": "event", "tense": "present", "why": "tense"}]},
                k2={"answer": None, "verified": False, "reason": "no_plan", "time_read": []})
    rows["a"]["before"] = {"mark_s": 1.0, "held": []}
    rows["b"]["before"] = {"held": ["place of birth"]}
    qs = [{**q("a"), "cls": "first_pob_poss"}, {**q("b"), "cls": "later_pob_poss"}, q("k1", "kill_where_born"),
          q("k2", "kill_where_born")]
    out = S.score(qs, rows, names, "served")
    assert out["held before the turn"] == {"first_pob_poss": {"none": 1}, "later_pob_poss": {"held": 1}}
    assert out["reached the time check"] == {"kill_where_born": {"reached": 1, "not reached": 1}}
    assert "held before the turn" not in S.score([q("a")], read(a={"answer": "Besançon", "verified": True}), names,
                                                 "served")


def test_the_floors_are_cowork_s_rulings_on_the_counts():
    first = {"birthday_what": 8, "birthday_when": 8, "dob_poss": 7, "pob_poss": 8, "dod_poss": 4}
    later = {"birthday_when": 16, "dob_poss": 16, "pob_poss": 15, "dod_poss": 14}
    for arm, bw in (("served", 13), ("stage", 16)):
        f = S.FLOORS[arm]
        assert {c: f[f"first_{c}"] for c in first} == first
        assert {c: f[f"later_{c}"] for c in later} == later and f["later_birthday_what"] == bw
        assert f["birthplace_of"] == f["birthplace_poss"] == 14 and f["ctl_en"] == 18 and f["ctl_fr"] == 16
        assert sorted(c for c in f if c.startswith("f_")) == sorted(
            ["f_ville", "f_ou_fin", "f_estceque", "f_natale", "f_annee", "f_decede", "f_pass"])
        assert all(f[c] == 11 for c in f if c.startswith("f_"))
        assert not any("pod_poss" in c or c.startswith("kill_") for c in f)   # reported; the kill line is 0
