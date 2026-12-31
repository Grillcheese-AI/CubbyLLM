"""Order 0166 (Cowork's ruling 2, 15:28): every English-only answer line gets a French twin, each with a made case.

Each case runs an existing test's made world with the flag on and the reader patched to say French (`french`), so
every site's French line is reached through the loop as it runs; the reader itself is pinned in
`test_reply_lang_0166.py`. Each English line, with the flag off, is pinned where it was.
"""
from __future__ import annotations

import importlib.util
import pathlib
from types import SimpleNamespace

import pytest

from cubbyllm.speech import reply_lang as RL

TESTS = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, TESTS / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


EV = _load("ev_0166", "worlds/test_events_world.py")
NS = _load("ns_0166", "reasoning/test_ask_namesake_answer.py")
HF = _load("hf_0166", "reasoning/test_heldout_fixes.py")
TR = _load("tr_0166", "worlds/test_time_rule.py")
CTT = _load("ct_0166", "reasoning/test_claim_turn_0017.py")
made = NS.made                                           # the namesakes' made world (a fixture)


@pytest.fixture
def french(monkeypatch):
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    monkeypatch.setattr(RL, "read", lambda question, names: "fr")


def test_an_events_date_in_french(french):
    lp = EV.loop()
    assert lp.ask("What is the inception of Rome?")["reply"] == "Selon la tradition, 753 BC."
    assert lp.ask("What is the time of discovery or invention of cuneiform?")["reply"] == "Vers 3500 BC."
    assert lp.ask("What is the inception of Londinium?")["reply"] == "Selon la tradition, 47 apr. J.-C."


def test_as_of_and_the_other_namesakes_in_french(made, french, monkeypatch):
    monkeypatch.setenv("CB_NAMESAKE_RELATION", "1")
    loop, _ids = made
    rec = loop.ask("What is the capital of Fredonia?")
    assert rec["lang"] == "fr" and rec["reply"] == (
        "En date de 2019 : Freedonia City. Si vous pensiez à autre chose, il existe aussi Fredonia (constituency). "
        "Voulez-vous en savoir plus sur celui-ci ?")


def test_the_also_line_word_for_word():
    from cubbyllm.reasoning.ask_namesake_answer import also_line
    two = [{"kind": "manga", "label": "Japan"}] * 2
    assert also_line(two, "fr") == ("Si vous pensiez à autre chose, il existe aussi Japan (manga, 2 entrées). "
                                    "Voulez-vous en savoir plus sur l'un d'eux ?")
    assert also_line(two) == also_line(two, "en") == (
        "If you meant something else, there is also a manga named Japan (2 of them). Want to know about one of them?")
    assert also_line([{"kind": "city", "label": "Olmo"}, {"kind": "film", "label": "Olmo"}], "fr") == (
        "Si vous pensiez à autre chose, il existe aussi Olmo (city) et Olmo (film). Voulez-vous en savoir plus sur "
        "l'un d'eux ?")


def test_several_namesakes_in_french(made, french, monkeypatch):
    monkeypatch.setenv("CB_NAMESAKE_RELATION", "1")
    loop, _ids = made
    monkeypatch.setattr(loop, "_time_check", lambda q, lr: "it ended" if lr.result.answer == "Grand Fenwick" else None)
    rec = loop.ask(f"What is the {NS.CIT} of Max Roe?")
    assert rec["reply"] == ("Max Roe (occupation: baseball player): Ruritania Land; "
                            "Max Roe (occupation: politician): je ne sais pas.")


def test_the_class_walk_in_french(french, monkeypatch):
    monkeypatch.setenv("CB_HELDOUT_FIXES", "1")
    monkeypatch.setenv("CB_CLASS_WALK", "1")
    rec = HF.loop_with(HF.jfk_source(), {}).ask("In which city did John F. Kennedy die?")
    assert rec["verified"] and rec["reply"] == "Dallas, où se trouve Parkland Memorial Hospital."


def test_the_hedges_in_french(french, tmp_path):
    rec = TR._loop(tmp_path / "a", TR.KUSH).ask("What is the capital of Kush?")
    assert rec["tier"] == "at_one_point" and rec["reply"] == "Kerma a été, à un moment, capital de Kush."
    rec = TR._loop(tmp_path / "b").ask("Who ruled England?")
    assert rec["tier"] == "attributed" and rec["reply"] == "Selon une source, Henry II."


def test_a_later_report_in_french():
    from cubbyllm.reasoning.ask import AskLoop
    loop = AskLoop.__new__(AskLoop)
    loop.news_changes = SimpleNamespace(since=lambda e, y: [{"day": "2026-10-21", "source": "item:1"}])
    h = SimpleNamespace(triple=SimpleNamespace(subj="Ada Lovelace"))
    assert loop._changed(h, "2019", {"lang": "fr"}) == " Des articles du 2026-10-21 disent que cela a pu changer."
    assert loop._changed(h, "2019", {}) == " Reports on 2026-10-21 say this may have changed."      # (no lang: as was)


def _claims(monkeypatch, *facts):
    from cubbyllm.reasoning import claim_turn as CT
    monkeypatch.setenv("CB_CLAIM_CHECK", "1")
    monkeypatch.setattr(CT, "functional", lambda: frozenset({"capital", "place of birth"}))
    monkeypatch.setattr(CT, "store_ids", lambda worlds: CTT._ids)
    monkeypatch.setattr(CT, "store_within", lambda worlds: CTT._within)
    from cubbyllm.speech.identity import load_facts
    b = CTT._Brain(CTT._loop({}))
    b.worlds, b.facts = {"facts": CTT._world(*facts)}, load_facts()
    return CT, b


