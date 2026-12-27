"""Order 0169, Cowork's rulings A, B and C (2026-12-27 07:16), made cases on order 0163's made store and wiki world:
with ``CB_DATE_PRECISION=1`` the worlds check meets two dates at the coarser of their precisions and never says the
answer finer than the store holds it; the store's BC year is read in the RDF dump's numbering; a French record's
date is said in French. Off, the check is as 0163 left it.
"""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import worlds_agree
from cubbyllm.reasoning import worlds_agree_precision as P
from cubbyllm.reasoning import worlds_agree_rules as R
from cubbyllm.sources import date_precision as D
from cubbyllm.speech import reply_lang
from cubbyllm.worlds import wiki_loose_dates as LD
from test_worlds_agree_0163 import _date, _item, armed, made_store, run  # noqa: F401  (armed: the fixture)


def store():
    s = made_store()
    s.ents.update({
        "Q901": _date(_item("Mia Made"), 569, "+1101-01-01T00:00:00Z", precision=7),        # the 12th century
        "Q902": _date(_item("Rex Made"), 569, "+0680-01-01T00:00:00Z", precision=8),        # the 680s
        "Q903": _date(_item("Pia Poet"), 569, "-0271-01-01T00:00:00Z", precision=9),        # 272 BC, the RDF dump's way
        "Q904": _date(_item("Leo Poet"), 569, "-0271-01-01T00:00:00Z", precision=7),        # the 3rd century BC
        "Q905": _date(_item("Ana Zero"), 569, "0000-01-01T00:00:00Z", precision=9),         # 1 BC
        "Q906": _date(_item("Pat Day"), 569, "+1895-06-12T00:00:00Z"),                      # a day
    })
    return s


