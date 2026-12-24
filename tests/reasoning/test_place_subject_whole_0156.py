"""Order 0156 (under CB_PLACE_SUBJECT=1): a name is tried whole before any word of it is read as a frame word or an
initial (rule 6), and a name word left beside a placed span stops the placement (rule 7). The three names 0154's read
cut, and the made names of the set's eighth class, against a small fake store."""
import pytest

from cubbyllm.reasoning import place_subject as P
from cubbyllm.reasoning.slots import NameIndex, extract

# the store: the whole names, and the pieces today's trim used to place ("J. Cole" is another person)
LABELS = {"bradford how", "bradford", "a. j. cole iii", "alice hirose", "doug mattis", "ii", "j. cole", "a. lee bentley, iii", "lee bentley", "charles i",
          "charles", "ercole procaccini", "ercole procaccini le jeune", "napoleon", "corsica", "ham", "of belgium",
          "belgium", "gouvernement de côte d'ivoire", "côte d'ivoire", "ernest iii", 'herman "roscoe" ernest iii'}


class Rel:
    WORDS = {"date of birth", "place of birth", "born", "date de naissance", "lieu de naissance", "lieu de décès",
             "jeune", "i", "capital", "capitale", "chef", "gouvernement", "province"}   # the table holds "chef" and
    # "gouvernement" apart, and reads "province" as a relation ("located in the administrative territorial entity")                                 # "i" and "jeune": the mask reads a name's last word as one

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
    assert names("What was the date of birth of Q. Bradford How?", world=["bradford", "how"]) == []
    assert P.LAST["how"].endswith("+stopped") and P.LAST["stopped"] == ["Bradford How", "Q"]
    assert names("Quel était le lieu de naissance de Darvin Ham ?") == ["Darvin Ham"]   # a run kept whole: no cut


def test_a_name_the_store_lacks_is_kept_whole_as_0153_kept_it(on):
    """An ordinal behind a one-item label (the set's eighth class): the run is whole, no store label, so it names no
    item and is refused downstream; neither "Bradford How" nor "Bradford" is placed."""
    assert names("What was the date of birth of Bradford How II?", world=["bradford", "how"]) == ["Bradford How II"]


def test_a_frame_word_that_starts_the_question_is_no_name_word(on):
    assert names("Was Napoleon born in Corsica?") == ["Napoleon", "Corsica"]


def test_a_longer_placement_is_never_replaced_by_a_shorter_label(on):
    """Rule 6 lengthens 0153's placement, never replaces it: the widened "province de Buenos Aires" holds a shorter
    label, the city."""
    global LABELS
    old, LABELS = LABELS, LABELS | {"province de buenos aires", "buenos aires"}
    try:
        assert names("What is the capital of province de Buenos Aires?") == ["province de Buenos Aires"]
    finally:
        LABELS = old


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


def test_a_span_never_starts_with_a_joint_nor_holds_the_relation_before_the_subject(on):
    """0150's and 0152's sets on the real store: "of Belgium" and "gouvernement de Côte d'Ivoire" are labels."""
    assert names("What is the capital of Belgium?") == ["Belgium"]
    assert names("what is the capital of belgium?") == ["belgium"]
    assert names("Qui est le chef du gouvernement de Côte d'Ivoire ?") == ["Côte d'Ivoire"]


def test_a_nicknames_quotes_are_read_through(on):
    """0153's s_ordinal_30: "Ernest III" (another person) is never placed for Herman "Roscoe" Ernest III."""
    assert names('What was the date of birth of Herman "Roscoe" Ernest III?') == ['Herman "Roscoe" Ernest III']


def test_a_question_typed_without_capitals_still_stops_a_made_name(on):
    """The eighth class in lower case (Cowork, 17:36): an initial counts whatever its case, and two placed spans with
    only a space between are one name the store lacks ("doug mattis" and "ii"). Nothing is placed for either."""
    assert names("quel était le lieu de naissance de n. alice hirose ?") == []
    assert P.LAST["stopped"] == ["alice hirose", "n"]
    assert names("quelle était la date de naissance de doug mattis ii ?") == []
    assert P.LAST["stopped"] == ["doug mattis", "ii"]
    assert names("what was the date of birth of bradford how?") == ["bradford how"]      # one span: placed
