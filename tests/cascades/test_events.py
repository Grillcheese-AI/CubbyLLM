"""Order 0134, step 1: the event record keeps time and place with their precision, the report time apart, and never
guesses a place."""
import datetime as dt

import pytest

from cubbyllm.cascades import enabled
from cubbyllm.cascades.event import Event, Kind, Place, When
from cubbyllm.cascades.kinds import kind_of, parents, web_kind
from cubbyllm.cascades.places import Gazetteer, km, precision_of_name
from cubbyllm.cascades.read_gdelt import from_archive, from_raw, host
from cubbyllm.cascades.read_ucdp import from_ged
from cubbyllm.cascades.read_web import events_of
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc


def raw_row(geo_type="4", name="Kharkiv, Kharkivs'ka Oblast', Ukraine", lat="49.98", lon="36.25", day="20240305",
            added="20240306001500", code="190"):
    r = [""] * 61
    r[0], r[1], r[26], r[27], r[28], r[32] = "123", day, code, code[:3], code[:2], "3"
    r[5], r[6], r[7], r[12] = "RUSMIL", "RUSSIA", "RUS", "MIL"
    r[15], r[16], r[17], r[22] = "UKR", "UKRAINE", "UKR", ""
    r[51], r[52], r[53], r[54], r[56], r[57], r[58] = geo_type, name, "UP", "UP07", lat, lon, "-1036384"
    r[59], r[60] = added, "https://www.example.com/a"
    return r


def test_flag_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_CASCADE", raising=False)
    assert not enabled()
    monkeypatch.setenv("CB_CASCADE", "1")
    assert enabled()


def test_an_unknown_place_has_no_coordinates_and_a_known_one_needs_them():
    with pytest.raises(ValueError):
        Place(precision="unknown", lat=1.0, lon=2.0)
    with pytest.raises(ValueError):
        Place(precision="city")
    with pytest.raises(ValueError):
        When(start="2024-01-01")                       # a start needs its precision
    assert When().day() is None and When(start="2024-01", precision="month").day() is None


def test_raw_gdelt_row_keeps_place_time_and_report_apart():
    e = from_raw(raw_row())
    assert e.kind == Kind("cameo", "190", "190", "19") and e.kind.levels() == ("cameo:190", "cameo:19")
    assert e.place.precision == "city" and (e.place.lat, e.place.lon) == (49.98, 36.25)
    assert e.place.country == "UP" and e.place.region == "UP07" and e.place.feature == "-1036384"
    assert e.when == When(start="2024-03-05", tz="unknown", precision="day")
    assert e.reported == "2024-03-06T00:15:00+00:00"            # the report is kept apart from when it happened
    assert e.sources == ("example.com",) and e.n_sources == 3 and e.world == "reality:news-events:2024"
    assert {a.group for a in e.actors} == {"MIL", ""} and e.provenance["feed"] == "gdelt"
    assert Event.from_dict(e.to_dict()) == e


@pytest.mark.parametrize("geo_type, prec", [("1", "country"), ("2", "region"), ("3", "city"), ("4", "city"),
                                            ("5", "region"), ("", "unknown"), ("0", "unknown")])
def test_gdelt_geo_type_is_the_precision(geo_type, prec):
    e = from_raw(raw_row(geo_type=geo_type))
    assert e.place.precision == prec
    assert (e.place.lat is None) == (prec == "unknown")


def test_a_place_without_coordinates_stays_unknown():
    assert not from_raw(raw_row(lat="", lon="")).place.known
    assert from_raw(raw_row(day="2024-13-01")) is None and from_raw(raw_row(code="")) is None


def test_archive_rows_read_precision_from_the_name():
    rec = {"id": "9", "day": "20261023", "code": "036", "base": "036", "root_code": "03", "geo": "Texas, United States",
           "geo_cc": "US", "adm1": "USTX", "lat": "31.1", "lon": "-97.6", "added": "20261023000000",
           "a2_code": "BMUGOV", "a2_country": "BMU", "a2_name": "MICHAEL SCOTT", "n_sources": "1",
           "source_url": "https://www.firstalert7.com/x"}
    e = from_archive(rec)
    assert e.place.precision == "region" and e.place.region == "USTX"
    assert e.actors[0].group == "GOV" and e.provenance["via"] == "0024-archive"
    assert not from_archive({**rec, "geo": "", "lat": "", "lon": ""}).place.known
    assert [precision_of_name(n) for n in ("", "Canada", "Ontario, Canada", "Toronto, Ontario, Canada")] == \
        ["unknown", "country", "region", "city"]
    assert precision_of_name("Atlantic Ocean, ,") == "city"                 # a feature with empty fields (type 4)
    assert precision_of_name("Korea, South", "KS", "KS") == "country"       # a country's region code is its own
    assert from_archive({**rec, "geo_type": "5"}).place.precision == "region"
    assert from_archive(rec).provenance["precision_from"] == "name"


