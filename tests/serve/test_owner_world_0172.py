"""Order 0172 (reopened; Cowork, 2026-12-28 00:37): the owner's overlay of the ask loop's world reads as one world
holding both would, and writes only to the owner's part."""
from __future__ import annotations

from cubby_serve.owner_world import OverlayFacts, OverlayIndex, overlay
from cubbyllm.reasoning.index import TripleIndex
from cubbyllm.reasoning.planner import parse_question
from cubbyllm.worlds.base import FactStore

SHARED = ["united stated is the country of citizenship of cynthia basinet", "united stated is the country united stated is in",
          "berlin is the capital of germany", "paris is the capital of france", "rome is the capital of italy"]
FETCHED = ["oceania portal is the continent of united stated", "canada is the country of citizenship of cynthia basinet",
           "Michelle Obama is the spouse of obama", "madrid is the capital of spain"]
QUESTIONS = ["What is the continent of the country of the country of citizenship of cynthia basinet?",
             "What is the capital of spain?", "Who is the spouse of obama?", "What is the capital of germany?"]


def _both():
    one = TripleIndex(SHARED)
    for f in FETCHED:
        one.add(f)
    shared = TripleIndex(SHARED)
    ov = OverlayIndex(TripleIndex(), shared)
    for f in FETCHED:
        ov.add(f)
    return one, ov, shared


def test_the_overlay_index_reads_as_one_index_holding_both():
    one, ov, _shared = _both()
    for q in QUESTIONS:
        plan = parse_question(q)
        for hop, ent in ((0, None), (1, "united stated"), (2, "united stated"), (1, "obama")):
            if hop < len(plan.relations):
                assert ov.hop(plan, hop, ent) == one.hop(plan, hop, ent), (q, hop)
        assert ov.hop(plan, 0, None) or q == QUESTIONS[0]
    for name in ("united stated", "obama", "spain", "cynthia basinet"):
        assert ov.about(name) == one.about(name) and ov.by_object(name) == one.by_object(name)
    assert ov.relations() == one.relations() and len(ov) == len(one) and ov.n_facts == one.n_facts
    assert ov.paths("cynthia basinet", "oceania portal") == one.paths("cynthia basinet", "oceania portal")
    assert all(f in ov for f in SHARED + FETCHED) and "x is the y of z" not in ov


def test_the_overlay_index_writes_only_the_owners_part():
    _one, ov, shared = _both()
    before = (set(shared._seen), dict(shared._rel_n), set(shared._reused))
    ov.declare_relation("date of birth")
    ov.add("1961-08-04 is the date of birth of obama")
    assert (set(shared._seen), dict(shared._rel_n), set(shared._reused)) == before
    assert not any("obama" in k for k in list(shared._by_subj) + list(shared._by_tail) + list(shared._seen))
    assert "date of birth" in ov._reused and "date of birth" not in shared._reused


def _world():
    w = FactStore(SHARED, name="wiki")
    w.provenance["paris is the capital of france"] = "wikidata"
    w.times["paris is the capital of france"] = {"start": "1944"}
    return w


def test_the_overlay_world_reads_both_and_writes_the_owners():
    shared = _world()
    ov = OverlayFacts(shared)
    assert ov.add("Michelle Obama is the spouse of obama") and not ov.add("berlin is the capital of germany")
    ov.provenance["Michelle Obama is the spouse of obama"] = "wikidata"
    ov.times.setdefault("Michelle Obama is the spouse of obama", {"start": "1992"})
    ov.provenance.setdefault("paris is the capital of france", "else")
    assert "Michelle Obama is the spouse of obama" in ov and "berlin is the capital of germany" in ov
    assert list(ov.texts) == SHARED + ["Michelle Obama is the spouse of obama"] and len(ov) == len(SHARED) + 1
    assert ov.texts[-1] == "Michelle Obama is the spouse of obama" and ov.texts[0] == SHARED[0]
    assert ov.provenance.get("paris is the capital of france") == "wikidata"         # the shared world's, read through
    assert ov.times["paris is the capital of france"] == {"start": "1944"} and len(ov.times) == 2
    assert ov.lookup(parse_question("Who is the spouse of obama?"), 0, None)[0][0] == "Michelle Obama is the spouse of obama"
    assert [t for _s, t in ov("spouse of obama", 2)][0] == "Michelle Obama is the spouse of obama"
    assert ov.name == "wiki" and ov._key("  a  b ") == "a b"
    # the shared world is as it was: no fact, provenance, time or index entry of the owner's
    assert list(shared.texts) == SHARED and set(shared.provenance) == set(shared.times) == {"paris is the capital of france"}
    assert "Michelle Obama is the spouse of obama" not in shared and shared.index.about("obama") == []


