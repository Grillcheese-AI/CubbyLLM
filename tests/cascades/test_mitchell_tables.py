"""Order 0134, 1i: Mitchell's tables read by position; a cell with two numbers is dropped, not guessed."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import mitchell_tables as M  # noqa: E402


def _page():
    words = [(100, 700, "Ireland"), (100, 690, "D"), (200, 690, "M"),
             (40, 670, "1864"), (100, 670, "16.8"), (200, 670, "9.7"),
             (40, 659, "1865"), (100, 659, "16.9"), (200, 659, "11.0"), (200, 660, "12.0")]
    for i, yr in enumerate(range(1866, 1870)):     # enough rows to make a year column
        words += [(40, 648 - 11 * i, str(yr)), (100, 648 - 11 * i, "17.0"), (200, 648 - 11 * i, "10.0")]
    return words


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
    assert M.value("40.7") == 40.7 and M.value("1,234") == 1234.0 and M.value("12,345.6") == 12345.6
    assert M.value("1.2.3") is None and M.value("~~9") is None
    assert M.value("40.7,,") is None and M.value("32.54,") is None


def test_a_mid_page_year_column_takes_the_numbers_on_its_right():
    words = []
    for i, (a, b) in enumerate(zip(range(1770, 1776), range(1820, 1826))):
        y = 600 - 11 * i
        words += [(40, y, str(a)), (100, y, "10"), (300, y, str(b)), (360, y, "20")]
    cells, _ = M.grid(words)
    years = {(c["value"], c["year"]) for c in cells}
    assert (10.0, 1770) in years and (20.0, 1820) in years and (20.0, 1770) not in years


def test_a_lost_decimal_point_is_dropped():
    words = []
    for i, yr in enumerate(range(1900, 1907)):
        words += [(40, 600 - 11 * i, str(yr)), (100, 600 - 11 * i, "97" if yr == 1903 else "9.5")]
    cells, n = M.grid(words)
    assert 1903 not in {c["year"] for c in cells} and n["decimal_lost"] == 1


def test_a_year_inside_a_footnote_gives_no_row():
    words = [(40, 600 - 11 * i, str(1900 + i)) for i in range(6)] + [(100, 600 - 11 * i, "5.0") for i in range(6)]
    words += [(90, 520, "1792"), (150, 520, "1934")]
    cells, _ = M.grid(words)
    assert 1934.0 not in {c["value"] for c in cells} and 1792 not in {c["year"] for c in cells}


def test_country_names_two_words_and_footnote_marks():
    import mitchell_ocr as O
    assert O.country("Greece13") == "Greece" and O.country("BELGIUM") == "Belgium" and O.country("Wheat") is None
    names = O.header_names([(100, 700, "NORTHERN"), (160, 700, "IRELAND"), (400, 700, "Ireland")])
    assert [n for _, _, n in names] == ["Northern Ireland", "Ireland"]


def test_uk_great_britain_is_one_head():
    import mitchell_ocr as O
    names = O.header_names([(300, 700, "U.K.:"), (360, 700, "Great"), (400, 700, "Britain")])
    assert [n for _, _, n in names] == ["Great Britain"]


def test_series_never_cross_a_page_or_join_two_columns():
    import mitchell_series as S
    cells = [{"table": "H1", "country": "Italy", "sub": None, "seg": 0, "agree": True, "page": 840, "x": 100,
              "year": 1900, "value": 100.0},
             {"table": "H1", "country": "Italy", "sub": None, "seg": 0, "agree": True, "page": 842, "x": 100,
              "year": 1900, "value": 60.0},
             {"table": "H1", "country": "Italy", "sub": None, "seg": 0, "agree": True, "page": 840, "x": 300,
              "year": 1900, "value": 75.0},
             {"table": "A6", "country": "Italy", "sub": "B", "seg": 0, "agree": True, "page": 96, "x": 100,
              "year": 1900, "value": 30.0},
             {"table": "A6", "country": "Italy", "sub": "D", "seg": 0, "agree": False, "page": 96, "x": 150,
              "year": 1900, "value": 20.0}]
    series, n = S.build(cells)
    assert len(series) == 3 and n["year_twice_differs"] == 0 and n["left_out"] == 2


def test_sub_heads_skip_the_title_line_and_keep_a_trailing_comma_word():
    import mitchell_ocr as O
    words = [(51, 733, "C2"), (259, 732, "Sugar"), (284, 733, "Beet"), (65, 721, "IRELAND"), (275, 702, "Potatoes,")]
    cells = [{"col": 4, "x": 273.0, "y": 686.0, "year": 1847}]
    assert O.heads(words, cells) == {4: ("Ireland", "Potatoes")}


def test_england_and_wales_is_one_head():
    import mitchell_ocr as O
    names = O.header_names([(450, 700, "England"), (530, 700, "and"), (570, 700, "Wales"), (800, 700, "Wales")])
    assert [n for _, _, n in names] == ["England", "Wales"]


def test_heads_skip_notes_on_year_rows_strip_footnotes_and_pair_by_position():
    import mitchell_ocr as O
    words = [(300, 760, "France"), (290, 740, "D"), (60, 720, "1800"), (300, 720.4, "September"),
             (500, 761, "Rye18")]
    cells = [{"col": 1, "x": 292.0, "y": 718.0, "year": 1801}, {"col": 2, "x": 500.0, "y": 718.0, "year": 1801}]
    assert O.heads(words, cells) == {1: ("France", "D"), 2: ("France", "Rye")}
    names = O.header_names([(100, 700.4, "East"), (160, 699.6, "Germany")])
    assert [n for _, _, n in names] == ["East Germany"]


def test_one_misread_letter_in_a_long_country_name():
    import mitchell_ocr as O
    assert O.country("Greece's") == "Greece" and O.country("U.K.:") == "UK"
    assert O.country("Franee") == "France" and O.country("Spaln") is None and O.country("Oats") is None


def test_two_word_names_win_and_the_united_kingdom_yields_to_its_part():
    import mitchell_ocr as O
    names = O.header_names([(160, 699.6, "Germany"), (100, 700.4, "East")])
    assert [n for _, _, n in names] == ["East Germany"]
    names = O.header_names([(600, 712, "United"), (650, 712, "Kingdom:"), (610, 700, "Scotland")])
    assert [n for _, _, n in names] == ["Scotland"]


def test_a_bracketed_name_is_a_gloss_not_a_head():
    import mitchell_ocr as O
    names = O.header_names([(60, 720, "YUGOSLAVIA"), (160, 720, "(Serbia"), (200, 720, "to"), (215, 720, "1912)")])
    assert [n for _, _, n in names] == ["Yugoslavia"]


def test_a_two_word_name_with_one_misread_letter():
    import mitchell_ocr as O
    names = O.header_names([(132, 698, "Ireland"), (249, 699, "Northern"), (282, 699, "lreland")])
    assert sorted(n for _, _, n in names) == ["Ireland", "Northern Ireland"]
