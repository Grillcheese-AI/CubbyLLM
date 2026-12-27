"""Order 0167's bench and set builder: ``--arm stage_agree`` is the stage arm with 0163's and 0164's flags and this
order's, 0166's flag off; ``--flag-off`` drops this order's flag only; ``--like`` repeats a read's flags and adds it;
the builder takes the spent or the fresh values, one row per value, with the store's dates of its one item."""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("bench_0167")
LS = pytest.importorskip("loose_set_0167")


@pytest.fixture(autouse=True)
def _env():
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_the_arm_has_the_three_flags_and_not_0166s(tmp_path):
    os.environ["CB_REPLY_LANG"] = "1"
    env = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"))
    assert env["CB_WORLDS_AGREE"] == "1" and env["CB_WIKI_LOOSE_DATES"] == "1"
    assert env["CB_WIKI_DATES"].endswith("r.wiki_rejected.jsonl")
    assert "CB_REPLY_LANG" not in os.environ and os.environ["CB_WIKI_LOOSE_DATES"] == "1"
    off = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"), flag_off=True)
    assert "CB_WIKI_LOOSE_DATES" not in off and "CB_WIKI_LOOSE_DATES" not in os.environ and off["CB_WORLDS_AGREE"] == "1"


def test_like_repeats_a_reads_flags_and_adds_this_one(tmp_path):
    read = tmp_path / "old.jsonl"
    read.write_text("", encoding="utf-8")
    read.with_suffix(".meta.json").write_text(json.dumps({"flags": {"CB_WORLDS_AGREE": "1", "CB_WIKI_DATES": "x"}}),
                                              encoding="utf-8")
    os.environ["CB_STRAY"] = "1"
    env = X.like_env(str(read), str(tmp_path / "new.jsonl"))
    assert env == {"CB_WORLDS_AGREE": "1", "CB_WIKI_DATES": str(tmp_path / "new.wiki_rejected.jsonl"),
                   "CB_WIKI_LOOSE_DATES": "1"}
    assert "CB_STRAY" not in os.environ


def test_the_builder_takes_the_values_asked_one_row_each():
    count = {"every value": [
        {"pid": "P569", "subject": "Gediminas", "value": "c. 1275", "class": "approximate", "gives": {}, "spent": False,
         "store items": ["Q1"], "store dates": {"Q1": ["1275"]}},
        {"pid": "P570", "subject": "Gediminas", "value": "c. 1341", "class": "approximate", "gives": {}, "spent": False,
         "store items": ["Q1"], "store dates": {"Q1": ["1341-12"]}},
        {"pid": "P569", "subject": "Jan Zizka", "value": "c. 1360", "class": "approximate", "gives": {}, "spent": False,
         "store items": ["Q2", "Q3"], "store dates": {"Q2": [], "Q3": []}},
        {"pid": "P569", "subject": "Henry Bessemer", "value": "Date18130119", "class": "glued day", "gives": {},
         "spent": True, "store items": ["Q4"], "store dates": {"Q4": ["1813-01-19"]}}]}
    fresh = LS.pool(count, "fresh")
    assert [(r["subject"], r["pid"], r["qid"], r["store"], r["store_dates"]) for r in fresh] == [
        ("Gediminas", "P569", "Q1", "one", ["1275"]), ("Gediminas", "P570", "Q1", "one", ["1341-12"]),
        ("Jan Zizka", "P569", None, "several", [])]
    assert [(r["subject"], r["outcome"]) for r in LS.pool(count, "spent")] == [("Henry Bessemer", "glued_day")]


class _Store:
    """A made store: Dobrodeia under a near spelling (her birth held as the 12th century), a namesake exact hit."""
    def ask(self, q):
        return {"hits": [{"id": "Q9", "how": "exact"}, {"id": "Q1", "how": "typo2"}, {"id": "Q1", "how": "typo2"},
                         {"id": "Q2", "how": "typo1"}]}

    def truthy(self, qid, pid):
        vals = {("Q1", 569): "+1101-01-01T00:00:00Z", ("Q9", 569): "+1950-03-02T00:00:00Z"}
        v = vals.get((qid, pid))
        return [{"value": {"typed": [v, "xsd:dateTime"]}, "value_node": f"n{qid}"}] if v else []

    def entity(self, qid):
        prec = {"Q1": "7", "Q9": "11"}.get(qid, "9")
        return {"nodes": {f"n{qid}": {"wikibase:timePrecision": prec}}}


def test_near_lists_the_store_items_found_only_by_a_near_spelling_with_their_precision():
    st = _Store()
    assert LS.dates_of(st, "Q1", 569) == [{"value": "1101", "precision": "century"}]
    assert LS.dates_of(st, "Q9", 569) == [{"value": "1950-03-02", "precision": "day"}]
    assert LS.near(st, "Dobrodeia Of Kiev", 569) == {"Q1": {"how": "typo2", "dates": [{"value": "1101", "precision": "century"}]}}
