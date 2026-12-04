"""0095's addendum: the BLiMP sample is a fixed number a phenomenon, seeded, the items' order kept."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import exp_0095_b2 as E  # noqa: E402


def test_sample_per_phenomenon():
    items = [{"id": f"{a}/{i}", "area": a} for a in ("x", "y") for i in range(50)] + [{"id": "z/0", "area": "z"}]
    got = E.sample(items, 10)
    assert [sum(it["area"] == a for it in got) for a in "xyz"] == [10, 10, 1]
    assert got == [it for it in items if it in got] and E.sample(list(items), 10) == got


def test_level_is_overlapping_intervals():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
    import exp_0095_reference as R
    b = {"ci95": [0.79, 0.81]}
    assert R.side(b, {"ci95": [0.80, 0.82]}) == "level"
    assert R.side(b, {"ci95": [0.70, 0.78]}) == "above" and R.side(b, {"ci95": [0.82, 0.84]}) == "below"
    assert "at least" in R.verdict("pythia410m_step4000", {"b2": "level", "blimp": "above"})
    assert "not more token-efficient" in R.verdict("pythia410m_step4000", {"b2": "above", "blimp": "below"})
    assert "40 times less" in R.verdict("pythia410m_step143000", {"b2": "level", "blimp": "level"})
