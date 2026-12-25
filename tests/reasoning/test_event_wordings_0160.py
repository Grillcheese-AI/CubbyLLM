"""Order 0160 (CB_EVENT_WORDINGS=1). Off: the table, the check and the profile question are as before. On: an event named
as a noun asks no tense, by a noun's filing or by the table's names in "the N of X" / "X's N"; the event's own verb in
the present or the future stays refused; a name is not an auxiliary; the profile entity is a placed span."""
import json
from types import SimpleNamespace as NS

import pytest

from cubbyllm.reasoning import event_wordings as EW
from cubbyllm.reasoning.ask_forms import profile_ask
from cubbyllm.reasoning.ask_memory import AskMemory
from cubbyllm.reasoning.everyday import EverydayForms, everyday_forms
from cubbyllm.reasoning.planner import Triple
from cubbyllm.reasoning.question_forms import Forms, tense_of

FLAGS = ("CB_EVENT_WORDINGS", "CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")
TABLE = {"properties": {
    "P19": {"label": {"en": "place of birth", "fr": "lieu de naissance"},
            "aliases": {"en": ["birthplace", "birth place", "born", "born in"], "fr": ["né à", "ville de naissance"]}},
    "P20": {"label": {"en": "place of death", "fr": "lieu de mort"}, "aliases": {"en": ["deathplace", "died in", "killed in"]}},
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"en": ["birth date", "born on"]}},
    "P570": {"label": {"en": "date of death", "fr": "date de mort"}, "aliases": {"en": ["death date", "death", "dead"]}}}}
NEW = {"Dans quelle ville est né {S} ?", "Dans quelle ville est née {S} ?", "{S} est né où ?", "{S} est née où ?",
       "Où est-ce que {S} est né ?", "Où est-ce que {S} est née ?", "Quelle est la ville natale de {S} ?",
       "What is {S}'s place of birth?", "En quelle année est né {S} ?", "En quelle année est née {S} ?",
       "What is {S}'s date of birth?", "Où est décédé {S} ?", "Où est décédée {S} ?", "Where did {S} pass away?"}
VERBS = ["When is {S} born?", "Where is {S} born?", "When does {S} die?", "Where does {S} die?", "When will {S} be born?",
         "Where will {S} be born?", "When will {S} die?", "Where will {S} die?"]
NOUNS = ["What is {S}'s birthday?", "When is {S}'s birthday?", "What is {S}'s date of birth?", "What is {S}'s place of birth?",
         "What is the birthplace of {S}?", "What is {S}'s birthplace?", "What is the birth date of {S}?",
         "Quelle est la ville natale de {S} ?"]


@pytest.fixture(autouse=True)
def table(monkeypatch, tmp_path):
    from cubbyllm.reasoning import statement_time
    from cubbyllm.sources import wikidata_aliases
    for f in FLAGS:
        monkeypatch.delenv(f, raising=False)
    (tmp_path / "props.json").write_text(json.dumps(TABLE), encoding="utf-8")
    monkeypatch.setattr(wikidata_aliases, "PROPERTY_TABLE", tmp_path / "props.json")
    monkeypatch.setattr(statement_time, "_FR_WORDS", None)
    monkeypatch.setattr(EW, "_NAMES", None)
    monkeypatch.setattr(EW, "_VOCAB", None)


def rel_of(form: str) -> str:
    return next(r for r, (_k, by) in EW.FORMS_0160.items() for fs in by.values() if form in fs)


def why(question: str, rel: str):
    """The loop's time check on one made fact of Victor Hugo's: a date, or a place with no date."""
    value = "1802-02-26" if rel.startswith("date") else "Besançon"
    loop = AskMemory.__new__(AskMemory)
    loop._forms, loop.world, loop._everyday = None, NS(times={}), EverydayForms(everyday_forms(templates=""))
    h = NS(triple=Triple(value, rel, "victor hugo"), fact=f"{value} is the {rel} of Victor Hugo")
    return loop._time_check(question.replace("{S}", "Victor Hugo"), NS(result=NS(trace=[h])))


def filed(forms: dict) -> dict:
    return {f: (rel, t) for rel, (_k, by) in forms.items() for t, fs in by.items() for f in fs}


def test_off_the_table_the_check_and_the_profile_are_as_before(monkeypatch):
    off = filed(everyday_forms(templates=""))
    assert not NEW & set(off) and off["What is {S}'s birthday?"] == ("date of birth", "present")
    assert why("What is {S}'s birthday?", "date of birth") and why("What is the birthplace of {S}?", "place of birth")
    assert tense_of("Quel était le lieu de naissance de Mattie Do ?") == "present"
    assert not EW.noun("What is the birthplace of X?", "place of birth") and EW.not_names("Mattie Do ?") == "Mattie Do ?"
    assert not EW.contracted("Victor Hugo's born where?", "place of birth")
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    pa = profile_ask("Où est décédé Bernhard Ankermann ?")
    assert EW.profile(NS(emitter=None), "Où est décédé Bernhard Ankermann ?", pa) == pa


def test_on_the_eleven_forms_and_no_other(monkeypatch):
    off = filed(everyday_forms(templates=""))
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    on = filed(everyday_forms(templates=""))
    assert set(on) - set(off) == NEW and set(off) == set(on) - NEW
    assert {f for f in on if on[f] != off.get(f, on[f])} == {"What is {S}'s birthday?", "When is {S}'s birthday?"}
    assert on["What is {S}'s birthday?"] == ("date of birth", EW.NOUN) == on["When is {S}'s birthday?"]
    for f in NEW:
        assert on[f][0] == rel_of(f)


