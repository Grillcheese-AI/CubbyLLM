"""Order 0134, step 1i: the kinds Cowork added (drought, England's burials and prices before 1750), and B3's code."""
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import history_1i_older as O  # noqa: E402
import mitchell_ocr  # noqa: E402


def test_drought_thresholds_are_palmers_moderate_and_severe():
    ev = O.drought_events({1: -1.99, 2: -2.0, 3: -3.0, 4: 0.5})
    assert ev == {1: (False, False), 2: (True, False), 3: (True, True), 4: (False, False)}


def test_a_cell_is_in_a_box_by_its_centre():
    b = {"lat_s": 50.0, "lat_n": 52.0, "lon_w": 0.0, "lon_e": 2.0}
    assert O._inside(b, 50.0, 2.0) and not O._inside(b, 52.25, 1.0) and not O._inside(b, 51.0, -0.25)


def _zip(tmp_path, rows):
    p = tmp_path / "b.zip"
    head = "ID|county|parish|urbangroup|interpol|year|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|all|notes\n"
    body = "".join(f"{i}|C|{par}||0|{y}|" + "|" * 12 + f"{n}|\n" for i, (par, y, n) in enumerate(rows))
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("621burialcounts.txt", head + body)
    return p


def test_burial_panel_needs_each_parish_in_all_eleven_years_and_the_floor(tmp_path, monkeypatch):
    rows = [(f"p{k}", y, 10) for k in range(O.FLOOR) for y in range(1600, 1611)]
    rows += [("gap", y, 1000) for y in range(1600, 1611) if y != 1605]     # misses a year: never in the panel
    rows += [("new", 1610, 5000)]                                          # appears only in t: not in it either
    monkeypatch.setattr(O, "BURIALS", "b.zip")
    _zip(tmp_path, rows)
    pan = O.burial_panels(tmp_path)
    assert list(pan) == [1610]
    total, base, size = pan[1610]
    assert size == O.FLOOR and total == 10.0 * O.FLOOR and base == [10.0 * O.FLOOR] * 10
    assert O.burial_cover(tmp_path) == {1610}


def test_burial_panel_below_the_floor_stays_empty(tmp_path, monkeypatch):
    rows = [(f"p{k}", y, 10) for k in range(O.FLOOR - 1) for y in range(1600, 1611)]
    monkeypatch.setattr(O, "BURIALS", "b.zip")
    _zip(tmp_path, rows)
    assert O.burial_panels(tmp_path) == {} and O.burial_cover(tmp_path) == set()


def test_burials_stop_at_1750(tmp_path, monkeypatch):
    rows = [(f"p{k}", y, 10) for k in range(O.FLOOR) for y in range(1735, 1752)]
    monkeypatch.setattr(O, "BURIALS", "b.zip")
    _zip(tmp_path, rows)
    assert max(O.burial_panels(tmp_path)) == 1749


def test_spike_rules():
    assert O.burial_spike(131.0, [100.0, 110.0] * 5) and not O.burial_spike(115.0, [100.0, 110.0] * 5)  # 105 + 2 x 5.27
    s = {y: 100.0 for y in range(1600, 1610)}
    assert O.price_spike({**s, 1610: 126.0}, 1610) is True and O.price_spike({**s, 1610: 125.0}, 1610) is False
    assert O.price_spike({1605: 1.0, 1610: 9.0}, 1610) is None        # fewer than 6 years before


def test_a_bold_b3_read_as_83_is_section_bs_code():
    words = [(500, 760, "167"), (60, 740, "83"), (100, 740, "Industrial"), (60, 700, "1890")]
    assert mitchell_ocr.stamp(words) == ("B3", 167)
    assert mitchell_ocr.stamp([(500, 760, "88"), (60, 740, "A6")])[0] == "A6"
