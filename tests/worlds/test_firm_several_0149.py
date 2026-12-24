"""Order 0149, fix 1: several fit, never one. Every binding that certifies is enumerated on the VM's side; a word
only one candidate's own path, sheet, header or row holds separates; else every value is shown with its place, or,
when they hold one value, it is said once with every place (made-up tables)."""
import pytest

from cubbyllm.bridges import cubelang_client as cc
from cubbyllm.worlds.firm import binder, certify, nightly, several
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm


@pytest.fixture(scope="module")
def vm():
    try:
        session = cc.CubelangSession()
    except Exception as e:                               # pragma: no cover - no VM on this machine
        pytest.skip(f"no CubeLang VM: {e}")
    return lambda source, fn: session.run(source, fn=fn)


def _firm(tmp_path, files):
    root = tmp_path / "Firm"
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    idx = FirmIndex(tmp_path / "s.sqlite")
    return idx, TypedFirm(idx)


def _ask(idx, t, q, vm):
    return certify.certify(idx, t, binder.bind(t, q), vm)


TWINS = {"sales/orders.csv": "Order no.,Due date,Total\nO-4410,2025-03-01,810\n",
         "sales/orders_2024.csv": "Order no.,Due date,Total\nO-4410,2024-11-15,640\n"}


def test_a_whole_token_is_a_token():
    assert {"factures", "2025", "t2"} <= several.tokens("factures_2025_T2".replace("_", " "))
    assert "202" not in several.tokens("factures 2025 T2")
    assert {"o-4410", "o", "4410"} <= several.tokens("O-4410")


def test_twins_under_one_header_show_both_values(tmp_path, vm):
    idx, t = _firm(tmp_path, TWINS)                      # the same header: the files-disagree check, both shown
    out = _ask(idx, t, "What is the due date of O-4410?", vm)
    assert out["kind"] in ("disagree", "several") and {v["value"] for v in out["values"]} == {"2025-03-01", "2024-11-15"}


LOOK = {"sales/orders.csv": "Order no.,Échéance,Total\nO-4410,2025-03-01,810\n",   # neither header holds "due"
        "sales/orders_2024.csv": "Order no.,Deadline,Total\nO-4410,2024-11-15,640\n"}


def test_twins_under_two_headers_the_words_fit_show_both_never_one(tmp_path, vm, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")         # "due" fits "Deadline" through the glossary
    idx, t = _firm(tmp_path, LOOK)
    out = _ask(idx, t, "What is the due date of O-4410?", vm)
    assert out["kind"] in ("several", "dont_know")       # never one: here the binder already refuses two attributes


def test_two_words_pointing_at_two_candidates_separate_neither(tmp_path, vm, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Due date,Total\nO-4410,2025-03-01,810\n",
                              "sales/orders_2024.csv": "Order no.,Deadline,Total\nO-4410,2024-11-15,640\n"})
    out = _ask(idx, t, "What is the due date of O-4410 in the 2024 orders?", vm)   # "due date": one; "2024": the other
    assert out["kind"] in ("several", "dont_know")       # never this year's date for last year's question


def _cand(file, header, value):
    c = {"header": header, "value": value, "type": "date", "place": {"file": file, "cell": "B2"}}
    return ({"file": file, "key": "O-4410", "cells": [{"header": "Order no.", "value": "O-4410", "type": "id",
                                                       "place": {"file": file, "cell": "A2"}}, c]}, c)


def test_a_token_only_one_candidates_path_holds_separates_it():
    a, b = _cand("sales/orders.csv", "Échéance", "2025-03-01"), _cand("sales/orders_2024.csv", "Deadline", "2024-11-15")
    assert several.separate("What is the due date of O-4410 in the 2024 orders?", [a, b], {"date"}) == [b]
    assert several.separate("What is the due date of O-4410?", [a, b], {"date"}) == [a, b]
    assert several.separate("What is the due date of O-4410 in 202?", [a, b], {"date"}) == [a, b]   # no part of a token


def test_one_value_in_two_tables_is_said_once_with_both_places(tmp_path, vm):
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Total\nO-1,810\n",
                              "sales/orders_north.csv": "Order no.,Total\nO-1,810\n"})
    out = _ask(idx, t, "What is the total of O-1?", vm)
    assert out["kind"] == "answer" and out["value"] == "810" and len(out["places"]) == 2


def test_two_columns_one_named_the_named_one_answers(tmp_path, vm):
    idx, t = _firm(tmp_path, {"site/rooms.csv": "Room,State,Status\nR-9,late,open\n"})
    out = _ask(idx, t, "What is the status of R-9?", vm)
    assert out["kind"] == "answer" and out["value"] == "open"