def test_a_stores_world_keeps_its_worlds_behind_with_the_overlay_first():
    from cubbyllm.worlds.hdc_store import Stores

    class Behind:                                    # a read-only world behind (as HdcWorld): its facts, its name
        name, provenance_name = "behind", "behind"
        facts = {"lisbon is the capital of portugal"}
        _by_subj = _by_obj = {}

        def __contains__(self, f):
            return f in self.facts

        def hop(self, plan, hop, entity):
            return []

        def relations(self):
            return {}
    behind = Behind()
    shared = Stores(_world(), behind)
    ov = overlay(shared)
    assert isinstance(ov, Stores) and ov.others == [behind] and ov.base is shared and isinstance(ov.primary, OverlayFacts)
    assert ov.add("Michelle Obama is the spouse of obama") and "Michelle Obama is the spouse of obama" not in shared
    assert ov.held_by("lisbon is the capital of portugal") is behind and ov.held_by("paris is the capital of france") is None
    assert ov.held_by("Michelle Obama is the spouse of obama") is None
    assert ov.provenance.get("lisbon is the capital of portugal") == "behind"
    assert ov.times["paris is the capital of france"] == {"start": "1944"}



def _plan(seed):
    return ('function plan(): str {\n    bind frame, SEED, "' + seed + '";\n    bind frame, HOP1, "country of citizenship";\n'
            '    bind frame, HOP2, "capital";\n    return recover(frame, SEED);\n}\n')


def test_two_sessions_one_spelling_never_reaches_the_other():
    """Cowork 00:37: A asks with a spelling of their own; B's world, index, provenance, times and prompts hold none
    of it, and B's own question about the same person is still answered."""
    import collections
    import pathlib
    import sys
    from types import SimpleNamespace
    root = pathlib.Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "validation")]
    from test_pipeline_plan_refusal import faithful_vm
    from test_search_learn import DictSource
    from cubby_serve import api_sessions, learned_scope
    from cubbyllm.reasoning.ask import AskLoop
    qa, qb = (f"What is the capital of the country of citizenship of {n}?" for n in ("barak obama", "Barack Obama"))
    prompts, now = collections.defaultdict(list), {}

    class Emitter:
        def emit(self, prompt, max_new_tokens=300, **kw):
            prompts[now["who"]].append(prompt)
            return _plan("barak obama" if "barak" in prompt else "barack obama")

    src = DictSource({n: [f"united states is the country of citizenship of {n}"] for n in ("barak obama", "barack obama")})
    world = FactStore(SHARED + ["washington is the capital of united states"], name="wiki")
    loop = AskLoop(Emitter(), world=world, source=src, lexicon=False, run_fn=faithful_vm([]))
    brain, held, got = SimpleNamespace(ask_loop=loop), collections.OrderedDict(), {}
    for who, q in (("a", qa), ("b", qb)):
        now["who"] = who
        with learned_scope.scoped(brain, who, api_sessions.Session(None, None), held):
            got[who] = loop.ask(q)
    assert loop.world is world                                   # put back after each turn
    assert got["a"]["verified"] and got["b"]["verified"], got
    assert got["a"]["answer"] == got["b"]["answer"] == "washington" and src.calls == ["barak obama", "barack obama"]
    spelled, b_world = "barak", held[("session", "b")]["fetched"]
    for what, xs in (("texts", list(b_world.texts) + list(world.texts)),
                     ("index", list(b_world.index._seen) + list(world.index._seen)),
                     ("provenance and times", [*b_world.provenance, *b_world.times, *world.provenance, *world.times]),
                     ("B's prompts", prompts["b"])):
        assert not any(spelled in x for x in xs), (what, [x for x in xs if spelled in x])
    assert any(spelled in x for x in held[("session", "a")]["fetched"].own.texts)      # A's own overlay holds it


SURFACE = ("_aside", "_key", "_snap", "add", "clear_withheld", "cued", "decision", "held_by", "lookup", "loose", "name",
           "namesakes", "others", "pick_by", "pinned", "primary", "withheld", "texts", "times", "provenance", "index")


def test_every_read_the_loop_makes_off_its_world_reads_through_the_overlay_and_writes_nothing_shared():
    """The surface recorded over the 40 AskLoop test files (every attribute the loop reads off its world): each is
    there on the overlay exactly when it is on the world, the data the same; the hash learn keeps (`_snap`) and the
    index's own sets are read through and written to the owner's."""
    from cubbyllm.reasoning import learn
    from cubbyllm.worlds.hdc_store import Stores
    for shared in (_world(), Stores(_world())):
        ov = overlay(shared)
        for name in SURFACE:
            assert hasattr(ov, name) == hasattr(shared, name), name
        assert list(ov.texts) == list(shared.texts) and dict(ov.provenance) == dict(shared.provenance)
        assert dict(ov.times) == dict(shared.times) and getattr(ov, "name", None) == getattr(shared, "name", None)
        before = learn.snapshot(shared)
        assert learn.snapshot(ov) == before                 # the same facts, the same fingerprint
        ov.add("Michelle Obama is the spouse of obama")
        one = FactStore(SHARED + ["Michelle Obama is the spouse of obama"], name="wiki")
        assert learn.snapshot(ov) == learn.snapshot(one) and learn.snapshot(shared) == before
        idx = ov.index if not isinstance(ov, Stores) else ov.primary.index
        sidx = shared.index if not isinstance(shared, Stores) else shared.primary.index
        assert "michelle obama is the spouse of obama" in {k.lower() for k in idx._seen} and len(sidx._seen) == len(SHARED)
        assert set(idx._by_subj.get("obama", [])) and "obama" not in sidx._by_subj
