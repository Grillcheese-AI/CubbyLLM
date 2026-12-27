"""Found on the way in order 0170: a bracketed template placeholder said to the person ("[date],"); a citation mark or
a reply with brackets around a number is not one."""
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation")]
import placeholder_0170 as X  # noqa: E402


def test_a_placeholder_is_a_bracketed_word():
    for said in ("[date],", "Hello [your name]!", "Il est né le [date de naissance]."):
        assert X.PLACEHOLDER.search(said), said
    for said in ("See [1].", "Stoyan Predev", "I don't know that one.", "[ ]"):
        assert not X.PLACEHOLDER.search(said), said
