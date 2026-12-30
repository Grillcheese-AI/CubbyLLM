"""Order 0166's made cases (`cubbyllm/speech/reply_lang.py`, CB_REPLY_LANG): the reply speaks the question's language.

The order's four:
- an English question with a French name;
- a French question with an English name;
- an ask-back in French;
- a disagreement line in French.

Cowork's two (15:28):
- the placement found no name: the question read whole, as today;
- a question that is almost all name once the names are out.

Then the refusal's line, each French twin, and the flag off: every line as it was.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

from cubbyllm.speech import reply_lang as RL
from cubbyllm.speech.identity import guess_lang

HERE = pathlib.Path(__file__).resolve().parent
LA_SALLE = "What birth date do you have for Rene Robert Cavelier Sieur De La Salle?"


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("CB_REPLY_LANG", "1")


@pytest.fixture
def off(monkeypatch):
    monkeypatch.delenv("CB_REPLY_LANG", raising=False)
    monkeypatch.setenv("CB_REPLY_LANG", "0")


def test_an_english_question_with_a_french_name_reads_english():
    assert guess_lang(LA_SALLE) == "fr"                                   # the host's reader today
    assert RL.read(LA_SALLE, ["rene robert cavelier sieur de la salle"]) == "en"
    assert RL.read("Was Amiens the place of birth of Walter of Châtillon?", ["Amiens", "Walter of Châtillon"]) == "en"


def test_a_french_question_with_an_english_name_reads_french():
    assert RL.read("Où est mort Bill Mollison ?", ["bill mollison"]) == "fr"
    assert RL.read("Quand est né Jean-Baptiste Say ?", ["jean baptiste say"]) == "fr"


def test_a_name_is_taken_out_whatever_its_case_and_separators():
    assert RL.drop_names("Quand est né Jean-Baptiste Say ?", ["jean baptiste say"]) == "Quand est né ?"
    assert RL.drop_names("Where was La Salle born?", ["rene robert cavelier sieur de la salle"]) == "Where was born?"
    assert RL.drop_names("Quelle est la capitale de La Paz ?", ["la paz"]) == "Quelle est la capitale de ?"


def test_no_name_found_reads_without_its_capitalized_words():
    """Cowork's rule (15:58), written after the count's 7 rows were seen: 467 of 467 on the same no-name questions."""
    assert guess_lang("Where did Nélida Bilbao pass away?") == "fr"                  # read whole, as before the rule
    assert RL.read("Where did Nélida Bilbao pass away?", []) == "en"
    assert RL.read("What is Désiré Dihau's date of death?", []) == "en"
    assert RL.read("Quand est mort Bill Mollison ?", []) == "fr"
    assert RL.read("Who wrote Les Misérables, the novel?", []) == "en"


def test_no_name_and_the_first_word_the_only_strong_cue():
    """Cowork's first made case: the rule also takes the first word out ("Où", "Where")."""
    assert RL.caps_out("Où est né Nélida Bilbao ?") == "est né ?" and RL.read("Où est né Nélida Bilbao ?", []) == "fr"
    assert RL.caps_out("Where was Désiré Dihau born?") == "was born ?" and RL.read("Where was Désiré Dihau born?", []) == "en"
    assert RL.read("When did Nélida Bilbao die?", []) == "en"



def test_no_name_and_under_two_words_left_the_first_word_back():
    """Cowork's amendment (16:06), written after these four short forms were seen (read whole, all four read fr)."""
    assert RL.read("Who Désiré Dihau?", []) == "en" and RL.read("Who wrote Les Misérables?", []) == "en"
    assert RL.read("Et Châtillon ?", []) == "fr" and RL.read("And La Jolla?", []) == "en"     # a lone function word
    for q in ("Où Nélida Bilbao ?", "Qui Désiré Dihau ?", "Quand Victor Hugo ?", "Pourquoi Napoléon ?"):
        assert RL.read(q, []) == "fr", q
    assert RL.read("Châtillon ?", []) == guess_lang("Châtillon ?")          # the name first and alone: as read whole


