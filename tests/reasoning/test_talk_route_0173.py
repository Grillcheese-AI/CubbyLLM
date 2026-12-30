"""Order 0173 (CB_TALK_ROUTE, Cowork's ruling of 2026-12-28 09:16): small talk is talk. A greeting, a farewell or a
remark that names nothing goes to talk in each language, even when its world score clears the threshold; a fact
question stays in ask, a lower-case subject in a frame and a title that begins "My" included; a question about the
person is refused in its language, never answered from the world store; one about Cubby is talk. The flag is built on
0170's (Cowork, 09:39): the boot refuses it alone; with 0170's alone or both off, nothing here is read and the route is
as it was."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "standin"), str(ROOT / "standin" / "data")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cubbyllm.reasoning import fact_route, talk_route as R  # noqa: E402

TO_TALK = {"en": ["Morning!", "See you!", "I lost my keys this morning."],
           "fr": ["Bon matin", "À demain !", "Il pleut encore ici."]}          # a greeting, a farewell, a remark
STAY_IN_ASK = ["Pourrais-tu me donner le lieu de naissance de Victor Hugo ?", "the capital of france",
               "quand est né victor hugo ?", "do you know when victor hugo was born?",
               "sais-tu qui a écrit les misérables ?", "Who founded My Chemical Romance?",
               "When was My Bloody Valentine formed?", "Quand est sorti « Ma vie en rose » ?",
               "is the earth flat?", "est-ce qu'il va pleuvoir demain ?"]
PERSON = ["What is my name?", "Quel est mon nom ?", "What did I tell you?"]
CUBBY = ["How old are you?", "quel âge as-tu ?", "Quel est ton nom ?"]
TO_CUBBY = ["On discute un peu ?", "Tu peux me remonter le moral un peu ?", "Do you remember what I told you earlier?",
            "Did you sleep well?"]
ALL = [t for v in TO_TALK.values() for t in v] + STAY_IN_ASK + PERSON + CUBBY + TO_CUBBY


@pytest.fixture(autouse=True)
def _props(monkeypatch):
    """The property table is data, not code: the labels the made cases ask, and the words a remark holds that the real
    table also lists (item 0: "i", "on", "me", "lost", "name", "nuit")."""
    monkeypatch.setattr(fact_route, "_PROPS", {"place of birth", "date of birth", "lieu de naissance", "date de naissance", "capital",
                                               "author", "i", "on", "me", "lost", "name", "nuit", "day"})
    monkeypatch.delenv("CB_FACT_ROUTE", raising=False)
    monkeypatch.delenv("CB_SNN_INPUT", raising=False)
    cached = R.framed
    cached.cache_clear()
    yield
    cached.cache_clear()


def _on(monkeypatch):
    """The fix on: both flags, as every fix-on read carries them."""
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    monkeypatch.setenv("CB_TALK_ROUTE", "1")


class _Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Nice to hear from you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["Nice to hear from you."] * n


def _brain():
    """A brain whose world resembles every turn (score 0.9 over a threshold of 0.1): residual small talk goes to ask by
    retrieval unless the flag says it names nothing."""
    from cubbyllm.brain import CubbyBrain
    return CubbyBrain(_Talk(), lambda q, k=3: [(0.9, "berlin is the capital of germany")],
                      ["berlin is the capital of germany"], route_tau=0.1)


def _cortex(text):
    return _brain().route(text)["cortex"]


def test_small_talk_goes_to_talk_in_each_language_even_when_the_store_resembles_it(monkeypatch):
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    off = {t: _brain().route(t) for v in TO_TALK.values() for t in v}
    assert {(r["cortex"], r["why"]) for r in off.values()} == {("reasoning", "retrieval")}   # the misroute
    _on(monkeypatch)
    for t in off:
        r = _brain().route(t)
        assert (r["cortex"], r["why"]) == ("talk", "small talk"), t


def test_a_fact_question_stays_in_ask_whatever_its_case_or_title(monkeypatch):
    _on(monkeypatch)
    for t in STAY_IN_ASK:
        assert _cortex(t) == "reasoning", t
    for t in STAY_IN_ASK[:3] + STAY_IN_ASK[4:5]:         # a property framed, in any case: ask, as 0170's frames go
        assert R.framed(t), t
    t = STAY_IN_ASK[3].rstrip("?")                       # no form reads it: its wh-clause of the world keeps it, "?"
    assert not R.names(t) and R.retrieves(t) and _cortex(t) == "reasoning"   # or not


def test_a_title_that_begins_with_my_is_a_subject_not_the_person():
    for t in STAY_IN_ASK[5:8]:
        assert R.names(t) and R._possessive(t) is None, t
    assert R._possessive("What is my name?") == "person" and R._possessive("Quel est ton nom ?") == "cubby"


def test_a_question_about_the_person_is_refused_in_its_language_never_the_world(monkeypatch):
    from cubbyllm.speech.identity import T, load_facts
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    assert {_cortex(t) for t in PERSON} == {"reasoning"}                     # off: the world store, as 0172 saw
    _on(monkeypatch)
    f = load_facts()
    for t, lang in zip(PERSON, ("en", "fr", "en")):
        b = _brain()
        assert b.route(t)["cortex"] == "own", t
        rec = b.turn(t)
        assert rec["kind"] == "own" and rec["dont_know"] and rec["reply"] == T(f, "dont_know_line", lang), t
        assert "task" not in rec                         # no store was asked


def test_a_question_about_cubby_and_one_to_cubby_are_talk(monkeypatch):
    _on(monkeypatch)
    for t in CUBBY:
        r = _brain().route(t)
        assert (r["cortex"], r["why"]) == ("talk", R.WHY_CUBBY), t
    for t in TO_CUBBY:
        r = _brain().route(t)
        assert (r["cortex"], r["why"]) == ("talk", R.WHY_TALK), t


def _boom(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("read with the flag off")
    for name in ("framed", "names", "question", "retrieves", "whose"):
        monkeypatch.setattr(R, name, boom)


def test_off_nothing_is_read_and_the_route_is_as_before(monkeypatch):
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    _boom(monkeypatch)
    routes = {t: _brain().route(t) for t in ALL}
    assert routes["What is my name?"]["why"] == "a question about the world"
    assert routes["On discute un peu ?"]["cortex"] == "reasoning"
    assert routes[STAY_IN_ASK[0]]["cortex"] == "talk"                       # 0170's wording, its flag off: as before


def test_with_0170s_flag_alone_each_framed_question_goes_where_0170_sent_it(monkeypatch):
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    _boom(monkeypatch)
    routes = {t: _brain().route(t) for t in ALL}
    assert (routes[STAY_IN_ASK[0]]["cortex"], routes[STAY_IN_ASK[0]]["why"]) == ("reasoning", fact_route.WHY)
    assert (routes[STAY_IN_ASK[4]]["cortex"], routes[STAY_IN_ASK[4]]["why"]) == ("talk", "about Cubby himself")


def test_both_flags_send_0170s_wording_and_a_lower_case_frame_to_ask(monkeypatch):
    _on(monkeypatch)
    r0, r4 = _brain().route(STAY_IN_ASK[0]), _brain().route(STAY_IN_ASK[4])
    assert (r0["cortex"], r0["why"]) == ("reasoning", fact_route.WHY)        # 0170's own frame, 0170's reason
    assert (r4["cortex"], r4["why"]) == ("reasoning", R.WHY_FRAMED)          # the frame in any case: this flag's


def test_the_boot_refuses_the_talk_flag_without_0170s(monkeypatch):
    monkeypatch.delenv("CB_FACT_ROUTE", raising=False)
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    R.refuse_alone()                                     # both off: boots
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    R.refuse_alone()                                     # 0170 alone: boots
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    R.refuse_alone()                                     # both: boots
    monkeypatch.delenv("CB_FACT_ROUTE")
    with pytest.raises(SystemExit, match="CB_TALK_ROUTE=1 without CB_FACT_ROUTE=1"):
        R.refuse_alone()
    import inspect
    from cubby_serve import cli
    assert "refuse_alone()" in inspect.getsource(cli.boot)


def test_a_turn_the_flag_sends_to_talk_names_nothing_and_asks_nothing_of_the_world(monkeypatch):
    _on(monkeypatch)
    for t in [t for v in TO_TALK.values() for t in v] + TO_CUBBY:
        assert not R.names(t), t
    for t in [t for v in TO_TALK.values() for t in v]:
        assert not R.retrieves(t), t
    assert R.names("Thanks, Marie!") and R.names("Bonne nuit, Paul !")      # a reported class: it names someone
    assert not R.framed("La fête d'anniversaire de mon ami était super.")    # its subject is the speaker's


def test_under_the_harness_a_question_about_the_person_is_framed_as_chat_with_no_store():
    from cubby_serve.harness_rules import GRANTS
    from cubby_serve.harness_think import KINDS
    assert KINDS["own"] == "chat" and not GRANTS["chat"] & {"read_store", "read_wiki", "fetch", "read_history"}


def test_a_name_is_not_a_song_and_a_wh_clause_inside_a_remark_is_not_an_ask(monkeypatch):
    """Two rules written after rows were seen (listed in the Report): a name is not a creative ask (the count before
    the freeze sent this fact question to talk), and a wh-clause keeps retrieval only as the turn's ask (the dry run
    sent the remark to ask)."""
    t = "Dis-moi la date de naissance de Song Zuying."
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    assert _brain().route(t)["why"] == "a feeling, opinion or creative ask"    # 0170 alone: as before
    _on(monkeypatch)
    assert _cortex(t) == "reasoning"
    for c in ("Write me a song about Paris.", "Écris-moi une chanson.", "Tell me a joke.", "Sing me a song!"):
        assert _brain().route(c)["why"] == "a feeling, opinion or creative ask", c
    r = "I can't decide what to cook for dinner."
    assert not R.retrieves(r) and _cortex(r) == "talk"
    assert R.retrieves("do you know when victor hugo was born") and R.retrieves("So what time is it")