@pytest.fixture
def on(armed, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    monkeypatch.setattr(worlds_agree, "STORE", store())


@pytest.fixture
def off(armed, monkeypatch):
    monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    monkeypatch.setattr(worlds_agree, "STORE", store())


def born(value, who):
    return f"{value} is the birth date of {who}"


@pytest.mark.parametrize("value,who,refused,said", [
    ("1108", "Mia Made", False, "the 12th century"),         # a century against a year inside it: the century said
    ("1250", "Mia Made", True, None),                        # and one outside it: refused
    ("0685-03-01", "Rex Made", False, "the 680s"),           # a decade against a day inside it
    ("0695-03-01", "Rex Made", True, None),
    ("the 1890s", "Pat Day", False, "the 1890s"),            # a decade against the store's day: the decade stands
    ("the 1880s", "Pat Day", True, None),
    ("1895-06-12", "Pat Day", False, "1895-06-12"),          # at the store's precision: as today
    ("272 BC", "Pia Poet", False, "272 BC"),                 # BC: -0271 is 272 BC (ruling C)
    ("271 BC", "Pia Poet", True, None),
    ("-0250", "Leo Poet", False, "the 3rd century BC"),      # a BC century against a year inside it
    ("-0320", "Leo Poet", True, None),
    ("1 BC", "Ana Zero", False, "1 BC"),                     # year 0 is 1 BC
])
def test_two_worlds_meet_at_the_coarser_precision(on, value, who, refused, said):
    f = born(value, who)
    got, rec = run([f], f, question=f"When was {who} born?")
    assert got is refused
    assert rec["answer"] == (None if refused else said)
    if not refused and said != value:
        assert rec["worlds_agree"]["said at the store's precision"] == {"walked": value, "said": said}


@pytest.mark.parametrize("value,who,refused,answer", [
    ("1108", "Mia Made", False, "1108"),                     # a century store says nothing to compare: as today
    ("272 BC", "Pia Poet", True, None),                      # today's store path says -0271 as "271 BC"
    ("271 BC", "Pia Poet", False, "271 BC"),
    ("1870-03-02", "Dee Moss", False, "1870-03-02"),         # a day of a year store stands, as today
])
def test_off_the_check_is_as_0163_left_it(off, value, who, refused, answer):
    f = born(value, who)
    got, rec = run([f], f, question=f"When was {who} born?")
    assert got is refused and rec["answer"] == answer


def test_on_a_day_of_a_year_store_is_said_as_the_year(on):
    f = born("1870-03-02", "Dee Moss")
    got, rec = run([f], f, question="When was Dee Moss born?")
    assert not got and rec["answer"] == "1870"


def test_the_disagreement_shows_the_stores_century_in_the_question_language(on):
    f = born("1250", "Mia Made")
    got, rec = run([f], f, question="Quand est née Mia Made ?")
    assert got and "le XIIe siècle" in rec["reply"] and "the 12th century" in rec["refused"]["verified_answers"]


@pytest.mark.parametrize("literal,prec,answer", [("+1101-01-01T00:00:00Z", 7, "the 12th century"),
                                                 ("-0271-01-01T00:00:00Z", 9, "272 BC"),
                                                 ("0000-01-01T00:00:00Z", 9, "1 BC"),
                                                 ("+1341-12-01T00:00:00Z", 10, "1341-12"),
                                                 ("+1895-06-12T00:00:00Z", 11, "1895-06-12"),
                                                 ("+1101-01-01T00:00:00Z", 5, None)])
def test_the_stores_date_at_its_own_precision(literal, prec, answer, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")         # store_value runs under the flag only
    got = P.store_value(literal, {"wikibase:timePrecision": str(prec)})
    assert (got or {}).get("answer") == answer


@pytest.mark.parametrize("e,literal,prec,kind", [
    ({"value": "1108", "precision": "year", "mark": "approximate"}, "+1101-01-01T00:00:00Z", 7, "same"),
    ({"value": "1250", "precision": "year", "mark": "approximate"}, "+1101-01-01T00:00:00Z", 7, "differ"),
    ({"value": "1910", "precision": "decade", "mark": "uncertain"}, "+1915-02-03T00:00:00Z", 11, "same"),
    ({"value": "1910", "precision": "decade", "mark": "uncertain"}, "+1925-02-03T00:00:00Z", 11, "differ"),
    ({"value": "-0270", "precision": "decade", "mark": "uncertain"}, "-0271-01-01T00:00:00Z", 9, "same"),
])
def test_a_loose_wiki_date_meets_the_store_at_the_coarser_precision(e, literal, prec, kind, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    assert LD.kind(e, [P.store_value(literal, {"wikibase:timePrecision": str(prec)})]) == kind


def test_off_a_date_is_met_as_0163_meets_one(monkeypatch):
    monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    assert R.date_kind("1895", [{"date": (1895, 6, 12)}]) == "coarser"
    assert R.date_kind("1895-06-13", [{"date": (1895, 6, 12)}]) == "differ"


@pytest.mark.parametrize("rec,reply", [
    ({"verified": True, "answer": "the 12th century"}, "le XIIe siècle"),
    ({"verified": True, "answer": "the 3rd century BC", "reply": "Vers the 3rd century BC."},
     "Vers le IIIe siècle av. J.-C."),
    ({"verified": True, "answer": "1895-06-12"}, None),
    ({"verified": False, "answer": "the 12th century"}, None),
])
def test_a_french_records_date_is_said_in_french(rec, reply, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    rec = dict(rec)
    D.in_french(rec)
    assert rec.get("reply") == reply


def test_at_the_keep_with_both_flags_a_french_question_gets_the_french_date(monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    rec = {"verified": True, "answer": "the 12th century", "seed": "Mia Made"}
    reply_lang.keep(rec, "Quand est née Mia Made ?")
    assert rec["lang"] == "fr" and rec["reply"] == "le XIIe siècle"
    en = {"verified": True, "answer": "the 12th century", "seed": "Mia Made"}
    reply_lang.keep(en, "When was Mia Made born?")
    assert en["lang"] == "en" and "reply" not in en


def test_with_the_date_flag_alone_both_languages_get_the_english_form(monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    monkeypatch.delenv("CB_REPLY_LANG", raising=False)
    rec = {"verified": True, "answer": "the 12th century", "seed": "Mia Made"}
    reply_lang.keep(rec, "Quand est née Mia Made ?")
    assert "reply" not in rec and rec["answer"] == "the 12th century"


@pytest.mark.parametrize("value,want", [("1967-12-00", (1967, 10, 12, None)), ("1967-00-00", (1967, 9, None, None)),
                                        ("1967-12-05", (1967, 11, 12, 5)), ("1967-12", (1967, 10, 12, None))])
def test_a_00_day_or_month_is_no_day_or_month(value, want):
    assert P.parts(value) == want