def test_each_wording_is_read_by_its_form_its_subject_whole(monkeypatch):
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    ev = EverydayForms(everyday_forms(templates=""))
    for f in NEW | {"What is {S}'s birthday?", "When is {S}'s birthday?"}:
        assert ev.parse(f.replace("{S}", "Marie Curie"))[:2] == ("Marie Curie", rel_of(f)), f
    assert ev.restate("Où est décédé Bernhard Ankermann ?")[1:] == ("place of death", "Bernhard Ankermann")


@pytest.mark.parametrize("tier", [False, True])
def test_a_noun_asks_no_tense_and_the_verb_forms_stay_refused(monkeypatch, tier):
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    if tier:
        monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    for q in NOUNS:
        rel = "date of birth" if "birth" in q and "place" not in q and "birthplace" not in q else "place of birth"
        assert why(q, rel) is None, q
    for q in VERBS:
        for rel in ([r for r in ("place of birth", "date of birth") if "born" in q] or ["place of death", "date of death"]):
            assert why(q, rel), (q, rel)
    assert why("Where was {S} born?", "place of birth") is None


def test_a_verb_among_the_names_is_never_a_noun(monkeypatch):
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    for q in ("Where was Victor Hugo born in?", "What city was Victor Hugo born in?", "Who was born in Besançon?",
              "Where is Victor Hugo born?", "When was Victor Hugo born on?"):
        assert not any(EW.noun(q, r) for r in ("place of birth", "date of birth")), q
    assert EW.noun("What is Victor Hugo’s Birthplace?", "place of birth") and EW.noun("When was the death of X?", "date of death")
    assert not EW.noun("What is the birthplace of X?", "date of birth")


@pytest.mark.parametrize("tier", [False, True])
def test_a_verb_after_s_asks_the_present(monkeypatch, tier):
    """Cowork, 13:09: the table's verbs are never a noun after "'s": that "'s" is "is", and the present is refused."""
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    if tier:
        monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    assert EW.split("place of birth") == ({"place of birth", "birthplace", "birth place"}, {"born", "born in"})
    assert EW.split("date of death") == ({"date of death", "death date", "death"}, {"dead"})
    for q, rel in (("Victor Hugo's born where?", "place of birth"), ("Where's Victor Hugo born?", "place of birth"),
                   ("Where Is Victor Hugo born?", "place of birth"), ("Victor Hugo's born in which city?", "place of birth"),
                   ("Victor Hugo's died in which city?", "place of death"), ("Victor Hugo's killed in which city?",
                   "place of death"), ("Victor Hugo's dead since when?", "date of death")):
        assert why(q, rel), q
    for q, rel in (("What is Victor Hugo's birthplace?", "place of birth"), ("When was Victor Hugo's death date?",
                   "date of death"), ("What is Victor Hugo's death date?", "date of death")):
        assert why(q, rel) is None, q
    assert tense_of("Where Is Victor Hugo born?") is None              # the capital "Is" is taken out as a name's word,
    assert Forms().parse("Where Is Victor Hugo born?")[2] == "present"  # and the table's own form refuses it


def test_a_name_is_not_an_auxiliary(monkeypatch):
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    assert tense_of("Quel était le lieu de naissance de Mattie Do ?") is None
    assert tense_of("Quelle était la date de naissance de Ronald Does ?") is None
    assert tense_of("Where was Mattie Do born?") == "past" and tense_of("What was the date of birth of Will Or?") == "past"
    assert tense_of("Does Victor Hugo have a son?") == "present" and tense_of("Is Paris big?") == "present"
    assert tense_of("WHERE IS VICTOR HUGO BORN?") == "present"          # no case: the auxiliary is kept


PLACED = {"Who is Victor Hugo?": ["Victor Hugo"], "Who was Marie Curie?": ["Marie Curie"],
          "What is the Eiffel Tower?": ["the Eiffel Tower"], "Where is Paris?": ["Paris"],
          "What is photosynthesis?": ["photosynthesis"], "What is a black hole?": ["a black hole"],
          "Where is the Louvre?": ["the Louvre"], "What was Victor Hugo known for?": ["Victor Hugo"],
          "Qui est Marie Curie ?": ["Marie Curie"], "Où est Besançon ?": ["Besançon"],
          "Qu'est-ce que la photosynthèse ?": ["photosynthèse"], "Où se trouve le Louvre ?": ["le Louvre"]}


class Index:
    def spans(self, question):
        return [(t, 0, 0) for t in PLACED.get(question, ["Bernhard Ankermann"])]


def test_the_profile_entity_is_a_placed_span_without_its_article(monkeypatch):
    monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    loop = NS(emitter=NS(index=Index()))
    for q in PLACED:                                            # Code C's 12 made questions: each keeps its path
        pa = profile_ask(q)
        assert pa and EW.profile(loop, q, pa) == pa, q
    q = "Où est décédé Bernhard Ankermann ?"
    assert profile_ask(q) == ("where", "décédé Bernhard Ankermann") and EW.profile(loop, q, profile_ask(q)) is None
    monkeypatch.delenv("CB_PLACE_SUBJECT")
    assert EW.profile(loop, q, profile_ask(q)) == profile_ask(q)   # the rule needs the placement
