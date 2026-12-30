"""Order 0159 (Cowork's rulings 2a-2c, under CB_STATEMENT_TIME=1, the span rule under CB_PLACE_SUBJECT=1): a question
the restate took is read in its form's tense; an event named as a noun asks no tense in French; "Où X est-il né ?"
reaches a form, its question word out of the name's span. Off, the table, the check and the placement are as before.
The time check is run as the loop runs it (`AskMemory._time_check`), on a walked fact made here."""
import json
from types import SimpleNamespace as NS

import pytest

from cubbyllm.reasoning import everyday, place_subject as P
from cubbyllm.reasoning.ask_memory import AskMemory
from cubbyllm.reasoning.everyday import INVERTED, EverydayForms, everyday_forms
from cubbyllm.reasoning.planner import Triple
from cubbyllm.reasoning.slots import NameIndex, extract

NAME = "Victor Hugo"


TABLE = {"properties": {          # a made property table: the source's labels and aliases for the event relations
    "P19": {"label": {"en": "place of birth", "fr": "lieu de naissance"}, "aliases": {"fr": ["né à", "ville de naissance"]}},
    "P20": {"label": {"en": "place of death", "fr": "lieu de mort"}, "aliases": {"fr": ["lieu de décès", "mort à"]}},
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"fr": ["naissance", "né le"]}},
    "P38": {"label": {"en": "currency", "fr": "monnaie"}, "aliases": {"fr": ["devise"]}}}}


@pytest.fixture
def tier(monkeypatch, tmp_path):
    from cubbyllm.reasoning import statement_time
    from cubbyllm.sources import wikidata_aliases
    monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    (tmp_path / "props.json").write_text(json.dumps(TABLE), encoding="utf-8")
    monkeypatch.setattr(wikidata_aliases, "PROPERTY_TABLE", tmp_path / "props.json")
    monkeypatch.setattr(statement_time, "_FR_WORDS", None)


class Loop(AskMemory):
    def __init__(self):
        self._forms, self.world, self._everyday = None, NS(times={}), EverydayForms(everyday_forms(templates=""))


def why(question: str, rel: str, value: str):
    """The time check on one walked fact, `value` the relation's of Victor Hugo (an undated fact: no `times`)."""
    h = NS(triple=Triple(value, rel, NAME.lower()), fact=f"{value} is the {rel} of {NAME}")
    return Loop()._time_check(question, NS(result=NS(trace=[h])))


def all_forms():
    return {f for _k, by in everyday_forms(templates="").values() for fs in by.values() for f in fs}


def test_off_the_table_and_the_check_are_as_before(monkeypatch, tier):
    monkeypatch.delenv("CB_STATEMENT_TIME")
    eight = {f for _k, by in INVERTED.values() for fs in by.values() for f in fs}
    assert len(eight) == 8 and not eight & all_forms()
    assert EverydayForms(everyday_forms(templates="")).parse(f"Où {NAME} est-il né ?") is None
    assert why("Quelle est la date de naissance de Victor Hugo ?", "date of birth", "1802-02-26") is None   # no French tense
    assert why("Where is Victor Hugo born?", "place of birth", "Besançon") is not None   # English, as before
    from cubbyllm.reasoning.question_forms import noun_tense
    assert noun_tense("Quelle est la date de naissance de Victor Hugo ?", "date of birth", "present") == "present"


def test_the_eight_forms_on_filed_under_the_past_and_no_other(tier):
    ev = EverydayForms(everyday_forms(templates=""))
    for q, rel in [("Où {} est-il né ?", "place of birth"), ("Où {} est-elle née ?", "place of birth"),
                   ("Où {} est-il mort ?", "place of death"), ("Où {} est-elle morte ?", "place of death"),
                   ("Quand {} est-il né ?", "date of birth"), ("Quand {} est-elle née ?", "date of birth"),
                   ("Quand {} est-il mort ?", "date of death"), ("Quand {} est-elle morte ?", "date of death")]:
        assert ev.parse(q.format(NAME)) == (NAME, rel, "past")
    for q in ("Où est décédé {} ?", "Où est-ce que {} est né ?", "Où {} est né ?", "Quel est le lieu de naissance de {} ?"):
        assert ev.parse(q.format(NAME)) is None                   # the unseen wordings stay unseen


def test_a_question_the_restate_took_is_read_in_its_forms_tense(tier):
    assert why("Où est né Victor Hugo ?", "place of birth", "Besançon") is None          # 0155's ten: filed past
    assert why("Où Victor Hugo est-il né ?", "place of birth", "Besançon") is None
    assert why("Quand est né Victor Hugo ?", "date of birth", "1802-02-26") is None
    assert why("Where is Victor Hugo born?", "place of birth", "Besançon") == \
        "asked in the present, the event carries no date"        # English's own form, filed present: as before


