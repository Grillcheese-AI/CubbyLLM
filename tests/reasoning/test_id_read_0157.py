"""Order 0157 through the ask loop: under CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1 a placed question is walked by
its ids -- the live source's statements of the placed property, the store's when the live source can't be read --
and no world without ids answers it; a placed name keeps its article at the seed; a stopped placement walks nothing.
Off (either flag), the turn is today's."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import id_read  # noqa: E402
from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import place_subject as PS  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning.planner import Triple, normalize  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_place_relation import TABLE, Store  # noqa: E402
from test_place_relation_loop import exact_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

TABLE7 = {"properties": {**TABLE["properties"], "P20": {"label": {"en": "place of death", "fr": "lieu de décès"},
                                                         "aliases": {}}}}
Q = "What was the place of death of Hugh Despenser the Younger?"
HUGH = "hugh despenser the younger"
WIKIKG = ["hereford england is the place of death of hugh despenser the younger"]   # a world whose rows carry no ids
ITEM = {"rank": "normal", "mainsnak": {"datavalue": {"type": "wikibase-entityid", "value": {"id": "Q204720"}}}}


class Live:
    """The live source read by id: its claims per item, its facts per name; `down` makes every call fail."""
    name = "wikidata"

    def __init__(self, claims, facts, down=None):
        self.claims, self.by, self.down, self.asked, self.times, self.miss = claims, facts, down, [], {}, None

    def _claims(self, qid):
        self.miss = self.down
        return {} if self.down else self.claims.get(qid, {})

    def facts(self, entity, relations=None, via=None):
        self.asked.append(entity)
        return [] if self.down else list(self.by.get(normalize(entity), []))


class IdStore(Store):
    def __init__(self, items, carries, statements=None):
        super().__init__(items, carries)
        self._st = statements or {}

    def statements(self, qid, pid):
        return list(self._st.get((qid, pid), []))


def ask(q, seed, rels, live, monkeypatch, flags=("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"), store=None, last=None,
        world=WIKIKG, **kw):
    for f in ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        monkeypatch.delenv(f, raising=False)
    for f in flags:
        monkeypatch.setenv(f, "1")
    monkeypatch.setattr(PR, "STORE", store or IdStore({HUGH: {"Q711383"}}, {"Q711383": {"P20"}},
                                                      {("Q711383", "P20"): [{"id": "Q204720", "label": "Hereford"}]}))
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE7))
    monkeypatch.setattr(PS, "LAST", dict(last or {}))
    loop = AskLoop(FakeEmitter({q: (seed, rels)}), world=LookupStore(world), source=live, lexicon=False,
                   run_fn=exact_vm(), everyday=False, **kw)
    try:
        return loop.ask(q)
    finally:
        V.PLACED.set(None)
        PR._ITEM.pin = None


def hereford_live(**kw):
    return Live({"Q711383": {"P20": [ITEM]}}, {HUGH: ["hereford is the place of death of hugh despenser the younger"]},
                **kw)


def test_on_the_id_read_answers_where_wikikg_holds_another_wording(monkeypatch):
    live = hereford_live()
    rec = ask(Q, HUGH, ["place of death"], live, monkeypatch)
    assert rec["verified"] and normalize(rec["answer"]) == "hereford", rec
    assert rec["id_read"] == {"qid": "Q711383", "pid": "P20", "source": "live", "statements": 1}
    assert live.asked                                       # the walk asked the live source, pinned on the item


def test_with_the_relation_flag_alone_the_walk_is_todays(monkeypatch):
    rec = ask(Q, HUGH, ["place of death"], hereford_live(), monkeypatch, flags=("CB_PLACE_RELATION",))
    assert normalize(rec["answer"] or "") == "hereford england" and "id_read" not in rec   # the world first, as 0156 read


def test_off_nothing_here_runs(monkeypatch):
    for f in ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        monkeypatch.delenv(f, raising=False)
    assert id_read.seed_norm(Q, normalize) is normalize
    assert not id_read.stopped(Q) and not id_read.placed({"placed_relation": {"case": "placed"}})
    rec = ask(Q, HUGH, ["place of death"], hereford_live(), monkeypatch, flags=())
    assert "id_read" not in rec and "placed_relation" not in rec and normalize(rec["answer"]) == "hereford england"


def test_no_statement_is_refused_and_no_world_is_read(monkeypatch):
    live = Live({"Q711383": {"P31": [ITEM]}}, {HUGH: ["hereford is the place of death of hugh despenser the younger"]})
    rec = ask(Q, HUGH, ["place of death"], live, monkeypatch)
    assert rec["answer"] is None and not rec["verified"] and rec["reason"] == "no_statement", rec
    assert rec["id_read"]["source"] == "live" and rec["id_read"]["statements"] == 0
    assert live.asked == [] and "hereford england" not in str(rec.get("trace"))   # neither the source's facts nor wikikg


@pytest.mark.parametrize("why", ["failed", "error_body", "offline"])
def test_the_live_source_unread_the_store_answers_and_says_why(why, monkeypatch):
    rec = ask(Q, HUGH, ["place of death"], hereford_live(down=why), monkeypatch)
    assert rec["verified"] and rec["answer"] == "Hereford", rec
    assert rec["id_read"] == {"qid": "Q711383", "pid": "P20", "source": "store", "why": why, "statements": 1}


def test_the_live_source_unread_and_no_statement_in_the_store_refuses(monkeypatch):
    store = IdStore({HUGH: {"Q711383"}}, {"Q711383": {"P20"}}, {})
    rec = ask(Q, HUGH, ["place of death"], hereford_live(down="failed"), monkeypatch, store=store)
    assert rec["answer"] is None and rec["reason"] == "no_statement" and rec["id_read"]["source"] == "store"


def test_a_placed_name_keeps_its_initial_and_is_walked_on_its_own_item(monkeypatch):
    q = "What was the date of birth of A. Austin Tate?"
    store = IdStore({"a austin tate": {"Q1"}, "austin tate": {"Q2"}}, {"Q1": {"P569"}, "Q2": {"P569"}})
    day = {"rank": "normal", "mainsnak": {"datavalue": {"type": "time", "value": {"time": "+1950-01-01T00:00:00Z"}}}}
    live = Live({"Q1": {"P569": [day]}}, {"austin tate": ["1950-01-01 is the date of birth of a austin tate"]})
    rec = ask(q, "A. Austin Tate", ["date of birth"], live, monkeypatch, store=store,
              last={"question": q, "placed": ["A. Austin Tate"], "how": "runs"})
    assert rec["seed"] == "a austin tate" and rec["placed_relation"]["qid"] == "Q1", rec
    assert rec["verified"] and rec["answer"] == "1950-01-01" and rec["id_read"]["qid"] == "Q1"
    stripped = ask(q, "A. Austin Tate", ["date of birth"], live, monkeypatch, store=store,
                   last={"question": "another question", "placed": ["A. Austin Tate"]})
    assert stripped["seed"] == "austin tate" and "id_read" not in stripped       # not this turn's placement: as today


def test_a_stopped_placement_walks_nothing(monkeypatch):
    q = "What was the place of birth of M. Gunjan Walia?"
    live = Live({}, {"m": ["delhi is the place of birth of m"]})
    last = {"question": q, "placed": [], "how": "runs+stopped", "stopped": ["Gunjan Walia", "M"]}
    rec = ask(q, "m", ["place of birth"], live, monkeypatch, flags=("CB_PLACE_SUBJECT",), last=last)
    assert rec["answer"] is None and rec["reason"] == "placement_stopped" and live.asked == [], rec
    off = ask(q, "m", ["place of birth"], live, monkeypatch, flags=(), last=last)
    assert off["reason"] != "placement_stopped" and live.asked                    # off: the seat's seed is walked


def test_a_stop_where_the_seat_wrote_no_plan_keeps_its_reason(monkeypatch):
    q = "What was the place of birth of M. Gunjan Walia?"
    last = {"question": q, "placed": [], "how": "runs+stopped", "stopped": ["Gunjan Walia", "M"]}
    rec = ask(q, "", [], Live({}, {}), monkeypatch, flags=("CB_PLACE_SUBJECT",), last=last)
    assert rec["answer"] is None and rec["reason"] == "no_plan", rec       # nothing to stop: the emitter's gap, as today


def test_the_record_splits_a_fact_read_by_id_on_the_relation_the_source_stated(monkeypatch, tmp_path):
    """The history's learned facts keep the source's relation ('date of birth', not 'date'), as when the walk learns
    into the loop's world: the bench's fetched facts and the changed-fact count read it."""
    q = "What was the date of birth of A. Austin Tate?"
    store = IdStore({"a austin tate": {"Q1"}}, {"Q1": {"P569"}})
    day = {"rank": "normal", "mainsnak": {"datavalue": {"type": "time", "value": {"time": "+1950-01-01T00:00:00Z"}}}}

    class Typed(Live):
        def facts(self, entity, relations=None, via=None):
            self.asked.append(entity)
            return [Triple(obj="1950-01-01", rel="date of birth", subj="A. Austin Tate")]
    rec = ask(q, "A. Austin Tate", ["date of birth"], Typed({"Q1": {"P569": [day]}}, {}), monkeypatch, store=store,
              last={"question": q, "placed": ["A. Austin Tate"], "how": "runs"},
              world=["1999 is the date of the founding", "2001 is the date of the treaty"], history_path=str(tmp_path / "h.jsonl"))
    assert rec["verified"] and rec["id_read"]["source"] == "live", rec
    import json
    line = json.loads((tmp_path / "h.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert [x["rel"] for x in line["learned"] if x["status"] == "accepted"] == ["date of birth"]
