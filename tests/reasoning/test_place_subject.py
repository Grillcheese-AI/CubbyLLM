"""Order 0153 (CB_PLACE_SUBJECT=1): the subject is the whole name; a word of it is never offered alone."""
import pytest

from cubbyllm.reasoning import place_subject as P
from cubbyllm.reasoning.slots import NameIndex, extract

WORLD = ["walker", "elder", "joseph", "date of birth", "place", "bosnia", "herzegovina"]   # the worlds' common words
LABELS = {"george herbert walker iii", "paul juvenell the elder", "bosnia and herzegovina", "ava roth", "walker",
          "elder", "joseph", "birth", "place of birth", "date of birth", "pieter brueghel le jeune", "pieter brueghel",
          "capital of france", "france", "japan"}


class Rel:
    """A property table: what it reads as a relation (labels, aliases, inflections)."""
    WORDS = {"date of birth", "place of birth", "born", "capital", "currency", "jeune", "lieu de naissance"}

    def relations(self, text):
        return ["x"] if " ".join(text.lower().split()) in self.WORDS else []


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    monkeypatch.setattr(P, "_REL", Rel())


def names(q, labels=None):
    ix = NameIndex(WORLD)
    ix.labels = labels
    return [s.text for s in extract(q, ix).spans if s.kind == "E"]


def store(seen=None):
    def labels(text):
        if seen is not None:
            seen.append(text)
        return " ".join(text.lower().split()) in LABELS
    return labels


def test_off_the_index_word_still_wins(monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    assert names("What was the place of birth of George Herbert Walker III?") == ["place", "Walker"]


def test_on_the_capitalised_name_is_kept_whole_with_or_without_the_store(on):
    for labels in (None, store()):
        assert names("What was the place of birth of George Herbert Walker III?", labels) == ["George Herbert Walker III"]
        assert names("What was the date of birth of Paul Juvenell the Elder?", labels) == ["Paul Juvenell the Elder"]


def test_two_runs_are_one_name_when_the_store_has_the_span(on):
    assert names("What is the capital of Bosnia and Herzegovina?", store()) == ["Bosnia and Herzegovina"]
    assert names("What is the capital of Bosnia and Herzegovina?") == ["Bosnia", "Herzegovina"]   # no store: as read


def test_lowercase_scan_masks_the_relations_words(on):
    assert names("what is the date of birth of ava roth", store()) == ["ava roth"]        # "birth" never looked up
    assert names("where was george herbert walker iii born?", store()) == ["george herbert walker iii"]
    assert names("what is the capital of france and the currency of japan", store()) == ["france", "japan"]


def test_a_name_running_into_a_relation_read_at_the_end(on):
    assert names("quel était le lieu de naissance de pieter brueghel le jeune ?", store()) == ["pieter brueghel le jeune"]


def test_no_store_and_no_run_offers_the_index_minus_relations(on):
    assert names("who is joseph?") == ["joseph"]
    assert names("what was the date of birth of joseph") == ["joseph"]                      # "date of birth" dropped


def test_the_scan_stops_at_the_cap(on):
    seen = []
    q = "what was the " + " ".join(f"word{i}" for i in range(12)) + " of nobody"
    names(q, lambda t: seen.append(t) or False)
    assert len(seen) == P.CAP and P.LAST["capped"] and P.LAST["how"] == "scan+index"


def test_a_run_widens_left_over_a_lowercase_label(on):
    LABELS.update({"république de venise", "union d'afrique du sud"})
    Rel.WORDS.add("monnaie")
    assert names("Quelle est la monnaie de république de Venise ?", store()) == ["république de Venise"]
    assert names("Quelle est la langue officielle de union d'Afrique du Sud ?", store()) == ["union d'Afrique du Sud"]
    assert names("Quelle est la monnaie de république de Venise ?") == ["Venise"]            # no store: the run as read
