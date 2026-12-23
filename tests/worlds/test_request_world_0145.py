"""Order 0145: a make request goes to the reality world's law checks (a stand-in checker here; MoWM's in use), an
imagine request skips 0135's premise check, ask is today's path; with the flag off every turn is today's."""
from __future__ import annotations

from types import SimpleNamespace as NS

import pytest

from cubbyllm.worlds import request_world as RW
from cubbyllm.worlds.base import FactStore


class _Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Nice to hear from you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["Nice to hear from you."] * n


def _laws(verdict):
    def check(text, facts, body):
        v = {"breaks": NS(law="support", status="breaks", numbers={"m_kg": 2000.0, "W_N": 19613.3}, axiom=None,
                          need=None, fix="it needs at least 19613.3 N of support or lift", sources=()),
             "holds": NS(law="support", status="holds", numbers={}, axiom=None, need=None, fix=None, sources=()),
             "cant_check": NS(law="support", status="cant_check", numbers={}, axiom=None, need="the mass it must hold",
                              fix=None, sources=())}[verdict]
        return {"verdict": verdict, "laws": [v], "body": body, "need": [v.need] if v.need else []}
    return check


def _brain(monkeypatch, laws=None):
    from cubbyllm.brain import CubbyBrain
    s = FactStore()
    s.add("Paris is the capital of France")
    b = CubbyBrain(_Talk(), s, route_tau=0.99)
    b.laws = laws
    monkeypatch.setattr(b, "route", lambda text: {"cortex": "talk", "world": "facts", "score": 0.0, "tau_eff": 1.0})
    return b


@pytest.fixture
def flags(monkeypatch):
    def set_(**on):
        for k in ("CB_REQUEST_KIND", "CB_PREMISE_CHECK"):
            if on.get(k):
                monkeypatch.setenv(k, "1")
            else:
                monkeypatch.delenv(k, raising=False)
    return set_


def test_a_make_request_that_breaks_a_law_is_refused_naming_it(monkeypatch, flags):
    flags(CB_REQUEST_KIND=True)
    rec = _brain(monkeypatch, _laws("breaks")).turn("Build a 2000 kg house floating in mid-air")
    assert rec["kind"] == "make" and rec["request_kind"] == "make" and rec["laws"]["verdict"] == "breaks"
    assert "support" in rec["reply"] and "19613.3 N" in rec["reply"]


def test_a_make_request_that_holds_says_so_as_a_scope(monkeypatch, flags):
    flags(CB_REQUEST_KIND=True)
    rec = _brain(monkeypatch, _laws("holds")).turn("Build a shelf rated 500 N for 20 kg of books")
    assert rec["reply"].startswith("It holds under these checks") and "safe" not in rec["reply"]


def test_no_checker_or_a_missing_value_never_passes(monkeypatch, flags):
    flags(CB_REQUEST_KIND=True)
    assert _brain(monkeypatch).turn("Build a bridge")["reply"].startswith("I can't check this yet")
    rec = _brain(monkeypatch, _laws("cant_check")).turn("Build a bridge")
    assert rec["reply"] == "I can't check this yet: I need the mass it must hold."


def test_an_imagined_premise_is_not_checked(monkeypatch, flags):
    text = "Suppose Atlantis is the capital of France, can you draw its harbour?"
    flags(CB_PREMISE_CHECK=True)
    assert _brain(monkeypatch).turn(text).get("reason") == "premise_not_held"      # today: refused
    flags(CB_PREMISE_CHECK=True, CB_REQUEST_KIND=True)
    rec = _brain(monkeypatch).turn(text)
    assert rec["request_kind"] == "imagine" and rec.get("reason") != "premise_not_held"


def test_ask_and_flag_off_are_todays(monkeypatch, flags):
    flags()
    off = _brain(monkeypatch, _laws("breaks")).turn("Build a 2000 kg house floating in mid-air")
    assert "request_kind" not in off and off["kind"] == "chat"
    flags(CB_REQUEST_KIND=True)
    ask = _brain(monkeypatch, _laws("breaks")).turn("What is the capital of France?")
    assert ask["request_kind"] == "ask" and ask["kind"] == "chat"


def test_the_line_in_french():
    res = {"verdict": "cant_check", "laws": [], "need": ["la masse"]}
    assert RW.line(res, "fr") == "Je ne peux pas encore le vérifier : il me faut la masse."


def _held(material, grade, basis):
    mat = NS(law="materials", status="holds", fix=None,
             numbers={"material": material, "grade": grade, "basis": basis, "stress_Pa": 1.0, "strength_Pa": 2.0})
    return {"verdict": "holds", "body": "Earth", "laws": [NS(law="support", status="holds", numbers={}), mat]}


def test_a_plain_word_names_the_grade_it_was_taken_as_and_wood_says_what_holding_means():
    steel = RW.line(_held("steel", "AISI 301 and Related Stainless Steels", "tensile yield (Fty)"), "en")
    assert steel.endswith("The steel is taken as AISI 301 and Related Stainless Steels, the weakest on record.")
    wood = RW.line(_held("wood", "balsam poplar, green", "modulus of rupture (a breaking stress)"), "en")
    assert wood.endswith("For wood, holding means it would not break; it may still bend.")
    assert "ne pas casser" in RW.line(_held("wood", "balsam poplar, green", "modulus of rupture"), "fr")
