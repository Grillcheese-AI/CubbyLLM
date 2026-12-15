"""Order 0134, step 1: Nick's seed rules read exactly as links, or refused (cubbyllm/cascades/seed_rules.py)."""
from __future__ import annotations

import datetime as dt

import pytest

from cascade_synth import world
from cubbyllm.cascades import record
from cubbyllm.cascades.event import Place, day_of
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.places import Gazetteer
from cubbyllm.cascades.seed_rules import RuleError, read
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc
EXAMPLE = """
# the two rules of the agreed format's example
rule:    protest-crackdown
when:    protest                       in: any country
then:    coerce, assault               by: government   in: same country
within:  7 days, 500 km
for:     harm, protesters
why:     governments often answer protests with arrests or force

rule:    agreement-aid
when:    sign formal agreement
then:    provide aid                   by: same actors
within:  60 days, anywhere
for:     good, both sides
"""


@pytest.fixture(scope="module")
def gaz():
    g = Gazetteer()
    g.add(Place(precision="country", lat=49.0, lon=32.0, country="UP", name="Ukraine"))
    g.add(Place(precision="region", lat=49.5, lon=36.5, country="UP", region="UP07",
                name="Kharkivs'ka Oblast', Ukraine"))
    g.add(Place(precision="city", lat=49.98, lon=36.25, country="UP", region="UP07", city="Kharkiv",
                name="Kharkiv, Kharkivs'ka Oblast', Ukraine", feature="-1036384"))
    return g


def rule(when="protest", then="arrest", within="7 days, 100 km", extra=""):
    return f"rule: r\nwhen: {when}\nthen: {then}\nwithin: {within}\nfor: harm, people\n{extra}"


def test_the_agreed_example_reads_as_two_links(gaz):
    a, b = read(EXAMPLE, gaz)
    assert (a.id, a.origin, a.a.kinds, a.a.place, a.b.kinds, a.b.actor) == \
        ("seed:protest-crackdown", "seed:nick", ("cameo:14",), "", ("cameo:17", "cameo:18"), "GOV")
    assert (a.rel.same_place, a.rel.same_actors, a.lag, a.km, a.direction, a.whom) == \
        ("country", False, 7, 500.0, "harm", "protesters")
    assert a.why.startswith("governments often answer")
    assert (b.a.kinds, b.b.kinds, b.rel.same_actors, b.lag, b.km, b.direction, b.whom, b.why) == \
        (("cameo:057",), ("cameo:07",), True, 60, None, "good", "both sides", "")


def test_places_and_actors_resolve_by_name_or_are_refused(gaz):
    l, = read(rule(when="fight  in: Ukraine", then="cameo 0871  by: Russia  in: Kharkivs'ka Oblast'"), gaz,
              {"RUSSIA": "RUS"})
    assert (l.a.place, l.b.place, l.b.actor, l.b.kinds) == ("UP", "UP07", "RUS", ("cameo:0871",))
    assert read(rule(then="arrest by: RUSMIL"), gaz)[0].b.actor == "RUSMIL"
    near, = read(rule(then="arrest in: same city", within="3 days, anywhere"), gaz)
    assert near.km == 10.0 and read(rule(then="arrest in: same place", within="3 days, 2 km"), gaz)[0].km == 2.0
    for bad in (rule(when="protest in: Kharkiv"),                      # a city is not a pattern's place
                rule(when="protest in: Atlantis"),
                rule(then="arrest by: russians"),
                rule(when="protest in: same country"),                 # nothing for A to be the same as
                rule(when="protest by: same actors")):
        with pytest.raises(RuleError):
            read(bad, gaz)


@pytest.mark.parametrize("text", [
    rule(when="protset"),                                              # misspelt kind: never a guess
    rule(within="7 days"),
    rule(within="0 days, 10 km"),                                      # a link's lag is at least a day
    rule(extra="p: 0.4\n"),                                            # no probability in the file
    rule(extra="why: one\nwhy: two\n"),
    rule().replace("for: harm, people", "for: bad, people"),
    "rule: r\nwhen: protest\nthen: arrest\nfor: harm, x\n",
    rule() + "\n" + rule(),                                            # one name, two rules
    "when protest\n",
])
def test_anything_not_read_exactly_is_refused(gaz, text):
    with pytest.raises(RuleError):
        read(text, gaz)


def test_a_seed_rule_is_scored_like_a_learned_link(tmp_path):
    s = EventStore(tmp_path / "e.sqlite")
    s.add(world())
    frame = Frame(s.rows(dt.datetime(2026, 2, 1, tzinfo=UTC)))
    span, last = record.months("2024-01", "2025-12"), day_of(dt.date(2025, 12, 31))
    planted, = read(rule(then="coerce in: same country", within="7 days, 50 km"), Gazetteer())
    null, = read(rule(then="consult in: same country", within="7 days, 50 km"), Gazetteer())
    assert planted.id == null.id                    # one name, scored on one frame: neither reads the other's answers
    assert record.score(frame, planted, span, last)["acts"]
    assert not record.score(frame, null, span, last)["acts"]
