"""Order 0135 (CB_PREMISE_CHECK=1): a stated premise the store does not confirm is refused, naming what it holds.

Pins the claim on fixtures (no network, EN and FR): a premise that agrees lets the turn go on; one the store holds
otherwise is refused ``premise_not_held`` with both named; one about a pair the store does not hold is refused
``premise_unchecked``; a name several items share is asked back before any check; a question with no premise form
is untouched; with the flag off nothing runs (the brain's and the board's turns never reach the check).
"""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import premise as P
from cubbyllm.worlds.base import FactStore

FR = {"nature de l'élément": "instance", "capitale": "capital", "date de naissance": "date of birth"}


def _store():
    s = FactStore()
    for t in ["Taxxon is the instance of Iridomyrmex", "Paris is the capital of France",
              "1932 is the date of birth of Masaki Tsuji", "mathematician is the occupation of Ada Lovelace",
              "writer is the occupation of Ada Lovelace", "genus is the instance of Formica"]:
        s.add(t)
    return s


def _screen(text, world=None):
    return P.screen(world if world is not None else _store(), text, fr_table=FR)


@pytest.mark.parametrize("text", [
    "Given that Taxxon is the instance of Iridomyrmex, what is the instance of Iridomyrmex?",
    "If Paris is the capital of France, what is the population of Paris?",
    "Suppose writer is the occupation of Ada Lovelace, what did she write?",
    "Étant donné que Taxxon est la nature de l'élément de Iridomyrmex, quelle est la nature de l'élément de Iridomyrmex ?",
    "Si Paris est la capitale de la France, quelle est la population de Paris ?"])
def test_a_premise_the_store_holds_agrees(text):
    assert _screen(text)["code"] == "premise_agrees"


def test_a_premise_the_store_holds_otherwise_is_refused_naming_both():
    r = _screen("Given that Atlantis is the instance of Iridomyrmex, what is the instance of Iridomyrmex?")
    assert (r["code"], r["held"]) == ("premise_not_held", ["Taxxon"])
    assert P.line(r) == "Your question says Atlantis; for Iridomyrmex's instance, I hold Taxxon."
    many = _screen("Assuming painter is the occupation of Ada Lovelace, what did she paint?")
    assert P.line(many) == "Your question says painter; for Ada Lovelace's occupation, I hold mathematician and writer."
    fr = _screen("Étant donné que Atlantis est la nature de l'élément de Iridomyrmex, quelle est sa nature ?")
    assert fr["code"] == "premise_not_held"
    assert P.line(fr) == "Votre question dit Atlantis ; pour la nature de l'élément d'Iridomyrmex, j'ai Taxxon."
    assert "false" not in P.line(r).lower() and "faux" not in P.line(fr).lower()


def test_a_pair_the_store_does_not_hold_is_refused_as_unchecked():
    r = _screen("Given that Atlantis is the instance of Lemuria, what is the instance of Lemuria?")
    assert (r["code"], r["subj"], r["rel"]) == ("premise_unchecked", "Lemuria", "instance")
    assert P.line(r) == "I cannot check your premise about Lemuria's instance."
    fr = _screen("Si Rome est la capitale de la Gaule, quelle est la capitale de la Gaule ?")
    assert fr["code"] == "premise_unchecked"
    assert P.line(fr) == "Je ne peux pas vérifier votre prémisse sur la capitale de Gaule."
    unread = _screen("Si Rome est la ville préférée de César, quelle est sa ville préférée ?")   # no label: not read
    assert unread["code"] == "premise_unchecked" and unread["tail"] is None


@pytest.mark.parametrize("text", [
    "What is the instance of Iridomyrmex?", "If it is the end of the world, what should I do?",
    "Given that you are here, what is the capital of France?", "Si tu es là, quelle est la capitale de la France ?",
    "hello", ""])
def test_a_question_with_no_premise_form_is_untouched(text):
    assert _screen(text) is None


