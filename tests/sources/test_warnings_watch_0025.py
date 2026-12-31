"""Order 0025 step A: the watch list -- what concerns a place, what is in effect now, what changed since a time."""
from cubbyllm.sources.warnings import watch
from cubbyllm.sources.warnings.store import Store

LEVIS = {"name": "Lévis", "countries": ["CA"], "point": [46.80, -71.18]}
KABUL = {"name": "Kabul", "countries": ["AF"], "point": [34.53, 69.17]}
SQUARE = [[46.0, -72.0], [46.0, -70.0], [47.5, -70.0], [47.5, -72.0], [46.0, -72.0]]


def alert(sid="wind|warning|024100", polygon=SQUARE, expires="2026-12-31T20:00:00+00:00", ended=False,
          change="issued", version="2026-12-31T08:00:00+00:00", level=1):
    return {"issuer": "eccc", "sid": sid, "kind": "weather_alert", "version": version, "level": level,
            "level_name": "yellow", "headline": {"en": "yellow warning - wind - in effect"},
            "area": {"countries": ["CA"], "names": {"en": "Lévis"}, "codes": ["024100"], "polygons": [polygon]},
            "expires": expires, "ended": ended, "change": change}


def quake(mag, point, sid="us1"):
    return {"issuer": "usgs", "sid": sid, "kind": "earthquake", "version": "2026-12-31T08:00:00+00:00", "level": None,
            "area": {"countries": [], "point": point}, "issued": "2026-12-31T07:59:00+00:00", "expires": None,
            "ended": False, "extra": {"magnitude": mag}}


def test_an_alert_concerns_a_place_inside_its_polygon_only():
    assert watch.concerns(alert(), LEVIS)
    assert not watch.concerns(alert(polygon=[[50, -60], [50, -59], [51, -59], [50, -60]]), LEVIS)
    assert not watch.concerns(alert(), KABUL)


def test_travel_advice_concerns_a_place_in_its_country():
    adv = {"issuer": "canada_travel", "kind": "travel_advice", "area": {"countries": ["AF"]}}
    assert watch.concerns(adv, KABUL) and not watch.concerns(adv, LEVIS)


def test_a_quake_concerns_a_place_within_its_magnitudes_radius():
    near = [46.80 + 0.8, -71.18]                                   # about 89 km north
    assert watch.concerns(quake(4.6, near), LEVIS)
    far = [46.80 + 2.5, -71.18]                                    # about 278 km
    assert not watch.concerns(quake(5.9, far), LEVIS) and watch.concerns(quake(6.0, far), LEVIS)
    farther = [46.80 + 5.0, -71.18]                                # about 556 km
    assert not watch.concerns(quake(6.9, farther), LEVIS) and watch.concerns(quake(7.0, farther), LEVIS)
    assert not watch.concerns(quake(4.4, near), LEVIS)            # under the feed's line: not watched


def test_in_effect_never_past_its_expiry_nor_after_its_end():
    now = "2026-12-31T10:00:00+00:00"
    assert watch.in_effect(alert(), now)
    assert not watch.in_effect(alert(expires="2026-12-31T09:59:59+00:00"), now)
    assert not watch.in_effect(alert(ended=True), now)
    assert not watch.in_effect(quake(6.5, [1, 2]), now)            # a quake is an event, never "in effect"


def test_the_watch_gives_each_place_what_is_in_effect_and_the_changes_since(tmp_path):
    st = Store(tmp_path)
    st.add([alert()], "2026-12-31T08:05:00+00:00")
    st.add([alert(version="2026-12-31T09:00:00+00:00", change="raised", level=2)], "2026-12-31T09:05:00+00:00")
    st.add([alert(sid="snow|warning|099", polygon=[[60, -60], [60, -59], [61, -59], [60, -60]])],
           "2026-12-31T09:05:00+00:00")
    got = watch.watch(Store(tmp_path), [LEVIS, KABUL], since="2026-12-31T08:30:00+00:00",
                      now="2026-12-31T10:00:00+00:00")
    assert [s["sid"] for s in got["Lévis"]["in_effect"]] == ["wind|warning|024100"]
    assert [(c["change"], c["published"]) for c in got["Lévis"]["changes"]] == [("raised", "2026-12-31T09:00:00+00:00")]
    assert got["Kabul"] == {"in_effect": [], "changes": []}
    later = watch.watch(Store(tmp_path), [LEVIS], since="2026-12-31T00:00:00+00:00", now="2026-12-31T21:00:00+00:00")
    assert later["Lévis"]["in_effect"] == []                       # expired at 20:00: never given as current
    assert all(c["expired"] for c in later["Lévis"]["changes"])     # its changes say so
