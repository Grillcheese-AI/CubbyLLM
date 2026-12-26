"""Order 0145: the MIL-HDBK-5J reader, on made-up table text (no source is read here)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import metal_strengths_0145 as M  # noqa: E402

PAGE = """MIL-HDBK-5J
31 January 2003

Table 2.2.1.0(b). Design Mechanical and Physical Properties of AISI 1025 Carbon Steel
Basis . . . . . .    S    S
Mechanical Properties:
 Ftu, ksi:
   L . . . . . . .   55   60
   LT . . . . . .    57   61
 Fty, ksi:
   L . . . . . . .   36   40
 Fcy, ksi:
   L . . . . . . .   20   22
                                    2-8
"""


def test_the_lowest_ftu_and_fty_of_a_table_and_its_folio():
    r = M.tables(PAGE)[0]
    assert (r["table"], r["page"], r["family"], r["Ftu"], r["Fty"]) == ("2.2.1.0(b)", "2-8", "steel", 55.0, 36.0)
    f = M.facts(M.merge([M.tables(PAGE)]))
    assert abs(f["fty:steel:2.2.1.0(b)"][0] - 36 * 6_894_757.293168) < 1e-3
    assert "p. 2-8" in f["fty:steel:2.2.1.0(b)"][1]


def test_the_header_date_and_glued_digits_never_become_a_strength():
    glued = PAGE.replace("   L . . . . . . .   55   60", "   L . . . . . 31 January 200357 6062")
    r = M.tables(glued)[0]
    assert r["Ftu"] == 57.0 and r["glued"] == ["6062"] and M.unread(r)


def test_dumps_that_disagree_give_no_value_and_a_floor_names_what_it_missed():
    a, b = M.tables(PAGE), M.tables(PAGE.replace("57   61", "57   61\n   ST . . . .   50"))
    m = M.merge([a, b])[0]
    assert "Ftu" not in m and m["Fty"] == 36.0 and m["differ"] == ["Ftu"]
    assert M.floors(M.merge([a, b]))["steel"]["Fty"]["ksi"] == 36.0


def test_a_copper_alloy_never_stands_for_copper():
    assert M.family("7.3.2.0(c)") == "copper_alloy" and "copper" not in M.COMMON
    assert M.family("3.9.4.0(b)") == "aluminium" and M.family("2.7.1.0(b)") == "steel"


def test_the_name_is_the_title_only():
    assert M.tables(PAGE)[0]["name"] == "AISI 1025 Carbon Steel"
