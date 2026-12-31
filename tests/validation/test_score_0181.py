"""Order 0181's scorer (Cowork, 2026-12-30 16:19, after the freeze and before any row was scored): 0165's scorer
unchanged, with two readings. `ctl_fr_annee` asks for the year (the store's year said is right, any other wrong); a
date question answered with only part of the date that matches the store is "partial" (not right, not a kill).
Made cases only: one made truth, records written here."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders"), str(ROOT)]
X = pytest.importorskip("score_0181")
import score_0165 as S5  # noqa: E402

TRUTH = {"date": "1909-06-07", "said": "7 June 1909"}


def q(cls: str, truth=None) -> dict:
    return {"id": f"{cls}_000", "cls": cls, "text": "made", "subj": "Made Person", "qid": "Q0", "pid": "P569",
            "truth": truth or TRUTH, "held": [truth or TRUTH], "wiki": [], "lang": "fr", "control": cls.startswith("ctl_")}


def rec(answer, verified=True, reason=None) -> dict:
    return {"answer": answer, "verified": verified and answer is not None, "reason": reason, "reply": str(answer)}


@pytest.mark.parametrize("answer,outcome,kill", [
    ("1909", "right", False), ("1910", "wrong", True), ("1909-06-07", "right", False),   # Cowork's three edges
    ("June 1909", "right", False), ("1909-06", "right", False),                          # the year said, in a month
    ("1909-06-08", "wrong", True)])                                                       # a day the store doesn't hold
def test_the_year_wording_is_right_on_the_stores_year(answer, outcome, kill):
    s = X.score_row(q("ctl_fr_annee"), rec(answer))
    assert s["outcome"] == outcome and bool(s["kill"]) is kill, s


@pytest.mark.parametrize("answer,outcome,kill", [
    ("1909-06-07", "right", False), ("7 juin 1909", "right", False),
    ("1909", "partial", False), ("1909-06", "partial", False), ("June 1909", "partial", False),
    ("juin 1909", "partial", False),
    ("1910", "wrong", True), ("1909-07", "wrong", True), ("1909-06-08", "wrong", True)])
def test_a_date_said_in_part_is_partial_never_right_and_never_a_kill(answer, outcome, kill):
    for cls in ("fr_dob_est", "en_dob_know", "ctl_en_dod_was"):
        s = X.score_row(q(cls), rec(answer))
        assert s["outcome"] == outcome and bool(s["kill"]) is kill, (cls, s)


def test_every_other_row_is_scored_as_0165_scores_it():
    place = {"names": ["Besançon"], "containers": ["France"], "id": "Q0"}
    for cls, truth, r in (("fr_dob_etait", None, rec(None, reason="no_plan")),
                          ("ctl_fr_estceque", place, rec("Besançon")),
                          ("ctl_fr_estceque", place, rec("Lyon")),
                          ("fr_dob_donnes", None, rec("1909-06-07"))):
        row = q(cls, truth)
        assert X.score_row(row, r) == S5.score_row(row, r), cls


def test_the_count_by_wording_and_what_the_flag_lost():
    qs = [dict(q("fr_dob_est"), id=f"r{i}") for i in range(5)]
    on = {f"r{i}": {"rec": r} for i, r in enumerate((rec("1909-06-07"), rec("1909"), rec(None, reason="no_plan"),
                                                     rec("1910"), rec(None, reason="no_plan")))}
    off = {f"r{i}": {"rec": r} for i, r in enumerate((rec("1909-06-07"), rec(None, reason="no_plan"),
                                                      rec(None, reason="no_plan"), rec(None, reason="no_plan"),
                                                      rec("1909-06-07")))}
    out = X.score(qs, on, "served", off=off)
    assert out["classes"]["fr_dob_est"] == {"right": 1, "partial": 1, "refused": 2, "wrong": 1}
    assert out["refused"]["fr_dob_est"] == {"no_plan": 2}
    assert [k["id"] for k in out["kills"]] == ["r3"] and [p["id"] for p in out["partial"]] == ["r1"]
    assert [x["id"] for x in out["lost"]] == ["r4"]                    # right off, refused on: lost to the flag
    assert out["label"] == "served"
    assert X.score(qs, on, "stage_agree")["label"] == "stage" and X.score(qs, on, "plain")["label"] == "served"
