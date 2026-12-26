"""Order 0162, rule 4 (CB_FIRST_ASK=1; Cowork, 2026-12-25 22:03; written after rows were seen): on the replan after
a fetch, a held label the property table names as a property is read as that property, the same as an unheld one.
0162's counts: the plan said "birthplace" (held), the siblings lever moved it to "place of birth", the walk found
nothing, the fetch brought "Wajima is the place of birth of Zuiho Yamaguchi", the replan went back to "birthplace" and
the walk asked for it again: refused. On, it is translated against what the store holds now. Off, and on a store where
"birthplace" isn't held, the path is as before."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import first_ask as FA  # noqa: E402
from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning.planner import QuestionPlan  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_first_ask_0162 import TABLE, Table  # noqa: E402
from test_place_relation import Store  # noqa: E402
from test_place_relation_loop import Counting, exact_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402
import pytest  # noqa: E402
from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE  # noqa: E402
needs_property_table = pytest.mark.skipif(not PROPERTY_TABLE.exists(), reason="needs the built Wikidata property table")

ASKS = {"What is the birthplace of Zuiho Yamaguchi?": ("Zuiho Yamaguchi", ["birthplace"]),
        "What is the place of birth of Zuiho Yamaguchi?": ("Zuiho Yamaguchi", ["place of birth"])}
FACTS = {"zuiho yamaguchi": ["Wajima is the place of birth of Zuiho Yamaguchi"]}
BOTH = ["Kyoto is the birthplace of Ann Ito", "Osaka is the place of birth of Ben Ito"]   # both wordings of P19 held
ONE = ["Osaka is the place of birth of Ben Ito"]                                          # "birthplace" not held


class Source(Counting):
    relations = Table.relations
    wordings = Table.wordings


def ask(q, monkeypatch, on, held):
    monkeypatch.setenv("CB_FIRST_ASK", "1" if on else "0")
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")          # both arms of 0160 and 0162: "the birthplace of" is a noun
    monkeypatch.setenv("CB_PLACE_RELATION", "0")
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    monkeypatch.setattr(PR, "STORE", Store(items={}))
    src = Source(FACTS)
    loop = AskLoop(FakeEmitter(ASKS), world=LookupStore(list(held)), source=src, lexicon=False, run_fn=exact_vm(),
                   everyday=False)
    try:
        return loop.ask(q)
    finally:
        V.PLACED.set(None); FA.PIN.set(None); PR._ITEM.pin = None


def path(rec):
    return {k: rec.get(k) for k in ("answer", "verified", "reason", "plan", "seed", "aliased")}


def test_off_a_held_birthplace_is_asked_again_after_the_fetch_and_refused(monkeypatch):
    rec = ask("What is the birthplace of Zuiho Yamaguchi?", monkeypatch, False, BOTH)
    assert rec["answer"] is None and rec["reason"] == "retrieval_exhausted", rec
    assert rec["plan"] == ["birthplace"]


@needs_property_table
def test_on_a_held_birthplace_is_read_as_its_property_after_the_fetch(monkeypatch):
    rec = ask("What is the birthplace of Zuiho Yamaguchi?", monkeypatch, True, BOTH)
    assert rec["verified"] and rec["answer"] == "Wajima", rec
    assert ["birthplace", "place of birth"] in [list(x) for x in rec.get("aliased") or []]


def test_where_birthplace_is_not_held_on_and_off_take_the_same_path(monkeypatch):
    off = ask("What is the birthplace of Zuiho Yamaguchi?", monkeypatch, False, ONE)
    on = ask("What is the birthplace of Zuiho Yamaguchi?", monkeypatch, True, ONE)
    assert path(on) == path(off)                          # the made store splits no unheld relation: on as off


def test_the_property_s_own_label_is_left_as_it_was(monkeypatch):
    off = ask("What is the place of birth of Zuiho Yamaguchi?", monkeypatch, False, BOTH)
    on = ask("What is the place of birth of Zuiho Yamaguchi?", monkeypatch, True, BOTH)
    assert off["answer"] == "Wajima" and path(on) == path(off)


PLAN = QuestionPlan(relations=["birthplace"], tail="birthplace of zuiho yamaguchi", n_hop=1)
KNOWN = {"birthplace", "place of birth"}


def test_off_the_replan_is_never_asked(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    called = []
    assert FA.replan(PLAN, ["birthplace"], [], KNOWN, {}, lambda *a: called.append(a)) == (PLAN, [])
    assert not called


def test_an_ambiguity_or_a_translation_into_itself_leaves_the_plan_and_the_aliases(monkeypatch):
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    aliases = {"place of birth": ["born"]}

    def amb(p, rs, al):
        al.setdefault("x", []).append("y")
        return p, [], {"relation": rs[0], "candidates": ["a", "b"]}

    def itself(p, rs, al):
        al.setdefault(rs[0], []).append(rs[0])
        return p, [(rs[0], rs[0])], None
    for resolve in (amb, itself):
        assert FA.replan(PLAN, ["birthplace"], [], KNOWN, aliases, resolve) == (PLAN, [])
    assert aliases == {"place of birth": ["born"]}


def test_an_unheld_label_or_one_the_table_does_not_name_is_not_asked_again(monkeypatch):
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    called = []
    plan = QuestionPlan(relations=["home"], tail="home of zuiho yamaguchi", n_hop=1)
    assert FA.replan(plan, ["home"], [], {"home"}, {}, lambda *a: called.append(a)) == (plan, [])   # no property
    assert FA.replan(PLAN, ["birthplace"], ["birthplace"], KNOWN, {}, lambda *a: called.append(a)) == (PLAN, [])
    assert not called                                     # unheld: the step before already translated it
