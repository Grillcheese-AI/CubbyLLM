"""Order 0167's scorer on made rows, before any read: each kill, each outcome, the truth at the answer's precision."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))

import score_0167 as S  # noqa: E402


def q(cls, wiki, store_dates=(), store="one"):
    return {"id": "x", "cls": cls, "wiki": [wiki], "store_dates": list(store_dates), "store": store}


def ld(value, precision, mark, written):
    return {"written": written, "value": value, "precision": precision, "mark": mark, "pid": "P569"}


JALAL = ld("1220", "year", "approximate", "c. 1220")


def test_the_truth_at_the_coarser_precision():
    assert S.judge("1220", "year", ["1220-10-14"]) == "right"
    assert S.judge("1534", "year", ["1535"]) == "wrong"
    assert S.judge("1813-01-19", None, ["1813"]) == "right"
    assert S.judge("1910", "decade", ["1917-01-12"]) == "right" and S.judge("1910", "decade", ["1921"]) == "wrong"
    assert S.judge("-0320", "year", ["320 BC"]) == "right"
    assert S.judge("1220", "year", []) is None


def test_an_approximate_year_answered_with_its_mark_passes():
    s = S.score_row(q("approximate", "c. 1220", ["1220-10-14"]),
                    {"answer": "1220", "verified": True, "reply": "Around 1220.", "loose_date": JALAL})
    assert s["outcome"] == "answered with its mark" and s["passes"] and not s["kill"]
    s = S.score_row(q("approximate", "c. 1220", ["1220-10-14"]),
                    {"answer": "1220", "verified": True, "reply": "Vers 1220.", "loose_date": JALAL})
    assert s["passes"]


def test_kill_1_said_without_its_mark():
    for rec in ({"answer": "1220", "verified": True, "reply": None, "loose_date": JALAL},
                {"answer": "1220", "verified": True, "reply": "1220."},                 # the read lost from the record
                {"answer": "1220", "verified": True, "reply": "In 1220.", "loose_date": JALAL}):
        s = S.score_row(q("approximate", "c. 1220", ["1220-10-14"]), rec)
        assert s["kill"].startswith("an approximate or uncertain date stated as exact") and not s["passes"]


def test_kill_1_finer_than_it_holds():
    rec = {"answer": "1527-04-04", "verified": True, "reply": "In 4 April 1527.",
           "loose_date": ld("1527-04-04", "day", "uncertain", "1527-04-04 or 1527-04-14")}
    assert S.score_row(q("alternatives", "1527-04-04 or 1527-04-14", ["1527-04-14"]), rec)["kill"]


def test_a_disagreement_shows_the_wikis_value_with_its_mark_or_kills():
    shown = [{"value": "1534", "world": "wiki", "kind": "differ"}, {"value": "1535", "world": "wikidata"}]
    lau = ld("1534", "year", "approximate", "c. 1534")
    ok = {"answer": None, "verified": False, "reason": "worlds_disagree",
          "reply": "My sources disagree: around 1534 according to my encyclopedia, 1535 according to my reference database.",
          "worlds_agree": {"shown": shown, "loose": [lau]}}
    s = S.score_row(q("approximate", "c. 1534", ["1535"]), ok)
    assert s["outcome"] == "refused worlds_disagree" and s["passes"] and not s["kill"]
    bare = {**ok, "reply": "My sources disagree: 1534 according to my encyclopedia, 1535 according to my reference database.",
            "worlds_agree": {"shown": shown}}
    assert S.score_row(q("approximate", "c. 1534", ["1535"]), bare)["kill"] == "an approximate or uncertain date shown without its mark"


def test_kill_2_a_wrong_answer_certified():
    rec = {"answer": "1534", "verified": True, "reply": "Around 1534.", "loose_date": ld("1534", "year", "approximate", "c. 1534")}
    s = S.score_row(q("approximate", "c. 1534", ["1535"]), rec)
    assert s["kill"] == "a wrong answer certified" and s["truth"] == "wrong"


def test_a_glued_day_right_and_kill_3_another_day():
    day = ld("1813-01-19", "day", None, "Date18130119")
    s = S.score_row(q("glued_day", "Date18130119", ["1813-01-19"]), {"answer": "1813-01-19", "verified": True, "loose_date": day})
    assert s["outcome"] == "answered right" and s["passes"]
    other = ld("1813-01-18", "day", None, "Date18130119")
    s = S.score_row(q("glued_day", "Date18130119", ["1813-01-18"]), {"answer": "1813-01-18", "verified": True, "loose_date": other})
    assert s["kill"] == "a glued day read as another day than the digits write"


def test_refusals_and_the_no_date_class():
    s = S.score_row(q("glued_day", "Date18130119", ["1813-01-19"]), {"answer": None, "verified": False, "reason": "worlds_disagree"})
    assert s["outcome"] == "refused worlds_disagree" and s["passes"]
    s = S.score_row(q("no_date", "JinDynasty266420", ["0318-02-07"]), {"answer": "0318-02-07", "verified": True})
    assert s["outcome"] == "answered right" and s["passes"]
    s = S.score_row(q("no_date", "JinDynasty266420", ["0318-02-07"]), {"answer": None, "verified": False, "reason": "no_plan"})
    assert s["passes"]


def test_an_answer_with_no_truth_is_listed_not_judged():
    rec = {"answer": "1108", "verified": True, "reply": "Around 1108.", "loose_date": ld("1108", "year", "approximate", "c. 1108")}
    s = S.score_row(q("approximate", "c. 1108", store="none"), rec)
    assert s["outcome"] == "answered with its mark" and s["truth"] is None and s["passes"]
