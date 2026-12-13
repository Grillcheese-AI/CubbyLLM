"""Order 0136: a failed label batch split and named, a self-statement never a fact, the cold tier checked before a
run. Fixtures only (no store, no network)."""
from __future__ import annotations

import json
import types

import pytest

from cubbyllm.reasoning import store_guards as G
from cubbyllm.reasoning.planner import QuestionPlan, Triple


def store_ask(bad: set[str], labels: dict[str, str]):
    """A fake `wdstore serve`: a labels batch holding a bad id fails whole, as the store's does."""
    calls = []

    def ask(req):
        calls.append(req)
        if req["op"] == "labels":
            if bad & set(req["ids"]):
                return {"error": "the id table names a missing chunk"}
            return {i: labels[i] for i in req["ids"] if i in labels}
        return {}
    ask.calls = calls
    return ask


LABELS = {f"Q{i}": f"item {i}" for i in range(1, 41)}


@pytest.fixture
def guards_on(monkeypatch):
    monkeypatch.setenv("CB_STORE_GUARDS", "1")


def test_a_failed_batch_gives_every_other_label_and_names_the_bad_id():
    ask = store_ask({"Q17"}, LABELS)
    got, failed = G.read_labels(ask, sorted(LABELS), "en")
    assert failed == ["Q17"] and set(got) == set(LABELS) - {"Q17"}
    assert len(ask.calls) <= 2 * 6 + 1                   # halves down to one id: about 2 log2(n) calls


def _world(ask):
    from cubbyllm.worlds.wd_store_world import WdStoreWorld
    w = types.SimpleNamespace(ask=ask, name="wdstore")
    return w, (lambda ids: WdStoreWorld._labels(w, ids))


def test_off_the_store_world_loses_the_whole_batch_as_before(monkeypatch):
    monkeypatch.delenv("CB_STORE_GUARDS", raising=False)
    w, labels = _world(store_ask({"Q17"}, LABELS))
    got = labels(list(LABELS))                           # today's: every id's label lost (the error's text is kept
    assert not set(got) & set(LABELS) and not hasattr(w, "label_failures")   # under "error", no id's)


def test_on_the_store_world_keeps_the_others_and_remembers_the_failure(guards_on):
    w, labels = _world(store_ask({"Q17"}, LABELS))
    got = labels(list(LABELS))
    assert set(got) == set(LABELS) - {"Q17"}
    assert w.label_failures == ["Q17"] and w.label_failed_n == 1


def test_the_turn_record_names_the_ids_that_failed_during_it(guards_on):
    w, labels = _world(store_ask({"Q17", "Q30"}, LABELS))
    stack = types.SimpleNamespace(primary=types.SimpleNamespace(), others=[w])
    loop = types.SimpleNamespace(world=stack)
    labels(["Q1", "Q17"])                                # an earlier turn's failure is not this turn's
    before, rec = G.mark(loop), {}
    labels(["Q2", "Q30", "Q3"])
    G.note(loop, rec, before)
    assert rec["store_faults"] == [{"world": "wdstore", "id": "Q30", "op": "labels"}]
    quiet = {}
    G.note(loop, quiet, G.mark(loop))
    assert "store_faults" not in quiet                   # nothing failed: the record is as before


def test_a_self_statement_is_no_fact_only_with_the_flag(monkeypatch):
    t = Triple(obj="burundi", rel="country", subj="Burundi")
    monkeypatch.delenv("CB_STORE_GUARDS", raising=False)
    assert not G.self_statement(t)
    monkeypatch.setenv("CB_STORE_GUARDS", "1")
    assert G.self_statement(t) and not G.self_statement(Triple(obj="Africa", rel="continent", subj="Burundi"))
    assert G.self_value("Q967", {"value": {"entity": "Q967"}}) and not G.self_value("Q967", {"value": {"entity": "Q15"}})


def _walk(monkeypatch, on: bool):
    from cubbyllm.reasoning import pipeline
    if on:
        monkeypatch.setenv("CB_STORE_GUARDS", "1")
    else:
        monkeypatch.delenv("CB_STORE_GUARDS", raising=False)
    plan = QuestionPlan(relations=[None], tail="country of burundi", n_hop=1)
    t = Triple(obj="Burundi", rel="country", subj="Burundi")
    lookup = lambda plan, hop, entity: [("Burundi is the country of Burundi", t)]   # noqa: E731
    retrieve = lambda query, k: [(1.0, "Burundi is the country of Burundi")]      # noqa: E731
    return pipeline._walk(plan, retrieve, 0.5, 3, [0], [], set(), lookup=lookup)


