"""Order 0163's made cases (item 4): two worlds of the store on one value, before the counts.

A made Wikidata store (items, P131 chains, constraints) and a made wiki world (a `FactStore` of template facts): both
worlds agreeing (certified as today), disagreeing on a single-valued property (refused, both shown), disagreeing on a
multi-valued one (unchanged); then items 2b (nested), 2c (the subject in doubt) and 2d (a spelling split), dates at the
store's precision, a shared name, a walk placed by id, and the flag off.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cubbyllm.reasoning import place_relation, worlds_agree
from cubbyllm.reasoning import worlds_agree_rules as R
from cubbyllm.reasoning.ask_memory import AskMemory
from cubbyllm.reasoning.pipeline import HopTrace
from cubbyllm.reasoning.planner import parse_fact
from cubbyllm.speech.audience import for_user
from cubbyllm.worlds.base import FactStore

TABLE = {"properties": {
    "P19": {"label": {"en": "place of birth"}, "aliases": {"en": ["birthplace"]}},
    "P20": {"label": {"en": "place of death"}},
    "P569": {"label": {"en": "date of birth"}, "aliases": {"en": ["birth date"]}},
    "P570": {"label": {"en": "date of death"}, "aliases": {"en": ["death date"]}},
    "P27": {"label": {"en": "country of citizenship"}, "aliases": {"en": ["citizenship"]}}}}
ONE_BEST = [{"pid": 2302, "rank": 1, "value": {"entity": "Q52060874"}}]


def _item(label, *st, aliases=()):
    names = [["en", 0, label]] + [["en", 1, a] for a in aliases]
    return {"names": names, "statements": [{"pid": p, "rank": 1, "value": {"entity": q}} for p, q in st], "nodes": {}}


def _date(rec, pid, literal, precision=11):
    n = f"n{len(rec['nodes'])}"
    rec["statements"].append({"pid": pid, "rank": 1, "value": {"typed": [literal, "xsd:dateTime"]}, "value_node": n})
    rec["nodes"][n] = {"wikibase:timePrecision": str(precision)}
    return rec


class Store:
    """The handle `store_client.relation_store` gives: ``items`` (exact or folded names) and ``entity``."""

    def __init__(self, ents):
        self.ents = ents

    def entity(self, qid):
        return self.ents.get(qid, {})

    def items(self, text):
        t = R.norm(text)
        return {q for q, e in self.ents.items() if q.startswith("Q") and any(R.norm(n) == t for _l, _r, n in e["names"])}


def made_store():
    e = {
        "P19": {"names": [], "statements": ONE_BEST, "nodes": {}}, "P20": {"names": [], "statements": ONE_BEST, "nodes": {}},
        "P569": {"names": [], "statements": ONE_BEST, "nodes": {}}, "P570": {"names": [], "statements": ONE_BEST, "nodes": {}},
        "P27": {"names": [], "statements": [], "nodes": {}},
        "Q99": _item("United States"), "Q40": _item("Indiana", (17, "Q99")),
        "Q30": _item("Wayne County", (131, "Q40")), "Q10": _item("Hagerstown", (131, "Q30")),
        "Q20": _item("Cambridge City", (131, "Q30")),
        "Q51": _item("Pennsylvania", (17, "Q99")), "Q50": _item("McKeesport", (131, "Q51")),
        "Q52": _item("Ein HaHoresh", (17, "Q99")), "Q61": _item("Missouri", (17, "Q99")),
        "Q60": _item("Springfield", (131, "Q61")), "Q62": _item("Illinois", (17, "Q99")),
        "Q80": _item("France"), "Q81": _item("Germany"),
        "Q1": _date(_item("Clark Wissler", (19, "Q10"), (27, "Q80")), 569, "+1870-09-18T00:00:00Z"),
        "Q2": _item("Ann Keys", (19, "Q50")), "Q3": _item("Ben Ora", (19, "Q52")), "Q4": _item("Cal Dunn", (19, "Q60")),
        "Q5": _date(_item("Dee Moss"), 569, "+1870-00-00T00:00:00Z", precision=9),
        "Q70": _date(_item("John Smith", (19, "Q10")), 569, "+1901-01-01T00:00:00Z"),
        "Q71": _date(_item("John Smith", (19, "Q60")), 569, "+1950-05-05T00:00:00Z"),
    }
    return Store(e)


@pytest.fixture
def armed(monkeypatch):
    monkeypatch.setenv(worlds_agree.FLAG, "1")
    monkeypatch.setattr(place_relation, "_TABLE", place_relation.load(TABLE))
    monkeypatch.setattr(worlds_agree, "STORE", made_store())
    monkeypatch.setattr(worlds_agree, "_SINGLE", {})


def turn(facts, answered, placed=None):
    """A certified walk whose last fact is `answered`, over a wiki world holding `facts`."""
    world = FactStore(list(facts), name="wiki")
    t = parse_fact(answered)
    lr = SimpleNamespace(result=SimpleNamespace(verified=True, answer=t.obj, trace=[HopTrace(t.rel, answered, t, 1.0)]))
    rec = {"answer": t.obj, "verified": True, "reason": None, "refused": None, "branches": None}
    if placed:
        rec["id_read"] = placed
    return SimpleNamespace(world=world), lr, rec


def run(facts, answered, placed=None, question="What is the birthplace of Clark Wissler?"):
    loop, lr, rec = turn(facts, answered, placed)
    return worlds_agree.check(loop, question, lr, rec), rec


WISSLER = "Cambridge City Indiana is the birthplace of Clark Wissler"


def test_agreeing_worlds_certify_as_today(armed):
    refused, rec = run(["Hagerstown is the birthplace of Clark Wissler"], "Hagerstown is the birthplace of Clark Wissler")
    assert not refused and rec["answer"] == "Hagerstown" and rec["verified"]
    assert rec["worlds_agree"]["outcome"] == "agree"


def test_disagreeing_on_a_single_valued_property_refuses_and_shows_both(armed):
    refused, rec = run([WISSLER], WISSLER)
    assert refused and rec["answer"] is None and not rec["verified"] and rec["reason"] == "worlds_disagree"
    assert [b["answer"] for b in rec["branches"]] == ["Cambridge City Indiana", "Hagerstown"]
    assert all(b["status"] == "verified" for b in rec["branches"])
    assert rec["refused"]["verified_answers"] == ["Cambridge City Indiana", "Hagerstown"]
    assert [(s["value"], s["world"], s["kind"]) for s in rec["worlds_agree"]["shown"]] == [
        ("Cambridge City Indiana", "wiki", "side by side"), ("Hagerstown", "wikidata", "the store's")]
    assert "worlds_agree" not in for_user(rec)                # the worlds are the audit view's, never a user's
    assert rec["reply"] == ("My sources disagree: Cambridge City Indiana according to my encyclopedia graph, "
                            "Hagerstown according to my reference database.")


def test_a_multi_valued_property_is_unchanged(armed):
    refused, rec = run(["Germany is the citizenship of Clark Wissler"], "Germany is the citizenship of Clark Wissler")
    assert not refused and rec == {"answer": "Germany", "verified": True, "reason": None, "refused": None, "branches": None}


def test_nested_places_are_no_conflict(armed):
    f = "Wayne County Indiana is the birthplace of Clark Wissler"
    assert not run([f], f)[0]


@pytest.mark.parametrize("fact", ["Mc Keesport Pennsylvania is the birthplace of Ann Keys",
                                  "Ein Ha Horesh is the birthplace of Ben Ora"])
def test_a_spelling_split_is_no_conflict(armed, fact):
    refused, rec = run([fact], fact)
    assert not refused and "spelling" in rec["worlds_agree"]["kinds"][next(iter(rec["worlds_agree"]["kinds"]))].values()


@pytest.mark.parametrize("fact,kind", [("Mc Keesburg is the birthplace of Ann Keys", "unresolved"),
                                       ("Springfield Illinois is the birthplace of Cal Dunn",
                                        "the store's name, then another place")])
def test_names_that_differ_by_more_stay_a_conflict(armed, fact, kind):
    refused, rec = run([fact], fact)
    assert refused and rec["reason"] == "worlds_disagree" and rec["worlds_agree"]["shown"][0]["kind"] == kind


def test_unconfirmed_more_words_are_no_conflict_until_a_ruling(armed):
    f = "Hagerstown Maryland Heights is the birthplace of Clark Wissler"
    refused, rec = run([f], f)
    assert not refused and rec["worlds_agree"]["kinds"]["Q1"][f.split(" is ")[0]] == "more words"


@pytest.mark.parametrize("value,refused", [("1870-09-18", False), ("1870", False), ("1870-09-19", True)])
def test_dates_at_the_stores_precision(armed, value, refused):
    f = f"{value} is the birth date of Clark Wissler"
    assert run([f], f)[0] is refused


def test_a_year_store_takes_a_day_of_that_year(armed):
    f = "1870-03-02 is the birth date of Dee Moss"
    assert not run([f], f)[0]


def test_a_subject_in_doubt_shows_only_the_wiki_value(armed):
    refused, rec = run([WISSLER, "1871-01-01 is the birth date of Clark Wissler"], WISSLER)
    assert refused and rec["reason"] == "subject_in_doubt"
    assert [b["answer"] for b in rec["branches"]] == ["Cambridge City Indiana"]
    assert rec["worlds_agree"]["doubt"] == {"Q1": "in doubt"}


def test_a_shared_name_sets_the_namesakes_in_doubt_aside(armed):
    f = "Hagerstown is the birthplace of John Smith"
    refused, rec = run([f, "1901-01-01 is the birth date of John Smith"], f)
    assert not refused and rec["worlds_agree"]["outcome"] == "agree once the namesakes in doubt are set aside"


def test_a_shared_name_with_no_way_to_tell_them_apart_refuses_in_doubt(armed):
    f = "Hagerstown is the birthplace of John Smith"
    refused, rec = run([f], f)
    assert refused and rec["reason"] == "subject_in_doubt" and [b["answer"] for b in rec["branches"]] == ["Hagerstown"]


def test_a_walk_placed_by_id_is_checked_against_the_wiki_world(armed):
    learned = "Hagerstown is the place of birth of Clark Wissler"
    refused, rec = run([WISSLER, learned], learned, placed={"qid": "Q1", "pid": "P19", "source": "live"})
    assert refused and rec["reason"] == "worlds_disagree"
    assert rec["refused"]["verified_answers"] == ["Cambridge City Indiana", "Hagerstown"]


def test_no_store_checks_nothing(armed, monkeypatch):
    monkeypatch.setattr(worlds_agree, "STORE", None)
    assert run([WISSLER], WISSLER) == (False, {"answer": "Cambridge City Indiana", "verified": True, "reason": None,
                                               "refused": None, "branches": None})


def _checked(rec, lr, loop, monkeypatch, calls):
    import cubbyllm.reasoning.ask_class as ac
    monkeypatch.setattr(ac, "check", lambda *a: calls.append("class") or False)
    AskMemory._checked(loop, "What is the birthplace of Clark Wissler?", lr, rec)


def test_off_the_check_never_runs(monkeypatch):
    monkeypatch.delenv(worlds_agree.FLAG, raising=False)
    monkeypatch.setattr(worlds_agree, "check", lambda *a: pytest.fail("ran with the flag off"))
    loop, lr, rec = turn([WISSLER], WISSLER)
    before, calls = dict(rec), []
    _checked(rec, lr, loop, monkeypatch, calls)
    assert rec == before and calls == ["class"]


def test_on_the_check_is_the_first_a_walked_answer_passes(armed, monkeypatch):
    loop, lr, rec = turn([WISSLER], WISSLER)
    calls = []
    _checked(rec, lr, loop, monkeypatch, calls)
    assert rec["reason"] == "worlds_disagree" and calls == []


# item 1b: the reply line, in both languages; 2c amended: the placed side only


def test_the_line_in_french():
    from cubbyllm.reasoning.worlds_agree_say import line
    assert line("worlds_disagree", [("Cambridge City Indiana", "wiki"), ("Hagerstown", "wikidata")], [], "fr") == (
        "Mes sources ne concordent pas : Cambridge City Indiana selon mon graphe encyclopédique, "
        "Hagerstown selon ma base de référence.")


def test_a_french_question_gets_the_french_line(armed):
    refused, rec = run([WISSLER], WISSLER, question="Dans quelle ville est né Clark Wissler ?")
    assert refused and rec["reply"].startswith("Mes sources ne concordent pas : Cambridge City Indiana selon ")


def test_a_wiki_date_is_said_as_a_date_and_kept_as_written(armed):
    f = "1870-09-19 is the birth date of Clark Wissler"
    refused, rec = run([f], f, question="When was Clark Wissler born?")
    assert rec["refused"]["verified_answers"] == ["1870-09-19", "18 September 1870"]
    assert rec["reply"] == ("My sources disagree: 19 September 1870 according to my encyclopedia graph, "
                            "18 September 1870 according to my reference database.")


@pytest.mark.parametrize("value,lang,said", [("1901-01-01", "fr", "1er janvier 1901"), ("-427", "en", "427 BC"),
                                              ("18 September 1870", "fr", "18 septembre 1870"),
                                              ("86 BC", "fr", "86 av. J.-C."), ("May 1968", "en", "May 1968"),
                                              ("Victoria 1", "fr", "Victoria 1"),
                                              ("-427", "fr", "427 av. J.-C."), ("1972-03", "en", "March 1972"),
                                              ("Paris", "fr", "Paris")])
def test_dates_said_in_the_line(value, lang, said):
    from cubbyllm.reasoning.worlds_agree_say import said as say
    assert say(value, lang) == said


def test_in_doubt_by_name_the_line_shows_the_wiki_side_and_says_the_other_may_be_another_person(armed):
    refused, rec = run([WISSLER, "1871-01-01 is the birth date of Clark Wissler"], WISSLER)
    assert rec["reply"] == ("I can't confirm this one: Cambridge City Indiana according to my encyclopedia graph, but "
                            "the entry under that name in my reference database may be another person.")
    assert "Hagerstown" not in rec["reply"]


def test_in_doubt_placed_by_id_shows_the_stores_side_only(armed):
    refused, rec = run([WISSLER, "1871-01-01 is the birth date of Clark Wissler"],
                       "Hagerstown is the place of birth of Clark Wissler", placed={"qid": "Q1", "pid": "P19"},
                       question="Où est né Clark Wissler ?")
    assert refused and rec["reason"] == "subject_in_doubt"
    assert [b["answer"] for b in rec["branches"]] == ["Hagerstown"] and "Cambridge" not in rec["reply"]
    assert rec["reply"] == ("Je ne peux pas le confirmer : Hagerstown selon ma base de référence, mais l'entrée à ce "
                            "nom dans mon graphe encyclopédique est peut-être celle d'une autre personne.")


def test_a_fact_the_turn_learned_from_the_stores_source_is_no_worlds_claim():
    from cubbyllm.reasoning.worlds_agree import _learned, held
    learned = "Hagerstown is the place of birth of Clark Wissler"
    world = FactStore([WISSLER, learned], name="wiki")
    lr = SimpleNamespace(learned=[{"fact": learned, "status": "accepted", "source": "wikidata"},
                                  {"fact": "x", "status": "rejected", "source": "wikidata"}])
    got = held(world, "Clark Wissler", place_relation.load(TABLE), _learned(lr))
    assert got["P19"] == [("Cambridge City Indiana", "wiki")]


def test_a_live_value_beside_the_dumps_is_not_shown_as_the_store_disagreeing_with_itself(armed):
    live = "Cambridge City Indiana is the place of birth of Clark Wissler"      # the live source agrees with the wiki
    loop, lr, rec = turn([WISSLER, live], WISSLER)
    lr.learned = [{"fact": live, "status": "accepted", "source": "wikidata"}]
    assert worlds_agree.check(loop, "Where was Clark Wissler born?", lr, rec)
    assert [(s["value"], s["world"]) for s in rec["worlds_agree"]["shown"]] == [
        ("Cambridge City Indiana", "wiki"), ("Hagerstown", "wikidata")]
    assert rec["worlds_agree"]["learned from the store's source, set aside"] == [live]


def test_no_line_names_a_source():
    from cubbyllm.reasoning.worlds_agree_say import DISPLAY, OTHER
    from cubbyllm.speech.audience import SOURCE_NAMES
    names = [n.lower() for d in [*DISPLAY.values(), OTHER] for n in d.values()]
    assert not [(n, s) for n in names for s in SOURCE_NAMES if s in n]


def test_a_french_date_line_says_the_stores_date_in_french(armed):
    f = "1870-09-19 is the birth date of Clark Wissler"
    refused, rec = run([f], f, question="Quand est né Clark Wissler ?")
    assert rec["refused"]["verified_answers"] == ["1870-09-19", "18 September 1870"]      # the record as each holds it
    assert rec["reply"] == ("Mes sources ne concordent pas : 19 septembre 1870 selon mon graphe encyclopédique, "
                            "18 septembre 1870 selon ma base de référence.")
