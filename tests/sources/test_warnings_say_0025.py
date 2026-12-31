"""Order 0025 step A: the fixed sentences -- the issuer, its dates, its channel; the alert's words as issued."""
from cubbyllm.sources.warnings import say

ALERT = {"issuer": "eccc", "sid": "wind|warning|024100", "kind": "weather_alert", "version": "2026-12-31T08:24:00+00:00",
         "level": 1, "headline": {"en": "yellow warning - wind - in effect", "fr": "avertissement jaune - vents - en vigueur"},
         "area": {"names": {"en": "Lévis", "fr": "Lévis"}}, "expires": "2026-12-31T20:00:00+00:00", "ended": False,
         "url": {"en": "https://weather.gc.ca/", "fr": "https://meteo.gc.ca/"}}
CANADA = {"issuer": "canada_travel", "sid": "AF", "kind": "travel_advice", "version": "2026-12-18T21:21:45+00:00",
          "level": 3, "headline": {"en": "Avoid all travel", "fr": "Éviter tout voyage"},
          "area": {"names": {"en": "Afghanistan", "fr": "Afghanistan"}}, "expires": None, "ended": False,
          "url": {"en": "https://travel.gc.ca/destinations/afghanistan",
                  "fr": "https://voyage.gc.ca/destinations/afghanistan"}, "extra": {"regional": False}}
UK = {"issuer": "uk_fcdo", "sid": "cuba", "kind": "travel_advice", "version": "2026-12-30T15:25:59+00:00", "level": 4,
      "level_name": "avoid_all_travel_to_whole_country", "area": {"names": {"en": "Cuba"}}, "expires": None,
      "ended": False, "url": {"en": "https://www.gov.uk/foreign-travel-advice/cuba"},
      "extra": {"alert_status": ["avoid_all_travel_to_whole_country"]}}
QUAKE = {"issuer": "usgs", "sid": "us1", "kind": "earthquake", "version": "2026-12-31T08:16:40+00:00",
         "issued": "2026-12-31T08:00:00+00:00", "area": {"names": {"en": "120 km SSE of Somewhere"}, "point": [47.6, -71.18]},
         "expires": None, "ended": False, "url": {"en": "https://earthquake.usgs.gov/earthquakes/eventpage/us1"},
         "extra": {"magnitude": 6.1}}
LEVIS = {"name": "Lévis", "point": [46.80, -71.18]}


def test_an_alert_in_effect_quotes_its_headline_as_issued_with_its_dates_and_channel():
    en = say.in_effect_line(ALERT, "en")
    assert en == ('Environment Canada: "yellow warning - wind - in effect" for Lévis. Issued 2026-12-31 08:24 UTC; '
                  'in effect until 2026-12-31 20:00 UTC. Official channel: https://weather.gc.ca/')
    fr = say.in_effect_line(ALERT, "fr")
    assert fr == ("Environnement Canada : « avertissement jaune - vents - en vigueur » pour Lévis. Émis le 2026-12-31 "
                  "08:24 UTC; en vigueur jusqu'au 2026-12-31 20:00 UTC. Canal officiel : https://meteo.gc.ca/")


def test_a_headline_missing_in_a_language_is_given_in_the_other_never_translated():
    one = dict(ALERT, headline={"en": "yellow warning - wind - in effect"})
    assert '« yellow warning - wind - in effect »' in say.in_effect_line(one, "fr")


def test_travel_advice_its_issuers_words_or_its_fixed_status_and_the_date():
    assert say.in_effect_line(CANADA, "en") == (
        'Government of Canada travel advice for Afghanistan: "Avoid all travel" (published 2026-12-18 21:21 UTC). '
        'Official channel: https://travel.gc.ca/destinations/afghanistan')
    assert say.in_effect_line(dict(CANADA, extra={"regional": True}), "fr").count("avertissements régionaux") == 1
    assert say.in_effect_line(UK, "en") == (
        "UK government (FCDO) travel advice for Cuba: advises against all travel to the whole country (updated "
        "2026-12-30 15:25 UTC). Official channel: https://www.gov.uk/foreign-travel-advice/cuba")
    assert "déconseille tout voyage dans l'ensemble du pays" in say.in_effect_line(UK, "fr")


def test_a_change_is_dated_and_an_expired_ones_said_in_the_past():
    c = {"change": "raised", "published": "2026-12-31T09:00:00+00:00", "statement": ALERT, "expired": False}
    assert say.change_line(c, "en", LEVIS) == ('On 2026-12-31 09:00 UTC, Environment Canada raised "yellow warning - '
                                               'wind - in effect" for Lévis. Official channel: https://weather.gc.ca/')
    gone = say.change_line(dict(c, expired=True), "fr", LEVIS)
    assert gone.startswith("Le 2026-12-31 09:00 UTC, Environnement Canada a relevé") and "a expiré le 2026-12-31 20:00" in gone


def test_a_quake_its_magnitude_time_and_distance_from_the_place():
    c = {"change": "issued", "published": QUAKE["version"], "statement": QUAKE, "expired": False}
    assert say.change_line(c, "en", LEVIS) == (
        "USGS: a magnitude 6.1 earthquake, 120 km SSE of Somewhere, at 2026-12-31 08:00 UTC, 89 km from Lévis. "
        "Official channel: https://earthquake.usgs.gov/earthquakes/eventpage/us1")


def test_each_issuers_attribution_once():
    assert say.attribution(["eccc", "canada_travel", "eccc"], "en") == [
        "Data Source: Environment and Climate Change Canada.",
        "Contains information licensed under the Open Government Licence – Canada."]
    assert say.attribution(["uk_fcdo"], "fr") == [
        "Contains public sector information licensed under the Open Government Licence v3.0."]
