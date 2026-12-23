"""Order 0134, 1i: Mitchell's tables read by position; a cell with two numbers is dropped, not guessed."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import mitchell_tables as M  # noqa: E402


def _page():
    return [(100, 700, "Ireland"), (100, 690, "D"), (200, 690, "M"),
            (40, 670, "1864"), (100, 670, "16.8"), (200, 670, "9.7"),
            (40, 659, "1865"), (100, 659, "16.9"), (200, 659, "11.0"), (200, 660, "12.0")]


def test_cells_land_on_their_year_and_column():
    cells, n = M.grid(_page())
    got = {(c["year"], c["col"]): c["value"] for c in cells}
    assert got[(1864, 0)] == 16.8 and got[(1864, 1)] == 9.7 and got[(1865, 0)] == 16.9
    assert "Ireland" in cells[0]["head"] or any("Ireland" in c["head"] for c in cells)


def test_two_numbers_in_one_cell_are_dropped():
    cells, n = M.grid(_page())
    assert (1865, 1) not in {(c["year"], c["col"]) for c in cells}
    assert n["conflict"] == 2


def test_value_rejects_ocr_noise():
    assert M.value("40.716") == 40.716 and M.value("1,234") == 1234.0
    assert M.value("1.2.3") is None and M.value("~~9") is None