class _Namesakes:
    """A world holding "Globe Theatre" as two items (the hdc world's shape)."""

    def __init__(self, store):
        self.store = store

    def lookup(self, plan, hop, entity):
        return self.store.lookup(plan, hop, entity)

    def namesakes(self, name):
        if name.lower() != "globe theatre":
            return {}
        from cubbyllm.reasoning.planner import Triple
        return {"Q1": [("f1", Triple(obj="London", rel="location", subj="Globe Theatre"))],
                "Q2": [("f2", Triple(obj="Boston", rel="location", subj="Globe Theatre"))]}


def test_a_shared_name_in_s_is_asked_back_before_any_check():
    r = _screen("Given that London is the location of Globe Theatre, what is the location of Globe Theatre?",
                world=_Namesakes(_store()))
    assert r["code"] == "ambiguous_entity" and r["of"] == 2 and len(r["choices"]) == 2
    assert P.line(r).startswith("Which one do you mean: Globe Theatre (")
    assert _screen("Given that Taxxon is the instance of Iridomyrmex, what is it?", world=_Namesakes(_store()))["code"] \
        == "premise_agrees"


class _Chat:
    def __init__(self):
        self.offered = []

    def mediate(self, text, offered, rejected=None, feedback=None):
        self.offered.append(list(offered))
        return {"user": text, "reply": offered[0], "offered": list(offered)}


class _Brain:
    def __init__(self):
        self.chat, self.worlds, self.traced = _Chat(), {"facts": _store()}, []

    def trace(self, kind, **d):
        self.traced.append((kind, d))


def test_the_turn_record_of_a_refusal_and_of_an_asked_back_name():
    b = _Brain()
    q = "Given that Atlantis is the instance of Iridomyrmex, what is the instance of Iridomyrmex?"
    rec = P.turn(b, q, {"cortex": "reasoning", "world": "facts"})
    assert rec["kind"] == "refused" and rec["reason"] == "premise_not_held" and rec["spoke_safe"]
    assert rec["task"] == {"speak_ok": False, "vm_answer": None, "verdict": "premise_not_held"}
    assert b.chat.offered == [[P.line(rec["premise"])]]                          # spoken through the VM's ASK
    assert P.turn(b, "Given that Taxxon is the instance of Iridomyrmex, what is it?", {}) is None   # agrees: goes on
    assert [k for k, _ in b.traced] == ["premise", "premise"]
    b2 = _Brain()
    asked = P.turn(b2, "Given that London is the location of Globe Theatre, where is it?", {}, world=_Namesakes(_store()))
    assert asked["reason"] == "ambiguous_entity" and len(asked["clarify"]["choices"]) == 2


def test_off_neither_turn_path_reaches_the_check(monkeypatch):
    monkeypatch.delenv("CB_PREMISE_CHECK", raising=False)
    assert not P.on()

    def boom(*a, **k):
        raise AssertionError("the premise check ran with its flag off")
    monkeypatch.setattr(P, "turn", boom)
    monkeypatch.setattr(P, "screen", boom)
    from cubbyllm.brain import CubbyBrain

    class _Talk:
        name = "fake"

        def emit(self, prompt, max_new_tokens=160, system=None, **kw):
            return "Nice to hear from you."

        def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
            return ["Nice to hear from you."] * n
    brain = CubbyBrain(_Talk(), _store(), route_tau=0.99)
    rec = brain.turn("If it rains, what should I wear?")
    assert rec["kind"] != "refused"
    monkeypatch.setenv("CB_PREMISE_CHECK", "1")
    assert P.on()


def test_the_french_relation_table_reads_the_property_labels(monkeypatch):
    from cubbyllm.worlds import hdc_world
    monkeypatch.setattr(hdc_world, "properties", lambda: {"P31": ("instance of", "nature de l’élément"),
                                                         "P36": ("capital", "capitale"), "P9": ("seat", "capitale")})
    P.fr_relations.cache_clear()
    try:
        t = P.fr_relations()
        assert t["nature de l'élément"] == "instance"                # the curly apostrophe read, the label's "of" dropped
        assert t["capitale"] is None                                 # a label two properties share is not read
        assert P.screen(_store(), "Si Atlantis est la nature de l’élément de Iridomyrmex, quelle est-elle ?")["code"] \
            == "premise_not_held"
    finally:
        P.fr_relations.cache_clear()


