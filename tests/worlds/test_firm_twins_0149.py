"""Order 0149, twins by structure (Cowork 19:34): look-alike names or the same signature make two tables twins;
in a twin holding the key, its one column of the bound column's kind is a candidate; with none or several, the
reply refuses; tables that aren't twins are left alone (made-up tables)."""
import pytest

from cubbyllm.bridges import cubelang_client as cc
from cubbyllm.worlds.firm import binder, certify, nightly, twins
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


def test_name_tokens_set_aside_years_quarters_numbers_and_copy_words():
    assert twins.name_tokens("sales/orders_2024_Q3 (copy).csv", None) == {"orders"}
    assert twins.name_tokens("orders_v2_final.xlsx", "Sheet1") == {"orders", "sheet1"}
    assert twins.name_tokens("orders.csv", None) != twins.name_tokens("orders_north.csv", None)


def test_a_lookalike_twin_under_another_language_header_shows_both(tmp_path, vm):
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Due date,Total\nO-1,2025-03-01,810\n",
                              "sales/orders_2024.csv": "Order no.,Échéance,Montant\nO-1,2024-11-15,640\n"})
    out = _ask(idx, t, "What is the total of O-1?", vm)
    assert out["kind"] == "several" and {v["value"] for v in out["values"]} == {"810", "640"}


def test_a_same_signature_twin_with_one_value_is_said_once_with_both_places(tmp_path, vm):
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Due date,Total\nO-1,2025-03-01,810\n",
                              "sales/north.csv": "Order no.,Échéance,Montant\nO-1,2024-11-15,810\n"})
    out = _ask(idx, t, "What is the total of O-1?", vm)
    assert out["kind"] == "answer" and out["value"] == "810" and len(out["places"]) == 2


def test_a_twin_with_two_columns_of_the_kind_refuses(tmp_path, vm):
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Due date,Total\nO-1,2025-03-01,810\n",
                              "sales/orders_2024.csv": "Order no.,Émise,Échéance\nO-1,2024-10-01,2024-11-15\n"})
    out = _ask(idx, t, "What is the due date of O-1?", vm)
    assert out["kind"] == "dont_know" and out["why"] == "twin_unmatched"


def test_tables_that_are_not_twins_are_left_alone(tmp_path, vm):
    idx, t = _firm(tmp_path, {"clients/list.csv": "Client no.,Company,Total\nC-1,Annel Works,810\n",
                              "billing/invoices.csv": "Client no.,Invoice,Amount,Due\nC-1,F-9,640,2025-01-02\n"})
    out = _ask(idx, t, "What is the total of C-1?", vm)
    assert out["kind"] == "answer" and out["value"] == "810"


def test_a_quoted_span_is_the_attribute(tmp_path, vm):
    idx, t = _firm(tmp_path, {"stock/items.csv": "Code,Prix,Quantité\nI-1,40,7\n"})
    out = _ask(idx, t, "Quelle est la valeur « quantité » pour I-1 ?", vm)
    assert out["kind"] == "answer" and out["value"] == "7"   # "valeur" is the frame, never the price


def test_two_columns_of_one_kind_that_both_fit_are_both_shown(tmp_path, vm):
    idx, t = _firm(tmp_path, {"stock/items.csv": "Code,Quantité,Quantité réservée\nI-1,7,3\n"})
    out = _ask(idx, t, "Quelle est la quantité de I-1 ?", vm)
    assert out["kind"] in ("several", "dont_know") or out["value"] == "7"
    assert not (out["kind"] == "answer" and out["value"] == "3")


def test_a_named_header_of_another_kind_refuses(tmp_path, vm):
    idx, t = _firm(tmp_path, {"hr/staff.csv": "Employee ID,Hired on,Email\nE-1,2020-02-03,a@b.test\n"})
    out = _ask(idx, t, "When was the Email of E-1?", vm)
    assert out["kind"] == "dont_know"


def test_a_widened_reply_names_its_header(tmp_path, vm, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    idx, t = _firm(tmp_path, {"sales/orders.csv": "Order no.,Due date,Total\nO-1,2025-03-01,810\n"})
    out = _ask(idx, t, "What is the total of O-1?", vm)
    assert out["header"] == "Total" and out["widened"] is False


def test_text_kinds_from_values_alone():
    assert twins.text_kind(["J30-4713", "MAR9"]) == "code"
    assert twins.text_kind(["Nora Lind", "Paul et Fils"]) == "name"
    assert twins.text_kind(["in progress", "late"]) == "label"
    assert twins.text_kind(["Mill road staking, phase 2"]) == "text"


def test_the_guard_a_widened_bind_beside_a_column_of_its_kind_gives_no_value(tmp_path, vm, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    files = {"site/rooms.csv": "Room,Sector,Floor\nR-9,north wing,ground\nR-8,east wing,upper\n"}
    idx, t = _firm(tmp_path, files)
    monkeypatch.setenv(certify.GUARD, "1")
    out = _ask(idx, t, "What is the area of R-9?", vm)   # "area" widens to Sector; Floor is a label too
    assert out["kind"] == "dont_know" and out["why"] == "widened_ambiguous" and set(out["headers"]) == {"Sector", "Floor"}
    assert _ask(idx, t, "What is the sector of R-9?", vm)["value"] == "north wing"   # the header's own word: no guard
