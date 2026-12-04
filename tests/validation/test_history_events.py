"""Order 0094's builder (validation/builders/): the copies of one event merged, its dates decided. Pinned: copies that
agree are kept; a majority decides when the years lie close, two thirds when they lie far apart, else the range is
kept and flagged approx; the event's own Wikidata item decides when no copy lies inside its date (a sign error
fixed), and breaks a tie among copies inside it; an object's item only breaks a tie; near titles with shared actors
and close years are one event, a phase word apart (Founding / Fall) or far years keep two; "according to
tradition" and a disputed event are flagged; a title that names an end takes the copies' end year; a copy's year 0 is
about AD 1, approx; an end before the start is no end; the change list names every merged, decided or flagged event."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation" / "builders")]

import build_history_events as B  # noqa: E402
import history_events_merge as M  # noqa: E402


def row(i, title, start, end=None, actors=("A",), region="Europe", text=""):
    return {"id": f"h{i}", "title": title, "year_start": start, "year_end": end, "actors": list(actors),
            "region": region, "text": text}


def test_the_copies_decide_agree_majority_two_thirds_or_range():
    assert M.decide([1066, 1066])["how"] == "agree"
    assert M.decide([1066, 1066, 1067]) == {"year": 1066, "approx": False, "range": None, "how": "majority"}
    wall = M.decide([-700, -700, -220])                  # far apart: 2 of 3 is not more than two thirds
    assert wall["approx"] and wall["range"] == [-700, -220] and wall["how"] == "range" and wall["year"] == -700
    assert M.decide([None, None])["how"] == "none"


def test_the_events_own_item_fixes_a_sign_and_breaks_a_tie_an_objects_item_only_breaks_a_tie():
    pax = M.decide([27, -27, 27], {"dates": [{"year": -27, "span": 0}], "whole": True})
    assert pax["year"] == -27 and pax["how"] == "wikidata"
    off = M.decide([1500, 1500], {"dates": [{"year": 1450, "span": 0}], "whole": True})
    assert off["year"] == 1450 and off["how"] == "wikidata"    # no copy inside the item's date: the item decides
    obj = M.decide([1440, 1440, 1450], {"dates": [{"year": 1450, "span": 0}], "whole": False})
    assert obj["year"] == 1440 and obj["how"] == "majority"    # the object's date does not overrule a majority
    tie = M.decide([1440, 1450], {"dates": [{"year": 1450, "span": 0}], "whole": False})
    assert tie["year"] == 1450 and tie["how"] == "wikidata"


def test_near_titles_join_a_phase_word_or_far_years_keep_two():
    rows = [row(1, "Invention of Cuneiform", -3500, actors=["Sumerians"]),
            row(2, "Invention of Cuneiform Script", -3200, actors=["Sumerians", "Scribes"]),
            row(3, "Founding of Rome", -753, actors=["Romulus"]), row(4, "Fall of Rome", 476, actors=["Odoacer"]),
            row(5, "Battle of Lepanto", 1571), row(6, "Battle of Lepanto", 1571)]
    cs = M.clusters(rows)
    titles = sorted(tuple(c["titles"]) for c in cs)
    assert ("Invention of Cuneiform", "Invention of Cuneiform Script") in titles
    assert ("Founding of Rome",) in titles and ("Fall of Rome",) in titles and ("Battle of Lepanto",) in titles
    assert M.near([row(1, "Fall of Rome", 476)], [row(2, "Fall of Rome Begins", 1200)]) == (False, "years")
    apart = M.clusters(rows[:2], split=[("Invention of Cuneiform", "Invention of Cuneiform Script")])
    assert len(apart) == 2


def test_a_later_phase_keeps_two_and_an_items_join_respects_the_readers_split():
    # Cowork's read (2026-12-04): "completes", "succeeds", "intensifies" name a later phase (stemmed as the rule reads)
    for later in ("Haitian Revolution Completes", "Cuban Revolution Succeeds", "Vietnam War Intensifies"):
        start = later.rsplit(" ", 1)[0]
        assert M.near([row(1, start, 1791)], [row(2, later, 1791)]) == (False, "phase word " +
                                                                         sorted(M.core(later) - M.core(start))[0])
    a = {"rows": [row(1, "Haitian Revolution", 1791)], "titles": ["Haitian Revolution"], "why": []}
    b = {"rows": [row(2, "Haitian Revolution Completes", 1791)], "titles": ["Haitian Revolution Completes"], "why": []}
    item = {"qid": "Q1", "whole": True}
    assert len(M.join_by_item([dict(a), dict(b)], [item, item])[0]) == 1      # the item alone joins them
    kept, _ = M.join_by_item([dict(a), dict(b)], [item, item], split=[("Haitian Revolution",
                                                                          "Haitian Revolution Completes")])
    assert len(kept) == 2


def test_tradition_and_disputed_events_are_flagged():
    assert M.tradition(["Rome was founded, according to tradition, by Romulus."], ["Founding of Rome"])
    assert "disputed" in M.tradition([""], ["The Exodus"])
    assert M.tradition(["Harold died at Hastings."], ["Battle of Hastings"]) is None


def test_a_record_reads_the_end_for_a_fall_year_zero_is_approx_and_an_end_before_the_start_is_dropped():
    fall = {"rows": [row(1, "Fall of Constantinople", 330, 1453), row(2, "Fall of Constantinople", 330, 1453)],
            "titles": ["Fall of Constantinople"], "why": []}
    rec, ch = B.record(0, fall, None, set())
    assert rec["start"] == 1453 and ch["at_end"] and "impact" not in rec and "categories" not in rec
    zero = {"rows": [row(1, "Birth of X", 0), row(2, "Birth of X", 0)], "titles": ["Birth of X"], "why": []}
    rz, chz = B.record(1, zero, None, set())
    assert rz["start"] == 1 and rz["approx"] and chz["year_zero"]
    back = {"rows": [row(1, "Reign of Y", 900, 800)], "titles": ["Reign of Y"], "why": []}
    rb, _ = B.record(2, back, None, set())
    assert rb["end"] is None


def test_the_change_list_names_every_merged_decided_or_flagged_event():
    c = {"rows": [row(1, "Invention of Cuneiform", -3500), row(2, "Invention of Cuneiform Script", -3200)],
         "titles": ["Invention of Cuneiform", "Invention of Cuneiform Script"], "why": ["near title"]}
    _, ch = B.record(0, c, None, set())
    assert {"merged", "start range", "approx"} <= set(B.changed(ch))
    plain = {"rows": [row(1, "Battle of Lepanto", 1571)], "titles": ["Battle of Lepanto"], "why": []}
    _, chp = B.record(1, plain, None, set())
    assert B.changed(chp) == []
    rome = {"rows": [row(1, "Founding of Rome", -753, text="according to tradition")], "titles": ["Founding of Rome"],
            "why": []}
    rr, chr_ = B.record(2, rome, None, set())
    assert rr["tradition"] and "tradition" in B.changed(chr_)


def test_a_start_outside_its_own_items_dates_is_counted_a_stated_range_is_not():
    m = {"whole": True, "starts": [{"year": -27, "span": 0}]}
    rec = {"wikidata": "Q1", "start": 27, "range": None}
    assert B.contradicted(rec, m) and not B.contradicted(dict(rec, start=-27), m)
    assert not B.contradicted(dict(rec, range=[-27, 27]), m) and not B.contradicted(rec, dict(m, whole=False))
