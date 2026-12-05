"""Order 0100, step 0: the tokens each run drew by source, a window's lines counted by language, and the run's share
as the drawn-weighted mean of its sources' shares."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT))

from validation import exp_0100_french_share as F  # noqa: E402


class Lid:
    class f:  # noqa: N801  (fastText's low-level object, as the script calls it)
        @staticmethod
        def predict(s, k, threshold, errors):
            if "zzz" in s:
                return [(0.2, "__label__en")]
            return [(0.9, "__label__fr" if "bonjour" in s else "__label__de" if "hallo" in s else "__label__en")]


def test_the_runs_draw_their_logged_tokens():
    for name, total in (("run1", 2.766e9), ("run2", 4.800e9)):
        got = sum(F.drawn(F.RUNS[name]).values())
        assert abs(got - total) / total < 0.001
    w = F.drawn(F.RUNS["run1"])
    assert w["unified"] > w["fineweb_edu"] > w["books"] and w["pretrain_ext"] == 0


def test_lines_are_counted_by_language():
    got = F.label_lines("bonjour le monde\n\nhello there\nhallo welt\nzzz", Lid, lambda s: s.split())
    assert got == {"en": 2, "fr": 3, "other": 2, "unsure": 1}


def test_the_run_share_weights_sources_by_their_draw():
    per = {"a": {"en": 1.0, "fr": 0.0, "other": 0.0, "unsure": 0.0},
           "b": {"en": 0.0, "fr": 1.0, "other": 0.0, "unsure": 0.0}}
    assert F.run_share(per, {"a": 3.0, "b": 1.0})["fr"] == 0.25
    wins = {"a": [{"en": 10, "fr": 0, "other": 0, "unsure": 0}] * 5, "b": [{"en": 0, "fr": 10, "other": 0, "unsure": 0}] * 5}
    lo, hi = F.boot(wins, {"a": 3.0, "b": 1.0}, draws=50)["fr"]
    assert lo == hi == 0.25
