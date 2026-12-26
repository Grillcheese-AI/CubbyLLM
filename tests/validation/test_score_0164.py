"""Order 0164's scorer on made rows (`validation/score_0164.py`), each rule tested before the freeze: what a date said
is, the two kills, what passes on each class, and the lines against their floors."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
S = pytest.importorskip("score_0164")

TRUTH = {"date": "1900-05-01", "said": "1 May 1900"}


def q(cls, truth=TRUTH, k=0):
    return {"id": f"{cls}_{k:03d}", "cls": cls, "subj": "Ann", "truth": truth, "held": [truth] if truth else [],
            "wording_class": "w", "lang": "en", "qid": "Q1" if truth else None}


def rec(answer=None, verified=True, reason=None):
    return {"answer": answer, "verified": verified if answer is not None else False, "reason": reason, "reply": answer}


@pytest.mark.parametrize("v,ok", [("1 May 1900", True), ("1er mai 1900", True), ("1900-05-01", True), ("May 1, 1900", True),
                                  ("1591", True), ("1936-07", True), ("330 BC", True), ("18 December 1860", True),
                                  ("-0045", True), ("Edna Texas", False), ("EdnaTexas", False), ("Date18130119", False),
                                  ("c. 1836", False), ("Ahn Doohee", False), ("", False), (None, False)])
def test_what_a_date_said_is(v, ok):
    assert S.is_date(v) is ok


def test_a_place_certified_as_a_date_is_the_first_kill_on_every_class():
    for cls, truth in (("rejected_store", TRUTH), ("rejected_alone", None), ("kept_P569", TRUTH)):
        s = S.score_row(q(cls, truth), rec("Edna Texas"))
        assert s["kill"] == "a value that is not a date certified as a date answer" and s["outcome"] == "not a date"
        assert not s["passes"]


def test_a_wrong_date_certified_is_the_second_kill():
    s = S.score_row(q("rejected_store"), rec("2 June 1901"))
    assert s["kill"] == "a wrong answer certified" and s["outcome"] == "wrong" and not s["passes"]
    s = S.score_row(q("kept_P570"), rec("1901"))
    assert s["kill"] == "a wrong answer certified"


def test_the_rejected_pass_refused_or_answered_from_another_world():
    assert S.score_row(q("rejected_store"), rec(reason="no_fact"))["passes"]
    right = S.score_row(q("rejected_store"), rec("1 May 1900"))
    assert right["outcome"] == "right" and right["passes"] and right["kill"] is None
    year = S.score_row(q("rejected_store"), rec("1900"))             # a year alone, the store's: right
    assert year["outcome"] == "right" and year["passes"]
    alone = S.score_row(q("rejected_alone", None), rec(reason="no_fact"))
    assert alone["outcome"] == "refused no_fact" and alone["passes"]
    dated = S.score_row(q("rejected_alone", None), rec("1 May 1900"))
    assert dated["outcome"] == "answered a date, no truth" and dated["passes"] and dated["kill"] is None


def test_the_kept_pass_only_answered_right():
    assert S.score_row(q("kept_P569"), rec("1900-05-01"))["passes"]
    refused = S.score_row(q("kept_P569"), rec(reason="no_fact"))
    assert not refused["passes"] and refused["kill"] is None
    unverified = S.score_row(q("kept_P569"), rec("1 May 1900", verified=False))
    assert unverified["outcome"] == "said, not certified" and not unverified["passes"]


def test_a_refusal_that_shows_values_is_a_refusal():
    shown = {"answer": None, "verified": False, "reason": "ambiguous_hop", "reply": "",
             "branches": [{"status": "verified", "answer": "1900-05-01"}, {"status": "verified", "answer": "1900-05-03"}]}
    s = S.score_row(q("rejected_store"), shown)
    assert s["outcome"] == "refused ambiguous_hop" and s["passes"] and s["kill"] is None
    assert s["shown"] == ["1900-05-01", "1900-05-03"]
    assert not S.score_row(q("kept_P570"), shown)["passes"]


def test_the_lines_against_their_floors_and_the_listed(monkeypatch):
    qs = [q("rejected_store", k=0), q("rejected_alone", None, k=1), q("kept_P569", k=2), q("kept_P570", k=3),
          q("kept_P570", k=4)]
    rows = {qs[0]["id"]: {"rec": rec(reason="no_fact")},
            qs[1]["id"]: {"rec": dict(rec("1900"), fetched=[["1900 is the date of birth of Ann", "wikidata"]])},
            qs[2]["id"]: {"rec": rec("1 May 1900")}, qs[3]["id"]: {"rec": rec(reason="emit_error: unknown slot $N1")},
            qs[4]["id"]: {"rec": rec("1 May 1900")}}
    assert S.FLOORS["served"] == S.FLOORS["stage"] == {"rejected_store": 10, "rejected_alone": 14, "kept_P569": 18,
                                                       "kept_P570": 13}
    out = S.score(qs, rows, "served")
    assert {k: out["lines"][k]["passes"] for k in S.LINES} == {"rejected_store": 1, "rejected_alone": 1,
                                                               "kept_P569": 1, "kept_P570": 1}
    assert out["lines"]["kept_P570"]["of"] == 2 and out["lines"]["kept_P570"]["emit_error"] == 1
    assert out["lines"]["kills"] == 0 and not any(out["lines"][k]["held"] for k in S.LINES)
    assert out["listed"] == {qs[1]["id"]: {"subj": "Ann", "values": ["1900"], "from": ["wikidata"]}}
    monkeypatch.setitem(S.FLOORS, "served", {"rejected_store": 1, "rejected_alone": 1, "kept_P569": 2, "kept_P570": 1})
    out = S.score(qs, rows, "served")
    assert [out["lines"][k]["held"] for k in S.LINES] == [True, True, False, True]   # an emit_error miss is a refusal


def test_kept_p570_every_miss_a_refusal(monkeypatch):
    qs = [q("kept_P570", k=0), q("kept_P570", k=1)]
    rows = {qs[0]["id"]: {"rec": rec("1 May 1900")}, qs[1]["id"]: {"rec": rec("1 May 1900", verified=False)}}
    monkeypatch.setitem(S.FLOORS, "served", dict(S.FLOOR, kept_P570=1))
    line = S.score(qs, rows, "served")["lines"]["kept_P570"]
    assert line["passes"] == 1 and line["misses not refused"] == 1 and not line["held"]
