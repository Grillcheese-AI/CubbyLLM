"""Order 0017: a claim's verdict from the ask loop's certified answer. Yes only when the loop certifies X; no only
on positive evidence (one value at a time, another certified, the tense allowing it); not quite only as a no whose X
S holds under another relation; can't confirm for everything else, absence first of all. The same verdict for the
three phrasings of a claim, EN and FR."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import claim_turn as CT
from cubbyllm.worlds.base import FactStore

FR = {"capitale": "capital"}


def _world(*extra, changes=()):
    s = FactStore()
    for t in ["Paris is the capital of France", "Canberra is the capital of Australia",
              "Salzburg is the place of birth of Mozart", "Vienna is the place of death of Mozart",
              "mathematician is the occupation of Ada Lovelace", "writer is the occupation of Ada Lovelace",
              "Keir Starmer is the head of government of United Kingdom",
              "English is the official language of Canada", "French is the official language of Canada", *extra]:
        s.add(t)
    s.time_sensitive = set(changes)
    return s


def _loop(answers: dict, tier=None, reply=None, values=True):
    """A fake ask loop; ``values``: its record lists the last hop's values (``hop_values``), as the served loop's
    does not yet (then there is no "no")."""
    asked = []

    def ask(q):
        asked.append(q)
        a = answers.get(q)
        rec = {"answer": a, "verified": a is not None, "tier": tier, "reply": reply or (f"{a}." if a else None),
               "reason": None if a else "fact_missing"}
        if values and a is not None:
            rec["hop_values"] = [a]
        if a is not None:                               # the loop's fact: "<a> is the <R> of <S>"
            rec["trace"] = [f"{a} is the {q[len('What was the '):-1] if q.startswith('What was') else q[len('What is the '):-1]}"]
        return rec
    ask.asked = asked
    return ask


@pytest.fixture(autouse=True)
def _functional(monkeypatch):
    monkeypatch.setattr(CT, "functional", lambda: frozenset({"capital", "place of birth", "place of death",
                                                             "head of government"}))


ALIASES = {"erevan": "Q1953", "yerevan": "Q1953", "atchison kansas": "Q753949", "atchison": "Q753949"}


def _ids(text):
    """A fake item lookup: every name is its own item, but for a few aliases; "Nowhere" names none."""
    from cubbyllm.reasoning.planner import normalize
    n = normalize(text)
    return set() if n == "nowhere" else {ALIASES.get(n, n)}


WITHIN = {"malaga": {"province of malaga", "andalusia", "spain"}, "ajaccio": {"corse du sud", "corsica", "france"}}


def _within(q):
    return WITHIN.get(q, set())


def _v(text, ask, world=None, ids=_ids, within=_within):
    return CT.verdict(text, world if world is not None else _world(), ask, fr_table=FR, ids=ids, within=within)


@pytest.fixture(autouse=True)
def _subjects(monkeypatch):
    """The worlds' fact_items: the subject of "<v> is the <R> of <S>" is S's own item, as _ids names it."""
    monkeypatch.setattr(CT, "_subject_items", lambda worlds, fact: _ids(fact.rsplit(" of ", 1)[-1]) if fact else set())


@pytest.mark.parametrize("texts", [
    ("Is Paris the capital of France?", "Paris is the capital of France, isn't it?",
     "Paris is the capital of France, right?", "Paris est la capitale de la France, n'est-ce pas ?",
     "Est-ce que Paris est la capitale de la France ?", "Paris est bien la capitale de la France ?"),
])
def test_yes_is_the_loops_certified_answer_and_the_same_for_every_phrasing(texts):
    ask = _loop({"What is the capital of France?": "Paris"})
    got = [_v(t, ask) for t in texts]
    assert {g["verdict"] for g in got} == {"yes"} and set(ask.asked) == {"What is the capital of France?"}
    assert got[0]["reply"] == "Yes: Paris is the capital of France."
    assert got[3]["reply"] == "Oui : Paris est la capitale de France."


def test_no_needs_one_value_at_a_time_and_another_certified():
    ask = _loop({"What is the capital of Australia?": "Canberra"})
    for t in ("Is Melbourne the capital of Australia?", "Melbourne is the capital of Australia, right?"):
        r = _v(t, ask)
        assert (r["verdict"], r["held_value"]) == ("no", "Canberra")
        assert r["reply"] == "No: the capital of Australia is Canberra."


def test_was_on_a_relation_that_changes_is_never_a_no():
    r = _v("Was Melbourne the capital of Australia?", _loop({"What was the capital of Australia?": "Canberra"}))
    assert (r["verdict"], r["why"]) == ("cant_confirm", "past_changes")


def test_not_quite_is_a_no_whose_value_s_holds_under_another_relation():
    r = _v("Was Vienna the place of birth of Mozart?", _loop({"What was the place of birth of Mozart?": "Salzburg"}))
    assert (r["verdict"], r["near"]) == ("not_quite", ("place of death", "Vienna"))
    assert r["reply"] == ("Not quite: Vienna was the place of death of Mozart; "
                          "the place of birth of Mozart was Salzburg.")
    no = _v("Was Linz the place of birth of Mozart?", _loop({"What was the place of birth of Mozart?": "Salzburg"}))
    assert no["verdict"] == "no"                           # fixed in time: the past may be a no


@pytest.mark.parametrize("text, ask, why", [
    ("Is Lima the capital of Peru?", _loop({}), "fact_missing"),                 # absence is never a no
    ("Is Lyon the capital of France?", _loop({}), "fact_missing"),               # the loop refused
    ("Is Spanish the official language of Canada?",                             # several values: never a no
     _loop({"What is the official language of Canada?": "English"}), "several_values"),
])
def test_everything_else_is_cant_confirm(text, ask, why):
    r = _v(text, ask)
    assert (r["verdict"], r["why"], r["reply"]) == ("cant_confirm", why, None)


def test_a_value_the_worlds_also_hold_for_the_pair_is_never_a_no():
    ask = _loop({"What is the capital of France?": "Paris"})
    r = _v("Is Versailles the capital of France?", ask, _world("Versailles is the capital of France"))
    assert (r["verdict"], r["why"]) == ("cant_confirm", "x_held")


def test_a_present_claim_on_a_value_that_changes_is_yes_only_as_of_the_loops_date():
    q = "What is the head of government of United Kingdom?"
    text = "Is Keir Starmer the head of government of United Kingdom?"
    w = _world(changes={"head of government"})
    plain = _v(text, _loop({q: "Keir Starmer"}), w)
    assert (plain["verdict"], plain["why"]) == ("cant_confirm", "changes_undated")
    dated = _v(text, _loop({q: "Keir Starmer"}, tier="as_of", reply="As of 2025, Keir Starmer."), w)
    assert (dated["verdict"], dated["as_of"]) == ("yes", "2025")
    assert dated["reply"] == "As of 2025, yes: Keir Starmer is the head of government of United Kingdom."
    other = _v("Is Rishi Sunak the head of government of United Kingdom?",
               _loop({q: "Keir Starmer"}, tier="as_of", reply="As of 2025, Keir Starmer."), w)
    assert other["reply"] == "As of 2025, no: the head of government of United Kingdom is Keir Starmer."


def test_one_account_alone_is_said_as_an_account():
    r = _v("Is Paris the capital of France?", _loop({"What is the capital of France?": "Paris"}, tier="attributed"))
    assert r["verdict"] == "yes" and r["reply"] == "One account says Yes: Paris is the capital of France."


def test_without_the_fetched_list_nothing_is_ever_a_no(monkeypatch):
    monkeypatch.undo()                                    # the real loader, on a missing file
    monkeypatch.setattr(CT, "RELATIONS", CT.RELATIONS.with_name("absent_0017.json"))
    CT.functional.cache_clear()
    try:
        assert CT.functional() == frozenset()
        r = _v("Is Melbourne the capital of Australia?", _loop({"What is the capital of Australia?": "Canberra"}))
        assert (r["verdict"], r["why"]) == ("cant_confirm", "several_values")
    finally:
        CT.functional.cache_clear()


def test_no_claim_no_verdict():
    assert _v("What is the capital of France?", _loop({})) is None


class _Chat:
    def mediate(self, text, offered, rejected, feedback):
        return {"reply": offered[0]}


class _Brain:
    def __init__(self, ask=None):
        self.chat, self.facts, self.worlds = _Chat(), {}, {"facts": _world()}
        self.ask_loop = type("L", (), {"ask": staticmethod(ask)})() if ask else None
        self.traced = []

    def trace(self, kind, **d):
        self.traced.append((kind, d))


def test_the_turn_says_the_verdict_and_marks_what_it_spoke(monkeypatch):
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    monkeypatch.setattr(CT, "store_ids", lambda worlds: _ids)
    monkeypatch.setattr(CT, "store_within", lambda worlds: _within)
    b = _Brain(_loop({"What is the capital of Australia?": "Canberra"}))
    rec = CT.turn(b, "Melbourne is the capital of Australia, right?", {"world": "facts"}, None, "I don't know.")
    assert (rec["kind"], rec["reply"], rec["task"]["speak_ok"], rec["spoke_safe"]) == (
        "claim", "No: the capital of Australia is Canberra.", True, False)
    assert b.traced[0][1]["verdict"] == "no"
    unsure = CT.turn(b, "Is Lima the capital of Peru?", {"world": "facts"}, None, "I don't know.")
    assert (unsure["reply"], unsure["task"]["speak_ok"], unsure["spoke_safe"]) == ("I don't know.", False, True)


def test_no_claim_or_no_loop_leaves_the_turn_as_today(monkeypatch):
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    assert CT.turn(_Brain(), "Is Paris the capital of France?", None, None, "x") is None          # no loop
    assert CT.turn(_Brain(_loop({})), "What is the capital of France?", None, None, "x") is None   # no claim


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_CLAIM_CHECK", raising=False)
    assert not CT.on()


def test_without_the_hop_values_there_is_no_no_or_not_quite():
    no = _v("Is Melbourne the capital of Australia?",
            _loop({"What is the capital of Australia?": "Canberra"}, values=False))
    nq = _v("Was Vienna the place of birth of Mozart?",
            _loop({"What was the place of birth of Mozart?": "Salzburg"}, values=False))
    assert {(r["verdict"], r["why"]) for r in (no, nq)} == {("cant_confirm", "no_off_hop_values_unlisted")}
    yes = _v("Is Paris the capital of France?", _loop({"What is the capital of France?": "Paris"}, values=False))
    assert yes["verdict"] == "yes"                       # yes needs only the certified answer


def test_the_reading_is_the_loops_first_certified_split_even_where_no_world_has_lookup():
    ask = _loop({"What was the king of France?": None, "What was the king of France of Napoleon?": None,
                 "What was the father of Napoleon Bonaparte?": "Carlo Buonaparte"})
    r = CT.verdict("Was Carlo Buonaparte the father of Napoleon Bonaparte?", [], ask)
    assert (r["verdict"], r["asked"]) == ("yes", "What was the father of Napoleon Bonaparte?")


def test_a_present_claim_the_loop_holds_true_only_at_one_point_is_not_a_yes():
    r = _v("Is Paris the capital of France?", _loop({"What is the capital of France?": "Paris"}, tier="at_one_point"))
    assert (r["verdict"], r["why"]) == ("cant_confirm", "changes_undated")


def test_x_matches_by_item_and_alias_never_by_words_alone():
    ask = _loop({"What is the capital of Armenia?": "Yerevan"})
    w = _world("Yerevan is the capital of Armenia")
    assert _v("Is Erevan the capital of Armenia?", ask, w)["verdict"] == "yes"       # one item, two names
    assert _v("Is Erevan the capital of Armenia?", ask, w, ids=None)["verdict"] == "cant_confirm"
    unknown = _v("Is Nowhere the capital of Armenia?", ask, w)
    assert (unknown["verdict"], unknown["why"]) == ("cant_confirm", "no_off_unresolved")
    plain = _v("Is Gyumri the capital of Armenia?", ask, w, ids=None)
    assert (plain["verdict"], plain["why"]) == ("cant_confirm", "no_off_no_item_lookup")


def test_the_walk_records_every_value_its_lookup_held_only_with_the_flag(monkeypatch):
    from cubbyllm.reasoning import hop_values
    from cubbyllm.reasoning.pipeline import HopTrace
    lr = type("LR", (), {"result": type("R", (), {"trace": [HopTrace("q", "f", None, 1.0, source="lookup",
                                                                     values=("Pretoria", "Cape Town"))]})()})()
    monkeypatch.delenv("CB_CLAIM_CHECK", raising=False)
    assert hop_values.record(lr) == {}
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    assert hop_values.record(lr) == {"hop_values": [{"value": "Pretoria"}, {"value": "Cape Town"}]}
    assert CT.hop_values(hop_values.record(lr)) == ["Pretoria", "Cape Town"]


def test_the_item_lookup_is_found_inside_a_stores_world():
    WdStoreWorld = type("WdStoreWorld", (), {"ask": staticmethod(lambda m: {"hits": [
        {"how": "exact", "id": "Q1953"}, {"how": "fuzzy", "id": "Q9"}]})})
    stores = type("Stores", (), {})()
    stores.others = [object(), WdStoreWorld()]
    ids = CT.store_ids([stores])
    assert ids is not None and ids("Erevan") == {"Q1953"}           # exact or folded only
    assert CT.store_ids([object()]) is None


def test_the_relation_is_the_longest_known_one_before_an_of():
    assert CT._relation({"lang": "en", "tail": "place of birth of Wolfgang Amadeus Mozart"}) == {
        "rel": "place of birth", "rel_said": "place of birth", "subj": "Wolfgang Amadeus Mozart"}
    r = _v("Was Linz the place of birth of Mozart?", _loop({"What was the place of birth of Mozart?": "Salzburg"}), [])
    assert (r["verdict"], r["premise"]["rel"]) == ("no", "place of birth")          # no world: the loop and the list


def test_a_no_needs_the_loops_subject_to_be_the_claims_own_item(monkeypatch):
    ask = _loop({"What was the place of birth of Sabine Bau?": "Takarazuka"})
    w = _world("Würzburg is the place of birth of Sabine Bau")
    monkeypatch.setattr(CT, "_subject_items", lambda worlds, fact: {"Q-another-bau"})     # the seed took "bau"
    r = _v("Was Linz the place of birth of Sabine Bau?", ask, w)
    assert (r["verdict"], r["why"]) == ("cant_confirm", "no_off_other_subject")
    monkeypatch.setattr(CT, "_subject_items", lambda worlds, fact: set())                  # no item recorded
    assert _v("Was Linz the place of birth of Sabine Bau?", ask, w)["why"] == "no_off_subject_unrecorded"


def test_a_claim_is_never_a_no_across_containment():
    ask = _loop({"What was the place of birth of Pablo Picasso?": "Malaga"})
    r = _v("Was Spain the place of birth of Pablo Picasso?", ask, [])
    assert (r["verdict"], r["why"]) == ("cant_confirm", "containment")              # Malaga lies in Spain
    nap = _v("Was Corsica the place of birth of Napoleon?", _loop({"What was the place of birth of Napoleon?": "Ajaccio"}), [])
    assert nap["why"] == "containment"
    assert _v("Was Spain the place of birth of Pablo Picasso?", ask, [], within=None)["why"] == "no_off_no_containment_check"
    assert _v("Was Linz the place of birth of Pablo Picasso?", ask, [])["verdict"] == "no"   # Linz: neither way


def test_the_verdict_is_the_same_whichever_route_the_phrasing_takes(monkeypatch):
    """c130: the talk route screened its routed world first, the board's path the loop's world. The tag phrasing went
    to the loop while the neutral one asked "which". The loop's world now comes first on both."""
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    shared = _world("Yamen is the place of birth of Song Bing")
    from cubbyllm.reasoning.planner import Triple
    two = {q: [(f"{c} is the occupation of Song Bing", Triple(obj=c, rel="occupation", subj="Song Bing"))]
           for q, c in (("Q1", "poet"), ("Q2", "general"))}
    shared.namesakes = lambda name: two if name == "Song Bing" else {}
    b = _Brain(_loop({"What was the place of birth of Song Bing?": "Yamen"}))
    b.ask_loop.world = shared
    b.worlds = {"facts": _world(), "wiki": shared}
    texts = ("Was Yamen the place of birth of Song Bing?", "Yamen was the place of birth of Song Bing, wasn't it?")
    talk = [CT.turn(b, t, {"world": "facts", "cortex": "talk"}, None, "x")["claim"]["verdict"] for t in texts]
    board = [CT.turn(b, t, {"world": "facts"}, None, "x", world=shared)["claim"]["verdict"] for t in texts]
    assert talk == board == ["which", "which"]


