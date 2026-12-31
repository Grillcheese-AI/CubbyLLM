"""Order 0025 step A: Canada's and the United Kingdom's travel advice, and USGS's quakes, read as statements."""
import json

from cubbyllm.sources.warnings import quakes, travel

CANADA = {"metadata": {"api-version": "2", "date-created": "2026-12-31T03:52:05-05:00"}, "data": {
    "AF": {"country-iso": "AF", "advisory-state": 3, "has-regional-advisory": 0,
           "date-published": {"timestamp": 1797628905, "date": "2026-12-18 16:21:45", "asp": "2026-12-18T16:21:45.36-05:00"},
           "eng": {"name": "Afghanistan", "url-slug": "afghanistan", "advisory-text": "Avoid all travel"},
           "fra": {"name": "Afghanistan", "url-slug": "afghanistan", "advisory-text": "Éviter tout voyage"}},
    "FR": {"country-iso": "FR", "advisory-state": 0, "has-regional-advisory": 1,
           "date-published": {"timestamp": 1, "date": "2026-11-02 10:00:00", "asp": "2026-11-02T10:00:00-05:00"},
           "eng": {"name": "France", "url-slug": "france", "advisory-text": "Take normal security precautions"},
           "fra": {"name": "France", "url-slug": "france", "advisory-text": "Prendre des mesures de sécurité normales"}}}}


def test_canada_one_statement_a_country_its_level_and_words_as_published():
    st = {s["sid"]: s for s in travel.canada(json.dumps(CANADA).encode())}
    af = st["AF"]
    assert af["issuer"] == "canada_travel" and af["kind"] == "travel_advice"
    assert af["level"] == 3 and af["headline"] == {"en": "Avoid all travel", "fr": "Éviter tout voyage"}
    assert af["version"] == "2026-12-18T21:21:45+00:00" and af["area"]["countries"] == ["AF"]
    assert af["url"]["en"] == "https://travel.gc.ca/destinations/afghanistan"
    assert af["url"]["fr"] == "https://voyage.gc.ca/destinations/afghanistan"
    assert st["FR"]["level"] == 0 and st["FR"]["extra"]["regional"] is True
    assert "change" not in af                                   # a snapshot: the store compares versions


UK_INDEX = {"links": {"children": [
    {"base_path": "/foreign-travel-advice/cuba", "public_updated_at": "2026-12-30T15:25:59Z",
     "details": {"country": {"name": "Cuba", "slug": "cuba"}}}]}}
UK_CUBA = {"base_path": "/foreign-travel-advice/cuba", "public_updated_at": "2026-12-30T15:25:59+00:00",
           "details": {"alert_status": ["avoid_all_travel_to_whole_country"], "country": {"name": "Cuba", "slug": "cuba"},
                       "change_description": "Updated information about leaving Cuba."}}


def test_uk_index_gives_each_country_and_its_last_update():
    assert travel.uk_index(json.dumps(UK_INDEX).encode()) == {"cuba": "2026-12-30T15:25:59+00:00"}


def test_uk_country_its_alert_status_ordered_and_named_as_published():
    s = travel.uk_country(json.dumps(UK_CUBA).encode())
    assert s["issuer"] == "uk_fcdo" and s["sid"] == "cuba" and s["area"]["countries"] == ["CU"]
    assert s["level"] == 4 and s["level_name"] == "avoid_all_travel_to_whole_country"
    assert s["url"] == {"en": "https://www.gov.uk/foreign-travel-advice/cuba"}
    assert s["extra"]["change_note"] == "Updated information about leaving Cuba."
    none = dict(UK_CUBA, details=dict(UK_CUBA["details"], alert_status=[]))
    assert travel.uk_country(json.dumps(none).encode())["level"] == 0
    parts = dict(UK_CUBA, details=dict(UK_CUBA["details"], alert_status=[
        "avoid_all_but_essential_travel_to_parts", "avoid_all_travel_to_parts"]))
    s = travel.uk_country(json.dumps(parts).encode())
    assert s["level"] == 2 and s["level_name"] == "avoid_all_but_essential_travel_to_parts,avoid_all_travel_to_parts"


def test_uk_a_slug_for_several_territories_gives_each_code_and_an_unknown_slug_none():
    many = dict(UK_CUBA, base_path="/foreign-travel-advice/cook-islands-tokelau-and-niue",
                details=dict(UK_CUBA["details"], country={"name": "Cook Islands, Tokelau and Niue",
                                                          "slug": "cook-islands-tokelau-and-niue"}))
    assert travel.uk_country(json.dumps(many).encode())["area"]["countries"] == ["CK", "TK", "NU"]
    odd = dict(UK_CUBA, details=dict(UK_CUBA["details"], country={"name": "Atlantis", "slug": "atlantis"}))
    assert travel.uk_country(json.dumps(odd).encode())["area"]["countries"] == []


USGS = {"type": "FeatureCollection", "features": [
    {"id": "us7000abcd", "properties": {"mag": 6.1, "place": "120 km SSE of Somewhere", "time": 1798704000000,
                                        "updated": 1798705000000, "alert": "yellow", "tsunami": 0,
                                        "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000abcd",
                                        "type": "earthquake", "status": "reviewed"},
     "geometry": {"type": "Point", "coordinates": [-70.5, 46.5, 10.0]}}]}


def test_usgs_a_quake_its_point_magnitude_and_impact_level():
    (s,) = quakes.usgs(json.dumps(USGS).encode())
    assert s["issuer"] == "usgs" and s["kind"] == "earthquake" and s["sid"] == "us7000abcd"
    assert s["area"]["point"] == [46.5, -70.5] and s["extra"]["magnitude"] == 6.1 and s["extra"]["depth_km"] == 10.0
    assert s["level"] == 2 and s["level_name"] == "yellow"         # USGS's own impact alert: green 1 ... red 4
    assert s["issued"] == "2026-12-31T08:00:00+00:00" and s["version"] == "2026-12-31T08:16:40+00:00"
    assert s["url"] == {"en": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000abcd"}
    nolevel = json.loads(json.dumps(USGS))
    nolevel["features"][0]["properties"]["alert"] = None
    assert quakes.usgs(json.dumps(nolevel).encode())[0]["level"] is None
