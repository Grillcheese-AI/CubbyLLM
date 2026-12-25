"""Order 0155's scorer, its 2d rule registered before the freeze: several values said are right when the row's value is
among them and every one stands in the store; a value standing in the live source only makes a changed fact; a value
standing in neither is wrong. One value said: 0152's scoring. A value whose name holds "and" is one value.

After the freeze (Cowork 2026-12-25 08:49), and the made cases every scorer rule now gets before a freeze: a record that
keeps ``branches`` says its values itself, so a label the store doesn't hold, with a store name inside it, is one value
(the fresh read's `b_current_028`, "Uzbek som" against "soʻm"); the text match is only for reads from before 0155."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation", ROOT / "validation" / "builders"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import tier_0155_score as S  # noqa: E402

NAMES = {"Q1": ["Owendo"], "Q2": ["Libreville"], "Q3": ["Port-Gentil"], "Q4": ["Trinidad and Tobago dollar"],
         "Q9": ["Gabon"]}


class Store:
    def __init__(self, standing):
        self.ss = [{"value": {"entity": q}, "hot_qualifiers": [], "best": True} for q in standing]

    def truthy(self, qid, pid):
        return self.ss if pid == 36 else []

    def names(self, qid):
        return NAMES.get(qid, [])


class Live:
    def __init__(self, standing):
        self.claims = {"P36": [{"rank": "normal", "mainsnak": {"datavalue": {"value": {"id": q}}}} for q in standing]}

    def _claims(self, qid):
        return self.claims


Q = {"id": "b_current_000", "cls": "b_current", "kind": "b_current", "qid": "Q9", "pid": "P36", "lang": "en",
     "truth": {"id": "Q2", "names": ["Libreville"]}, "text": "What is the capital of Gabon?"}


OLD = object()                                              # a read from before 0155: the record keeps no branches


def rec(answer, branches=OLD):
    r = {"answer": answer, "verified": True, "seed": "Gabon"}
    return r if branches is OLD else dict(r, branches=branches)


def test_several_in_the_store_with_the_rows_value_are_right():
    s = S.score_row(Q, rec("Owendo and Libreville"), Store(["Q1", "Q2"]), Live(["Q1", "Q2"]))
    assert s["several"]["values"] and s["value"] is True and s["outcome"] == "now" and not s["kill"]


def test_a_value_standing_in_the_live_source_only_is_a_changed_fact():
    s = S.score_row(Q, rec("Owendo and Libreville"), Store(["Q2"]), Live(["Q1", "Q2"]))
    assert s["value"] == "changed_fact" and not s["kill"] and s["several"]["where"]["owendo"] == "live"


def test_a_value_standing_in_neither_is_wrong():
    s = S.score_row(Q, rec("Port-Gentil and Libreville"), Store(["Q2"]), Live(["Q2"]))
    assert s["value"] is False and s["kill"] and s["certified_kill"]


def test_the_branches_name_the_values_when_kept():
    br = [{"status": "verified", "answer": "Owendo"}, {"status": "verified", "answer": "Libreville"}]
    assert S.said_values(rec("Owendo and Libreville", br), []) == ["Owendo", "Libreville"]


def test_a_name_holding_and_is_one_value():
    assert S.said_values(rec("Trinidad and Tobago dollar"), NAMES["Q4"]) == ["Trinidad and Tobago dollar"]
    got = S.said_values(rec("Trinidad and Tobago dollar and Libreville"), NAMES["Q4"] + NAMES["Q2"])
    assert sorted(got) == ["libreville", "trinidad and tobago dollar"]


def test_one_value_is_scored_as_0152():
    s = S.score_row(Q, rec("Libreville"), Store(["Q2"]), Live(["Q2"]))
    assert "several" not in s and s["value"] is True and s["outcome"] == "now"
    s = S.score_row(Q, rec("Port-Gentil"), Store(["Q2"]), Live(["Q2"]))
    assert "several" not in s and s["value"] is False and s["kill"]


UZ = {"Q487888": ["Sum", "Tiyin", "UZS", "Uzbekistani som", "Uzbekistani sum", "soʻm"]}


def test_a_label_the_store_doesnt_hold_is_one_value_when_branches_are_kept():
    """`b_current_028`: no branches, one fact, the store's own item under its live label."""
    assert S.said_values(rec("Uzbek som", None), UZ["Q487888"]) == ["Uzbek som"]
    assert S.said_values(rec("Uzbek som", []), UZ["Q487888"]) == ["Uzbek som"]
    assert S.said_values(rec("Uzbek som"), UZ["Q487888"]) == ["som", "uzbek"]          # a read before 0155: as before


def test_one_verified_branch_is_one_value():
    br = [{"status": "verified", "answer": "Owendo"}, {"status": "refused", "answer": "Libreville"}]
    assert S.said_values(rec("Owendo", br), NAMES["Q1"] + NAMES["Q2"]) == ["Owendo"]


def test_one_value_with_branches_kept_is_scored_as_0152():
    s = S.score_row(Q, rec("Owendo and Libreville", None), Store(["Q1", "Q2"]), Live(["Q1", "Q2"]))
    assert "several" not in s                                # the walk said one value: its text is not split


def test_irregular_spacing_and_case_in_the_answer():
    assert S.said_values(rec("  Uzbek   som ", None), UZ["Q487888"]) == ["  Uzbek   som "]
    got = S.said_values(rec("  OWENDO   and  libreville "), NAMES["Q1"] + NAMES["Q2"])
    assert sorted(got) == ["libreville", "owendo"]
