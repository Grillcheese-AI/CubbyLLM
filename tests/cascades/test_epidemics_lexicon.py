"""Order 0134, 1h beside: the place table places whole, case-sensitive words; two regions place nothing."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import epidemics_lexicon_0134 as L  # noqa: E402

LEX = [("Mexico", "Mexico", "New"), ("Turkey", "Anatolia-Caucasus", ""), ("France", "Western Europe", ""),
       ("Spain", "Southern Europe", "")]


def test_whole_words_case_and_new_block():
    assert L.place("plague in France", LEX)[0] == "Western Europe"
    assert L.place("plague in New Mexico", LEX)[0] is None
    assert L.place("a turkey dinner", LEX)[0] is None
    assert L.place("Frances wrote", LEX)[0] is None


def test_two_regions_place_nothing():
    region, names = L.place("from Spain to France", LEX)
    assert region is None and set(names) == {"Spain", "France"}


def test_events_year_must_be_in_text_and_dedup():
    recs = [{"source_text": "The plague struck France in 1348.", "earliest_date_year": 1348,
             "entities": '{"GPE": ["France"], "LOC": []}'},
            {"source_text": "The plague struck France.", "earliest_date_year": 1348,
             "entities": '{"GPE": ["France"], "LOC": []}'},
            {"source_text": "Cholera reached Spain in the year 1855 by sea.", "earliest_date_year": 1855,
             "entities": '{"GPE": ["Spain"], "LOC": []}'}]
    seen = [L.norm("Cholera reached Spain in the year 1855 by sea.")]
    out, why = L.events(recs, LEX, seen)
    assert out == [(1348, "Western Europe", ["France"])]
    assert why["year_not_in_text"] == 1 and why["already_counted"] == 1


def test_chrystal_rows_expand_years(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("chapter,year_from,year_to,place,seshat_region,status,basis\n"
                 "1,1500,1502,x,Mexico,kept,b\n2,,,,,dropped,b\n", encoding="utf-8")
    assert L.chrystal(p) == [(1500, "Mexico"), (1501, "Mexico"), (1502, "Mexico")]
