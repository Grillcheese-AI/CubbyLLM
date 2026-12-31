"""Order 0185 (Cowork 2026-12-31 08:17): a 200 that is HTML where a feed was expected is "challenged", not "failed"
(a bot check is a refusal, whatever the status code says), and that many in a row hold the feed until a person looks.
On only with CUBBY_NEWS_CHALLENGE_HOLD (the count); absent, a bot check stays the parse error it always was."""
from __future__ import annotations

import json

from cubbyllm.sources.news import archive as na
from cubbyllm.sources.news import challenge
from cubbyllm.sources.news.health import health

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>Budget passes</title><link>https://pt.example/1</link><guid>g1</guid>
<pubDate>Wed, 31 Dec 2026 08:00:00 +0000</pubDate></item></channel></rss>"""
CHECK = b"""<!DOCTYPE html><html lang="en-US"><head><meta charset="UTF-8"><title>Just a moment...</title>
<style>.ft svg{width:14px}</style></head><body>Verifying you are human</body></html>"""
URL = "https://pt.example/feed"


def _archive(tmp_path, page, calls):
    def fetch(url, timeout=20):
        calls.append(url)
        return (200, page[0]) if url == URL else (404, b"")
    m = tmp_path / "feeds.json"
    m.write_text(json.dumps({"feeds": [{"id": "pt", "url": URL, "status": "active", "every_h": 0}]}), encoding="utf-8")
    return na.Archive(tmp_path / "arch", fetch=fetch), m


def test_html_is_told_from_a_feed():
    assert challenge.is_html(CHECK)
    assert challenge.is_html(b"\xef\xbb\xbf  \n<html><body>x</body></html>")
    assert challenge.is_html(b"<!-- served by an edge -->\n<!doctype HTML>\n<html>")
    assert not challenge.is_html(RSS)
    assert not challenge.is_html(b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>')
    assert not challenge.is_html(b'{"version": "https://jsonfeed.org/version/1.1", "items": []}')
    assert not challenge.is_html(b"")


def test_off_a_bot_check_stays_a_parse_error(tmp_path, monkeypatch):
    monkeypatch.delenv("CUBBY_NEWS_CHALLENGE_HOLD", raising=False)
    monkeypatch.setattr(na, "_challenge_hold", lambda: 0)          # paths.local.json is not read in a test
    a, m = _archive(tmp_path, [CHECK], [])
    rows = a.poll_all(m)
    assert rows[0]["error"].startswith("ParseError") and "challenged" not in rows[0]
    assert not (tmp_path / "arch" / challenge.STATE).exists()
    h = health(tmp_path / "arch", rows)
    assert h["failed"][0]["feed"] == "pt" and "challenged" not in h and "challenge_held" not in h


def test_on_html_where_a_feed_was_expected_is_challenged(tmp_path, monkeypatch):
    monkeypatch.setattr(na, "_challenge_hold", lambda: 2)
    a, m = _archive(tmp_path, [CHECK], [])
    rows = a.poll_all(m)
    assert rows[0]["challenged"] == challenge.WHY and "error" not in rows[0] and "items" not in rows[0]
    h = health(tmp_path / "arch", rows)
    assert h["challenged"] == ["pt"] and h["failed"] == [] and "challenge_held" not in h


def test_two_in_a_row_hold_the_feed_until_a_person_clears_it(tmp_path, monkeypatch):
    monkeypatch.setattr(na, "_challenge_hold", lambda: 2)
    calls = []
    a, m = _archive(tmp_path, [CHECK], calls)
    a.poll_all(m)
    assert challenge.held(tmp_path / "arch") == []
    a.poll_all(m)
    assert challenge.held(tmp_path / "arch") == ["pt"]
    n = calls.count(URL)
    rows = a.poll_all(m)                                            # held: the feed is not fetched at all
    assert calls.count(URL) == n and not [r for r in rows if r.get("feed") == "pt"]
    assert health(tmp_path / "arch", rows)["challenge_held"] == ["pt"]
    state = tmp_path / "arch" / challenge.STATE                     # a person looked: the entry is taken out
    s = json.loads(state.read_text(encoding="utf-8"))
    s.pop("pt")
    state.write_text(json.dumps(s), encoding="utf-8")
    a.poll_all(m)
    assert calls.count(URL) == n + 1


def test_a_clean_read_resets_the_count(tmp_path, monkeypatch):
    monkeypatch.setattr(na, "_challenge_hold", lambda: 2)
    page = [CHECK]
    a, m = _archive(tmp_path, page, [])
    a.poll_all(m)
    page[0] = RSS
    rows = a.poll_all(m)
    assert rows[0]["new"] == 1 and rows[0]["items"] == 1
    page[0] = CHECK
    a.poll_all(m)
    assert challenge.held(tmp_path / "arch") == []


def test_a_poll_closes_the_files_it_reads(tmp_path, monkeypatch):
    """Found on the way: the day files and the poll log were read without being closed (ResourceWarning)."""
    import gc
    import warnings
    monkeypatch.setattr(na, "_challenge_hold", lambda: 0)
    page = [RSS]
    a, m = _archive(tmp_path, page, [])
    a.poll_all(m)
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always", ResourceWarning)
        b, _ = _archive(tmp_path, page, [])                         # reads the day file back
        b.poll_all(m)                                               # reads the poll log
        gc.collect()
    assert not [w for w in seen if issubclass(w.category, ResourceWarning)]
