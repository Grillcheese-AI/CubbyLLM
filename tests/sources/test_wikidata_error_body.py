"""An API error at HTTP 200 is a failed call, not a reply (found by Code C in order 0153's read, 2026-12-24).

Wikidata's search sometimes answers `cirrussearch-too-busy-error` with a 200. The source used to cache that body and
read it as no hits, so its query stayed unresolvable on every later read. Pinned: an error body is retried once like a
failed call, never cached and never returned; it is counted by its code in `wikidata.ERRORS`; an error body an older
run cached is moved aside (`.error`) and the call made again; a good body is cached and read as before; an error
that is an answer (`no-such-entity`) is a plain miss, not retried, counted apart in `wikidata.MISSING`.
"""
from __future__ import annotations

import json

import pytest

from cubbyllm.sources import wikidata as wd
from cubbyllm.sources.wikidata import WikidataSource

BUSY = {"error": {"code": "cirrussearch-too-busy-error", "info": "Search is currently too busy."}, "servedby": "x"}
HITS = {"searchinfo": {"search": "Palau"}, "search": [{"id": "Q695", "label": "Palau"}], "success": 1}
PARAMS = {"action": "wbsearchentities", "search": "Palau", "language": "en", "type": "item", "limit": 5}


class Fetch:
    def __init__(self, *bodies):
        self.bodies, self.urls = list(bodies), []

    def __call__(self, url):
        self.urls.append(url)
        return json.dumps(self.bodies.pop(0)).encode("utf-8")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(wd, "RETRY_S", 0.0)
    wd.ERRORS.clear()
    wd.MISSING.clear()


def src(tmp_path, fetch, offline=False):
    return WikidataSource(cache_dir=tmp_path, sleep_s=0.0, offline=offline, fetch=fetch)


def test_a_busy_body_is_retried_and_the_reply_after_it_is_cached(tmp_path):
    f = Fetch(BUSY, HITS)
    s = src(tmp_path, f)
    assert s._get(PARAMS) == HITS and len(f.urls) == 2
    assert wd.ERRORS == {"cirrussearch-too-busy-error": 1}
    assert [p.suffix for p in tmp_path.glob("*.json")] == [".json"]
    assert src(tmp_path, Fetch())._get(PARAMS) == HITS             # the next read is the cache's, with no call


def test_two_busy_bodies_are_a_miss_and_nothing_is_cached(tmp_path):
    f = Fetch(BUSY, BUSY)
    assert src(tmp_path, f)._get(PARAMS) is None and len(f.urls) == 2
    assert wd.ERRORS["cirrussearch-too-busy-error"] == 2
    assert list(tmp_path.iterdir()) == []


def test_a_cached_error_body_is_moved_aside_and_asked_again(tmp_path):
    src(tmp_path, Fetch(HITS))._get(PARAMS)
    (path,) = tmp_path.glob("*.json")
    path.write_text(json.dumps(BUSY), encoding="utf-8")              # what an older run left
    f = Fetch(HITS)
    assert src(tmp_path, f)._get(PARAMS) == HITS and len(f.urls) == 1
    assert json.loads(path.read_text(encoding="utf-8")) == HITS
    assert json.loads(path.with_suffix(".error").read_text(encoding="utf-8")) == BUSY


def test_offline_a_cached_error_body_is_a_miss_not_no_hits(tmp_path):
    src(tmp_path, Fetch(HITS))._get(PARAMS)
    (path,) = tmp_path.glob("*.json")
    path.write_text(json.dumps(BUSY), encoding="utf-8")
    assert src(tmp_path, None, offline=True)._get(PARAMS) is None
    assert not path.exists() and path.with_suffix(".error").exists()


def test_no_such_entity_is_a_plain_miss_not_retried_and_counted_apart(tmp_path):
    gone = {"error": {"code": "no-such-entity", "info": "Could not find an entity with the ID \"Q0\"."}}
    f = Fetch(gone, HITS)
    assert src(tmp_path, f)._get({"action": "wbgetentities", "ids": "Q0"}) is None and len(f.urls) == 1
    assert wd.MISSING == {"no-such-entity": 1} and not wd.ERRORS
    assert list(tmp_path.iterdir()) == []
