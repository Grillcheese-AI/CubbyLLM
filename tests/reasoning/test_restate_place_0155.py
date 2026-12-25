"""Order 0155's item 2c through the ask loop: under CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1 the everyday
restate's subject and relation are placed as on any other question; where both are placed the turn is walked by its
ids (0157), so a world without ids doesn't answer it; a stopped placement is refused; a name the store gives no single
item walks the restate's own seed, as today. Off (either flag), the turn is today's and no placement runs."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import place_subject as PS  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning import restate_place  # noqa: E402
from cubbyllm.reasoning.everyday import EverydayForms, everyday_forms  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_id_read_0157 import IdStore, Live  # noqa: E402
from test_place_relation import TABLE  # noqa: E402
from test_place_relation_loop import exact_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

Q = "What is the capital of Gabon?"
WORLD = ["port gentil is the capital of gabon"]          # a world whose rows carry no ids
LIBREVILLE = {"rank": "normal", "mainsnak": {"datavalue": {"type": "wikibase-entityid", "value": {"id": "Q3824"}}}}
FLAGS = ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION")


def live():
    return Live({"Q2": {"P36": [LIBREVILLE]}}, {"gabon": ["libreville is the capital of gabon"]})


def ask(q, monkeypatch, flags=FLAGS, items=None, src=None):
    for f in FLAGS:
        monkeypatch.delenv(f, raising=False)
    for f in flags:
        monkeypatch.setenv(f, "1")
    monkeypatch.setattr(PR, "STORE", IdStore(items if items is not None else {"gabon": {"Q2"}}, {"Q2": {"P36"}}))
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    monkeypatch.setattr(PS, "LAST", {})
    loop = AskLoop(FakeEmitter({}), world=LookupStore(WORLD), source=src or live(), lexicon=False, run_fn=exact_vm(),
                   everyday=False)
    loop._everyday = EverydayForms(everyday_forms(templates=""))     # the hand-written table alone: no dataset
    p0 = dict(PS.TOTAL)
    try:
        return loop.ask(q), PS.TOTAL["placements"] - p0["placements"]
    finally:
        V.PLACED.set(None)
        PR._ITEM.pin = None


def test_on_both_are_placed_and_the_turn_is_walked_by_its_ids(monkeypatch):
    rec, placements = ask(Q, monkeypatch)
    assert placements == 1 and rec["restated"] == "What is the capital of Gabon?"
    assert rec["placed_relation"]["case"] == "placed" and rec["placed_relation"]["qid"] == "Q2"
    assert rec["id_read"]["source"] == "live" and rec["id_read"]["statements"] == 1
    assert rec["verified"] and normalize(rec["answer"]) == "libreville", rec    # not the world's row without ids


def test_off_the_restate_walks_its_own_seed_and_nothing_is_placed(monkeypatch):
    for flags in ((), ("CB_PLACE_RELATION",), ("CB_PLACE_SUBJECT",)):
        rec, placements = ask(Q, monkeypatch, flags=flags)
        assert placements == 0 and "placed_relation" not in rec and "id_read" not in rec, flags
        assert rec["seed"] == "Gabon" and normalize(rec["answer"] or "") == "port gentil", flags


def test_a_name_the_store_gives_no_single_item_walks_the_restates_seed(monkeypatch):
    rec, placements = ask(Q, monkeypatch, items={"gabon": {"Q2", "Q99"}})
    assert placements == 1 and rec["placed_relation"]["case"] == "no_item" and "id_read" not in rec
    assert rec["seed"] == "Gabon" and normalize(rec["answer"] or "") == "port gentil"


def test_a_stopped_placement_is_refused(monkeypatch):
    rec, placements = ask("What is the capital of J. Gabon?", monkeypatch)
    assert placements == 1 and PS.LAST.get("stopped")
    assert rec["answer"] is None and rec["reason"] == "placement_stopped", rec


def test_plan_off_is_the_restates_plan():
    ed = ("What is the capital of Gabon?", "capital", "Gabon")
    assert restate_place.plan(None, Q, ed, {}) == ((["capital"], "Gabon"), ed)
