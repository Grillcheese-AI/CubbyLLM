"""Order 0154: the host places the asked relation from the question's words (CB_PLACE_RELATION=1), with Cowork's
rulings: the frame from the placement, the label first, the store confirms and never chooses, a word left over or a
word before the run stops it, a disagreement with the seat refuses, several or none abstains. The table and the store
here are small fakes written for the claims; a last test reads the real table when it is on disk."""
import ast
import pathlib

import pytest

from cubbyllm.reasoning import place_relation as PR
from cubbyllm.reasoning import plan_verify as V
from cubbyllm.reasoning.planner import QuestionPlan

TABLE = {"properties": {
    "P19": {"label": {"en": "place of birth", "fr": "lieu de naissance"}, "aliases": {"en": ["birthplace"]}},
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"en": ["birth date"], "fr": ["naissance"]}},
    "P36": {"label": {"en": "capital", "fr": "capitale"}, "aliases": {}},
    "P1376": {"label": {"en": "capital of", "fr": "capitale de"}, "aliases": {"en": ["capital"]}},
    "P5054": {"label": {"en": "cabinet", "fr": "gouvernement"}, "aliases": {}},
    "P27": {"label": {"en": "country of citizenship", "fr": "pays de nationalité"}, "aliases": {}},
    "P8": {"label": {"en": "flux"}, "aliases": {}},
    "P9": {"label": {"en": "flux"}, "aliases": {}},
    "P10": {"label": {"en": "former"}, "aliases": {}},
}}
T = PR.load(TABLE)


class Store:
    def __init__(self, items=None, carries=None):
        self._items = items if items is not None else {"jon kolb": {"Q1"}, "gabon": {"Q2"}, "liberia": {"Q3"}}
        self._carries = carries if carries is not None else {"Q1": {"P19", "P569", "P27"}, "Q2": {"P36", "P8", "P9"},
                                                             "Q3": {"P5054"}}

    def items(self, text):
        return set(self._items.get(text, set()))

    def carries(self, qid, pid):
        return pid in self._carries.get(qid, set())


def place(q, seed, store=None):
    return PR.place(q, seed, store or Store(), T)


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_PLACE_RELATION", raising=False)
    assert not PR.on() and V.PLACED.get() is None


def test_french_run_places_the_property_by_its_label():
    got = place("Quelle était la date de naissance de Jon Kolb ?", "jon kolb")
    assert (got["case"], got["pid"], got["label"], got["run"]) == ("placed", "P569", "date of birth", "date de naissance")
    assert place("Quel était le lieu de naissance de Jon Kolb ?", "jon kolb")["pid"] == "P19"


def test_the_label_comes_first():
    # "capital" is P36's label and P1376's alias: the label decides, the alias doesn't count
    assert place("What is the capital of Gabon?", "gabon")["pid"] == "P36"


def test_a_run_that_names_several_places_nothing():
    assert place("What is the flux of Gabon?", "gabon")["case"] == "several"


def test_the_frame_comes_from_the_placement():
    assert place("Where was Jon Kolb born?", "jon kolb")["case"] == "form"
    assert place("What is the capital of Gabon?", "nowhere")["case"] == "form"


def test_the_word_right_before_the_run_stops_it():
    assert place("Qui est le chef du gouvernement de Liberia ?", "liberia")["case"] == "stopped"     # a joint
    assert place("What is the former capital of Gabon?", "gabon")["case"] == "stopped"              # a modifier
    assert place("Quelle est l'ancienne capitale de Gabon ?", "gabon")["case"] == "stopped"


def test_a_leftover_word_of_the_table_stops_it():
    got = place("Quel est le pays de naissance de Jon Kolb ?", "jon kolb")      # never date of birth through "naissance"
    assert got["case"] == "stopped" and got["left"] == ["pays"]
    assert place("What was the place of birth in 1947 of Jon Kolb?", "jon kolb")["case"] != "placed"   # a digit


def test_the_store_confirms_and_never_chooses():
    assert place("Quelle était la date de naissance de Jon Kolb ?", "jon kolb",
                 Store(carries={"Q1": {"P19"}}))["case"] == "not_carried"
    assert place("Quelle était la date de naissance de Jon Kolb ?", "jon kolb", Store(items={}))["case"] == "no_item"
    assert place("Quelle était la date de naissance de Jon Kolb ?", "jon kolb",
                 Store(items={"jon kolb": {"Q1", "Q4"}}))["case"] == "no_item"            # two items: no pick


class Src:                                             # the resolver's shape, with a store_decided hook already there
    def resolve(self, *a):
        return None

    def store_decided(self, name):
        return "Q99"


@pytest.fixture
def placed(monkeypatch):
    import types
    monkeypatch.setattr(PR, "STORE", Store())
    monkeypatch.setattr(PR, "_TABLE", T)
    yield types.SimpleNamespace(source=Src())
    V.PLACED.set(None)
    PR._ITEM.pin = None


def test_the_seat_and_the_placement_disagree_refuses(placed):
    rec = {}
    assert PR.apply(placed, "Quelle était la date de naissance de Jon Kolb ?", ["place of birth"], "jon kolb", rec) is None
    assert rec["reason"] == "relation_conflict" and rec["placed_relation"]["case"] == "conflict"


