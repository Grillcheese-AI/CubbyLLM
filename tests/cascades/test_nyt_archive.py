"""Order 0134, step 1f's NYT series: a record is kept compact (no body text, snippet, lead paragraph, byline or
link); months already kept are never asked again; 2026 is never asked; a 429 stops the run; the key never reaches the
log."""
from __future__ import annotations

import gzip
import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import nyt_archive_0134 as nyt  # noqa: E402

REC = {"pub_date": "1901-03-04T05:00:00+0000", "headline": {"main": "Riot in the square"}, "abstract": "a",
       "lead_paragraph": "BODY", "snippet": "BODY", "byline": {"original": "By X"}, "web_url": "https://x",
       "section_name": "Archives", "type_of_material": "Archives",
       "keywords": [{"name": "glocations", "value": "Paris (France)"}]}


def test_a_record_is_kept_compact_with_no_body_text():
    c = nyt.compact(REC)
    assert c == {"date": "1901-03-04T05:00:00+0000", "headline": "Riot in the square", "abstract": "a",
                 "section": "Archives", "type": "Archives", "keywords": [["glocations", "Paris (France)"]]}
    assert "BODY" not in json.dumps(c) and "https://x" not in json.dumps(c)


def _args(tmp_path, **kw):
    return types.SimpleNamespace(first="2025-11", last="2026-02", pause=12, per_day=480, max=0,
                                 log=str(tmp_path / "log.json"), **kw)


def test_kept_months_are_not_asked_again_and_2026_never(tmp_path):
    out = tmp_path / "nyt"
    out.mkdir()
    nyt.write(out, 2025, 11, [REC])
    asked, slept = [], []

    def get(url):
        asked.append(url)
        return 200, json.dumps({"response": {"docs": [REC, REC]}}).encode()
    log = nyt.run_fetch(_args(tmp_path), out, get=get, sleep=slept.append)
    assert [u.split("?")[0] for u in asked] == [nyt.ARCHIVE.format(2025, 12)] and slept == []
    with gzip.open(out / "2025_12.jsonl.gz", "rt", encoding="utf-8") as fh:
        assert len(fh.read().splitlines()) == 2
    assert log["fetched"] == 1


def test_a_429_stops_the_run_and_the_key_is_never_logged(tmp_path):
    out = tmp_path / "nyt"
    out.mkdir()
    calls = []

    def get(url):
        calls.append(url)
        if len(calls) == 1:
            raise OSError(f"cannot reach {url}")                   # an error that would carry the URL and key
        return 429, b""
    a = _args(tmp_path)
    a.first, a.last = "2024-10", "2024-12"
    log = nyt.run_fetch(a, out, get=get, sleep=lambda s: None)
    assert log["stopped"].startswith("429 at 2024-11") and len(calls) == 2
    text = (tmp_path / "log.json").read_text(encoding="utf-8")
    assert "api-key" not in text and "test" not in text and log["failed"] == {"2024-10": "error (OSError)"}


def test_no_24_hours_hold_more_requests_than_the_day_allows_across_restarts(tmp_path):
    clock, slept = [1_000_000.0], []

    def sleep(s):
        slept.append(s)
        clock[0] += s
    path = tmp_path / "_requests.log"
    first = nyt.Ledger(path, 3, now=lambda: clock[0], sleep=sleep)
    for _ in range(2):
        first.take()
        clock[0] += 12
    again = nyt.Ledger(path, 3, now=lambda: clock[0], sleep=sleep)     # a restart reads what was sent
    again.take()
    assert slept == []
    again.take()                                                      # the 4th within 24 h waits for the 1st to age
    assert len(slept) == 1 and 86_000 < slept[0] < 86_402
    assert len(path.read_text(encoding="utf-8").split()) == 4
