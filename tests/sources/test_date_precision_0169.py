"""Order 0169 (CB_DATE_PRECISION=1): a Wikidata time is said at the precision its source holds, never finer.

Pinned, on made literals (item 4's made cases; no row of any set):
  * off, `time_obj` is as it was, literal for literal, on a grid of precisions and eras;
  * on, a century, a decade, a millennium and a month are said as such, in English and in French, BC included, and a
    day, a month and a year keep the answers' ISO forms; coarser than a millennium is not said;
  * both callers get it: the live source's fact sentence and the store's statement read by id (order 0157);
  * `within` reads a said value against the store's literal at its precision: at, coarser, finer or outside.
"""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import id_read
from cubbyllm.reasoning import place_relation as PR
from cubbyllm.sources import date_precision as D
from cubbyllm.sources.wikidata_times import time_obj
from test_sources import FakeWikidata, _hit


def before(ts, prec):
    """`time_obj` as it was before order 0169, verbatim: the reference the flag's off path is held to."""
    if ts.startswith("-"):
        return (ts[1:5].lstrip("0") or "0") + " BC"
    return ts[1:5] if prec <= 9 else ts[1:11]


LITERALS = ["+1101-01-01T00:00:00Z", "+1800-01-01T00:00:00Z", "+0680-01-01T00:00:00Z", "+1341-12-01T00:00:00Z",
            "+1895-06-12T00:00:00Z", "+2000-00-00T00:00:00Z", "-0272-01-01T00:00:00Z", "-2560-00-00T00:00:00Z",
            "-0000-01-01T00:00:00Z", ""]


@pytest.mark.parametrize("ts", LITERALS)
@pytest.mark.parametrize("prec", [3, 6, 7, 8, 9, 10, 11, 14])
def test_off_a_time_is_said_as_it_was(ts, prec, monkeypatch):
    monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    assert time_obj(ts, prec) == before(ts, prec)


