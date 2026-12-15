"""Order 0134, step 1: events come in from 0024's poll and 0093's read only when CB_CASCADE=1."""
import datetime as dt
import json

from cubbyllm.cascades import hooks
from cubbyllm.cascades.event import Place
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc
ROW = {"id": "77", "day": "20261023", "code": "190", "base": "190", "root_code": "19", "geo": "Kharkiv, Kharkiv, Ukraine",
       "geo_cc": "UP", "adm1": "UP07", "lat": "49.98", "lon": "36.25", "added": "20261023001500", "n_sources": "2",
       "source_url": "https://www.example.org/x", "file": "20261023001500", "stream": "en"}
READ = {"kept": [{"names": ["kharkiv"], "numbers": ["2026-10-24"], "site": "a.org", "sites": ["a.org", "b.net"],
                  "witnesses": 2, "url": "https://a.org/1", "sentence": "Shelling hit Kharkiv overnight."}], "held": []}


def test_off_nothing_runs(monkeypatch, tmp_path):
    monkeypatch.delenv("CB_CASCADE", raising=False)
    monkeypatch.setattr(hooks, "store", lambda: (_ for _ in ()).throw(AssertionError("store opened while off")))
    assert hooks.archive_poll(tmp_path, dt.date(2026, 10, 23))["off"]
    assert hooks.web_read(READ) == 0


def test_on_the_archive_rows_and_the_kept_claims_come_in(monkeypatch, tmp_path):
    monkeypatch.setenv("CB_CASCADE", "1")
    (tmp_path / "2026-10-23.events.jsonl").write_text(json.dumps(ROW) + "\n", encoding="utf-8")
    s = EventStore(tmp_path / "events.sqlite")
    assert hooks.archive_poll(tmp_path, dt.date(2026, 10, 23), into=s)["new"] == 1
    assert hooks.archive_poll(tmp_path, dt.date(2026, 10, 24), into=s)["new"] == 0       # yesterday's file, kept once
    assert s.gazetteer().resolve("Kharkiv").country == "UP"
    hooks._gaz.clear()
    assert hooks.web_read(READ, dt.datetime(2026, 10, 24, 9, tzinfo=UTC), into=s) == 1
    web = [e for e in s.events(dt.datetime(2027, 1, 1, tzinfo=UTC)) if e.provenance["feed"] == "web"]
    assert web[0].place.city == "Kharkiv" and web[0].when.start == "2026-10-24"
    assert web[0].reported == "2026-10-24T09:00:00+00:00"


def test_a_failing_store_never_breaks_the_read(monkeypatch):
    monkeypatch.setenv("CB_CASCADE", "1")
    monkeypatch.setattr(hooks, "store", lambda: (_ for _ in ()).throw(OSError("disk gone")))
    assert hooks.web_read(READ) == 0
    assert Place().precision == "unknown"
