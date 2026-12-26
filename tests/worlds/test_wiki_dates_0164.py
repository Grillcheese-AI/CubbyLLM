"""Order 0164 (CB_WIKI_DATES): a time relation holds a date, or its triple is not loaded. Made cases (item 3 and
Cowork's item 0b): a date kept, a place under a date relation rejected with its reason, a partial date kept at its
precision, a three-digit year, a BC year and "18 December 1860" kept; the date-like forms no reader reads rejected; the
form "so" read on its subject; a world with no other source for the subject finds nothing; off, the world as before;
the rejected log; and the world cache: a store built without the rule is not reused with it."""
from __future__ import annotations

import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from cubbyllm.reasoning.planner import parse_question
from cubbyllm.worlds import hygiene, wiki_dates, wikikg

PROPS = {
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"en": ["birth date"]}, "datatype": "time"},
    "P570": {"label": {"en": "date of death"}, "aliases": {"en": ["death date"]}, "datatype": "time"},
    "P585": {"label": {"en": "point in time"}, "aliases": {"en": ["date"]}, "datatype": "time"},
    "P19": {"label": {"en": "place of birth"}, "aliases": {"en": ["birthplace"]}, "datatype": "wikibase-item"},
}
KEPT = [("GirardDesargues", "BORN_ON", "1591-02-21"), ("AnnaYear", "BORN_ON", "1591"), ("BoMonth", "BORN_ON", "1936-07"),
        ("Charlemagne", "DIED_ON", "814-01-28"), ("JuliusCaesarJr", "BORN_ON", "-0045"), ("Aristotle", "DIED_ON", "322 BC"),
        ("SaidPerson", "BORN_ON", "18 December 1860"), ("1945-05-08", "DATE_OF", "VEDay"),
        ("CandyBarr", "BORN_IN", "EdnaTexas")]
REJECTED = [("CandyBarr", "BORN_ON", "EdnaTexas"), ("KimKu", "DIED_ON", "AhnDoohee"), ("SesshuToyo", "BORN_ON", "c. 1420"),
            ("HenryBessemer", "BORN_ON", "Date18130119"), ("Puccini", "DIED_ON", "1924-06-08/1924-06-09"),
            ("Berlin", "DATE_OF", "SomeEvent")]


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setattr(wiki_dates, "_PROPS", PROPS)
    monkeypatch.setattr(hygiene, "same_place_pairs", lambda path=None: set())


def test_the_time_relations_are_those_placed_on_a_time_property(table):
    got = wiki_dates.time_relations({"BORN_ON", "DIED_ON", "BORN_IN", "DATE_OF", "SPOUSE_OF"})
    assert got == {"BORN_ON": "P569", "DIED_ON": "P570", "DATE_OF": "P585"}
    assert wiki_dates.time_relations({"BORN_ON"}, {}) == {}            # no table on disk: nothing is a time relation


def test_a_date_is_kept_at_its_precision_and_a_place_is_rejected_with_its_reason(table):
    kept, rejected = wiki_dates.split(KEPT + REJECTED)
    assert kept == KEPT
    assert [(x["subject"], x["relation"], x["object"]) for x in rejected] == REJECTED
    barr = rejected[0]
    assert barr["pid"] == "P569" and barr["value"] == "EdnaTexas" and "does not parse as a date" in barr["reason"]
    assert rejected[-1]["value"] == "Berlin"                           # the form "so": the value is the subject


def test_off_the_world_is_as_before(table, monkeypatch):
    for v in (None, "0"):
        if v is None:
            monkeypatch.delenv("CB_WIKI_DATES", raising=False)
        else:
            monkeypatch.setenv("CB_WIKI_DATES", v)
        w = wikikg.wiki_world(triples=KEPT + REJECTED)
        assert "Edna Texas is the birth date of Candy Barr" in w.texts
        assert "dropped_not_a_date" not in w.hygiene and not hasattr(w, "rejected")


