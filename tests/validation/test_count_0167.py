"""Order 0167 item 0: the count's classes and what each form gives, on made values (no store, no set)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))

import count_0167 as C  # noqa: E402


def test_the_classes():
    assert C.cls("c. 1220") == C.cls("ca. 1220") == C.cls("circa 1220") == C.cls("c.1290") == "approximate"
    assert C.cls("Date18130119") == C.cls("BirthDate19081225") == C.cls("Date1213_1_18") == "glued day"
    assert C.cls("June111939") == C.cls("May12004") == "glued month"
    assert C.cls("1527-04-04 or 1527-04-14") == C.cls("1692/93") == "alternatives and ranges"
    assert C.cls("12 January 191?") == "uncertain digit"
    assert C.cls("CodeOfCanonLaw1917") == C.cls("Year1997") == C.cls("JinDynasty266420") == "no date"


def test_a_glued_day_is_the_day_its_digits_write_or_none():
    assert C.gives("Date18130119") == {"date": "1813-01-19", "precision": "day"}
    assert C.gives("Date1213_1_18") == {"date": "1213-01-18", "precision": "day"}
    assert C.gives("Date18130231") == {"not": "no such calendar day"}


def test_a_glued_month_gives_every_split_the_calendar_has():
    assert C.gives("June111939")["splits"] == ["1939-06-11"]
    assert C.gives("May12004")["splits"] == ["2004-05-01", "0004-05-12"]          # two: not read by the order's rule
    assert C.gives("May12004")["splits, no year with a leading 0"] == ["2004-05-01"]


def test_approximate_alternatives_and_an_uncertain_digit():
    assert C.gives("c. 464 BCE") == {"year": -464, "month": None, "precision": "year", "mark": "approximate"}
    assert C.gives("c. July 892")["month"] == 7
    assert C.gives("1527-04-04 or 1527-04-14")["shared"] == "1527-04"
    assert C.gives("1740-04-08/09")["alternatives"] == ["1740-04-08", "1740-04-09"]
    assert C.gives("May 22 or 28, 1887")["shared"] == "1887-05"
    assert C.gives("1692/93")["shared"] is None and C.gives("1451-07-10/1452-05")["shared"] is None
    assert C.gives("12 January 191?")["decade"] == "1910s"


def test_the_store_date_inside_the_form():
    assert C.iso((1220, 10, 14)) == "1220-10-14" and C.iso((-318, None, None)) == "-0318"
    assert C.inside(C.gives("c. 1220"), "1220-10-14") is True
    assert C.inside(C.gives("c. 1534"), "1535") is False
    assert C.inside(C.gives("c. 320 BC"), "-0320") is True and C.inside(C.gives("c. 320 BC"), "-0318") is False
    assert C.inside(C.gives("Date18840201"), "1884") is True                      # the store coarser: its year agrees
    assert C.inside(C.gives("1527-04-04 or 1527-04-14"), "1527-04-14") is True
    assert C.inside(C.gives("12 January 191?"), "1917-01-12") is True