def test_an_alias_the_question_lacks_names_nothing_and_the_placed_property_is_used(placed):
    """Order 0156, rule 4 narrowed: "birth date" is only P569's alias, and the French question doesn't hold it (0154's
    "mort" for "lieu de décès"): no conflict, P19 is walked."""
    rec = {}
    assert PR.apply(placed, "Quel était le lieu de naissance de Jon Kolb ?", ["birth date"], "jon kolb", rec) == ["place of birth"]
    assert rec["placed_relation"]["case"] == "placed"


def test_an_alias_the_question_holds_still_conflicts(placed):
    """Cowork's ruling 2 on 0156's counts: an alias-only wording that is in the question still makes a conflict."""
    rec = {}
    assert PR.apply(placed, "Quel était le lieu de naissance de Jon Kolb ?", ["naissance"], "jon kolb", rec) is None
    assert rec["reason"] == "relation_conflict" and rec["placed_relation"]["seat_named"] == ["P569"]


def test_a_label_against_a_label_still_refuses(placed):
    """0150's Darvin Ham: the seat's wording is another property's label ("date de naissance", P569) against P19."""
    rec = {}
    assert PR.apply(placed, "Quel était le lieu de naissance de Jon Kolb ?", ["date de naissance"], "jon kolb", rec) is None
    assert rec["placed_relation"]["case"] == "conflict" and rec["placed_relation"]["seat_named"] == ["P569"]


def test_the_seats_wording_is_replaced_and_the_tail_pinned(placed):
    rec = {}
    for seat in (["lieu de naissance de"], ["birth"], ["place of birth"]):
        assert PR.apply(placed, "Quel était le lieu de naissance de Jon Kolb ?", seat, "jon kolb", rec) == ["place of birth"]
    entity, label, run, words = V.PLACED.get()
    assert (entity, label, run) == ("jon kolb", "place of birth", "lieu de naissance")
    assert {"place of birth", "birthplace", "lieu de naissance"} <= words and "naissance" not in words   # P569's


def test_several_or_none_abstains_and_keeps_the_seats_plan(placed):
    rec = {}
    assert PR.apply(placed, "Where was Jon Kolb born?", ["place of birth"], "jon kolb", rec) == ["place of birth"]
    assert V.PLACED.get() is None and rec["placed_relation"]["case"] == "form"
    assert PR.apply(placed, "What is the r of x of Jon Kolb?", ["r", "s"], "jon kolb", rec) == ["r", "s"]   # two hops


class Known:
    def __contains__(self, r):
        return r == "date"                             # a cold store that holds a short "date" only

    def match(self, r):
        return None


def test_the_placed_tail_is_never_re_cut():
    assert V.split_tail("date of birth of jon kolb", Known())[0] == "date"            # Jon Kolb's cut, unpinned
    tok = V.PLACED.set(("jon kolb", "date of birth", "date de naissance", T["wordings"]["P569"]))
    try:
        assert V.split_tail("date of birth of jon kolb", Known()) == ("date of birth", "jon kolb")
        assert V.split_tail("birth date of jon kolb", Known()) == ("birth date", "jon kolb")   # a sibling's rewrite
        assert V.split_tail("date of jon kolb", Known())[0] == "date"                  # not a wording: as before
        assert V.split_tail("date of birth of jon kolb jr", Known())[1] != "jon kolb"   # another entity: as before
    finally:
        V.PLACED.reset(tok)


def test_coverage_reads_the_questions_own_words():
    q = "Quelle était la date de naissance de Christoph Weigel l'Ancien ?"
    plan = QuestionPlan([None], "date of birth of christoph weigel l ancien", 1)
    known = V.StoreRelations(["date of birth of christoph weigel l ancien"])
    assert not V.covers(q, plan, known)
    sib = QuestionPlan([None], "birth date of christoph weigel l ancien", 1)       # the loop's sibling retry
    assert not V.covers(q, sib, known)
    tok = V.PLACED.set(("christoph weigel l ancien", "date of birth", "date de naissance", T["wordings"]["P569"]))
    try:
        assert V.covers(q, plan, known) and V.covers(q, sib, known)
        assert not V.covers(q, QuestionPlan([None], "place of birth of christoph weigel l ancien", 1), known)
    finally:
        V.PLACED.reset(tok)


def test_item_3_reads_the_placed_item_by_its_id(placed):
    PR.apply(placed, "Quelle était la date de naissance de Jon Kolb ?", ["date of birth"], "jon kolb", {})
    assert placed.source.store_decided("jon kolb") == "Q1"
    assert placed.source.store_decided("someone else") == "Q99"                      # the hook already there, as before


def test_no_relation_wording_is_written_in_the_code():
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    words = {w for p in TABLE["properties"].values() for v in (*p["label"].values(), *(a for x in p["aliases"].values()
                                                                                        for a in x)) for w in [v.lower()]}
    if PROPERTY_TABLE.exists():
        import json
        real = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))["properties"]
        for pid in ("P19", "P569", "P20", "P570", "P36", "P6"):
            p = real.get(pid, {"label": {}, "aliases": {}})
            words |= {t.lower() for t in [*p["label"].values(), *(a for x in p["aliases"].values() for a in x)] if t}
    src = pathlib.Path(PR.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    consts = [n.value.lower() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
              and id(n) not in docs]
    assert not [c for c in consts if c in words], "a relation's wording is written in the code"
