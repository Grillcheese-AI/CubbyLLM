"""Order 0190's word-overlap baseline, fixed before any set is written (Cowork, 2027-01-02 06:46: "a fixed scorer
written before the sets (which overlap, which threshold)"). Made cases only."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT)]
X = pytest.importorskip("overlap_0190")

A = "The airline suspended all flights to Madeupia on Monday after the airport closed."
B = "Officials in Otherland opened a new bridge."


def test_the_threshold_and_the_fold_are_fixed():
    assert X.THRESHOLD == 0.6
    assert X.words("L'aéroport de Madeupia, fermé !") == ["aeroport", "madeupia", "ferme"]   # folded, stop words out


@pytest.mark.parametrize("claim,want,snip", [
    ("The airline suspended flights to Madeupia", "seen", 0),              # every content word in snippet 0
    ("The airline has not suspended flights to Madeupia", "contradicted", 0),   # the same words, a negation on one side
    ("Officials opened a bridge in Otherland", "seen", 1),                 # the other snippet is the one named
    ("The army entered Madeupia", "unknown", None),                        # under the threshold: names no snippet
    ("", "unknown", None),
])
def test_the_three_way_judgment_by_overlap(claim, want, snip):
    assert X.judge(claim, [A, B]) == {"label": want, "snippet": snip, "overlap": pytest.approx(X.judge(claim, [A, B])["overlap"])}


def test_a_negation_on_both_sides_is_seen():
    s = "The airline has not suspended flights to Madeupia."
    assert X.judge("The airline did not suspend flights to Madeupia", [s])["label"] == "seen"


def test_french_negation_and_accents():
    s = "La compagnie a suspendu ses vols vers Madeupia."
    assert X.judge("La compagnie a suspendu les vols vers Madeupia", [s])["label"] == "seen"
    assert X.judge("La compagnie n'a pas suspendu ses vols vers Madeupia", [s])["label"] == "contradicted"


def test_a_tie_names_the_first_snippet_and_the_overlap_is_the_claims_recall():
    got = X.judge("flights Madeupia", [A, A])
    assert got["snippet"] == 0 and got["overlap"] == 1.0
    assert X.judge("flights Madeupia army navy", [A])["overlap"] == 0.5


def test_the_lists_and_the_threshold_are_frozen():
    """A change to a list or the threshold after the sets exist is a new baseline: this hash says it changed."""
    import hashlib
    s = "|".join(sorted(X.STOP)) + "#" + "|".join(sorted(X.NEG)) + "#" + str(X.THRESHOLD)
    assert hashlib.sha256(s.encode()).hexdigest()[:16] == "cea6bff351c6f327"