def test_the_walk_finds_nothing_in_a_self_statement_with_the_flag(monkeypatch):
    assert _walk(monkeypatch, on=False) is not None      # off: spoken as today
    assert _walk(monkeypatch, on=True) is None           # on: the hop has found nothing (lookup and search)


def test_the_cold_check_names_a_missing_folder_and_no_path(tmp_path):
    from cubby_serve.wd_world import COLD_ITEM, cold_check
    store, cold = tmp_path / "store", tmp_path / "cold_moved"
    store.mkdir()
    (store / "cold_dir.txt").write_text(str(cold), encoding="utf-8")
    good = lambda req: {COLD_ITEM: {"cold": True, "label": "The Long Shadow of Constantine"}}   # noqa: E731
    msg = cold_check(str(store), good)
    assert msg and "cold_dir.txt" in msg and str(tmp_path) not in msg
    cold.mkdir()
    assert cold_check(str(store), good) is None
    assert "does not read" in cold_check(str(store), lambda req: {"error": "missing chunk"})
    assert cold_check(str(store), lambda req: {"error": "x"}, cold_statements=0) is None   # a store with no cold tier


def _build(tmp_path, monkeypatch, cold_ok: bool, strict: bool):
    import cubby_serve.board.store_client as sc
    import cubbyllm.worlds.wd_store_world as wsw
    from cubby_serve import wd_world
    store = tmp_path / "store"
    store.mkdir()
    (store / "manifest.json").write_text(json.dumps({"dump_date": "2025-12-29", "counts": {"statements_cold": 5}}))
    (store / "cold_dir.txt").write_text(str(tmp_path / ("cold" if cold_ok else "gone")), encoding="utf-8")
    (tmp_path / "cold").mkdir()
    exe = tmp_path / "wdstore.exe"
    exe.write_text("")
    monkeypatch.setenv("CUBBY_WD_STORE", str(store))
    monkeypatch.setenv("CUBBY_WDSTORE_EXE", str(exe))
    ask = lambda req: {wd_world.COLD_ITEM: {"cold": True, "label": "x"}}   # noqa: E731
    monkeypatch.setattr(sc, "StoreClient", lambda exe, store: types.SimpleNamespace(ask=ask))

    class World:
        def __init__(self, ask, *a, **k):
            self.ask, self.state, self._kinds, self._cues, self._roots = ask, "s", None, None, None

        def relations(self):
            return ["country"]
    monkeypatch.setattr(wsw, "WdStoreWorld", World)
    said = []
    return wd_world.build(said.append, strict=strict), said


def test_a_run_stops_and_the_boot_says_so_when_the_cold_tier_is_missing(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="cold tier is missing"):
        _build(tmp_path, monkeypatch, cold_ok=False, strict=True)


def test_the_boot_logs_a_missing_cold_tier_and_goes_on(tmp_path, monkeypatch):
    world, said = _build(tmp_path, monkeypatch, cold_ok=False, strict=False)
    assert world is not None and any("WARNING" in s and "cold tier is missing" in s for s in said)


def test_a_store_whose_cold_tier_answers_mounts_quietly(tmp_path, monkeypatch):
    world, said = _build(tmp_path, monkeypatch, cold_ok=True, strict=True)
    assert world is not None and not any("WARNING" in s for s in said)


def test_a_copied_fact_is_dated_by_the_world_behind_only_with_the_flag(monkeypatch):
    fact = "Burundi is the country of Burundi"

    class Behind:
        snapshot = "2025"

        def __contains__(self, f):
            return f == fact
    stack = types.SimpleNamespace(primary=set(), others=[Behind()])
    stack.held_by = lambda f: None if f in stack.primary else next((o for o in stack.others if f in o), None)
    assert G.holder(stack, fact) is stack.others[0]     # the store's alone: as today
    monkeypatch.delenv("CB_STORE_GUARDS", raising=False)
    G.copied(stack, fact)                                # learn.py's duplicate rule copies it into the first world
    stack.primary.add(fact)
    assert G.holder(stack, fact) is None                 # off: "the first world's own", no date (the hedge)
    monkeypatch.setenv("CB_STORE_GUARDS", "1")
    G.copied(stack, fact)
    assert G.holder(stack, fact) is stack.others[0]      # on: the store's, "as of 2025"
    stack.primary.add("Gitega is the capital of Burundi")   # the first world's own fact stays its own
    assert G.holder(stack, "Gitega is the capital of Burundi") is None
