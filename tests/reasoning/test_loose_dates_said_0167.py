"""Order 0167's made cases (items 2, 3 and 5), through the ask loop over a made wiki world and a made store, before
any read: an approximate year said with its mark in each language; an approximate year agreeing with the store's
date and disagreeing with it (both shown, the wiki's with its mark); an uncertain date said at its shared part; a
decade; a glued day said as any date, its read on the record; a marked date is no identity evidence for the doubt
test (Cowork, 21:14, Q2); the claim path never confirms one as exact; with the flag off, the loop is as before."""
from __future__ import annotations

import importlib.util
import pathlib
import re
import types

import pytest

from cubbyllm.reasoning import claim_turn as CT
from cubbyllm.reasoning import place_relation, worlds_agree
from cubbyllm.speech import reply_lang as RL
from cubbyllm.worlds import hygiene, wiki_dates, wikikg
from cubbyllm.worlds import wiki_loose_dates as LD

TESTS = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, TESTS / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


WA = _load("wa_0167", "reasoning/test_worlds_agree_0163.py")       # 0163's made store and its handle
EV = _load("ev_0167", "worlds/test_events_world.py")               # a loop over a made world, the VM exact
PROPS = {"P569": {"label": {"en": "date of birth"}, "aliases": {"en": ["birth date"]}, "datatype": "time"},
         "P570": {"label": {"en": "date of death"}, "aliases": {"en": ["death date"]}, "datatype": "time"},
         "P20": {"label": {"en": "place of death"}, "datatype": "wikibase-item"}}
TRIPLES = [("JalalUdDinKhalji", "BORN_ON", "c. 1220"), ("Lautaro", "BORN_ON", "c. 1534"),
           ("BarghashBinSaid", "BORN_ON", "c. 1836"), ("BarghashBinSaid", "DIED_IN", "Zanzibar"),
           ("AbrahamOrtelius", "BORN_ON", "1527-04-04 or 1527-04-14"),
           ("MaharishiYogi", "BORN_ON", "12 January 191?"), ("HenryBessemer", "BORN_ON", "Date18130119")]


def store():
    s = WA.made_store()
    s.ents.update({
        "Q901": WA._date(WA._item("Jalal Ud Din Khalji"), 569, "+1220-10-14T00:00:00Z"),
        "Q902": WA._date(WA._item("Lautaro"), 569, "+1535-00-00T00:00:00Z", precision=9),
        "Q906": WA._date(WA._item("Barghash Bin Said", (20, "Q907")), 569, "+1837-00-00T00:00:00Z", precision=9),
        "Q907": WA._item("Stone Town"),
        "Q904": WA._date(WA._item("Abraham Ortelius"), 569, "+1527-04-14T00:00:00Z"),
        "Q905": WA._date(WA._item("Maharishi Yogi"), 569, "+1917-01-12T00:00:00Z"),
    })
    return s


@pytest.fixture
def armed(monkeypatch):
    monkeypatch.setattr(wiki_dates, "_PROPS", PROPS)
    monkeypatch.setattr(hygiene, "same_place_pairs", lambda path=None: set())
    for flag in ("CB_WIKI_DATES", worlds_agree.FLAG, LD.FLAG):
        monkeypatch.setenv(flag, "1")
    monkeypatch.setattr(place_relation, "_TABLE", place_relation.load(WA.TABLE))
    monkeypatch.setattr(worlds_agree, "STORE", store())
    monkeypatch.setattr(worlds_agree, "_SINGLE", {})


class Emitter:
    """Plans "What is the {relation} of {name}?" as one hop from the name (the events test's plan, any name)."""

    def emit(self, prompt, max_new_tokens=300, **kw):
        m = re.fullmatch(r"What is the (.+?) of (.+)\?", prompt.strip())
        if not m:
            return "no plan\n"
        return (f'function plan(): str {{\n    bind frame, SEED, "{m.group(2).lower()}";\n'
                f'    bind frame, HOP1, "{m.group(1)}";\n    return recover(frame, SEED);\n}}\n')


def loop():
    world = wikikg.wiki_world(triples=TRIPLES)
    return EV.AskLoop(Emitter(), world=world, source=EV.DictSource({}), lexicon=False, run_fn=EV.exact_vm)


def french(monkeypatch):
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    monkeypatch.setattr(RL, "read", lambda question, names: "fr")


def test_an_approximate_year_inside_the_stores_date_is_said_with_its_mark(armed):
    r = loop().ask("What is the birth date of Jalal Ud Din Khalji?")
    assert r["verified"] and r["answer"] == "1220" and r["reply"] == "Around 1220." and r["tier"] == "loose_date"
    assert r["loose_date"] == {"written": "c. 1220", "value": "1220", "precision": "year", "mark": "approximate",
                               "pid": "P569"}
    assert r["worlds_agree"]["outcome"] == "agree"


