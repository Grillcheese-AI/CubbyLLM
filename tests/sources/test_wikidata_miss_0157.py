"""Order 0157: the live source says why a call came back empty -- a failed call, an error body, no connection
(offline), an ask's budget spent -- and says nothing (``miss`` None) when it was read, the API's own "no such entity"
included; a time value is said as before the rendering moved to ``wikidata_times.time_obj``."""
from __future__ import annotations

import json

import pytest

from cubbyllm.sources import wikidata as W
from cubbyllm.sources.wikidata_times import time_obj


def source(fetch, **kw):
    return W.WikidataSource(cache_dir=None, sleep_s=0, fetch=fetch, **kw)


def body(obj):
    return lambda url: json.dumps(obj).encode()


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    monkeypatch.setattr(W, "RETRY_S", 0)


def test_a_read_says_nothing():
    s = source(body({"entities": {"Q1": {"claims": {"P31": []}}}}))
    assert s._claims("Q1") == {"P31": []} and s.miss is None


def test_a_failed_call_and_an_error_body_say_so():
    def down(url):
        raise OSError("no route")
    s = source(down)
    assert s._claims("Q1") == {} and s.miss == "failed"
    s = source(body({"error": {"code": "cirrussearch-too-busy-error"}}))
    assert s._claims("Q1") == {} and s.miss == "error_body"


def test_no_such_entity_is_the_apis_answer_not_a_failure():
    s = source(body({"error": {"code": "no-such-entity"}}))
    assert s._claims("Q1") == {} and s.miss is None


def test_offline_says_so_and_a_later_read_clears_it():
    s = source(body({"entities": {"Q1": {"claims": {}}}}), offline=True)
    assert s._claims("Q1") == {} and s.miss == "offline"
    s.offline = False
    s._claims("Q1")
    assert s.miss is None


@pytest.mark.parametrize("ts,prec,said", [("+1895-06-12T00:00:00Z", 11, "1895-06-12"), ("+1895-00-00T00:00:00Z", 9, "1895"),
                                          ("-2560-00-00T00:00:00Z", 9, "2560 BC"), ("-0086-09-19T00:00:00Z", 11, "86 BC"),
                                          ("-0000-01-01T00:00:00Z", 11, "0 BC")])
def test_a_time_is_said_as_before(ts, prec, said):
    assert time_obj(ts, prec) == said