def test_ucdp_precisions_and_report_after_release():
    row = {"id": "7", "type_of_violence": "1", "date_start": "2024-05-02", "date_end": "2024-05-04", "date_prec": "2",
           "where_prec": "1", "latitude": "15.6", "longitude": "32.5", "country": "Sudan", "adm_1": "Khartoum state",
           "where_coordinates": "Khartoum town", "side_a": "Government of Sudan", "side_b": "RSF",
           "source_office": "AFP;Reuters", "number_of_sources": "3", "best": "12"}
    e = from_ged(row)
    assert e.place.precision == "point" and e.when.precision == "week" and e.when.end == "2024-05-04"
    assert e.reported == "2025-07-01T00:00:00+00:00"
    assert from_ged(row, "candidate").reported == "2024-07-01T00:00:00+00:00"
    assert e.sources == ("AFP", "Reuters") and e.n_sources == 3
    assert not from_ged({**row, "where_prec": ""}).place.known


def gazetteer():
    g = Gazetteer()
    g.add(Place("city", 49.98, 36.25, "UP", "UP07", "Kharkiv", "Kharkiv, Kharkivs'ka Oblast', Ukraine"))
    g.add(Place("country", 49.0, 32.0, "UP", "", "", "Ukraine"))
    g.add(Place("city", 48.85, 2.35, "FR", "FR11", "Paris", "Paris, Ile-de-France, France"))
    g.add(Place("city", 33.66, -95.55, "US", "USTX", "Paris", "Paris, Texas, United States"))
    return g


def test_gazetteer_resolves_one_place_or_none():
    g = gazetteer()
    assert g.resolve("kharkiv").city == "Kharkiv"
    assert g.resolve("Paris") is None                            # two places carry the name: never guessed
    assert g.resolve("Paris", "FR").country == "FR" and g.country("Ukraine") == "UP"
    assert km(g.resolve("Paris", "FR"), g.resolve("Kharkiv")) == pytest.approx(2390, rel=0.02)


def test_web_claims_become_events_only_when_kept_and_kinded():
    read = {"kept": [
        {"names": ["kharkiv", "ukraine"], "numbers": ["2024-03-05"], "site": "a.org", "sites": ["a.org", "b.net"],
         "witnesses": 2, "url": "https://a.org/1", "sentence": "Shelling hit Kharkiv, Ukraine on 5 March 2024."},
        {"names": ["paris"], "numbers": [], "site": "a.org", "sites": ["a.org", "c.fr"], "witnesses": 2,
         "url": "https://a.org/2", "sentence": "Protesters marched in Paris."},
        {"names": ["acme"], "numbers": ["5"], "site": "a.org", "sites": ["a.org", "c.fr"], "witnesses": 2,
         "url": "https://a.org/3", "sentence": "Acme sold 5 boats."}],
        "held": [{"names": ["kyiv"], "numbers": [], "site": "z.org", "url": "u", "sentence": "Clashes in Kyiv."}]}
    evs = events_of(read, gazetteer(), "2024-03-06T10:00:00+00:00")
    assert len(evs) == 2                                         # the held claim and the kindless one are no events
    shell, protest = evs
    assert shell.kind.root == "19" and shell.place.city == "Kharkiv" and shell.when.start == "2024-03-05"
    assert protest.kind.root == "14" and not protest.place.known and protest.when.precision == "unknown"
    assert shell.sources == ("a.org", "b.net") and "question" not in shell.provenance


def test_kinds_by_name_and_code():
    assert kind_of("protest") == "cameo:14" and kind_of("cameo 145") == "cameo:145"
    assert kind_of("Sign formal agreement") == "cameo:057"
    with pytest.raises(ValueError):
        kind_of("protst")
    assert parents("1451") == ("1451", "145", "14")
    assert web_kind("Air strikes hit the city") == "19" and web_kind("A quiet day") is None
    assert web_kind("Les manifestants ont défilé") == "14"


def test_store_is_idempotent_and_reads_only_what_was_reported(tmp_path):
    s = EventStore(tmp_path / "e.sqlite")
    a, b = from_raw(raw_row()), from_raw(raw_row(added="20240310001500"))
    b = Event.from_dict({**b.to_dict(), "id": "gdelt:124"})
    assert s.add([a, b]) == 2 and s.add([a]) == 0
    cut = dt.datetime(2024, 3, 7, tzinfo=UTC)
    assert [e.id for e in s.events(cut)] == ["gdelt:123"] and s.count(cut) == 1
    assert len(s.rows(dt.datetime(2025, 1, 1, tzinfo=UTC))) == 2
    assert s.worlds() == {"reality:news-events:2024": 2}
    with pytest.raises(ValueError):
        s.count(dt.datetime(2024, 3, 7))                         # a naive time is refused
    assert host("https://www.bbc.co.uk/x") == "bbc.co.uk"
