"""Order 0185: the hourly task's run. A dead poller's lock is cleared by the next run (a live one's still holds), the
pause file stops a run before any fetch and says so, the disk line stops it the same way, and the health line counts
the feeds answered, refused and failed, the new items of the last hour and day, GDELT's last file and the folder."""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

import pytest

from cubby_serve.sources import news
from cubbyllm.sources.news import health as nh
from cubbyllm.sources.news.archive import Archive

ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>gc</title>
<entry><id>urn:gc:1</id><title>Minister announces funding</title><link href="https://gc.example/1"/>
<published>2026-10-22T10:00:00-04:00</published><summary>Funding for roads.</summary></entry></feed>"""


def _fetcher(calls: list):
    def fetch(url, timeout=20):
        calls.append(url)
        return (200, ATOM) if url == "https://gc.example/atom" else (404, b"")
    return fetch


def _manifest(tmp_path):
    p = tmp_path / "feeds.json"
    p.write_text(json.dumps({"feeds": [{"id": "gc", "url": "https://gc.example/atom", "lang": "en",
                                        "status": "active", "every_h": 0}]}), encoding="utf-8")
    return p


def _dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_a_dead_pollers_lock_is_cleared_and_the_run_polls_clean(tmp_path):
    root = tmp_path / "arch"
    root.mkdir()
    (root / "_poll.lock").write_text(str(_dead_pid()), encoding="utf-8")     # killed mid-poll: a fresh lock
    calls = []
    rows = Archive(root, fetch=_fetcher(calls)).poll_all(_manifest(tmp_path))
    assert [r["new"] for r in rows] == [1] and not (root / "_poll.lock").exists()


def test_a_live_pollers_lock_still_holds(tmp_path):
    root = tmp_path / "arch"
    root.mkdir()
    (root / "_poll.lock").write_text(str(os.getpid()), encoding="utf-8")
    calls = []
    with pytest.raises(FileExistsError):
        Archive(root, fetch=_fetcher(calls)).poll_all(_manifest(tmp_path))
    assert calls == [] and (root / "_poll.lock").exists()


def test_the_lock_names_its_poller(tmp_path):
    root, seen = tmp_path / "arch", []

    def fetch(url, timeout=20):
        seen.append((root / "_poll.lock").read_text(encoding="utf-8"))
        return _fetcher([])(url)
    Archive(root, fetch=fetch).poll_all(_manifest(tmp_path))
    assert seen and set(seen) == {str(os.getpid())}


def test_the_pause_fetches_nothing_and_says_so(tmp_path):
    root = tmp_path / "arch"
    root.mkdir()
    (root / "PAUSE-NEWS").write_text("", encoding="utf-8")
    calls = []
    h = news.run_once(root, _manifest(tmp_path), fetch=_fetcher(calls))
    assert calls == [] and h["paused"] is True and "nothing fetched" in h["note"]
    assert json.loads((root / "_health.json").read_text(encoding="utf-8")) == h
    assert not (root / "_polls.jsonl").exists()


def test_the_disk_line_stops_the_run_before_any_fetch(tmp_path, monkeypatch):
    root = tmp_path / "arch"
    root.mkdir()
    monkeypatch.setattr(nh, "free_gb", lambda p: 4.0)
    calls = []
    h = news.run_once(root, _manifest(tmp_path), fetch=_fetcher(calls), stop_under_gb=5.0)
    assert calls == [] and h["stopped"] is True and h["free_gb"] == 4.0


def test_the_health_line_counts_the_run(tmp_path):
    root = tmp_path / "arch"
    (root / "gdelt").mkdir(parents=True)
    now = dt.datetime(2026, 12, 31, 12, 0, tzinfo=dt.timezone.utc)
    seen = [now - dt.timedelta(minutes=10), now - dt.timedelta(hours=5), now - dt.timedelta(hours=30)]
    for t in seen:
        with (root / f"{t.date().isoformat()}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"key": t.isoformat(), "first_seen": t.isoformat(timespec="seconds")}) + "\n")
    (root / "gdelt" / "_taken.txt").write_text("20261231114500 {}\n20261231113000 {}\n", encoding="utf-8")
    at = now.isoformat(timespec="seconds")                     # the feeds' rows carry their time (Archive.poll)
    rows = [{"feed": "a", "at": at, "new": 2, "items": 9}, {"feed": "b", "at": at, "new": 0, "skipped": "refused"},
            {"feed": "c", "at": at, "new": 0, "skipped": "new_ai_block: gptbot"},
            {"feed": "d", "at": at, "new": 0, "error": "HTTP 503"},
            {"feed": "gdelt", "files": 4, "new": 7}, {"feed": "changes", "new": 0}]
    h = nh.health(root, rows, now=now)
    assert h["feeds"] == {"answered": 1, "refused": 1, "held_new_block": 1, "failed": 1}
    assert h["failed"] == [{"feed": "d", "error": "HTTP 503"}] and h["held_new_block"] == ["c"]
    assert h["new_1h"] == 1 and h["new_24h"] == 2 and h["gdelt_last"] == "20261231114500"
    assert h["gdelt_new"] == 7 and h["bytes"] > 0 and h["at"] == "2026-12-31T12:00:00+00:00"
    assert h["paused"] is False and h["stopped"] is False and "free_gb" in h
