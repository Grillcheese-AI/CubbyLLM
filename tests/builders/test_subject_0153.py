"""Order 0153: the scorer's two faults, pinned on planted cases (no store, no model)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import subject_0153_score as S  # noqa: E402
from cubbyllm.reasoning import place_subject as P  # noqa: E402


def test_a_word_of_the_name_is_an_inner_word_and_the_whole_name_is_not():
    assert S.inner_word("walker", "George Herbert Walker III")
    assert S.inner_word("george herbert", "George Herbert Walker III")
    assert not S.inner_word("George Herbert Walker III", "George Herbert Walker III")
    assert not S.inner_word("southgate", "George Herbert Walker III") and not S.inner_word(None, "x")


def test_a_relations_wording_seeded_is_counted(monkeypatch):
    class Rel:
        def relations(self, t):
            return ["date of birth"] if t.lower() == "date of birth" else []
    monkeypatch.setattr(P, "_REL", Rel())
    assert S.relation_seed("date of birth") and not S.relation_seed("Ava Roth") and not S.relation_seed(None)
