"""Order 0156 (under CB_PLACE_SUBJECT=1): a name is tried whole before any word of it is read as a frame word or an
initial (rule 6), and a name word left beside a placed span stops the placement (rule 7). The three names 0154's read
cut, and the made names of the set's eighth class, against a small fake store."""
import pytest

from cubbyllm.reasoning import place_subject as P
from cubbyllm.reasoning.slots import NameIndex, extract

# the store: the whole names, and the pieces today's trim used to place ("J. Cole" is another person)
LABELS = {"bradford how", "bradford", "a. j. cole iii", "j. cole", "a. lee bentley, iii", "lee bentley", "charles i",
          "charles", "ercole procaccini", "ercole procaccini le jeune", "napoleon", "corsica", "ham"}


class Rel:
    WORDS = {"date of birth", "place of birth", "born", "date de naissance", "lieu de naissance", "lieu de décès",
             "jeune", "i"}                                 # "i" and "jeune": the mask reads a name's last word as one

    def relations(self, text):
        return ["x"] if " ".join(text.lower().split()) in self.WORDS else []


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    monkeypatch.setattr(P, "_REL", Rel())


def labels(text):
    return " ".join(text.lower().split()) in LABELS


def names(q, world=()):
    ix = NameIndex(list(world))
    ix.labels = labels
    return [s.text for s in extract(q, ix).spans if s.kind == "E"]


def test_the_three_cut_names_are_placed_whole(on):
    assert names("What was the date of birth of Bradford How?") == ["Bradford How"]
    assert names("Quelle était la date de naissance de A. J. Cole III ?") == ["A. J. Cole III"]
    assert names("Quel était le lieu de naissance de A. Lee Bentley, III ?") == ["A. Lee Bentley, III"]


def test_a_question_typed_without_capitals_tries_the_span_that_ends_it(on):
    assert names("what was the date of birth of bradford how?") == ["bradford how"]


def test_a_name_word_beside_the_placed_span_stops_it_and_the_index_is_not_offered(on):
    for q in ("What was the date of birth of Q. Bradford How?", "What was the date of birth of Bradford How II?"):
        assert names(q, world=["bradford", "how"]) == []
        assert P.LAST["how"].endswith("+stopped")
    assert names("Quel était le lieu de naissance de Darvin Ham ?") == ["Darvin Ham"]   # a run kept whole: no cut


def test_a_frame_word_that_starts_the_question_is_no_name_word(on):
    assert names("Was Napoleon born in Corsica?") == ["Napoleon", "Corsica"]


def test_only_the_questions_own_relation_bars_a_span(on):
    """The mask reads "I" and "Jeune" as relations at the end; the whole name is still tried, so the father
    ("Ercole Procaccini") and "Charles" are never placed for the son and the king."""
    assert names("What was the place of birth of Charles I?") == ["Charles I"]
    assert names("Quel était le lieu de décès de Ercole Procaccini le Jeune ?") == ["Ercole Procaccini le Jeune"]


def test_without_the_store_the_cut_run_is_stopped_not_placed(on):
    """No store: no whole name is looked up, and 0153's trim leaves "Bradford" beside "How": rule 7 stops it."""
    ix = NameIndex([])
    assert [s.text for s in extract("What was the date of birth of Bradford How?", ix).spans if s.kind == "E"] == []
    assert P.LAST["stopped"] == ["Bradford", "How"]
