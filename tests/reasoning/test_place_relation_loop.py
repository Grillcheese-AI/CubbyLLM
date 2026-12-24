"""Order 0154 through the ask loop: with CB_PLACE_RELATION=1 a French question whose relation the seat wrote in French
(or as one word) is placed on the property its words name, walked on the placed subject and verified; the seat naming
another property refuses before any walk (`relation_conflict`); off, the same turn is refused as before."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from test_ask import STORE, FakeEmitter  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_place_relation import TABLE, Store  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

Q = "Quel était le lieu de naissance de Jon Kolb ?"
FACTS = {"jon kolb": ["ada is the place of birth of jon kolb", "1947-08-30 is the date of birth of jon kolb"]}


class Counting(DictSource):
    def __init__(self, facts):
        super().__init__(facts)
        self.asked = []

    def search(self, entity, *a, **k):
        self.asked.append(entity)
        return super().search(entity, *a, **k)


def exact_vm():
    inner = faithful_vm([])

    def run(source, fn):
        r = inner(source, fn)
        return dict(r, similarity=1.0 if r["similarity"] else None)
    return run


def ask(seat_rels, on, monkeypatch):
    if on:
        monkeypatch.setenv("CB_PLACE_RELATION", "1")
    else:
        monkeypatch.delenv("CB_PLACE_RELATION", raising=False)
    monkeypatch.setattr(PR, "STORE", Store())
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    src = Counting(FACTS)
    loop = AskLoop(FakeEmitter({Q: ("jon kolb", seat_rels)}), world=LookupStore(STORE), source=src, lexicon=False,
                   run_fn=exact_vm(), everyday=False)
    try:
        return loop.ask(Q), src
    finally:
        V.PLACED.set(None)
        PR._ITEM.pin = None


@pytest.mark.parametrize("seat", [["lieu de naissance de"], ["naissance"], ["place of birth"]])
def test_on_the_french_question_is_placed_walked_and_verified(seat, monkeypatch):
    rec, _ = ask(seat, True, monkeypatch)
    if seat == ["naissance"]:                       # the seat's one word names date of birth: two properties, refused
        assert rec["answer"] is None and rec["reason"] == "relation_conflict"
        return
    assert rec["verified"] and normalize(rec["answer"]) == "ada", rec
    assert rec["placed_relation"]["case"] == "placed" and rec["placed_relation"]["pid"] == "P19"
    assert rec["plan"] == ["place of birth"] and rec["seed"] == "jon kolb"


def test_a_conflict_refuses_before_any_walk(monkeypatch):
    rec, src = ask(["date of birth"], True, monkeypatch)
    assert rec["answer"] is None and rec["reason"] == "relation_conflict" and src.asked == []


def test_off_the_turn_is_as_before(monkeypatch):
    rec, _ = ask(["lieu de naissance de"], False, monkeypatch)
    assert "placed_relation" not in rec and rec["plan"] == ["lieu de naissance de"]
    assert not rec.get("verified")


def test_the_loops_sibling_retry_keeps_the_placement(monkeypatch, tmp_path):
    """The served read's failure (2026-12-24, 14:26): the world holds the property under both wordings, the first
    walk finds nothing, and the loop retries the other wording ('birthplace') before it fetches. That retry's tail is
    the placed property's, so it is covered and the fetch follows."""
    import json

    from cubbyllm.sources.wikidata_aliases import PropertyAliases
    path = tmp_path / "props.json"
    path.write_text(json.dumps(TABLE), encoding="utf-8")

    class Src(Counting):
        aliases = PropertyAliases(path)

        def relations(self, text):
            return self.aliases.relations(text)

        def wordings(self, label):
            return self.aliases.wordings(label)

    monkeypatch.setenv("CB_PLACE_RELATION", "1")
    monkeypatch.setattr(PR, "STORE", Store())
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    world = LookupStore(["york is the place of birth of ann", "leeds is the birthplace of bob"])
    src = Src(FACTS)
    loop = AskLoop(FakeEmitter({Q: ("jon kolb", ["lieu de naissance de ."])}), world=world, source=src,
                   lexicon=False, run_fn=exact_vm(), everyday=False)
    try:
        rec = loop.ask(Q)
    finally:
        V.PLACED.set(None)
        PR._ITEM.pin = None
    assert rec["verified"] and normalize(rec["answer"]) == "ada", rec
    assert ["place of birth", "birthplace"] in [list(x) for x in rec.get("aliased") or []]   # the retry happened