def test_an_english_claim_with_a_french_name_is_refused_in_english(monkeypatch):
    CT, b = _claims(monkeypatch, "Reims is the place of birth of Walter of Châtillon")
    q = "Was Amiens the place of birth of Walter of Châtillon?"
    monkeypatch.setenv("CB_REPLY_LANG", "0")
    assert CT.turn(b, q, {"world": "facts"}, None, None)["reply"] == RL.dont_know("fr")   # off: as the count found
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    rec = CT.turn(b, q, {"world": "facts"}, None, None)
    assert rec["lang"] == "en" and rec["reply"] == RL.dont_know("en") and rec["spoke_safe"]
    fr = CT.turn(b, "Est-ce qu'Amiens était le lieu de naissance de Walter of Châtillon ?", {"world": "facts"}, None, None)
    assert fr["lang"] == "fr" and fr["reply"] == RL.dont_know("fr")


def test_the_claims_which_in_the_turns_language():
    from cubbyllm.reasoning.claim_say import which_line
    p = {"code": "ambiguous_entity", "lang": "en", "choices": [("Q1", "Paris", "city"), ("Q2", "Paris", "film")]}
    assert which_line({"premise": p, "lang": "fr"}) == "Lequel voulez-vous dire : Paris (city) ou Paris (film) ?"
    assert which_line({"premise": p}) == "Which one do you mean: Paris (city) or Paris (film)?"     # off: as was


def test_the_premises_ask_back_in_the_turns_language(monkeypatch):
    from cubbyllm.reasoning import premise as P
    res = {"code": "ambiguous_entity", "subj": "Paris", "rel": "capital", "rel_said": "capitale", "x": "France",
           "lang": "en", "choices": [("Q1", "Paris", "city"), ("Q2", "Paris", "film")], "of": 2, "held": None}
    monkeypatch.setattr(P, "screen", lambda worlds, text, pin=None: dict(res))
    q = "Si Paris est la capitale de la France, non ?"
    monkeypatch.setenv("CB_REPLY_LANG", "0")
    off = P.turn(CTT._Brain(), q, None)
    assert off["clarify"]["question"] == "Which one do you mean?" and "lang" not in off
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    rec = P.turn(CTT._Brain(), q, None)
    assert rec["lang"] == "fr" and rec["clarify"]["question"] == "Lequel voulez-vous dire ?"
    assert rec["reply"] == "Lequel voulez-vous dire : Paris (city) ou Paris (film) ?"


def test_a_refusal_so_lined_is_not_counted_spoken(monkeypatch):
    from cubby_serve.harness import Harness
    monkeypatch.setenv("CB_REPLY_LANG", "1")
    rec = {"question": "Où est né Bill Mollison ?", "seed": "bill mollison", "answer": None, "verified": False}
    RL.keep(rec)
    assert rec["reply"] == RL.dont_know("fr") and rec["dont_know"] is True and not Harness._spoken_rec(rec)


WORDS_ONLY = {"reply", "clarify", "lang", "dont_know", "wall_s", "also", "said",   # the reply's words; never its outcome
              "hash",                                    # (the audit's seal: over the whole record, its words too)
              "id", "fetched_at", "ts"}                  # (stamps: the record's time and counter; a fetch's time; the
                                                         # turn's clock second, which two arms can straddle)


def _outcome(x):
    """A record without its words: what the flag must never move (answer, verified, reason, tier, trace, ...). The
    event graph is compared by its nodes, kind and label: its ids come from a counter of the process."""
    if isinstance(x, dict) and "nodes" in x and "roots" in x:
        return sorted((n.get("kind"), str(n.get("label"))) for n in x["nodes"])
    if isinstance(x, dict):
        return {k: _outcome(v) for k, v in x.items() if k not in WORDS_ONLY}
    if isinstance(x, (list, tuple)):
        return [_outcome(v) for v in x]
    return x


def _asks(tmp_path, made):
    loop, _ids = made
    yield from ((EV.loop(), q) for q in ("What is the inception of Rome?", "What is the inception of Londinium?",
                                         "What is the inception of Atlantis?"))
    yield from ((loop, q) for q in ("What is the capital of Fredonia?", f"What is the {NS.CIT} of Max Roe?"))
    yield HF.loop_with(HF.jfk_source(), {}), "In which city did John F. Kennedy die?"
    yield TR._loop(tmp_path / "k", TR.KUSH), "What is the capital of Kush?"
    yield TR._loop(tmp_path / "e"), "Who ruled England?"


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_the_flag_moves_the_words_never_the_outcome(made, tmp_path, monkeypatch, lang):
    monkeypatch.setenv("CB_NAMESAKE_RELATION", "1")
    monkeypatch.setenv("CB_HELDOUT_FIXES", "1")
    monkeypatch.setenv("CB_CLASS_WALK", "1")
    monkeypatch.setattr(RL, "read", lambda question, names: lang)
    seen = 0
    for (loop, q), (loop2, q2) in zip(_asks(tmp_path / "off", made), _asks(tmp_path / "on", made)):
        monkeypatch.setenv("CB_REPLY_LANG", "0")
        off = loop.ask(q)
        monkeypatch.setenv("CB_REPLY_LANG", "1")
        on = loop2.ask(q2)
        assert _outcome(on) == _outcome(off), q
        assert on["lang"] == lang and "lang" not in off
        seen += 1
    assert seen == 8
