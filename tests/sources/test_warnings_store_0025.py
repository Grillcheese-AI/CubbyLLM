"""Order 0025 step A: the warnings' store keeps each version once and each change the source published, once."""
from cubbyllm.sources.warnings.store import Store

SEEN = "2026-12-31T10:05:00+00:00"


def advice(level, version, sid="AF"):
    return {"issuer": "canada_travel", "sid": sid, "kind": "travel_advice", "version": version, "level": level,
            "level_name": None, "headline": {"en": f"level {level}"}, "area": {"countries": [sid]}, "ended": False}


def test_a_snapshots_first_read_is_a_baseline_then_its_level_changes_are_raised_and_lowered(tmp_path):
    st = Store(tmp_path)
    assert st.add([advice(2, "2026-12-01T00:00:00+00:00")], SEEN) == []
    assert st.add([advice(2, "2026-12-01T00:00:00+00:00")], SEEN) == []          # the same version: nothing at all
    (ch,) = st.add([advice(3, "2026-12-31T09:00:00+00:00")], SEEN)
    assert ch["change"] == "raised" and ch["from"] == 2 and ch["to"] == 3
    assert ch["published"] == "2026-12-31T09:00:00+00:00" and ch["seen"] == SEEN
    (ch,) = st.add([advice(3, "2026-12-31T11:00:00+00:00")], SEEN)
    assert ch["change"] == "updated"
    (ch,) = Store(tmp_path).add([advice(1, "2027-01-01T00:00:00+00:00")], SEEN)  # read back from its files
    assert ch["change"] == "lowered"


def test_a_change_the_issuer_declares_is_kept_once_however_often_its_file_is_read(tmp_path):
    s = dict(advice(1, "2026-12-31T08:24:00+00:00"), issuer="eccc", sid="rainfall|warning|024100", change="raised")
    st = Store(tmp_path)
    assert [c["change"] for c in st.add([s], SEEN)] == ["raised"]
    assert st.add([s], SEEN) == []
    assert Store(tmp_path).add([s], SEEN) == []


def test_a_quake_first_seen_is_issued_and_its_impact_level_rising_is_raised(tmp_path):
    q = {"issuer": "usgs", "sid": "us1", "kind": "earthquake", "version": "2026-12-31T08:00:00+00:00", "level": None,
         "area": {"point": [1.0, 2.0]}, "ended": False}
    st = Store(tmp_path)
    assert [c["change"] for c in st.add([q], SEEN)] == ["issued"]
    assert [c["change"] for c in st.add([dict(q, level=1, version="2026-12-31T08:30:00+00:00")], SEEN)] == ["updated"]
    assert [c["change"] for c in st.add([dict(q, level=2, version="2026-12-31T09:00:00+00:00")], SEEN)] == ["raised"]


def test_the_current_state_and_the_changes_since_a_time(tmp_path):
    st = Store(tmp_path)
    st.add([advice(2, "2026-12-01T00:00:00+00:00"), advice(0, "2026-12-01T00:00:00+00:00", sid="FR")], SEEN)
    st.add([advice(3, "2026-12-31T09:00:00+00:00")], SEEN)
    assert {k: v["level"] for k, v in Store(tmp_path).current().items()} == {("canada_travel", "AF"): 3,
                                                                           ("canada_travel", "FR"): 0}
    assert [c["sid"] for c in Store(tmp_path).changes(since="2026-12-31T00:00:00+00:00")] == ["AF"]
    assert Store(tmp_path).changes(since="2026-12-31T10:00:00+00:00") == []


def test_a_raw_file_is_kept_once_and_a_day_file_only_grows(tmp_path):
    st = Store(tmp_path)
    assert st.keep_raw("eccc", "T_1.cap", b"<alert/>", SEEN) is True
    assert st.keep_raw("eccc", "T_1.cap", b"<alert/>", SEEN) is False
    assert Store(tmp_path).keep_raw("eccc", "T_1.cap", b"<alert/>", SEEN) is False
    assert (tmp_path / "raw" / "eccc" / "2026-12-31" / "T_1.cap").read_bytes() == b"<alert/>"
    st.add([advice(2, "2026-12-01T00:00:00+00:00")], SEEN)
    day = tmp_path / "2026-12-31.jsonl"
    size = day.stat().st_size
    st.add([advice(3, "2026-12-31T09:00:00+00:00")], SEEN)
    assert day.stat().st_size > size and day.read_bytes().startswith(b'{"kind": "version"')


def test_a_version_read_late_is_kept_but_never_replaces_a_newer_one(tmp_path):
    st = Store(tmp_path)
    new = dict(advice(3, "2026-12-31T09:00:00+00:00"), change="ended", ended=True)
    old = dict(advice(3, "2026-12-30T09:00:00+00:00"), change="issued")
    st.add([new], SEEN)
    (ch,) = st.add([old], SEEN)                                    # the issuer did publish it: its change is kept
    assert ch["change"] == "issued" and ch["published"] == "2026-12-30T09:00:00+00:00"
    assert st.current()[("canada_travel", "AF")]["ended"] is True  # the later version stays the current one
    assert Store(tmp_path).current()[("canada_travel", "AF")]["ended"] is True
    assert st.add([advice(3, "2026-12-29T09:00:00+00:00")], SEEN) == []   # nothing classified against a newer one
