"""Order 0109: the era probe's scoring frame -- the era's ids after the prefix (none when the tokenizer moves the
split), the floor (the most common era's share), the summary."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import era_probe_0109 as P  # noqa: E402


def test_tails_and_a_moved_split():
    enc = lambda s: [ord(c) for c in s]                       # one id a character: the split never moves
    p, t = P.tails(enc, "X · reality:")
    assert p == enc("X · reality:") and t["Modern"] == enc("Modern")
    joined = lambda s: [hash(s)] if s.endswith(P.ERAS) else enc(s)    # a tokenizer that joins: the split moves
    assert all(v is None for v in P.tails(joined, "X · reality:")[1].values())


def test_floor_and_summary():
    rows = [{"era": "Modern", "pick": "Modern"}, {"era": "Modern", "pick": "Modern"},
            {"era": "Modern", "pick": "EarlyModern"}, {"era": "MiddleAges", "pick": "Modern"}]
    s = P.summary(rows)
    assert s["accuracy"] == 0.5 and s["floor"] == 0.75 and s["by_era"]["Modern"] == {"n": 3, "right": 2}
