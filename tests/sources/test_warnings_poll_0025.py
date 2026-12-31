"""Order 0025 step A: the warnings' poll, inside the collector's run, only when its key names a folder."""
import datetime as dt
import json

from cubbyllm.sources.news import archive as news_archive
from cubbyllm.sources.news import health as nh
from cubbyllm.sources.warnings import poll

NOW = dt.datetime(2026, 12, 31, 10, 5, tzinfo=dt.timezone.utc)
CAP = (b'<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>x</identifier><sent>2026-12-31T09:10:00-00:00'
       b'</sent><msgType>Alert</msgType><info><language>en-CA</language><event>wind</event><headline>yellow warning - '
       b'wind - in effect</headline><expires>2026-12-31T20:00:00-00:00</expires><parameter><valueName>layer:EC-MSC-SMC:'
       b'1.0:Alert_Location_Status</valueName><value>active</value></parameter><area><areaDesc>L\xc3\xa9vis</areaDesc>'
       b'<geocode><valueName>layer:EC-MSC-SMC:1.0:CLC</valueName><value>024100</value></geocode></area></info></alert>')


class Fake:
    """The collector's archive as the poll sees it: robots by host, and a polite GET that records each URL."""

    def __init__(self, pages, robots=None):
        self.pages, self.robots_txt, self.got = pages, robots or {}, []

    def robots(self, host):
        return self.robots_txt.get(host)

    def polite(self, url):
        self.got.append(url)
        v = self.pages.get(url, 404)
        return (v, b"") if isinstance(v, int) else (200, v)


def eccc_pages():
    b = poll.eccc_day("20261231")
    return {b: b'<a href="CWUL/">', f"{b}CWUL/": b'<a href="09/">', f"{b}CWUL/09/": b'<a href="T_1.cap">',
            f"{b}CWUL/09/T_1.cap": CAP}


def test_off_without_its_key_the_collector_polls_no_warning(tmp_path, monkeypatch):
    monkeypatch.setattr(news_archive, "_warnings_root", lambda: None)
    called = []
    monkeypatch.setattr(poll, "poll_all", lambda *a, **k: called.append(a) or [])
    (tmp_path / "m.json").write_text(json.dumps({"feeds": []}), encoding="utf-8")
    rows = news_archive.Archive(tmp_path / "a", fetch=lambda u: (404, b"")).poll_all(tmp_path / "m.json")
    assert rows == [] and called == [] and not (tmp_path / "a" / "warnings").exists()


def test_on_its_rows_follow_the_feeds(tmp_path, monkeypatch):
    monkeypatch.setattr(news_archive, "_warnings_root", lambda: str(tmp_path / "w"))
    monkeypatch.setattr(poll, "poll_all", lambda root, arc, **k: [{"feed": "warnings:eccc", "new_versions": 1}])
    (tmp_path / "m.json").write_text(json.dumps({"feeds": []}), encoding="utf-8")
    rows = news_archive.Archive(tmp_path / "a", fetch=lambda u: (404, b"")).poll_all(tmp_path / "m.json")
    assert rows == [{"feed": "warnings:eccc", "new_versions": 1}]


def test_eccc_each_file_fetched_once_and_its_change_kept(tmp_path):
    arc = Fake(eccc_pages())
    (row,) = poll.poll_source("eccc", tmp_path, arc, NOW)
    assert row == {"feed": "warnings:eccc", "fetched": 1, "raw_kept": 1, "new_versions": 1, "changes": 1}
    arc.got.clear()
    (row,) = poll.poll_source("eccc", tmp_path, arc, NOW)
    assert not any(u.endswith(".cap") for u in arc.got) and row["changes"] == 0


def test_a_robots_refusal_is_obeyed_and_nothing_else_is_fetched(tmp_path):
    arc = Fake(eccc_pages(), robots={"dd.weather.gc.ca": "User-agent: *\nDisallow: /\n"})
    (row,) = poll.poll_source("eccc", tmp_path, arc, NOW)
    assert row == {"feed": "warnings:eccc", "skipped": "refused"} and arc.got == []


