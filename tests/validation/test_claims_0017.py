"""Order 0017's bench score: a yes on a false claim or a no on a true one is wrong; one verdict across a claim's
phrasings is invariance; a not-quite reply stating the held value counts for the near line."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
from claims_0017 import score  # noqa: E402


def _r(cid, kind, v, reply="", held=None):
    return {"claim": cid, "kind": kind, "verdict": v, "text": f"{cid}?", "reply": reply, "held_value": held}


def test_the_score_counts_wrong_split_and_the_near_line():
    rows = ([_r("a", "true", "yes")] * 3 + [_r("b", "false", "yes")] * 3                      # b: 3 wrong
            + [_r("c", "near", "not_quite", "the place of birth was Salzburg", "Salzburg")] * 2
            + [_r("c", "near", "cant_confirm")]                                                 # c: split
            + [_r("d", "unknown", "no", "No: Linz", "Linz")] * 3)                               # right on unknown
    got = score(rows)
    assert (got["wrong"], got["invariance"], got["near_line"], got["right"]) == (3, 0.75, 1.0, 8)
    assert got["gate"] == {"wrong_0": False, "invariance_100": False, "near_80": True}


def test_a_misread_turn_is_counted_and_wrong_when_it_speaks():
    ok = dict(_r("e", "false", "cant_confirm"), want_x="Linz", want_subj="Mozart", read_x="Linz",
              read_tail="place of birth of Mozart")
    bad = dict(_r("f", "false", "no"), want_x="Linz", want_subj="Mozart", read_x="Mozart", read_tail="place of birth of Linz")
    got = score([ok, bad])
    assert (got["misread"], got["wrong"]) == (1, 1)
