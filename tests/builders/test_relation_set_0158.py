"""Order 0158's ninth class: a label's end as the builder reads it (`counts_0158.end_kind`), and the 5 a language and
relation of each kind."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

from counts_0158 import end_kind  # noqa: E402
import relation_set_0158 as B  # noqa: E402


def test_a_label_s_end_is_read_as_the_ninth_class_reads_it():
    assert end_kind("John Wolfe Jr.") == "an abbreviation with a period"
    assert end_kind("William P. Greene, Jr.") == "an abbreviation with a period"
    assert end_kind("Tommy Sale (rugby league)") == "a bracketed part"
    assert end_kind("Jan Lauwryn Krafft (I)") == "a bracketed part"
    assert end_kind("Leo Linbeck III") == "a number or ordinal"
    assert end_kind("John Smith") is None and end_kind("Madonna") is None
    assert end_kind("J. Smith") is None                     # an initial in front is not the label's end


def test_each_kind_takes_5_a_language_and_relation():
    from collections import Counter
    assert Counter(B._slot(j) for j in range(20)) == {("en", 19): 5, ("fr", 19): 5, ("en", 569): 5, ("fr", 569): 5}
    assert Counter(B._slot(j) for j in range(20, 30)) == {("en", 19): 3, ("fr", 19): 3, ("en", 569): 2, ("fr", 569): 2}


def test_the_tenth_class_asks_with_the_verb_after_the_name():
    assert B.TENTH_ASK["en"].format(s="Ann Lee") == "Where was Ann Lee born?"
    assert B.TENTH_ASK["fr"].format(s="Ann Lee") == "Où Ann Lee est-il né ?"


def test_the_french_template_follows_the_item_s_sex():
    class St:
        def __init__(self, *vals):
            self.vals = vals

        def truthy(self, qid, pid):
            return [{"value": {"entity": v}} for v in self.vals] if pid == 21 else []
    assert B.sex(St("Q6581097"), "Q1") == "fr" and B.sex(St("Q6581072"), "Q1") == "fr_f"
    assert B.sex(St(), "Q1") is None and B.sex(St("Q48270"), "Q1") is None                 # neither: passed over
    assert B.sex(St("Q6581097", "Q6581072"), "Q1") is None
    assert B.TENTH_ASK["fr_f"].format(s="Ann Lee") == "Où Ann Lee est-elle née ?"
