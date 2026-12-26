"""tests/validation/test_slot_tables_0165.py -- probe (a) reads the host's slot table as extract makes it."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import slot_tables_0165 as P  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex  # noqa: E402

__wiring__ = "TEST"


def test_a_number_inside_a_name_the_index_knows_gets_no_N_slot(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    idx = NameIndex(["Francis Burdett (1743-1794)"])
    got = P.table("What was the place of birth of Francis Burdett (1743-1794)?", idx, {})
    assert got["has_N"] is False and got["numbers_inside_E"] == ["1743", "1794"]
    assert got["spans"] == [["$E1", "Francis Burdett (1743-1794"]]


def test_a_number_outside_the_name_is_an_N_slot_and_the_kinds(monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    got = P.table("Who was born in Paris in 1900?", NameIndex(["Paris"]), {})
    assert got["has_N"] and not got["numbers_inside_E"] and ["$N1", "1900"] in got["spans"]
    assert P.kind("Quelle était la date de naissance de A. J. Cole III ?") == "numbered"
    assert P.kind("What is Danny Kay's date of death?") == "plain"


def test_the_shape_of_the_subject_in_the_table():
    assert P.shape("What is Danny Kay's date of death?", [["$E1", "Danny"]]) == "fragment"
    assert P.shape("What is Anthony Marreco's date of death?", [["$E1", "Anthony Marreco's"]]) == "possessive"
    assert P.shape("Quelle était la date de naissance de Cao Xueqin ?", [["$E1", "Cao Xueqin"]]) == "whole"
    assert P.shape("Quelle était la date de naissance de Man Singh II ?", [["$E1", "II"]]) == "fragment"
    assert P.shape("Quel était le lieu de naissance de A. B. Morris ?", [["$E1", "B"], ["$E2", "Morris"]]) == "split"
    assert P.shape("Où est-il né ?", []) == "none"
