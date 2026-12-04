"""Order 0079 (Cowork, 2026-12-04): a Facts line whose relation ends in "of" reads once and the right way round."""
import pytest

from cubbyllm.reasoning import fact_words as F


@pytest.mark.parametrize("line, said", [
    ("city is the instance of of Paris", "Paris is an instance of city"),
    ("vehicle is the subclass of of tram", "tram is a subclass of vehicle"),
    ("France is the part of of Alsace", "Alsace is part of France"),
    ("Germany is the capital of of Berlin", "Berlin is the capital of Germany"),
    ("France is the country of Paris", "France is the country of Paris"),
    ("not a fact line", "not a fact line"),
])
def test_say(line, said):
    assert F.say(line) == said


def test_off_by_default_at_serving(monkeypatch):
    monkeypatch.delenv("CB_FACT_WORDING", raising=False)
    assert F.say_all(["city is the instance of of Paris"]) == ["city is the instance of of Paris"]
    assert F.say_all(["city is the instance of of Paris"], "1") == ["Paris is an instance of city"]
    monkeypatch.setenv("CB_FACT_WORDING", "0")
    assert F.say_all(["city is the instance of of Paris"], "1") == ["city is the instance of of Paris"]