def test_guard_1s_store_fallback_when_the_loops_fact_records_no_item(monkeypatch):
    """Cowork, 2026-12-23: the loop unchanged; the claim check reads R of S's one item from the store, and only when
    the name is one item's and the store holds the loop's answer."""
    monkeypatch.setattr(CT, "_subject_items", lambda worlds, fact: set())             # the loop's fact: no item
    ask = _loop({"What was the place of birth of Mozart?": "Salzburg"})
    agree = lambda item, rel: {"salzburg"} if item == "mozart" else set()             # noqa: E731
    r = CT.verdict("Was Linz the place of birth of Mozart?", [], ask, ids=_ids, within=_within, store_vals=agree)
    assert (r["verdict"], r.get("subject_by")) == ("no", "store")
    held = CT.verdict("Was Linz the place of birth of Mozart?", [], ask, ids=_ids, within=_within,
                      store_vals=lambda item, rel: {"salzburg", "linz"})
    assert held["why"] == "x_held"                                                   # the store holds Linz too
    other = CT.verdict("Was Linz the place of birth of Mozart?", [], ask, ids=_ids, within=_within,
                       store_vals=lambda item, rel: {"vienna"})                       # the store disagrees with the loop
    assert other["why"] == "no_off_subject_unrecorded"
    two = lambda t: {"q1", "q2"} if "mozart" in t.lower() else _ids(t)               # noqa: E731
    many = CT.verdict("Was Linz the place of birth of Mozart?", [], ask, ids=two, within=_within, store_vals=agree)
    assert many["why"] == "no_off_subject_unrecorded"                                # two items hold the name
