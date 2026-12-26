"""Order 0134, step 1k: the new records' rules and parsers, on made-up data (no source is read here)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import history_1k_records as K  # noqa: E402


def test_cold_and_late_are_mirrors_over_the_hundred_years_before():
    base = {y: (1.0 if y % 2 else -1.0) for y in range(1000, 1020)}
    cold = K.extremes({**base, 1020: -2.5}, -1)
    late = K.extremes({**base, 1020: 2.5}, +1)
    assert 1020 in cold[0] and 1020 in late[0]
    assert 1020 not in K.extremes({**base, 1020: 2.5}, -1)[0] and 1020 not in K.extremes({**base, 1020: -2.5}, +1)[0]
    assert min(cold[1]) == 1010          # 10 values before are needed


def test_the_grape_file_is_read_on_its_21_character_pitch(tmp_path):
    head = "Year" + " " * 14 + "Als" + " " * 18 + "Auv"
    row1 = "1400" + " " * 13 + "  20" + " " * 17 + "  31"
    row2 = "1401" + " " * 13 + "    " + " " * 17 + "  -4"
    p = tmp_path / "older_1i" / "europe_hist"
    p.mkdir(parents=True)
    (p / "europe2012ghd.txt").write_text("DATA:\n" + "\n".join([head, row1, row2]) + "\n", encoding="latin-1")
    g = K.ghd(tmp_path)
    assert g == {"GHD Als": {1400: 20.0}, "GHD Auv": {1400: 31.0, 1401: -4.0}}


def test_rows_naming_clark_or_mitchell_are_not_new():
    assert K.NOT_NEW.search("(Gregory Clark) (Long March of History-England)")
    assert K.NOT_NEW.search("(B. R. Mitchell) (Abstract of British Historical Statistics)")
    assert not K.NOT_NEW.search("(Earl J. Hamilton) (American Treasure and the Price Revolution in Spain)")
