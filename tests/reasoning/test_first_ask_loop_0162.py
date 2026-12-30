"""Order 0162 through the ask loop: the first date of birth anyone asks, on a store that holds P585's "date" and
"occurred on" and no date of birth yet (0160's first 60 rows). Off: split at "date", translated to "occurred on",
"birth of Vincent Fago" fetched, refused (as 0160 read it). On (CB_FIRST_ASK=1): Vincent Fago is fetched for his
date of birth and the answer verified, the relation placed (no item yet: the stage) or not (the served arm)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import first_ask as FA  # noqa: E402
from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_first_ask_0162 import TABLE, Table  # noqa: E402
from test_place_relation import Store  # noqa: E402
from test_place_relation_loop import Counting, exact_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

HELD = ["1066 is the date of hastings", "1066 is the occurred on of hastings"]       # P585 held, no date of birth
FACTS = {"vincent fago": ["1918-06-04 is the date of birth of vincent fago"],
         "birth of vincent fago": []}
ASKS = {"What is the date of birth of Vincent Fago?": ("Vincent Fago", ["date of birth"]),
        "What is the date of death of Vincent Fago?": ("Vincent Fago", ["date of death"])}


class Source(Counting):
    """The made source: Vincent Fago's facts, and the property table as its resolver (the siblings lever's)."""
    relations = Table.relations
    wordings = Table.wordings


def ask(q, monkeypatch, first, stage, facts=FACTS):
    for flag, on in (("CB_FIRST_ASK", first), ("CB_PLACE_RELATION", stage)):
        monkeypatch.setenv(flag, "1" if on else "0")
    monkeypatch.setattr(PR, "STORE", Store(items={}))             # the relation store holds no item yet: no_item
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    src = Source(facts)
    loop = AskLoop(FakeEmitter(ASKS), world=LookupStore(list(HELD)), source=src, lexicon=False, run_fn=exact_vm(),
                   everyday=False)
    try:
        return loop.ask(q), src
    finally:
        V.PLACED.set(None); FA.PIN.set(None); PR._ITEM.pin = None


@pytest.mark.parametrize("stage", [False, True])
def test_off_the_first_date_of_birth_is_refused_as_0160_read_it(stage, monkeypatch):
    rec, src = ask("What is the date of birth of Vincent Fago?", monkeypatch, False, stage)
    assert rec["answer"] is None and rec["reason"] == "retrieval_exhausted"
    assert [normalize(e) for e in src.calls] == ["birth of vincent fago"]
    assert rec.get("aliased") == [["date", "occurred on"]] or rec.get("aliased") == [("date", "occurred on")]


@pytest.mark.parametrize("stage", [False, True])
def test_on_the_first_date_of_birth_is_fetched_for_the_person_and_verified(stage, monkeypatch):
    rec, src = ask("What is the date of birth of Vincent Fago?", monkeypatch, True, stage)
    assert rec["verified"] and rec["answer"] == "1918-06-04", rec
    assert [normalize(e) for e in src.calls] == ["vincent fago"] and not rec.get("aliased")
    if stage:
        assert rec["placed_relation"]["case"] == "no_item" and rec["placed_relation"]["pid"] == "P569"


def test_on_a_date_of_death_the_source_lacks_is_refused_never_said(monkeypatch):
    rec, src = ask("What is the date of death of Vincent Fago?", monkeypatch, True, True)
    assert rec["answer"] is None and not rec["verified"]
    assert [normalize(e) for e in src.calls] == ["vincent fago"]           # asked about him, not "death of ..."
