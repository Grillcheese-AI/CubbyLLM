"""Order 0147, (a) (Cowork, 2026-12-24): a fact the loop learned keeps the items its fetch came with, so a claim asked
again, which walks the learned fact, is matched by item as the first ask was. On a stub source, not the bench's rows:
the same claim asked three times gets one verdict."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import claim_turn as CT  # noqa: E402
from cubbyllm.reasoning import fact_items as FI  # noqa: E402
from cubbyllm.reasoning import learned_items as LI  # noqa: E402
from cubbyllm.reasoning.planner import Triple, normalize  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

IDS = {"manatuto": {"Q1009830"}, "xanana gusmao": {"Q312854"}, "dili": {"Q9310"}}
CLAIM = ["Was Manatuto the place of birth of Xanana Gusmao?",
         "Manatuto was the place of birth of Xanana Gusmao, wasn't it?",
         "Manatuto was the place of birth of Xanana Gusmao, right?"]
QUESTION = "What was the place of birth of Xanana Gusmao?"
FACT = "Manatuto is the place of birth of Xanana Gusmao"


def _ids(text):
    return set(IDS.get(normalize(text), set()))


class ItemSource:
    """Resolves the name to an item and links each served fact's value to its item, as ``WikidataSource`` does."""
    name = "wikidata"

    def __init__(self, items: bool = True):
        self.items, self.last, self.links, self.calls = items, {}, {}, 0

    def facts(self, entity, relations=None, via=None):
        self.calls += 1
        if normalize(entity) != "xanana gusmao":
            self.last = {"entity": entity, "qid": None}
            return []
        self.last = {"entity": entity, "qid": "Q312854" if self.items else None}
        if self.items:
            self.links[normalize(FACT)] = ["Q1009830"]
        return [Triple(obj="Manatuto", rel="place of birth", subj="Xanana Gusmao")]


@pytest.fixture(autouse=True)
def _functional(monkeypatch):
    monkeypatch.setattr(CT, "functional", lambda: frozenset({"capital", "place of birth"}))


def _on(monkeypatch):
    """The bench's flags: the claim check (its hop values) and the facts' items."""
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    monkeypatch.setenv(FI.FLAG, "1")


def _exact_vm(calls):
    """A one-hop walk is verified at TAU_VM[1] = 1.0 (as ``test_ask``'s)."""
    inner = faithful_vm(calls)

    def run(source, fn):
        r = inner(source, fn)
        return dict(r, similarity=1.0 if r["similarity"] else None)
    return run


def _loop(src):
    return AskLoop(FakeEmitter({QUESTION: ("xanana gusmao", ["place of birth"])}),
                   world=LookupStore(["warsaw is the place of birth of marie curie"]), source=src,
                   lexicon=False, run_fn=_exact_vm([]), everyday=False)


def _verdicts(loop, claim=CLAIM):
    return [CT.verdict(t, [loop.world], loop.ask, ids=_ids, within=lambda q: set()) for t in claim]


def test_a_claim_asked_three_times_walks_the_learned_fact_and_gets_one_verdict(monkeypatch):
    _on(monkeypatch)
    src = ItemSource()
    loop = _loop(src)
    got = _verdicts(loop)
    assert [v["verdict"] for v in got] == ["yes", "yes", "yes"]
    assert src.calls == 1                                # the repeats walk the learned fact: no second fetch
    assert LI.of(loop.world, "Xanana Gusmao", "place of birth", "Manatuto") == {
        "subject": ["Q312854"], "value": ["Q1009830"], "world": "wikidata"}


def test_a_false_claim_asked_three_times_is_corrected_three_times(monkeypatch):
    _on(monkeypatch)
    loop = _loop(ItemSource())
    got = _verdicts(loop, [t.replace("Manatuto", "Dili") for t in CLAIM])
    assert {v["verdict"] for v in got} == {"no"}


def test_a_source_that_resolves_no_item_records_nothing_and_no_repeat_is_a_yes(monkeypatch):
    _on(monkeypatch)
    loop = _loop(ItemSource(items=False))
    got = _verdicts(loop)
    assert {v["verdict"] for v in got} == {"cant_confirm"} and {v["why"] for v in got} == {"value_unresolved"}
    assert LI.ATTR not in vars(loop.world)


def test_off_nothing_is_kept_and_the_record_has_no_items(monkeypatch):
    monkeypatch.delenv(FI.FLAG, raising=False)
    loop = _loop(ItemSource())
    rec = loop.ask(QUESTION)
    assert normalize(rec["answer"]) == "manatuto" and "fact_items" not in rec
    assert LI.ATTR not in vars(loop.world)


def test_two_fetches_behind_one_fact_text_keep_both_items_never_one_chosen(monkeypatch):
    _on(monkeypatch)
    store, t = LookupStore([]), Triple(obj="Dili", rel="capital", subj="Timor oriental")
    for q, v in (("Q574", "Q9310"), ("Q999", "Q998")):
        src = type("S", (), {"name": "wikidata", "links": {normalize("Dili is the capital of Timor oriental"): [v]}})()
        LI.note(store, t, src, {"qid": q})
    assert LI.of(store, "Timor oriental", "capital", "Dili") == {"subject": ["Q574", "Q999"], "value": ["Q9310", "Q998"],
                                                                 "world": "wikidata"}
