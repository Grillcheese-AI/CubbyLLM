"""Order 0158 (under CB_PLACE_SUBJECT=1): nothing is left after the placed name (rule 2), a label is matched with its own
end (rule 3), and a placed name's words are not the question's grammar (3b). The two names 0157's read cut, the
store's labels ending in an abbreviation or a bracketed part, and the made ", Jr." of the set's eighth class, against
a small fake store."""
import pytest

from cubbyllm.reasoning import place_subject as P
from cubbyllm.reasoning.question_forms import tense_of
from cubbyllm.reasoning.slots import NameIndex, extract

LABELS = {"sir hereward wake, 13th bt.", "sir hereward wake", "bt", "jan lauwryn krafft (i)", "jan lauwryn krafft",
          "william p. greene, jr.", "william p. greene", "tommy sale (rugby league)", "tommy sale", "hilarion (alfeyev)",
          "hilarion", "alfeyev", "john smith", "john wolfe jr", "mattie do", "will or", "ronald does", "napoleon"}


class Rel:
    WORDS = {"date of birth", "place of birth", "date de naissance", "lieu de naissance", "lieu de décès", "born", "i"}

    def relations(self, text):
        return ["x"] if " ".join(text.lower().split()) in self.WORDS else []


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    monkeypatch.setattr(P, "_REL", Rel())


def labels(text):
    return " ".join(text.lower().split()) in LABELS


def names(q, store=labels):
    ix = NameIndex([])
    ix.labels = store
    return [s.text for s in extract(q, ix).spans if s.kind == "E"]


def without(*gone):
    return lambda text: labels(text) and " ".join(text.lower().split()) not in gone


def test_0157s_two_names_are_placed_whole_where_the_store_holds_them(on):
    assert names("Quel était le lieu de décès de Sir Hereward Wake, 13th Bt. ?") == ["Sir Hereward Wake, 13th Bt."]
    assert names("What was the place of birth of Jan Lauwryn Krafft (I)?") == ["Jan Lauwryn Krafft (I)"]


def test_0157s_two_names_are_stopped_where_the_store_lacks_the_whole_never_placed_in_part(on):
    assert names("Quel était le lieu de décès de Sir Hereward Wake, 13th Bt. ?",
                 without("sir hereward wake, 13th bt.")) == []
    assert P.LAST["how"].endswith("+stopped") and P.LAST["stopped"] == ["Sir Hereward Wake", "13th"]
    assert names("What was the place of birth of Jan Lauwryn Krafft (I)?", without("jan lauwryn krafft (i)")) == []
    assert P.LAST["stopped"] == ["Jan Lauwryn Krafft", "(I)"]       # read first, whatever the mask reads in "i"


@pytest.mark.parametrize("q, left", [
    ("What was the place of birth of John Smith 3rd?", "3rd"),             # a number or ordinal
    ("What was the place of birth of John Smith, Esq.?", "Esq"),           # an abbreviation
    ("What was the place of birth of John Smith (senior)?", "(senior)"),   # a bracketed part
    ("What was the place of birth of John Smith, Jr.?", "Jr"),             # the made name: the son isn't in the store
    ("What was the place of birth of John Smith, Napoleon?", "Napoleon"),  # a second placed span
])
def test_a_token_after_the_placed_span_stops_it(on, q, left):
    assert names(q) == []
    assert P.LAST["stopped"][1] == left


def test_a_capitalised_run_is_kept_whole_as_0153_kept_it(on):
    """The run is the name, even where the store lacks it: placed whole, so nothing is left, and it names no item."""
    assert names("What was the place of birth of John Smith Esq.?") == ["John Smith Esq"]


def test_the_end_part_is_read_as_the_label_s_own(on):
    assert names("What was the date of birth of William P. Greene, Jr.?") == ["William P. Greene, Jr."]
    assert names("Quel était le lieu de naissance de Tommy Sale (rugby league) ?") == ["Tommy Sale (rugby league)"]
    assert names("What was the place of birth of Hilarion (Alfeyev)?") == ["Hilarion (Alfeyev)"]   # one span, not two


def test_a_period_alone_after_the_span_is_no_token(on):
    assert names("What was the place of birth of John Wolfe Jr.?") == ["John Wolfe Jr"]


def test_a_name_with_nothing_after_it_is_placed_as_before(on):
    assert names("What was the place of birth of John Smith?") == ["John Smith"]
    assert names("Where was John Smith born?") == ["John Smith"]              # the relation word ends the reach
    assert names("What was the date of birth of Napoleon in 1769?") == ["Napoleon"]   # a frame word does


def test_a_placed_name_s_words_are_not_the_question_s_tense(on, monkeypatch):
    monkeypatch.delenv("CB_STATEMENT_TIME", raising=False)
    for q, before, now in [("Quel était le lieu de naissance de Mattie Do ?", "present", None),
                           ("Quelle était la date de naissance de Ronald Does ?", "present", None),
                           ("What was the date of birth of Will Or?", "future", "past")]:
        assert names(q) and tense_of(q) == now
        monkeypatch.setenv("CB_PLACE_SUBJECT", "0")
        assert tense_of(q) == before                        # off: as asked
        monkeypatch.setenv("CB_PLACE_SUBJECT", "1")


def test_the_tense_is_read_as_asked_where_the_host_placed_nothing_on_this_question(on):
    names("What was the date of birth of John Smith?")
    assert tense_of("Quel était le lieu de naissance de Mattie Do ?") == "present"    # another question's placement
