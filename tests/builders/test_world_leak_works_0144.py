"""Order 0144, item 5 (Cowork, 2026-12-26 03:43: better title and author matching first): a catalog title is looked
up in its forms, the first part, then without a volume or "Complete", then without a leading article; an item
matches only when its author (P50, else P170) carries a catalog author's surname; every hit is tried, not the first
eight; a work's characters come from P1441 and from the work's own P674, the second counted apart."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import world_leak_works_0144 as W  # noqa: E402


class Store:
    def __init__(self, names, claims, labels, who=None, aliases=None):
        self.names, self.claims, self.lab, self.who, self.asked = names, claims, labels, who or {}, []
        self.aliases = aliases or {}

    def get(self, q):
        return {"names": [(lg, 0, t) for (i, lg), t in self.lab.items() if i == q and t]
                + [("en", 1, t) for t in self.aliases.get(q, [])]}

    def ask(self, r):
        self.asked.append(r)
        if r["op"] == "name":
            return {"hits": [[q] for q in self.names.get(r["text"], [])]}
        return {"hits": [[c] for c in self.who.get(r["value"], [])]}

    def items(self, q, pid):
        return self.claims.get((q, pid), [])

    def labels(self, ids, lang):
        return {i: self.lab.get((i, lang)) for i in ids}


def test_title_forms_keep_the_first_part_first_and_cut_only_a_numbered_volume():
    assert W.titles("Pride and Prejudice") == ["Pride and Prejudice"]
    assert W.titles("Moby Dick; Or, The Whale") == ["Moby Dick"]
    assert W.titles("The Adventures of Tom Sawyer, Complete")[2:] == ["The Adventures of Tom Sawyer",
                                                                      "Adventures of Tom Sawyer"]
    assert "Le Comte de Monte-Cristo" in W.titles("Le Comte de Monte-Cristo, Tome I")
    assert W.titles("The Jungle Book") == ["The Jungle Book", "Jungle Book"]       # "Book" alone is the title's


def test_a_work_matches_on_its_author_through_any_form_and_any_hit():
    films = [f"Q{i}" for i in range(1, 11)]                          # ten earlier hits with no author
    st = Store({"The Adventures of Tom Sawyer": films + ["Q99"]},
               {("Q99", 50): ["Q7"]}, {("Q7", "fr"): "Mark Twain"})
    w = {"title": "The Adventures of Tom Sawyer, Complete", "authors": "Twain, Mark, 1835-1910"}
    assert W.match(st, w) == "Q99"                                    # the 11th hit, its author's French label
    st = Store({"Ivanhoe": ["Q5"]}, {("Q5", 170): ["Q8"]}, {("Q8", "en"): "Walter Scott"})
    assert W.match(st, {"title": "Ivanhoe: A Romance", "authors": "Scott, Walter, Sir"}) == "Q5"    # P170
    assert W.match(st, {"title": "Ivanhoe", "authors": "Dumas, Alexandre"}) is None                 # not its author


def test_a_work_s_characters_are_p1441_then_its_own_p674():
    st = Store({}, {("Q99", 674): ["Q2", "Q3"]}, {}, who={"Q99": ["Q1", "Q2"]})
    chars, only = W.characters(st, "Q99")
    assert chars == ["Q1", "Q2", "Q3"] and only == {"Q3"}


def test_gaps_fall_in_bands_and_the_window_never_passes_1000(tmp_path):
    assert [W.band(g) for g in (None, 0, 500, 501, 750, 1000, 1001)] == [
        "a_name_absent", "within_500", "within_500", "within_750", "within_750", "within_1000", "farther"]
    import pytest
    with pytest.raises(SystemExit):
        W.candidates(str(tmp_path / "c.jsonl"), window=3000)


# The one pass of 04:37 (Cowork): made cases written before it was applied to the catalog.

def test_the_part_before_a_comma_is_the_last_form():
    assert W.titles("Frankenstein, or the Modern Prometheus") == ["Frankenstein, or the Modern Prometheus",
                                                                  "Frankenstein"]
    assert W.titles("Frankenstein, or the Modern Prometheus", comma=False) == ["Frankenstein, or the Modern Prometheus"]
    assert W.titles("The Adventures of Tom Sawyer, Complete")[-1] == "Adventures of Tom Sawyer"   # nothing new


def test_a_translation_s_item_leads_to_its_work():
    st = Store({"The Three Musketeers": ["Q50"]}, {("Q50", 629): ["Q51"], ("Q51", 50): ["Q7"]},
               {("Q7", "en"): "Alexandre Dumas"})
    why = __import__("collections").Counter()
    assert W.match(st, {"title": "The Three Musketeers", "authors": "Dumas, Alexandre, 1802-1870"}, why) == "Q51"
    assert why["translation"] == 1
    st.claims[("Q50", 50)] = ["Q7"]                                   # the edition names its author too: still the work
    assert W.match(st, {"title": "The Three Musketeers", "authors": "Dumas, Alexandre"}) == "Q51"


def test_an_author_s_other_label_counts_only_after_the_rest():
    claims = {("Q60", 50): ["Q8"], ("Q61", 50): ["Q9"]}
    labels = {("Q8", "en"): "Fyodor Dostoevsky", ("Q9", "en"): "Somebody Dostoyevsky"}
    st = Store({"Crime and Punishment": ["Q60", "Q61"]}, claims, labels, aliases={"Q8": ["Fyodor Dostoyevsky"]})
    w = {"title": "Crime and Punishment", "authors": "Dostoyevsky, Fyodor, 1821-1881"}
    assert W.match(st, w) == "Q61"                     # an earlier rule's hit wins, though Q60 comes first
    del st.claims[("Q61", 50)]
    why = __import__("collections").Counter()
    assert W.match(st, w, why) == "Q60" and why["author_alias"] == 1
    st.aliases.clear()
    assert W.match(st, w) is None


def test_an_old_match_does_not_move():
    st = Store({"Emma, a Novel": ["Q70"], "Emma": ["Q71"]}, {("Q70", 50): ["Q7"], ("Q71", 50): ["Q7"]},
               {("Q7", "en"): "Jane Austen"})
    assert W.match(st, {"title": "Emma, a Novel", "authors": "Austen, Jane"}) == "Q70"
