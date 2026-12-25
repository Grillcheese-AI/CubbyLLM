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
          "hilarion", "alfeyev", "john smith", "john wolfe jr", "mattie do", "will or", "ronald does", "napoleon",
          "victor hugo", "paris", "london", "victor hugo.", "marie curie", "ann lee sr."}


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


@pytest.mark.parametrize("q", ["What did Victor Hugo write?", "Where is Victor Hugo buried?", "Quand Victor Hugo est-il né ?",
                               "Is Paris bigger than London?", "Was John Smith the father of Napoleon?"])
def test_a_plain_lowercase_word_after_the_name_ends_the_reach_placed_as_before_this_order(on, monkeypatch, q):
    from cubbyllm.reasoning import place_span
    got, stopped = names(q), P.LAST.get("stopped")
    monkeypatch.setattr(place_span, "_after", lambda *a: None)          # rule 2 away: as before this order
    assert stopped is None and got == names(q) and got


@pytest.mark.parametrize("q, left", [
    ("What was the place of birth of John Smith, the Younger?", "Younger"),      # a joint a capitalised word follows
    ("Quel était le lieu de naissance de John Smith, le Jeune ?", "Jeune"),
])
def test_a_joint_before_a_capitalised_word_does_not_end_the_reach(on, q, left):
    assert names(q) == [] and P.LAST["stopped"] == ["John Smith", left]


@pytest.mark.parametrize("q, left", [
    ("Where was john smith 1802 born?", "1802"),          # a number
    ("Where was john smith, j. born?", "j"),             # an initial, whatever its case
    ("Where was john smith, napoleon born?", "napoleon"),  # a second placed span
    ("Where was john smith born?", None),                 # a plain lowercase word
    ("Where was john smith the father born?", None),      # a joint a lowercase word follows
])
def test_the_token_after_a_span_is_read_by_its_shape(q, left):
    from cubbyllm.reasoning.place_span import _after
    s = q.index("john smith")
    span, other = ("john smith", s, s + 10), [("napoleon", q.find("napoleon"), q.find("napoleon") + 8)]
    assert _after(q, P._toks(q), span, [span] + (other if "napoleon" in q else [])) == left


@pytest.mark.parametrize("q, got", [
    ("Tell me about Marie Curie. Where was she born?", ["Marie Curie"]),   # the sentence's end ends the reach
    ("Tell me about Paris! Where is London?", ["Paris", "London"]),
    ("Tell me about Victor Hugo.", ["Victor Hugo"]),          # "Victor Hugo." is another item's label: the period
    ("Tell me about Victor Hugo. Where was he born?", ["Victor Hugo"]),   # is the sentence's where the name is a label
    ("Where was Victor Hugo. born?", ["Victor Hugo."]),       # (a period no sentence ends at is the label's)
    ("Tell me about Ann Lee Sr.", ["Ann Lee Sr."]),           # the name without it is no label: the label's
])
def test_a_sentence_s_end_after_the_name(on, q, got):
    assert names(q) == got and P.LAST.get("stopped") is None


def test_an_initial_s_period_is_no_sentence_s_end():
    from cubbyllm.reasoning.place_span import _after
    q = "Where was John Q. Madeupname born?"
    span = ("John Q", 10, 16)
    assert _after(q, P._toks(q), span, [span]) == "Madeupname"
    assert _after("Where was John Smith. Madeupname born?", P._toks("Where was John Smith. Madeupname born?"),
                  ("John Smith", 10, 20), []) is None                       # the sentence's end