def test_no_form_the_auxiliary_is_read(tier):
    assert why("Où est décédé Victor Hugo ?", "place of death", "Paris") == "asked in the present, the event carries no date"


def test_an_event_named_as_a_noun_asks_no_tense_in_french(tier):
    assert why("Quelle est la date de naissance de Victor Hugo ?", "date of birth", "1802-02-26") is None
    assert why("Quel est le lieu de naissance de Victor Hugo ?", "place of birth", "Besançon") is None
    assert why("Quel est le lieu de décès de Victor Hugo ?", "place of death", "Paris") is None   # an alias of P20
    assert why("Quelle est la date du baptême de Victor Hugo ?", "date of birth", "1802-02-26") is not None   # not its words


def test_the_present_stays_the_present(tier):
    ev = EverydayForms(everyday_forms(templates=""))
    assert ev.parse("De quoi est fait le pain ?")[2] == "present"                         # the present passive
    from cubbyllm.reasoning import statement_time as st
    assert st.form_tense(Loop(), "De quoi est faite la Tour Eiffel ?") == "present"
    assert st.form_tense(Loop(), "Quelle est la capitale de la France ?") == "present"
    assert st.form_tense(Loop(), "Quelle est la population de la France ?") is None       # no form: the auxiliary
    assert why("Quelle est la monnaie de la France ?", "currency", "euro") is None        # a state: undated, not checked


class Rel:
    WORDS = {"lieu de naissance", "date de naissance", "né", "née", "born"}

    def relations(self, text):
        return ["x"] if " ".join(text.lower().split()) in self.WORDS else []


def names(q, store):
    ix = NameIndex([])
    ix.labels = store
    return [s.text for s in extract(q, ix).spans if s.kind == "E"]


@pytest.fixture
def place(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")                 # the stage: rule c runs with the tier on (ruling 11)
    monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    monkeypatch.setattr(P, "_REL", Rel())


def store(*labels):
    return lambda text: " ".join(text.lower().split()) in labels


def test_the_question_word_leaves_the_span_where_the_store_has_no_whole_run(place):
    assert names("Où Victor Hugo est-il né ?", store("victor hugo")) == ["Victor Hugo"]
    assert names("Quand Victor Hugo est-elle morte ?", store("victor hugo")) == ["Victor Hugo"]
    assert names("Où Victor Hugo est-il né ?", store("victor hugo", "où victor hugo")) == ["Où Victor Hugo"]   # whole


def test_the_span_rule_needs_a_frame_word_first_and_a_store(place):
    assert names("Victor Hugo est né où ?", store("victor hugo")) == ["Victor Hugo"]
    assert names("Le Corbusier est né où ?", store("le corbusier")) == ["Le Corbusier"]   # the store holds it whole
    assert P._ask_word_out("Où Victor Hugo est-il né ?", [("Où Victor Hugo", 0, 14)], lambda t: False) == \
        [("Victor Hugo", 3, 14)]
    assert names("Où Victor Hugo est-il né ?", None) == ["Où Victor Hugo"]                # no store: as before


def test_ruling_11_the_three_flags_lose_ou_the_two_placement_flags_keep_it(monkeypatch):
    """With the stage's three flags the run loses "Où"; with the two placement flags alone it keeps it, as 0158
    read it (`71ba3358`, `acc0158_new`)."""
    monkeypatch.setattr(P, "_REL", Rel())
    for f in ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION", "CB_STATEMENT_TIME"):
        monkeypatch.setenv(f, "1")
    assert names("Où Victor Hugo est-il né ?", store("victor hugo")) == ["Victor Hugo"]
    monkeypatch.delenv("CB_STATEMENT_TIME")
    assert names("Où Victor Hugo est-il né ?", store("victor hugo")) == ["Où Victor Hugo"]
    assert names("Quand Victor Hugo est-elle morte ?", store("victor hugo")) == ["Quand Victor Hugo"]


def test_the_span_rule_is_off_with_the_flag(monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    ix = NameIndex([])
    ix.labels = store("victor hugo")
    assert [s.text for s in extract("Où Victor Hugo est-il né ?", ix).spans if s.kind == "E"] == ["Où Victor Hugo"]
    assert everyday.__wiring__ == "WIRED"


def test_a_state_keeps_its_auxiliary_even_named_as_a_noun(tier):
    loop = Loop()
    fact = "franc is the currency of Victor Hugo"
    loop.world.times = {fact: {"start": "1795", "end": "2001"}}
    h = NS(triple=Triple("franc", "currency", NAME.lower()), fact=fact)
    assert loop._time_check("Quelle est la monnaie de Victor Hugo ?", NS(result=NS(trace=[h]))) is not None   # ended
    assert loop._time_check("Quelle était la monnaie de Victor Hugo ?", NS(result=NS(trace=[h]))) is None
