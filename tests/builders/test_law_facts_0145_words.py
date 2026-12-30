"""Order 0145 (Cowork, 2026-12-23, 12:46): a plain material word gets the lowest sourced value, naming it."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import law_facts_0145 as L  # noqa: E402


def test_wood_gets_its_lowest_species_and_condition():
    wood = {"bending:wood:white_oak:green": [5.7e7, "WH, green"], "bending:wood:white_oak:12pct": [1.05e8, "WH"],
            "bending:wood:balsam_poplar:green": [2.7e7, "WH, green"]}
    v, src, extra = L.wood_word(wood)["bending:wood"]
    assert v == 2.7e7 and extra["grade"] == "balsam poplar, green" and extra["basis"].startswith("modulus of rupture")


def test_a_metal_word_gets_its_familys_lowest_yield_and_never_over_an_unchecked_table():
    floors = {"steel": {"Fty": {"ksi": 26.0, "table": "2.7.1.0(b)", "page": "2-223", "name": "AISI 301",
                                "unread_below": []}},
              "aluminium": {"Fty": {"ksi": 9.5, "table": "3.5.1.0(b1)", "page": "3-220", "name": "5052",
                                    "unread_below": ["3.6.2.0(b2)"]}}}
    out = L.metal_words({"floors": floors})
    assert abs(out["strength:steel"][0] - 26 * 6_894_757.293168) < 1e-3
    assert out["strength:steel"][2] == {"grade": "AISI 301", "basis": "tensile yield (Fty)"}
    assert "strength:aluminium" not in out and "strength:copper" not in out