def test_the_same_short_form_rule_where_a_name_is_found():
    """Cowork, 16:10: one rule on both paths (read whole before it, all three read fr)."""
    assert RL.read("Who Désiré Dihau?", ["désiré dihau"]) == "en"
    assert RL.read("Who La Jolla?", ["la jolla"]) == "en"
    assert RL.read("Qui Bill Mollison ?", ["bill mollison"]) == "fr"


def test_no_name_and_capitalized_words_that_are_no_name():
    """Cowork's second made case: a month, "King", a place, taken out with the names."""
    assert RL.read("What happened in Paris in May 1940?", []) == "en"
    assert RL.read("Que s'est-il passé à Paris en Mai 1940 ?", []) == "fr"
    assert RL.read("Who was King of France in July 1830?", []) == "en"
    assert RL.read("Quel roi régnait en France en Juillet 1830 ?", []) == "fr"
    assert guess_lang("Who was the King of Le Mans?") == "fr" and RL.read("Who was the King of Le Mans?", []) == "en"
    assert RL.read("Qui était le roi de New York ?", []) == "fr"


def test_almost_all_name_falls_back_as_written():
    assert RL.read("Et Châtillon ?", ["Châtillon"]) == "fr"              # one word left, a French function word
    assert RL.read("And La Jolla?", ["La Jolla"]) == "en"                # one word left, an English function word
    assert RL.read("Châtillon ?", ["Châtillon"]) == guess_lang("Châtillon ?") == "fr"   # nothing left: read whole
    assert RL.read("La Jolla?", ["La Jolla"]) == guess_lang("La Jolla?") == "fr"        # (as today: the rule's limit)


def test_the_record_reads_once(on):
    rec = {"question": LA_SALLE, "seed": "rene robert cavelier sieur de la salle", "entities": []}
    assert RL.of(rec) == "en" and rec["lang"] == "en"
    rec["seed"] = None                                                     # read once: a later name moves nothing
    assert RL.of(rec) == "en"


def test_off_no_lang_and_no_line(off):
    rec = {"question": "Où est né Bill Mollison ?", "answer": None, "verified": False, "reason": "no_plan"}
    before = dict(rec)
    RL.keep(rec)
    assert RL.of(rec) is None and rec == before


def test_a_refusal_gets_the_facts_line_in_the_questions_language(on):
    fr = {"question": "Où est né Bill Mollison ?", "seed": "bill mollison", "answer": None, "verified": False}
    en = {"question": LA_SALLE, "seed": "rene robert cavelier sieur de la salle", "answer": None, "verified": False}
    RL.keep(fr), RL.keep(en)
    assert fr["reply"] == RL.dont_know("fr") and fr["reply"].startswith("Je suis désolé") and fr["dont_know"]
    assert en["reply"] == RL.dont_know("en") and en["reply"].startswith("I am sorry") and en["dont_know"]


def test_an_answer_or_a_line_already_said_is_left_alone(on):
    rec = {"question": "Où est né Bill Mollison ?", "answer": "Withersfield", "verified": True}
    said = {"question": "Où est né Bill Mollison ?", "answer": None, "verified": False, "reply": "Mes sources..."}
    RL.keep(rec), RL.keep(said)
    assert "reply" not in rec and said["reply"] == "Mes sources..." and "dont_know" not in said


