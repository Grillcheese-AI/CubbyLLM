"""Order 0163's census rules on made cases: dates at the store's precision, item names with more words, a subject's
worst outcome, shared names and missing values."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import census_0163 as C  # noqa: E402


def test_dates_at_the_store_s_precision():
    day, year = [{"date": (1848, 3, 10)}], [{"date": (1848, None, None)}]
    assert C.compare("1848-03-10", day) == "same"
    assert C.compare("1848-03-11", day) == "differ"
    assert C.compare("1848", day) == "coarser"            # the wiki world gives fewer parts, and they agree
    assert C.compare("1849", day) == "differ"
    assert C.compare("1848-07-01", year) == "same"        # the store says the year only
    assert C.compare("c. 1848", day) == "differ"
    assert C.compare("1848-03-10", [{"date": (1847, 3, 10)}, {"date": (1848, 3, 10)}]) == "same"   # any store value


def test_said_dates_read_back():
    assert C.said_date("16 April 1635") == (1635, 4, 16)
    assert C.said_date("April 1635") == (1635, 4, None)
    assert C.said_date("86 BC") == (-86, None, None)
    assert C.said_date("Spring 1635") is None


def test_item_names_same_more_words_differ():
    hag = [{"names": ["Hagerstown", "Hagerstown, Indiana"]}]
    assert C.compare("Hagerstown Indiana", hag) == "same"           # an alias, punctuation aside
    assert C.compare("Hagerstown Indiana US", hag) == "more words"
    assert C.compare("Cambridge City Indiana", hag) == "differ"
    assert C.compare("Hagerstownville", hag) == "differ"            # a word, not a prefix of letters
    assert C.compare("anything", []) == "not compared"


def test_a_subject_s_worst_outcome():
    assert C.worst(["same", "coarser"]) == "coarser"
    assert C.worst(["same", "more words", "differ"]) == "differ"


class Store:
    def __init__(self, names, statements):
        self._n, self._s = names, statements

    def items(self, text):
        return set(self._n.get(text, ()))

    def truthy(self, qid, pid):
        return [s for s in self._s.get(qid, []) if s["pid"] == pid]

    def names(self, qid):
        return {"Q2": ["Hagerstown"], "Q3": ["Cambridge City"]}.get(qid, [])

    def entity(self, qid):
        return {}


def test_the_census_counts_one_item_shared_names_and_none():
    st = Store({"Clark Wissler": ["Q1"], "Jo Smith": ["Q4", "Q5"], "Nobody Known": []},
               {"Q1": [{"pid": 19, "value": {"entity": "Q2"}}], "Q4": [{"pid": 19, "value": {"entity": "Q3"}}],
                "Q5": [{"pid": 19, "value": {"entity": "Q2"}}]})
    props = {"P19": {"label": {"en": "place of birth"}, "datatype": "wikibase-item"}}
    triples = [("ClarkWissler", "BORN_IN", "CambridgeCityIndiana"), ("JoSmith", "BORN_IN", "Hagerstown"),
               ("NobodyKnown", "BORN_IN", "Paris"), ("ClarkWissler", "UNMAPPED", "X")]
    from cubbyllm.worlds.wikikg import decamel
    out = C.census(triples, {"BORN_IN": "P19"}, props, st, decamel)
    p = out["properties"]["P19"]
    assert p["subjects"] == 3 and p["both hold one item's value"] == 1 and p["differ"] == 1
    assert p["shared name"] == 1 and p["the store holds no value under the name"] == 1
    assert out["rows"] == [{"pid": "P19", "subject": "Clark Wissler", "qid": "Q1", "relations": ["BORN_IN"],
                            "wiki": ["Cambridge City Indiana"], "store": [["Hagerstown"]], "outcome": "differ"}]