def test_on_the_rejected_are_not_loaded_and_the_kept_read_as_before(table, monkeypatch):
    monkeypatch.setenv("CB_WIKI_DATES", "1")
    w = wikikg.wiki_world(triples=KEPT + REJECTED)
    monkeypatch.delenv("CB_WIKI_DATES")
    before = wikikg.wiki_world(triples=KEPT)
    assert w.texts == before.texts and w.hygiene["dropped_not_a_date"] == len(REJECTED) == len(w.rejected)
    for fact in ("1591 is the birth date of Anna Year", "1936-07 is the birth date of Bo Month",
                 "814-01-28 is the death date of Charlemagne", "322 BC is the death date of Aristotle",
                 "18 December 1860 is the birth date of Said Person", "Edna Texas is the birthplace of Candy Barr"):
        assert fact in w.texts, fact


def test_a_subject_with_no_other_world_finds_no_date(table, monkeypatch):
    plan = parse_question("What is the birth date of Candy Barr?")
    monkeypatch.delenv("CB_WIKI_DATES", raising=False)
    assert [t.obj for _, t in wikikg.wiki_world(triples=KEPT + REJECTED).lookup(plan, 0, None)] == ["Edna Texas"]
    monkeypatch.setenv("CB_WIKI_DATES", "1")
    assert wikikg.wiki_world(triples=KEPT + REJECTED).lookup(plan, 0, None) == []


def test_a_named_file_holds_the_rejected_log(table, monkeypatch, tmp_path):
    log = tmp_path / "rejected.jsonl"
    monkeypatch.setenv("CB_WIKI_DATES", str(log))
    wikikg.wiki_world(triples=KEPT + REJECTED)
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    assert [r["value"] for r in rows] == ["EdnaTexas", "AhnDoohee", "c. 1420", "Date18130119", "1924-06-08/1924-06-09", "Berlin"]


def write(path, rows):
    pq.write_table(pa.table({"subject": [r[0] for r in rows], "relation": [r[1] for r in rows],
                             "object": [r[2] for r in rows]}), path)


def test_a_cached_store_built_without_the_rule_is_not_reused_with_it(table, monkeypatch, tmp_path):
    src = tmp_path / "t.parquet"; write(src, KEPT + REJECTED)
    monkeypatch.setenv("CB_WORLD_CACHE", "1")
    monkeypatch.delenv("CB_WIKI_DATES", raising=False)
    without = wikikg.wiki_world(str(src))
    assert len(list(tmp_path.glob("_world_wiki_*.pkl"))) == 1
    monkeypatch.setenv("CB_WIKI_DATES", "1")
    with_rule = wikikg.wiki_world(str(src))
    assert len(list(tmp_path.glob("_world_wiki_*.pkl"))) == 2
    assert "Edna Texas is the birth date of Candy Barr" in without.texts
    assert "Edna Texas is the birth date of Candy Barr" not in with_rule.texts and len(with_rule.rejected) == len(REJECTED)
    back = wikikg.wiki_world(str(src))                                  # read back, its rejected kept with it
    assert back.texts == with_rule.texts and back.rejected == with_rule.rejected
    assert len(list(tmp_path.glob("_world_wiki_*.pkl"))) == 2


def test_the_mending_is_in_the_cache_key(table, monkeypatch, tmp_path):
    from cubbyllm.worlds import world_cache
    seen = {}
    real = world_cache.cached

    def spy(folder, name, sources, code, build, extra="", log=None):
        seen.update(code=code, extra=extra)
        return real(folder, name, sources, code, build, extra, log)
    src = tmp_path / "t.parquet"; write(src, KEPT)
    monkeypatch.setenv("CB_WORLD_CACHE", "1")
    monkeypatch.setattr(world_cache, "cached", spy)
    monkeypatch.delenv("CB_WIKI_DATES", raising=False)
    wikikg.wiki_world(str(src))
    assert hygiene.__file__ in seen["code"] and wiki_dates.__file__ not in seen["code"] and seen["extra"] == "inverse=True"
    monkeypatch.setenv("CB_WIKI_DATES", "1")
    wikikg.wiki_world(str(src))
    assert wiki_dates.__file__ in seen["code"] and seen["extra"].endswith("dates=on")
