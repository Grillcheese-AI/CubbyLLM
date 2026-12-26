"""Order 0163's items 2b and 2c on made cases: nested places either way, side by side, the store's name then
another place, unresolved; the subject in doubt on another identifying property."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import census_places_0163 as P  # noqa: E402

N = {"Q1": ["Hagerstown"], "Q2": ["Cambridge City"], "Q3": ["Wayne County"], "Q4": ["Indiana"], "Q5": ["Savannah"],
     "Q6": ["Georgia"], "Q7": ["Hilton Village"], "Q8": ["Newport News"], "Q9": ["Kennington"], "Q10": ["Surrey"],
     "Q11": ["Lambeth"]}
UP = {"Q1": "Q3", "Q2": "Q3", "Q3": "Q4", "Q5": "Q6", "Q7": "Q8", "Q9": "Q11"}


class Store:
    def __init__(self, stmts=None):
        self.s = stmts or {}

    def items(self, text):
        t = " ".join(text.lower().split())
        return {q for q, ns in N.items() if any(n.lower() == t for n in ns)}

    def names(self, qid):
        return N.get(qid, [])

    def truthy(self, qid, pid):
        if pid == 131 and qid in UP:
            return [{"pid": 131, "value": {"entity": UP[qid]}}]
        if pid == 17 and qid in N:
            return [{"pid": 17, "value": {"entity": "Q30"}}]
        return [s for s in self.s.get(qid, []) if s["pid"] == pid]

    def entity(self, qid):
        return {"nodes": {"n": {"wikibase:timePrecision": "11"}}}


def test_the_kinds_of_a_place_row():
    st = Store()
    assert P.kind(st, "Cambridge City", ["Q1"], "differ") == "side by side"           # both in Wayne County
    assert P.kind(st, "Wayne County", ["Q1"], "differ") == "nested"                   # the wiki coarser
    assert P.kind(st, "Georgia", ["Q5"], "differ") == "nested"
    assert P.kind(st, "Hilton Village Newport News Virginia", ["Q8"], "differ") == "nested"   # a leading run, finer
    assert P.kind(st, "Kennington Surrey England", ["Q9"], "differ") == "the store's name, then another place"
    assert P.kind(st, "Unshinagh", ["Q1"], "differ") == "unresolved"
    assert P.kind(st, "anything", ["Q1"], "more words") == "more words"
    assert P.places_of(st, "Hilton Village Newport News Virginia") == (["Q7"], "a leading run")
    assert P.worst_kind(["nested", "side by side"]) == "side by side"


def test_the_subject_in_doubt():
    t = lambda d: {"pid": 569, "value": {"typed": [d]}, "value_node": "n"}                       # noqa: E731
    st = Store({"S1": [t("+1898-04-20T00:00:00Z")], "S2": [t("+1870-10-18T00:00:00Z")],
                "S3": [{"pid": 19, "value": {"entity": "Q1"}}]})
    assert P.in_doubt(st, "S1", {"BORN_ON": ["1868-12-20"]}, "place") == "in doubt"   # a namesake: the son
    assert P.in_doubt(st, "S2", {"BORN_ON": ["1870-10-18"]}, "place") == "agrees"
    assert P.in_doubt(st, "S2", {}, "place") == "not both held"
    assert P.in_doubt(st, "S3", {"BORN_IN": ["Wayne County"]}, "date") == "agrees"     # nested is no disagreement
    assert P.in_doubt(st, "S3", {"BORN_IN": ["Cambridge City"]}, "date") == "in doubt"


def test_the_read_keeps_one_value_place_rows_and_the_dates():
    st = Store({"P19": [{"pid": 2302, "value": {"entity": "Q52060874"}}], "P27": [],
                "S1": [{"pid": 19, "value": {"entity": "Q1"}}, {"pid": 27, "value": {"entity": "Q30"}}]})
    rows = [{"pid": "P19", "qid": "S1", "subject": "Clark Wissler", "wiki": ["Cambridge City"], "outcome": "differ"},
            {"pid": "P27", "qid": "S1", "subject": "Clark Wissler", "wiki": ["Canada"], "outcome": "differ"}]
    kept = []
    out = P.read(rows, st, {"Clark Wissler": {"BORN_ON": ["1870-09-18"]}}, kept=kept)
    assert out == {"P19": {"rows (place)": 1, "side by side": 1, "resolved whole": 1, "subject not both held": 1}}
    assert [(k["pid"], k["kind"], k["subject_line"]) for k in kept] == [("P19", "side by side", "not both held")]


def test_a_bare_string_value_is_no_item():
    class Some(Store):
        def truthy(self, qid, pid):
            return [{"pid": 131, "value": "somevalue"}] if (qid, pid) == ("Q1", 131) else super().truthy(qid, pid)
    st = Some()
    assert P.chain(st, "Q1") == set() and P.nested(st, "Q1", "Q1")
    assert P.C.entity({"value": "novalue"}) is None and P.C.entity({"value": {"entity": "Q3"}}) == "Q3"
    assert P.C.store_values(st, "Q1", 131, "wikibase-item") == []
