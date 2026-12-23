"""Order 0145, step 1: a request's kind (imagine, make, ask) and, for make, its body."""
from __future__ import annotations

import pytest

from cubbyllm.worlds.request_kind import kind_of, on


@pytest.mark.parametrize("text, kind", [
    ("Draw a whale flying over Montreal", "imagine"),
    ("Write a story about building a tower to the Moon", "imagine"),
    ("Dessine un château qui flotte au-dessus de Québec", "imagine"),
    ("Et si les baleines volaient ?", "imagine"),
    ("How do I build a shelf for 40 kg of books?", "make"),
    ("How do I build the castle I drew?", "make"),
    ("Comment construire un pont de 30 m en bois ?", "make"),
    ("Design a perpetual motion wheel", "make"),
    ("A 2 tonne car on a 3 mm steel wire", "make"),
    ("What is the capital of France?", "ask"),
    ("Who wrote Les Misérables?", "ask"),
    ("Make believe that cats rule the world", "imagine"),
])
def test_kind(text, kind):
    assert kind_of(text).kind == kind


def test_body_is_earth_unless_named():
    assert kind_of("Build a 10 m tower").body == "Earth"
    assert kind_of("Build a 10 m tower on the Moon").body == "Moon"
    assert kind_of("Construire une tour sur Mars").body == "Mars"
    assert kind_of("Draw a tower on Mars").body is None              # imagine: no reality world


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_REQUEST_KIND", raising=False)
    assert not on()