def test_an_ask_back_in_french(on):
    rec = {"question": "Où est né John Smith ?", "seed": "john smith", "answer": None, "verified": False,
           "clarify": {"question": "Which one do you mean?", "choices": [{"label": "John Smith", "detail": "x"}]}}
    RL.keep(rec)
    assert rec["clarify"]["question"] == "Lequel voulez-vous dire ?" and "reply" not in rec
    hop = {"question": "Quelle est la capitale du pays de Marie Curie ?", "seed": "marie curie", "answer": None,
           "verified": False, "clarify": {"question": "Marie Curie has more than one country of citizenship. Which one do "
                                                       "you mean?", "parts": ["Marie Curie", "country of citizenship"],
                                          "choices": [{"label": "France", "detail": "leads to Paris"},
                                                      {"label": "Poland", "detail": "leads to Warsaw or Kraków"}]}}
    RL.keep(hop)
    assert hop["clarify"]["question"] == ("Marie Curie a plus d'une valeur pour country of citizenship. "
                                          "Laquelle voulez-vous dire ?")
    assert [c["detail"] for c in hop["clarify"]["choices"]] == ["mène à Paris", "mène à Warsaw ou Kraków"]
    assert "parts" not in hop["clarify"]


def test_an_english_ask_back_drops_its_parts_and_keeps_its_words(on):
    q = "Marie Curie has more than one country of citizenship. Which one do you mean?"
    rec = {"question": "What is the capital of Marie Curie's country?", "seed": "marie curie", "answer": None,
           "verified": False, "clarify": {"question": q, "parts": ["Marie Curie", "country of citizenship"]}}
    RL.keep(rec)
    assert rec["clarify"] == {"question": q}


def test_the_hop_ask_back_carries_its_parts_only_under_the_flag(on, monkeypatch):
    from types import SimpleNamespace as N
    from cubbyllm.reasoning.ask_claims import branch_clarify
    plan = N(n_hop=2, tail="country of citizenship of Marie Curie", relations=["country of citizenship", "capital"])
    res = N(reason="ambiguous_hop", trace=[], branches=[
        {"via": [{"hop": 0, "object": "France"}], "status": "verified", "answer": "Paris"},
        {"via": [{"hop": 0, "object": "Poland"}], "status": "verified", "answer": "Warsaw"}])
    assert branch_clarify(plan, res)["parts"] == ["Marie Curie", "country of citizenship"]
    monkeypatch.setenv("CB_REPLY_LANG", "0")
    assert "parts" not in branch_clarify(plan, res)


def _wa():
    spec = importlib.util.spec_from_file_location("wa0163", HERE / "test_worlds_agree_0163.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def armed(monkeypatch):
    from cubbyllm.reasoning import place_relation, worlds_agree
    m = _wa()
    monkeypatch.setenv(worlds_agree.FLAG, "1")
    monkeypatch.setattr(place_relation, "_TABLE", place_relation.load(m.TABLE))
    monkeypatch.setattr(worlds_agree, "STORE", m.made_store())
    monkeypatch.setattr(worlds_agree, "_SINGLE", {})
    return m


def test_a_disagreement_line_in_french_and_an_english_one_with_a_french_name(armed, monkeypatch):
    from cubbyllm.reasoning import worlds_agree
    m = armed
    store = m.made_store()
    store.ents["Q90"] = m._item("Jean de La Fontaine", (19, "Q10"))
    monkeypatch.setattr(worlds_agree, "STORE", store)
    fact = "Cambridge City Indiana is the birthplace of Jean de La Fontaine"

    def said(question, flag):
        monkeypatch.setenv("CB_REPLY_LANG", flag)
        loop, lr, rec = m.turn([fact], fact)
        rec.update(question=question, seed="jean de la fontaine", entities=["jean de la fontaine"])
        assert worlds_agree.check(loop, question, lr, rec)
        return rec

    en = "What is the birthplace of Jean de La Fontaine?"
    assert guess_lang(en) == "fr"                                          # the host's reader today: "La"
    assert said(en, "0")["reply"].startswith("Mes sources ne concordent pas : ")      # off: as today
    on_en = said(en, "1")
    assert on_en["lang"] == "en" and on_en["reply"].startswith("My sources disagree: ")
    on_fr = said("Dans quelle ville est né Jean de La Fontaine ?", "1")
    assert on_fr["lang"] == "fr" and on_fr["reply"].startswith("Mes sources ne concordent pas : ")
