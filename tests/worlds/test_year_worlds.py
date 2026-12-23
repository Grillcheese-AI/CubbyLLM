"""Order 0134, step 1i's worlds: the fact table, its rights classes, a world's view and a question asked of it."""
import os
import pathlib

import pytest

from cubbyllm.worlds import year_worlds as Y
from cubbyllm.worlds.year_worlds_say import answer, routed


def _fact(place, y, kind="temperature_anomaly", value=-1.0, rights="served", season="JJA", end=None, retired=None,
          source="src A"):
    return Y.Fact(place, y, end or y, "year", "weather", kind, season, value, "°C, anomaly from the 1961-1990 average",
                  source, "cite", rights, "f.txt", "0" * 64, "2026-12-23", retired)


@pytest.fixture()
def worlds(tmp_path):
    con = Y.create(str(tmp_path / "facts.sqlite"))
    Y.add_place(con, "Europe", None, "Northern Hemisphere", [])
    Y.add_place(con, "Central Europe", "Europe", None, ["Europe centrale"])
    Y.insert(con, [_fact("Central Europe", 1816, value=-2.68, source="Dobrovolny"),
                   _fact("Central Europe", 1816, kind="war_onset", value=5000, rights="internal", source="Brecke"),
                   _fact("Central Europe", 1816, value=+9.0, retired="2026-12-24", source="old reading"),
                   _fact("Europe", 1816, value=-1.6, season="annual", source="PAGES 2k"),
                   _fact("Europe", 1800, value=-0.5, season="annual", end=1830, source="an era's mean"),
                   _fact("Northern Hemisphere", 1815, kind="sulphur_injection", value=28.1, season="event"),
                   _fact("Europe", 1817, value=-1.0, season="annual")])
    con.commit()
    return Y.YearWorlds(str(tmp_path / "facts.sqlite"))


def test_off_by_default():
    assert os.environ.get(Y.FLAG) is None or not Y.on()


def test_a_world_is_its_place_then_parents_then_hemisphere_and_world(worlds):
    assert worlds.chain("Central Europe") == ["Central Europe", "Europe", "Northern Hemisphere", "World"]
    got = [(f.place, f.source) for f in worlds.world("Central Europe", 1816)]
    assert got == [("Central Europe", "Dobrovolny"), ("Europe", "PAGES 2k"), ("Europe", "an era's mean")]


def test_internal_facts_are_never_served_and_the_audit_view_opens_them(worlds):
    assert all(f.rights == "served" for f in worlds.world("Central Europe", 1816))
    assert "Brecke" in [f.source for f in worlds.world("Central Europe", 1816, audit=True)]
    with pytest.raises(ValueError):
        Y.insert(Y.create(":memory:"), [_fact("X", 1, rights="public")])


def test_a_question_is_answered_from_the_worlds_facts_only_and_names_no_source(worlds):
    r = answer(worlds, "What was the 1816 summer like in Central Europe?", lang="en")
    assert r.text == ("In 1816, in Central Europe: the summer (June to August) was 2.7 °C colder than the 1961–1990 "
                      "average; across Europe, the year was 1.6 °C colder than the 1961–1990 average; across Europe, "
                      "the year was 0.5 °C colder than the 1961–1990 average.")
    assert "Dobrovolny" not in r.text and "war" not in r.text
    assert "Dobrovolny" in answer(worlds, "1816 summer in Central Europe", audit=True, lang="en").text
    fr = answer(worlds, "Comment était l'été 1816 en Europe centrale ?", lang="fr").text
    assert fr.startswith("En 1816, en Europe centrale : l'été (juin à août) a été plus froid de 2,7 °C")


def test_no_world_no_fact_or_no_year_is_the_dont_know_line(worlds):
    for q in ("What was 1816 like in Atlantis?", "What was Central Europe like?", "Central Europe in 1700?"):
        r = answer(worlds, q, lang="en")
        assert r.facts == [] and r.text == "I don't have a record of that place in that year."


def test_mount_hands_each_worlds_served_lines_to_add_world(worlds):
    class Possibility:
        def __init__(self):
            self.worlds = {}

        def add_world(self, name, facts):
            self.worlds[name] = facts

    p = Possibility()
    assert Y.mount(p, worlds, ["Central Europe@1816", "Atlantis@1816"]) == {"Central Europe@1816": 3}
    assert p.worlds["Central Europe@1816"][0] == ("In 1816, in Central Europe, the summer (June to August) was 2.7 °C "
                                                   "colder than the 1961–1990 average (-2.68 °C, anomaly from the "
                                                   "1961-1990 average)")
    assert not any("war" in x for x in p.worlds["Central Europe@1816"])


def test_the_real_table_answers_1816_in_central_europe():
    from cubbyllm.local_paths import expand
    path = expand(Y.TABLE)
    if not pathlib.Path(path).exists():
        pytest.skip("the fact table is built on the machine that holds the records")
    w = Y.YearWorlds(path)
    r = answer(w, "What was the 1816 summer like in Central Europe?", lang="en")
    first = r.facts[0]
    assert (first.place, first.season, round(first.value, 3)) == ("Central Europe", "JJA", -2.683)
    assert "2.7 °C colder" in r.text and all(f.rights == "served" for f in r.facts)
    assert first.source.startswith("Central European 500 Year Temperature Reconstructions")


def test_routed_answers_by_the_exact_lookup_and_asks_when_unsure(worlds):
    """Route with MoWM, answer by the exact lookup; no year, another world or a thin margin asks (Cowork, 15:17)."""
    q = "What was the 1816 summer like in Central Europe?"
    good = routed(worlds, q, lambda t: ("Central Europe@1816", 0.45, 0.11), lang="en")
    assert not good.asks and "2.7 °C colder" in good.text and good.facts
    for route in (lambda t: ("Central Europe@1817", 0.45, 0.11), lambda t: ("Central Europe@1816", 0.45, 0.03),
                  lambda t: ("Central Europe@1816", 0.45, None)):
        r = routed(worlds, q, route, lang="en")
        assert r.asks and r.text == "Which place and which year do you mean?" and not r.facts
    no_year = routed(worlds, "What was the summer like in Central Europe?", lambda t: ("Central Europe@1816", .5, .2),
                     lang="en")
    assert no_year.asks and not no_year.facts
