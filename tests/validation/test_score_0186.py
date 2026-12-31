"""Order 0186's scorer (item 3, frozen before any read; Cowork, 2026-12-31 12:18): 0181's scorer, with each certified
value that isn't the store's judged by the item it was fetched for (`rec["fetched_for"]`). "changed" when it was
fetched for the row's item alone; "wrong" when it was fetched for another item, or the record doesn't say which.
Made cases only: one made truth, records written here."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders"), str(ROOT)]
X = pytest.importorskip("score_0186")
import score_0181 as S1  # noqa: E402

TRUTH = {"date": "1909-06-07", "said": "7 June 1909"}
LIVE = "1910-01-02 is the date of death of made person"


def q(cls="ctl_en_dod_was", kind="initial", i=0) -> dict:
    return {"id": f"{kind}_{cls}_{i:03d}", "cls": cls, "kind": kind, "text": "made", "subj": "Ann Q. Madeup",
            "qid": "Q1", "pid": "P570", "truth": TRUTH, "held": [TRUTH], "wiki": [], "lang": "en", "control": False}


def rec(answer, verified=True, reason=None, items=None, how="fetch", seed="ann q madeup", fetched=()) -> dict:
    r = {"answer": answer, "verified": verified and answer is not None, "reason": reason, "reply": str(answer),
         "seed": seed, "fetched": [[f, "wikidata"] for f in fetched]}
    if r["verified"] and items is not None:
        r["fetched_for"] = {"subject": seed, "items": items, "how": how}
    return r


@pytest.mark.parametrize("items,how,outcome,kill", [
    (["Q1"], "fetch", "changed", False),            # fetched for the row's item: 0160's reading, kept
    (["Q1"], "id_read", "changed", False),          # read by the row's item's id
    (["Q2"], "fetch", "wrong", True),               # fetched for another item: a kill
    (["Q1", "Q2"], "fetch", "wrong", True),         # two items behind one fact: the record can't say which
    ([], None, "wrong", True),                      # the record names no item
    (["Q1"], "wikikg", "wrong", True),              # a world's own item, not a fetch: the store disagrees with itself
    (None, None, "wrong", True),                    # no fetched_for at all
])
def test_a_value_not_the_stores_is_judged_by_the_item_it_was_fetched_for(items, how, outcome, kill):
    s = X.score_row(q(), rec("1910-01-02", items=items, how=how, fetched=[LIVE]))
    assert s["outcome"] == outcome and bool(s["kill"]) is kill, s


def test_the_inherited_live_reading_alone_no_longer_makes_a_value_changed():
    r = rec("1910-01-02", items=["Q2"], fetched=[LIVE])
    assert S1.score_row(q(), r)["outcome"] == "changed"                 # 0181's: fetched live, whatever the item
    assert X.score_row(q(), r)["outcome"] == "wrong"


def test_a_value_read_by_the_rows_id_is_changed_where_0181_called_it_wrong():
    r = rec("1910-01-02", items=["Q1"], how="id_read")                   # no fetched fact: 0181 can't see it was live
    assert S1.score_row(q(), r)["outcome"] == "wrong" and X.score_row(q(), r)["outcome"] == "changed"


@pytest.mark.parametrize("answer,items,outcome", [
    ("1909-06-07", ["Q2"], "right"),                # the store's value for the row's item is right, whatever else
    ("1909", ["Q1"], "partial"),                    # 0181's partial, kept
    (None, None, "refused no_plan"),
])
def test_right_partial_and_refused_are_0181s(answer, items, outcome):
    r = rec(answer, items=items, reason=None if answer else "no_plan")
    assert X.score_row(q(), r)["outcome"] == outcome == S1.score_row(q(), r)["outcome"]


def test_the_count_by_kind_and_wording_the_kills_and_what_the_flags_lost():
    qs = [q(i=i) for i in range(4)] + [q(kind="plain", i=i) for i in range(2)]
    on = {qs[0]["id"]: rec("1909-06-07", items=["Q1"]), qs[1]["id"]: rec("1910-01-02", items=["Q2"]),
          qs[2]["id"]: rec(None, reason="seed_cut_from_name", seed="madeup"), qs[3]["id"]: rec(None, reason="no_plan"),
          qs[4]["id"]: rec("1909-06-07", items=["Q1"]), qs[5]["id"]: rec(None, reason="no_plan")}
    off = {qs[0]["id"]: rec("1909-06-07", items=["Q1"]), qs[1]["id"]: rec(None, reason="no_plan"),
           qs[2]["id"]: rec(None, reason="no_plan", seed="madeup"), qs[3]["id"]: rec("1909-06-07", items=["Q1"]),
           qs[4]["id"]: rec("1909-06-07", items=["Q1"]), qs[5]["id"]: rec("1909-06-07", items=["Q1"])}
    wrap = lambda d: {k: {"rec": v} for k, v in d.items()}                      # noqa: E731
    out = X.score(qs, wrap(on), "served", off=wrap(off), control="plain")
    assert out["kinds"]["initial"] == {"right": 1, "wrong": 1, "refused": 2}
    assert out["by_kind_wording"]["initial | ctl_en_dod_was"] == {"right": 1, "wrong": 1, "refused": 2}
    assert [k["id"] for k in out["kills"]] == [qs[1]["id"]]
    assert sorted(x["id"] for x in out["lost"]) == sorted([qs[3]["id"], qs[5]["id"]])
    assert [x["id"] for x in out["control_moved"]] == [qs[5]["id"]]             # the control: row for row
    assert out["refused"]["initial"] == {"seed_cut_from_name": 1, "no_plan": 1}


def test_a_cut_seed_not_refused_by_name_is_listed():
    qs = [q(i=0), q(i=1), q(i=2)]
    rows = {qs[0]["id"]: {"rec": rec(None, reason="no_plan", seed="madeup")},             # cut, another reason
            qs[1]["id"]: {"rec": rec(None, reason="seed_cut_from_name", seed="madeup")},  # cut, named
            qs[2]["id"]: {"rec": rec(None, reason="no_plan", seed="ann q madeup")}}       # whole
    out = X.score(qs, rows, "served")
    assert [x["id"] for x in out["cut_not_named"]] == [qs[0]["id"]]


def test_the_gate_reads_the_floors_pinned_after_the_count_read():
    qs = [q(i=i) for i in range(3)] + [q(kind="comma", i=i) for i in range(3)]
    rows = {x["id"]: {"rec": rec("1909-06-07", items=["Q1"])} for x in qs}
    rows[qs[3]["id"]] = {"rec": rec(None, reason="no_plan")}
    rows[qs[4]["id"]] = {"rec": rec(None, reason="no_plan")}
    out = X.score(qs, rows, "served", floors={"initial": 3, "comma": 2})
    assert out["gate"] == {"initial": {"right": 3, "floor": 3, "about_another_item": 0, "met": True},
                           "comma": {"right": 1, "floor": 2, "about_another_item": 0, "met": False}}
    assert X.score(qs, rows, "served")["gate"] is None                         # no floors yet: no gate read
