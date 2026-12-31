"""Order 0025 step A: the reply -- a place it watches, its statements in effect, dated and attributed; else a refusal."""
import json

from cubbyllm.sources.warnings import reply
from cubbyllm.sources.warnings.store import Store

LEVIS = {"name": "Lévis", "aliases": ["Levis"], "countries": ["CA"], "point": [46.80, -71.18]}
KABUL = {"name": "Kabul", "aliases": ["Kaboul"], "countries": ["AF"], "point": [34.53, 69.17]}
NOW = "2026-12-31T10:00:00+00:00"
SQUARE = [[46.0, -72.0], [46.0, -70.0], [47.5, -70.0], [47.5, -72.0], [46.0, -72.0]]
ALERT = {"issuer": "eccc", "sid": "wind|warning|024100", "kind": "weather_alert", "version": "2026-12-31T08:24:00+00:00",
         "level": 1, "headline": {"en": "yellow warning - wind - in effect", "fr": "avertissement jaune - vents - en vigueur"},
         "area": {"countries": ["CA"], "names": {"en": "Lévis", "fr": "Lévis"}, "polygons": [SQUARE]},
         "expires": "2026-12-31T20:00:00+00:00", "ended": False, "change": "issued",
         "url": {"en": "https://weather.gc.ca/", "fr": "https://meteo.gc.ca/"}}
AF = {"issuer": "canada_travel", "sid": "AF", "kind": "travel_advice", "version": "2026-12-18T21:21:45+00:00", "level": 3,
      "headline": {"en": "Avoid all travel", "fr": "Éviter tout voyage"}, "area": {"countries": ["AF"],
      "names": {"en": "Afghanistan", "fr": "Afghanistan"}}, "expires": None, "ended": False,
      "url": {"en": "https://travel.gc.ca/destinations/afghanistan", "fr": "https://voyage.gc.ca/destinations/afghanistan"},
      "extra": {"regional": False}}


def stocked(tmp_path, polled="2026-12-31T09:05:00+00:00"):
    st = Store(tmp_path)
    st.add([ALERT, AF], "2026-12-31T09:05:00+00:00")
    (tmp_path / "_state.json").write_text(json.dumps({"last_poll": {k: polled for k in
                                          ("eccc", "canada_travel", "uk_fcdo", "usgs")}}), encoding="utf-8")
    return Store(tmp_path)


def test_a_watched_place_gets_its_statements_dated_attributed_and_with_their_channel(tmp_path):
    r = reply.answer("any warning for Lévis?", [LEVIS, KABUL], stocked(tmp_path), tmp_path, NOW)
    assert r["refused"] is False and r["lang"] == "en"
    assert r["lines"] == ['Environment Canada: "yellow warning - wind - in effect" for Lévis. Issued 2026-12-31 08:24 '
                          'UTC; in effect until 2026-12-31 20:00 UTC. Official channel: https://weather.gc.ca/']
    assert r["attribution"] == ["Data Source: Environment and Climate Change Canada."]


def test_in_french_and_by_an_alias(tmp_path):
    r = reply.answer("Y a-t-il un avertissement pour Kaboul ?", [LEVIS, KABUL], stocked(tmp_path), tmp_path, NOW)
    assert r["lang"] == "fr" and r["lines"][0].startswith("Conseils aux voyageurs du gouvernement du Canada pour Afghanistan")


def test_past_its_expiry_an_alert_is_never_given_and_none_is_said_only_from_a_fresh_read(tmp_path):
    late = "2026-12-31T21:00:00+00:00"
    r = reply.answer("any warning for Levis?", [LEVIS], stocked(tmp_path, polled="2026-12-31T20:05:00+00:00"),
                     tmp_path, late)
    assert r["refused"] is False and len(r["lines"]) == 1 and "yellow warning" not in r["lines"][0]
    assert r["lines"][0].startswith("As of 2026-12-31 20:05 UTC, none of the official sources I read")
    stale = reply.answer("any warning for Levis?", [LEVIS], stocked(tmp_path, polled="2026-12-31T17:05:00+00:00"),
                         tmp_path, late)
    assert stale["refused"] is True and stale["lines"] == []


def test_a_place_it_does_not_watch_is_a_refusal_never_a_no(tmp_path):
    r = reply.answer("any warning for Atlantis?", [LEVIS, KABUL], stocked(tmp_path), tmp_path, NOW)
    assert r["refused"] is True and r["lines"] == []


def test_a_quake_near_it_in_the_last_day_is_said_with_its_distance_an_older_one_is_not(tmp_path):
    def quake(sid, at):
        return {"issuer": "usgs", "sid": sid, "kind": "earthquake", "version": at, "issued": at, "level": None,
                "headline": {}, "area": {"countries": [], "names": {"en": "near Lévis"}, "point": [47.6, -71.18]},
                "expires": None, "ended": False, "url": {"en": f"https://earthquake.usgs.gov/{sid}"},
                "extra": {"magnitude": 4.8}}
    st = stocked(tmp_path)
    st.add([quake("us_new", "2026-12-31T08:00:00+00:00"), quake("us_old", "2026-12-29T08:00:00+00:00")],
           "2026-12-31T09:05:00+00:00")
    r = reply.answer("any warning for Lévis?", [LEVIS], Store(tmp_path), tmp_path, NOW)
    assert r["lines"][1] == ("USGS: a magnitude 4.8 earthquake, near Lévis, at 2026-12-31 08:00 UTC, 89 km from Lévis. "
                             "Official channel: https://earthquake.usgs.gov/us_new")
    assert len(r["lines"]) == 2 and "Earthquake data: U.S. Geological Survey." in r["attribution"]