@pytest.mark.parametrize("ts,prec,en,fr", [
    ("+1895-06-12T00:00:00Z", 11, "1895-06-12", "1895-06-12"),
    ("+1895-06-12T00:00:00Z", 14, "1895-06-12", "1895-06-12"),
    ("+1341-12-01T00:00:00Z", 10, "1341-12", "1341-12"),
    ("+1341-12-00T00:00:00Z", 10, "1341-12", "1341-12"),
    ("+1101-01-01T00:00:00Z", 9, "1101", "1101"),
    ("+0680-01-01T00:00:00Z", 9, "0680", "0680"),
    ("+0680-01-01T00:00:00Z", 8, "the 680s", "les années 680"),
    ("+1101-01-01T00:00:00Z", 7, "the 12th century", "le XIIe siècle"),
    ("+1800-01-01T00:00:00Z", 7, "the 18th century", "le XVIIIe siècle"),
    ("+1335-01-01T00:00:00Z", 7, "the 14th century", "le XIVe siècle"),
    ("+0050-01-01T00:00:00Z", 7, "the 1st century", "le Ier siècle"),
    ("+2000-00-00T00:00:00Z", 6, "the 2nd millennium", "le IIe millénaire"),
    ("-0272-01-01T00:00:00Z", 11, "272 BC", "272 av. J.-C."),
    ("-0272-01-01T00:00:00Z", 9, "272 BC", "272 av. J.-C."),
    ("-0272-01-01T00:00:00Z", 8, "the 270s BC", "les années 270 av. J.-C."),
    ("-0272-01-01T00:00:00Z", 7, "the 3rd century BC", "le IIIe siècle av. J.-C."),
    ("-0500-01-01T00:00:00Z", 6, "the 1st millennium BC", "le Ier millénaire av. J.-C."),
])
def test_on_a_time_is_said_at_its_precision(ts, prec, en, fr, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    assert time_obj(ts, prec) == en and D.fr(en) == fr


@pytest.mark.parametrize("ts,prec", [("+13798000000-00-00T00:00:00Z", 3), ("+1101-01-01T00:00:00Z", 5), ("", 11),
                                     ("not a time", 9)])
def test_on_coarser_than_a_millennium_or_no_literal_is_not_said(ts, prec, monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    assert time_obj(ts, prec) is None


@pytest.mark.parametrize("n,word", [(1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"), (12, "12th"),
                                    (13, "13th"), (21, "21st"), (22, "22nd"), (111, "111th")])
def test_the_ordinals(n, word):
    assert D.ordinal(n) == word


@pytest.mark.parametrize("value,got", [("1895-06-12", (1895, 11)), ("1341-12", (1341, 10)), ("1101", (1101, 9)),
                                       ("272 BC", (-272, 9)), ("272 av. J.-C.", (-272, 9)), ("the 680s", (680, 8)),
                                       ("les années 680", (680, 8)), ("the 12th century", (1101, 7)),
                                       ("le XIIe siècle", (1101, 7)), ("the 3rd century BC", (-201, 7)),
                                       ("le IIIe siècle av. J.-C.", (-201, 7)), ("the 2nd millennium", (1001, 6)),
                                       ("Paris", None), ("the 12th of never", None)])
def test_a_said_value_is_read_back_in_either_language(value, got):
    assert D.read(value) == got


@pytest.mark.parametrize("value,ts,prec,rdf,how", [
    ("the 12th century", "+1101-01-01T00:00:00Z", 7, False, "at"),
    ("le XIIe siècle", "+1101-01-01T00:00:00Z", 7, False, "at"),
    ("1101", "+1101-01-01T00:00:00Z", 7, False, "finer"),          # Dobrodeia's row in item 0
    ("0680", "+0680-01-01T00:00:00Z", 8, False, "finer"),          # Liutprand's
    ("the 1330s", "+1335-01-01T00:00:00Z", 7, False, "finer"),
    ("1341-12-01", "+1341-12-01T00:00:00Z", 10, False, "finer"),   # Gediminas's
    ("1341-12", "+1341-12-01T00:00:00Z", 10, False, "at"),
    ("the 14th century", "+1341-12-01T00:00:00Z", 10, False, "coarser"),
    ("1895-06", "+1895-06-12T00:00:00Z", 11, False, "coarser"),
    ("1895-06-12", "+1895-06-12T00:00:00Z", 11, False, "at"),
    ("1895-06-13", "+1895-06-12T00:00:00Z", 11, False, "outside"),
    ("1500", "+1335-01-01T00:00:00Z", 7, False, "outside"),
    ("the 13th century", "+1335-01-01T00:00:00Z", 7, False, "outside"),
    ("272 BC", "-0272-01-01T00:00:00Z", 9, False, "at"),
    ("272 BC", "-0271-01-01T00:00:00Z", 9, True, "at"),             # the RDF dump numbers BC years from 0
    ("271 BC", "-0271-01-01T00:00:00Z", 9, True, "outside"),
    ("the 270s BC", "-0272-01-01T00:00:00Z", 9, False, "coarser"),
    ("the 3rd century BC", "-0271-01-01T00:00:00Z", 9, True, "coarser"),
    ("the 2nd century BC", "-0200-01-01T00:00:00Z", 7, True, "at"),      # a century's digits: the JSON's, unshifted
    ("the 3rd century BC", "-0200-01-01T00:00:00Z", 7, True, "outside"),
    ("Paris", "+1101-01-01T00:00:00Z", 7, False, None),
])
def test_a_said_value_against_the_stores_literal_at_its_precision(value, ts, prec, rdf, how):
    assert D.within(value, ts, prec, rdf=rdf) == how


def century_source():
    claims = {"claims": {"P569": [{"mainsnak": {"datatype": "time", "datavalue": {"type": "time", "value": {
        "time": "+1101-01-01T00:00:00Z", "precision": 7}}}}]}, "labels": {"en": {"value": "Made Subject"}}}
    return FakeWikidata([_hit("Q900001", "Made Subject", "a made person")],
                        {"Q900001": claims, "P569": {"labels": {"en": {"value": "date of birth"}}}})


@pytest.mark.parametrize("flag,said", [(None, "1101"), ("1", "the 12th century")])
def test_the_live_sources_fact_sentence_says_it(flag, said, monkeypatch):
    if flag:
        monkeypatch.setenv("CB_DATE_PRECISION", flag)
    else:
        monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    assert [(t.obj, t.rel) for t in century_source().facts("made subject")] == [(said, "date of birth")]


class Statements:
    def __init__(self, got):
        self.got = got

    def statements(self, qid, pid):
        return self.got


@pytest.mark.parametrize("flag,said", [(None, ["1101", "1341-12-01"]), ("1", ["the 12th century", "1341-12"])])
def test_the_stores_statement_read_by_id_says_it(flag, said, monkeypatch):
    if flag:
        monkeypatch.setenv("CB_DATE_PRECISION", flag)
    else:
        monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    monkeypatch.setattr(PR, "STORE", Statements([{"time": "+1101-01-01T00:00:00Z", "precision": 7},
                                                 {"time": "+1341-12-01T00:00:00Z", "precision": 10}]))
    got = id_read.store_triples("Q900001", "P569", "date of birth", "made subject")
    assert [t.obj for t in got] == said


def test_on_a_statement_coarser_than_a_millennium_is_not_read(monkeypatch):
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    monkeypatch.setattr(PR, "STORE", Statements([{"time": "+13798000000-00-00T00:00:00Z", "precision": 3}]))
    assert id_read.store_triples("Q900001", "P580", "start time", "made subject") == []


@pytest.mark.parametrize("ts,prec,said", [("+0000-01-01T00:00:00Z", 9, "1 BC"), ("-0001-01-01T00:00:00Z", 9, "2 BC"),
                                          ("-0271-01-01T00:00:00Z", 9, "272 BC"), ("-0271-01-01T00:00:00Z", 11, "272 BC"),
                                          ("-0271-01-01T00:00:00Z", 7, "the 3rd century BC"),
                                          ("-0099-01-01T00:00:00Z", 7, "the 1st century BC"),
                                          ("-0271-01-01T00:00:00Z", 8, "the 270s BC"),
                                          ("-0200-01-01T00:00:00Z", 7, "the 2nd century BC"),   # coarser than a year:
                                          ("-0001-01-01T00:00:00Z", 6, "the 1st millennium BC"),  # the JSON's digits
                                          ("+1101-01-01T00:00:00Z", 7, "the 12th century")])
def test_on_the_stores_literal_is_read_in_the_rdf_dumps_bc_numbering(ts, prec, said, monkeypatch):
    """Cowork's ruling C (2026-12-27 07:16): the store's literal follows the RDF dump (XSD 1.1: year 0 is 1 BC)."""
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    assert time_obj(ts, prec, rdf=True) == said


def test_off_the_rdf_numbering_is_unread(monkeypatch):
    monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    for ts in LITERALS:
        for prec in (7, 9, 11):
            assert time_obj(ts, prec, rdf=True) == before(ts, prec)


@pytest.mark.parametrize("flag,said", [(None, "271 BC"), ("1", "272 BC")])
def test_the_stores_bc_statement_read_by_id(flag, said, monkeypatch):
    if flag:
        monkeypatch.setenv("CB_DATE_PRECISION", flag)
    else:
        monkeypatch.delenv("CB_DATE_PRECISION", raising=False)
    monkeypatch.setattr(PR, "STORE", Statements([{"time": "-0271-01-01T00:00:00Z", "precision": 9}]))
    assert [t.obj for t in id_read.store_triples("Q900002", "P569", "date of birth", "made poet")] == [said]


@pytest.mark.parametrize("literal,prec,on,off", [
    ("0000-01-01T00:00:00Z", 9, "1 BC", "0"),                # year 0's literal: never a year "0" under the flag
    ("+0000-01-01T00:00:00Z", 9, "1 BC", "0"),
    ("-0271-01-01T00:00:00Z", 9, "272 BC", "271 BC"),        # the RDF dump's -0271 is 272 BC
    ("-0271-05-03T00:00:00Z", 11, "3 May 272 BC", "3 May 271 BC"),
    ("+1101-01-01T00:00:00Z", 7, None, None),                # coarser than a year: the boot store's refusal stays
    ("+1895-06-12T00:00:00Z", 11, "12 June 1895", "12 June 1895"),
])
def test_the_boot_stores_say_time_reads_the_bc_year_right_under_the_flag(literal, prec, on, off, monkeypatch):
    """Cowork, Q2 (2026-12-27 07:34): the same defect and the same rule as ruling C."""
    from cubbyllm.worlds.wd_store_values import say_time
    node = {"wikibase:timePrecision": str(prec)}
    monkeypatch.setenv("CB_DATE_PRECISION", "1")
    assert say_time(literal, node) == on
    monkeypatch.delenv("CB_DATE_PRECISION")
    assert say_time(literal, node) == off
