"""Order 0162, item 6's undo (validation/reset_0162.py), proof (a) on made cases: a store marked, grown and undone
equals one built fresh, field by field, and parses the next fact as the fresh one does; through the ask loop, a
question asked after the undo takes the path it took on the fresh store, and the census is the mark's; the source's
links (a boot reads them from disk) are kept; an attribute added since the mark, a rebound global, a closure cell
and a context variable are put back."""
from __future__ import annotations

import contextvars
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import reset_0162 as R  # noqa: E402
from cubbyllm.reasoning import first_ask as FA  # noqa: E402
from cubbyllm.reasoning import place_relation as PR  # noqa: E402
from cubbyllm.reasoning import plan_verify as V  # noqa: E402
from cubbyllm.reasoning.plan_verify import StoreRelations  # noqa: E402
from cubbyllm.worlds.base import FactStore  # noqa: E402

BOOT = ["1066 is the date of hastings", "1066 is the occurred on of hastings", "paris is the capital of france",
        "lyon is the place of birth of ann ito"]
GROW = ["1918-06-04 is the date of birth of vincent fago", "1914-11-28 is the date of birth of jordan harrod",
        "1215 is the date of magna carta", "wajima is the place of birth of zuiho yamaguchi"]


def fields(s: FactStore, k: StoreRelations) -> dict:
    ix = s.index
    lists = lambda d: {key: list(v) for key, v in d.items() if v}                     # noqa: E731
    return {"texts": list(s.texts), "seen": set(s._seen), "post": {t: list(a) for t, a in s._post.items()},
            "times": dict(s.times), "prov": dict(s.provenance), "tail": lists(ix._by_tail), "subj": lists(ix._by_subj),
            "obj": lists(ix._by_obj), "rel_n": dict(ix._rel_n), "reused": set(ix._reused), "ix_seen": set(ix._seen),
            "n": (ix.n_facts, ix.n_parsed), "keys": (len(ix._by_tail), len(ix._by_subj), len(ix._by_obj)),
            "known": (set(k._rels), dict(k._n), k.n_parsed)}


def test_a_store_marked_grown_and_undone_equals_one_built_fresh():
    s, k = FactStore(BOOT), StoreRelations(BOOT)
    m = R.Mark(s, k, modules=False)
    for f in GROW:
        s.add(f); k.add(f)
        s.times[s._key(f)] = {"point": "1918"}; s.provenance[s._key(f)] = "wikidata"
    s.index._by_subj["nobody"]                                     # a lookup's empty key, as hop() leaves them
    got = m.undo()
    assert got["changed"] and got["seconds"] >= 0
    fresh_s, fresh_k = FactStore(BOOT), StoreRelations(BOOT)
    assert fields(s, k) == fields(fresh_s, fresh_k)
    f = "1300 is the date of birth of dante"                       # parsed as the fresh store parses it (_reused)
    assert s.index.add(f) == fresh_s.index.add(f)


@pytest.fixture
def loop(monkeypatch):
    from test_ask import FakeEmitter
    from test_first_ask_0162 import TABLE, Table
    from test_place_relation import Store
    from test_place_relation_loop import Counting, exact_vm
    from ask import AskLoop
    for flag, v in (("CB_FIRST_ASK", "1"), ("CB_EVENT_WORDINGS", "1"), ("CB_PLACE_RELATION", "0")):
        monkeypatch.setenv(flag, v)
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    monkeypatch.setattr(PR, "STORE", Store(items={}))

    class Source(Counting):
        relations = Table.relations
        wordings = Table.wordings
    asks = {f"What is the date of birth of {n}?": (n, ["date of birth"]) for n in ("Vincent Fago", "Jordan Harrod")}
    asks["What is the place of birth of Zuiho Yamaguchi?"] = ("Zuiho Yamaguchi", ["place of birth"])
    facts = {"vincent fago": [GROW[0]], "jordan harrod": [GROW[1]], "zuiho yamaguchi": [GROW[3]]}
    lp = AskLoop(FakeEmitter(asks), world=FactStore(list(BOOT)), source=Source(facts), lexicon=False,
                 run_fn=exact_vm(), everyday=False)
    yield lp
    V.PLACED.set(None); FA.PIN.set(None); PR._ITEM.pin = None


def test_through_the_loop_a_question_after_the_undo_takes_the_fresh_store_s_path(loop):
    c, a, b = ("What is the date of birth of Vincent Fago?", "What is the date of birth of Jordan Harrod?",
               "What is the place of birth of Zuiho Yamaguchi?")
    m = R.Mark(loop)
    try:
        first = loop.ask(c)
        assert first["verified"] and first["answer"] == "1918-06-04"
        loop.ask(a); loop.ask(b)
        got = m.undo()
        assert any("FactStore" in lab or "TripleIndex" in lab for lab in got["changed"]), got
        assert R.census(loop) == m.census                          # proof (b), modules first imported since included
        again = loop.ask(c)
        assert R.path(again) == R.path(first)
        without = loop.ask(c)                                      # no undo: the store holds him now
        assert R.path(without) != R.path(first)
    finally:
        m.close()
    assert m._watch not in sys.meta_path


def test_the_source_s_links_are_kept_as_a_boot_would_read_them():
    class WikidataSource:
        __module__ = "cubbyllm.sources.wikidata"
    src = WikidataSource(); src.links = {"a": ["Q1"]}; src.cache = {"x": 1}
    m = R.Mark(src, modules=False)
    src.links["b"] = ["Q2"]; src.cache["y"] = 2
    m.undo()
    assert src.links == {"a": ["Q1"], "b": ["Q2"]} and src.cache == {"x": 1}


CV = contextvars.ContextVar("cv_0162", default=None)


def test_an_added_attribute_a_rebound_or_new_global_a_cell_and_a_context_variable_are_put_back(monkeypatch):
    import types as T
    mod = T.ModuleType("cubbyllm._reset_probe_0162"); mod.TABLE = None; mod.CV = CV
    monkeypatch.setitem(sys.modules, mod.__name__, mod)
    box = {"n": 0}

    def counter():
        return box
    counter.__module__ = mod.__name__; mod.counter = counter

    class Thing:
        __module__ = mod.__name__
    t = Thing(); t.a = [1]; mod.thing = t
    CV.set("mark")
    m = R.Mark()
    m.close()
    t.a.append(2); t.b = 3; mod.TABLE = {"loaded": 1}; box["n"] = 5; CV.set("later")
    mod.LATER = {"set": "after the mark"}; Thing.seen = ["x"]                # first set after the mark
    m.undo()
    assert t.a == [1] and not hasattr(t, "b") and mod.TABLE is None and box == {"n": 0} and CV.get() == "mark"
    assert not hasattr(mod, "LATER") and not hasattr(Thing, "seen") and mod.counter is counter


def test_a_module_first_imported_after_the_mark_goes_back_to_its_import_state(tmp_path, monkeypatch):
    pkg = tmp_path / "probe0162"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("STATE = {'n': 0}\nSEEN = []\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(R, "OWN", R.OWN + ("probe0162",))
    m = R.Mark()
    try:
        import probe0162
        probe0162.STATE["n"] = 7; probe0162.SEEN.append("row"); probe0162.STATE = {"rebound": 1}
        m.undo()
        assert m.adopted == ["probe0162"] and probe0162.STATE == {"n": 0} and probe0162.SEEN == []
        assert R.census() == m.census
    finally:
        m.close()
        sys.modules.pop("probe0162", None)