def test_gdacs_is_held_until_its_terms_are_read_and_then_only_in_its_window(tmp_path, monkeypatch):
    arc = Fake({}, robots={"www.gdacs.org": "User-agent: *\nDisallow: \nRequest-rate: 1/60\nVisit-time: 0400-0645\n"})
    (row,) = poll.poll_source("gdacs", tmp_path, arc, NOW)
    assert row["skipped"].startswith("held") and arc.got == []
    monkeypatch.setitem(poll.SOURCES["gdacs"], "status", "active")
    (row,) = poll.poll_source("gdacs", tmp_path, arc, NOW)       # 10:05 UT: outside 04:00 to 06:45
    assert row["skipped"] == "outside its visit time" and arc.got == []
    assert poll.in_window("Visit-time: 0400-0645", dt.datetime(2026, 12, 31, 4, 5, tzinfo=dt.timezone.utc))
    assert not poll.in_window("Visit-time: 0400-0645", dt.datetime(2026, 12, 31, 6, 46, tzinfo=dt.timezone.utc))
    assert poll.in_window("User-agent: *\nDisallow:", NOW)          # no visit time: any hour


def test_the_health_line_gains_its_warnings_only_when_they_ran(tmp_path):
    feeds = [{"feed": "a", "at": "2026-12-31T10:05:00+00:00", "new": 1, "items": 1}]
    off = nh.health(tmp_path, feeds, now=NOW)
    assert "warnings" not in off and off["feeds"]["answered"] == 1
    on = nh.health(tmp_path, feeds + [{"feed": "warnings:usgs", "fetched": 1, "raw_kept": 1, "new_versions": 3,
                                       "changes": 3}], now=NOW)
    assert on["feeds"] == off["feeds"]                          # not counted as a news feed
    assert on["warnings"] == {"usgs": {"fetched": 1, "raw_kept": 1, "new_versions": 3, "changes": 3}}


def test_a_file_that_does_not_parse_is_not_kept_so_the_next_poll_reads_it_again(tmp_path):
    pages = eccc_pages()
    good = pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"]
    pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"] = b"<alert"
    (row,) = poll.poll_source("eccc", tmp_path, Fake(pages), NOW)
    assert row["parse_errors"] == 1 and row["raw_kept"] == 0 and row["changes"] == 0
    pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"] = good
    (row,) = poll.poll_source("eccc", tmp_path, Fake(pages), NOW)
    assert row["raw_kept"] == 1 and row["changes"] == 1


def state(root):
    return json.loads((root / "_state.json").read_text(encoding="utf-8"))


def test_a_clean_read_is_recorded_as_the_sources_last_poll(tmp_path):
    poll.poll_source("eccc", tmp_path, Fake(eccc_pages()), NOW)
    assert state(tmp_path)["last_poll"] == {"eccc": "2026-12-31T10:05:00+00:00"}


def test_a_listing_that_fails_is_an_error_never_an_empty_read(tmp_path):
    pages = eccc_pages()
    pages[poll.eccc_day("20261231")] = 503                         # a 404 is a day with no folder; a 503 is not
    (row,) = poll.poll_source("eccc", tmp_path, Fake(pages), NOW)
    assert row["errors"] == 1 and "eccc" not in state(tmp_path).get("last_poll", {})


def test_an_hour_with_a_file_not_read_is_not_closed(tmp_path):
    later = dt.datetime(2026, 12, 31, 11, 30, tzinfo=dt.timezone.utc)   # hour 09 is over and read after it
    pages = eccc_pages()
    cap = pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"]
    pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"] = 503
    (row,) = poll.poll_source("eccc", tmp_path, Fake(pages), later)
    assert row["errors"] == 1 and state(tmp_path)["eccc_closed"] == []
    pages[f"{poll.eccc_day('20261231')}CWUL/09/T_1.cap"] = cap
    (row,) = poll.poll_source("eccc", tmp_path, Fake(pages), later)
    assert row["raw_kept"] == 1 and state(tmp_path)["eccc_closed"] == ["20261231/CWUL/09"]