class _Loop:
    def __init__(self):
        self.world, self.asked = _store(), []

    def ask(self, text, **kw):
        self.asked.append(text)
        return {"reply": "Taxxon", "kind": "ask"}


class _BoardBrain(_Brain):
    plugins = None

    def __init__(self):
        super().__init__()
        self.ask_loop = _Loop()

    def route(self, text):
        return {"cortex": "reasoning", "world": "facts"}


def test_the_board_path_checks_the_loops_world_only_with_the_flag(monkeypatch):
    from cubby_serve import post
    q = "Given that Atlantis is the instance of Iridomyrmex, what is the instance of Iridomyrmex?"
    monkeypatch.delenv("CB_PREMISE_CHECK", raising=False)
    b = _BoardBrain()
    assert post._board_rec(None, b, q, {})["reply"] == "Taxxon" and b.ask_loop.asked == [q] and not b.chat.offered
    monkeypatch.setenv("CB_PREMISE_CHECK", "1")
    b = _BoardBrain()
    rec = post._board_rec(None, b, q, {})
    assert rec["reason"] == "premise_not_held" and b.ask_loop.asked == []
    assert rec["reply"] == "Your question says Atlantis; for Iridomyrmex's instance, I hold Taxxon."


def test_a_pair_another_world_holds_is_checked_there_and_the_routed_world_comes_first():
    other = FactStore()
    other.add("Lemurian is the instance of Lemuria")
    assert _screen("Given that Atlantis is the instance of Lemuria, what is it?", world=[_store(), other])["held"] \
        == ["Lemurian"]
    first = FactStore()
    first.add("Ant is the instance of Iridomyrmex")
    assert _screen("Given that Ant is the instance of Iridomyrmex, what is it?", world=[first, _store()])["code"] \
        == "premise_agrees"
    b = _Brain()
    b.worlds = {"wiki": FactStore(), "facts": _store()}
    rec = P.turn(b, "Given that Atlantis is the instance of Iridomyrmex, what is it?", {"world": "wiki"})
    assert rec["reason"] == "premise_not_held"


def test_an_unheld_tail_is_split_at_a_relation_a_world_states():
    s = _store()
    s.add("French is the country of citizenship of Jean")
    s.add("Belgian is the country of citizenship of Anne")
    r = _screen("Given that Peru is the country of citizenship of Lemuria Smith, what is it?", world=s)
    assert (r["code"], r["rel"], r["subj"]) == ("premise_unchecked", "country of citizenship", "Lemuria Smith")


def test_x_agrees_when_any_world_holds_it_for_the_pair():
    other = FactStore()
    other.add("Ant is the instance of Iridomyrmex")
    r = _screen("Given that Ant is the instance of Iridomyrmex, what is it?", world=[_store(), other])
    assert (r["code"], r["held"]) == ("premise_agrees", ["Taxxon", "Ant"])


def test_the_french_reply_elides_de_before_a_vowel():
    s = _store()
    s.add("village is the instance of Ashkarlet")
    r = P.screen(s, "Si Atlantis est la nature de l'élément d'Ashkarlet, qu'en dites-vous ?", fr_table=FR)
    assert P.line(r) == "Votre question dit Atlantis ; pour la nature de l'élément d'Ashkarlet, j'ai village."


def test_a_relation_of_several_words_asks_its_name_back_on_its_subject():
    """Found on order 0017's way (2026-12-23): the reader cut "the place of birth of S" at the first " of ", so the
    namesake check asked about "birth of S" and never asked the name back."""
    from cubbyllm.reasoning.planner import Triple
    w = _store()
    w.add("Ulm is the place of birth of Albert Einstein")
    two = {q: [(f"{c} is the occupation of Albert Einstein", Triple(obj=c, rel="occupation", subj="Albert Einstein"))]
           for q, c in (("Q937", "physicist"), ("Q99", "footballer"))}
    w.namesakes = lambda name: two if name == "Albert Einstein" else {}
    r = _screen("Given that Ulm is the place of birth of Albert Einstein, what is its population?", w)
    assert (r["code"], r["subj"]) == ("ambiguous_entity", "Albert Einstein")