def test_an_approximate_year_said_with_its_mark_in_french(armed, monkeypatch):
    french(monkeypatch)
    assert loop().ask("What is the birth date of Jalal Ud Din Khalji?")["reply"] == "Vers 1220."


def test_an_approximate_year_outside_the_stores_is_a_disagreement_the_wikis_shown_with_its_mark(armed, monkeypatch):
    r = loop().ask("What is the birth date of Lautaro?")
    assert not r["verified"] and r["answer"] is None and r["reason"] == "worlds_disagree"
    assert r["reply"] == "My sources disagree: around 1534 according to my encyclopedia, 1535 according to my reference database."
    assert r["worlds_agree"]["loose"][0]["written"] == "c. 1534"
    french(monkeypatch)
    assert loop().ask("What is the birth date of Lautaro?")["reply"] == (
        "Mes sources ne concordent pas : vers 1534 selon mon encyclopédie, 1535 selon ma base de référence.")


def test_an_uncertain_date_is_said_at_the_part_its_alternatives_share(armed, monkeypatch):
    r = loop().ask("What is the birth date of Abraham Ortelius?")
    assert r["verified"] and r["answer"] == "1527-04" and r["reply"] == "In April 1527."
    assert r["loose_date"]["mark"] == "uncertain" and r["loose_date"]["precision"] == "month"
    french(monkeypatch)
    assert loop().ask("What is the birth date of Abraham Ortelius?")["reply"] == "En avril 1527."


def test_a_french_question_has_its_mark_said_in_french_with_0166s_flag_off(armed, monkeypatch):
    """The acceptance's Ortelius row (alternatives_003): 0166's flag off, its French question had "In April 1527.".
    The made planner plans English only, so: the loop hands `say` the question, and `say` reads its language."""
    monkeypatch.delenv("CB_REPLY_LANG", raising=False)
    real, seen = LD.say, []
    monkeypatch.setattr(LD, "say", lambda w, h, rec, lang, question=None: seen.append(question) or real(w, h, rec, lang, question))
    q = "What is the birth date of Abraham Ortelius?"
    assert loop().ask(q)["reply"] == "In April 1527." and seen == [q]
    for e, fr in (({"value": "1527-04", "precision": "month", "mark": "uncertain"}, "En avril 1527."),
                  ({"value": "1220", "precision": "year", "mark": "approximate"}, "Vers 1220.")):
        monkeypatch.setattr(LD, "entry", lambda world, fact, e=e: dict(e))
        rec = {}
        assert real(None, types.SimpleNamespace(fact="f"), rec, None, "En quelle année est né Abraham Ortelius ?")
        assert rec["reply"] == fr and rec["tier"] == "loose_date"


def test_an_uncertain_digit_is_said_as_its_decade(armed, monkeypatch):
    r = loop().ask("What is the birth date of Maharishi Yogi?")
    assert r["verified"] and r["reply"] == "In the 1910s." and r["loose_date"]["precision"] == "decade"
    french(monkeypatch)
    assert loop().ask("What is the birth date of Maharishi Yogi?")["reply"] == "Dans les années 1910."


def test_a_glued_day_is_said_as_any_date_its_read_on_the_record(armed):
    r = loop().ask("What is the birth date of Henry Bessemer?")
    assert r["verified"] and r["answer"] == "1813-01-19" and r.get("tier") != "loose_date" and r.get("reply") is None
    assert r["loose_date"]["written"] == "Date18130119" and r["loose_date"]["mark"] is None


def test_a_marked_date_is_no_identity_evidence_for_the_doubt_test(armed):
    r = loop().ask("What is the place of death of Barghash Bin Said?")   # "c. 1836" against the store's 1837
    assert r["reason"] == "worlds_disagree" and r["worlds_agree"]["doubt"] == {"Q906": "not both held"}


def test_the_claim_path_never_confirms_a_marked_date_as_exact():
    def ask(q):
        return {"answer": "Carlo Buonaparte", "verified": True, "tier": "loose_date",
                "loose_date": {"value": "Carlo Buonaparte", "precision": "year", "mark": "approximate"}}
    r = CT.verdict("Was Carlo Buonaparte the father of Napoleon Bonaparte?", [], ask)
    assert (r["verdict"], r["why"]) == ("cant_confirm", "loose_date")


def test_off_the_loop_is_as_before(armed, monkeypatch):
    monkeypatch.delenv(LD.FLAG)
    r = loop().ask("What is the birth date of Jalal Ud Din Khalji?")
    assert not r["verified"] and "loose_date" not in r
