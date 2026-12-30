"""Order 0167's made cases (item 5), before any read: each loose form read at the precision it holds; a glued four-digit
year, an ambiguous glued month, alternatives with no shared year and a day the calendar lacks not read; the world
loads the read date and keeps its mark; the flag acts only where 0164's and 0163's flags are both on; off, the world
is as 0164 left it."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import worlds_agree
from cubbyllm.worlds import hygiene, wiki_dates, wikikg
from cubbyllm.worlds import wiki_loose_dates as LD

PROPS = {
    "P569": {"label": {"en": "date of birth"}, "aliases": {"en": ["birth date"]}, "datatype": "time"},
    "P570": {"label": {"en": "date of death"}, "aliases": {"en": ["death date"]}, "datatype": "time"},
    "P19": {"label": {"en": "place of birth"}, "aliases": {"en": ["birthplace"]}, "datatype": "wikibase-item"},
}


@pytest.mark.parametrize("written, value, precision, mark", [
    ("Date18130119", "1813-01-19", "day", None),
    ("BirthDate19081225", "1908-12-25", "day", None),
    ("Date1213_1_18", "1213-01-18", "day", None),
    ("June111939", "1939-06-11", "day", None),
    ("December192013", "2013-12-19", "day", None),
    ("c. 1220", "1220", "year", "approximate"),
    ("c.1290", "1290", "year", "approximate"),
    ("ca. 1475", "1475", "year", "approximate"),
    ("circa 1480", "1480", "year", "approximate"),
    ("c. 295", "0295", "year", "approximate"),
    ("c. July 892", "0892-07", "month", "approximate"),
    ("c. 320 BC", "-0320", "year", "approximate"),
    ("c. 464 BCE", "-0464", "year", "approximate"),
    ("1527-04-04 or 1527-04-14", "1527-04", "month", "uncertain"),
    ("1740-04-08/09", "1740-04", "month", "uncertain"),
    ("1924-06-08/1924-06-09", "1924-06", "month", "uncertain"),
    ("May 22 or 28, 1887", "1887-05", "month", "uncertain"),
    ("1527-04-04 or 1527-06-14", "1527", "year", "uncertain"),
    ("12 January 191?", "1910", "decade", "uncertain"),
])
def test_each_form_is_read_at_the_precision_it_holds(written, value, precision, mark):
    assert LD.read(written) == {"value": value, "precision": precision, "mark": mark}


@pytest.mark.parametrize("written", [
    "Year1997", "CodeOfCanonLaw1917",          # four glued digits alone: a year inside a name, not read
    "JinDynasty266420",                        # six glued digits: no day
    "May12004",                                # a glued month splitting two ways (2004-05-01, 0004-05-12): not read
    "1692/93", "1451-07-10/1452-05",           # alternatives sharing no year
    "Date18130231", "February301900",          # a day the calendar does not have
    "c. late 1220", "EdnaTexas", "1527 or so",
])
def test_anything_else_stays_rejected(written):
    assert LD.read(written) is None


def test_a_glued_day_is_the_day_its_digits_write():
    for written in ("Date19991121", "DeathDate19991121", "Date1999_11_21"):
        assert LD.read(written)["value"] == "1999-11-21"


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setattr(wiki_dates, "_PROPS", PROPS)
    monkeypatch.setattr(hygiene, "same_place_pairs", lambda path=None: set())
    monkeypatch.setenv("CB_WIKI_DATES", "1")
    monkeypatch.setenv(worlds_agree.FLAG, "1")
    monkeypatch.setenv(LD.FLAG, "1")


TRIPLES = [("JalalUdDinKhalji", "BORN_ON", "c. 1220"), ("HenryBessemer", "BORN_ON", "Date18130119"),
           ("AbrahamOrtelius", "BORN_ON", "1527-04-04 or 1527-04-14"), ("CandyBarr", "BORN_ON", "EdnaTexas"),
           ("GranTurismo", "BORN_ON", "Year1997"), ("GirardDesargues", "BORN_ON", "1591-02-21")]


def test_the_world_loads_the_read_date_and_keeps_its_mark(table):
    w = wikikg.wiki_world(triples=TRIPLES)
    for fact in ("1220 is the birth date of Jalal Ud Din Khalji", "1813-01-19 is the birth date of Henry Bessemer",
                 "1527-04 is the birth date of Abraham Ortelius", "1591-02-21 is the birth date of Girard Desargues"):
        assert fact in w.texts
    assert w.loose["1220 is the birth date of Jalal Ud Din Khalji"] == {
        "written": "c. 1220", "value": "1220", "precision": "year", "mark": "approximate", "pid": "P569"}
    assert w.loose["1813-01-19 is the birth date of Henry Bessemer"]["mark"] is None
    assert "1591-02-21 is the birth date of Girard Desargues" not in w.loose
    assert sorted(x["value"] for x in w.rejected) == ["EdnaTexas", "Year1997"]
    assert w.hygiene["dropped_not_a_date"] == 2 and w.hygiene["read_loose"] == 3


@pytest.mark.parametrize("off", [LD.FLAG, worlds_agree.FLAG])
def test_without_its_flag_or_0163s_the_world_is_as_0164_left_it(table, monkeypatch, off):
    monkeypatch.delenv(off)
    w = wikikg.wiki_world(triples=TRIPLES)
    assert not hasattr(w, "loose") and "read_loose" not in w.hygiene
    assert sorted(x["value"] for x in w.rejected) == sorted(
        ["c. 1220", "Date18130119", "1527-04-04 or 1527-04-14", "EdnaTexas", "Year1997"])


def test_without_0164s_flag_nothing_is_read(table, monkeypatch):
    monkeypatch.delenv("CB_WIKI_DATES")
    w = wikikg.wiki_world(triples=TRIPLES)
    assert "c. 1220 is the birth date of Jalal Ud Din Khalji" in w.texts and not hasattr(w, "loose")
    assert not LD.on()


@pytest.mark.parametrize("value, precision, mark, en, fr", [
    ("1220", "year", "approximate", "Around 1220.", "Vers 1220."),
    ("0892-07", "month", "approximate", "Around July 892.", "Vers juillet 892."),
    ("-0320", "year", "approximate", "Around 320 BC.", "Vers 320 av. J.-C."),
    ("1527-04", "month", "uncertain", "In April 1527.", "En avril 1527."),
    ("1527", "year", "uncertain", "In 1527.", "En 1527."),
    ("1910", "decade", "uncertain", "In the 1910s.", "Dans les années 1910."),
])
def test_said_with_its_mark_at_its_precision_in_each_language(value, precision, mark, en, fr):
    e = {"value": value, "precision": precision, "mark": mark}
    assert LD.sentence(e, "en") == LD.sentence(e, None) == en
    assert LD.sentence(e, "fr") == fr
