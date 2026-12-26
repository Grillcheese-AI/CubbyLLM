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


def test_a_relation_of_the_form_so_is_its_objects_property_and_the_same_rows_are_kept():
    """0b: "Hagerstown is the location of Clark Wissler" (LOCATION_OF, form so) is a fact about Clark Wissler."""
    st = Store({"Clark Wissler": ["Q1"], "Hagerstown": ["Q9"]}, {"Q1": [{"pid": 276, "value": {"entity": "Q2"}}]})
    props = {"P276": {"label": {"en": "location"}, "datatype": "wikibase-item"}}
    from cubbyllm.worlds.wikikg import decamel
    out = C.census([("Hagerstown", "LOCATION_OF", "ClarkWissler")], {"LOCATION_OF": "P276"}, props, st, decamel)
    assert out["properties"]["P276"]["same"] == 1
    assert [(r["subject"], r["wiki"], r["outcome"]) for r in out["rows"]] == [("Clark Wissler", ["Hagerstown"], "same")]


def test_a_datatype_the_census_does_not_compare_spends_no_lookup():
    class Never(Store):
        def items(self, text):
            raise AssertionError("looked up")
    props = {"P1107": {"label": {"en": "proportion"}, "datatype": "quantity"}}
    from cubbyllm.worlds.wikikg import decamel
    out = C.census([("A", "SHARE", "0.5"), ("B", "SHARE", "0.2")], {"SHARE": "P1107"}, props, Never({}, {}), decamel, limit=1)
    assert out["properties"]["P1107"]["not compared (datatype)"] == 2 and out["rows"] == []


class Places(Store):
    """Indianapolis in Marion County in Indiana in the US; a Springfield in Missouri; Illinois a place too."""
    N = {"Q6346": ["Indianapolis"], "Q1": ["Marion County"], "Q1415": ["Indiana", "IN"], "Q30": ["United States", "US"],
         "Q2": ["Springfield"], "Q1581": ["Missouri"], "Q1204": ["Illinois"]}

    def __init__(self):
        super().__init__({"illinois": ["Q1204"], "indiana": ["Q1415"]},          # folded, as the index
                         {"Q6346": [{"pid": 131, "value": {"entity": "Q1"}}], "Q1": [{"pid": 131, "value": {"entity": "Q1415"}}],
                          "Q1415": [{"pid": 17, "value": {"entity": "Q30"}}], "Q2": [{"pid": 131, "value": {"entity": "Q1581"}}],
                          "Q1581": [{"pid": 17, "value": {"entity": "Q30"}}], "Q1204": [{"pid": 17, "value": {"entity": "Q30"}}]})

    def names(self, qid):
        return self.N.get(qid, [])


def test_more_words_are_the_same_place_only_when_they_are_its_containers():
    st, indy, spring = Places(), [{"id": "Q6346", "names": ["Indianapolis"]}], [{"id": "Q2", "names": ["Springfield"]}]
    assert C.settle(st, "Indianapolis Indiana US", indy) == "same"             # its P131 chain and P17
    assert C.settle(st, "Indianapolis Marion County Indiana", indy) == "same"
    assert C.settle(st, "Springfield Illinois", spring) == "differ"           # another place, by the store
    assert C.settle(st, "Springfield Missouri", spring) == "same"
    assert C.settle(st, "Indianapolis Speedway", indy) == "more words"        # the store confirms nothing
    assert C.settle(st, "Indianapolis", indy) == "same"
    assert C.contained("indiana us", ["Indiana", "US"]) and not C.contained("indiana usa", ["Indiana", "US"])
    assert not C.contained("", ["Indiana"])


def test_the_constraints_a_property_carries():
    st = Store({}, {"P19": [{"pid": 2302, "value": {"entity": "Q52060874"}}, {"pid": 2302, "value": {"entity": "Q21502838"}}],
                    "P1": [{"pid": 2302, "value": {"entity": "Q19474404"}}, {"pid": 2302, "value": {"entity": "Q52060874"}}]})
    assert C.constraints(st, "P19") == ["single best value"]
    assert C.constraints(st, "P1") == ["single best value", "single value"] and C.constraints(st, "P27") == []


def test_exact_keeps_exact_and_folded_hits():
    class Raw:
        def ask(self, req):
            return {"hits": [{"id": "Q1", "how": "exact"}, {"id": "Q2", "how": "folded"}, {"id": "Q3", "how": "prefix"}]}
    assert C.Exact(Raw()).items("x") == {"Q1", "Q2"}
