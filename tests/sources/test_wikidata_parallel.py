"""Order 0092, step 2 (CB_WD_PARALLEL): the Wikidata source when serving. Pinned: off, the calls go one after another
with the pause, as before; on, the same facts and labels, no pause, a lookup's chunks at most 4 in flight, and the
candidates' claims read in one call and filed under each item's own key (a later read of one item calls nothing);
an item the batch does not return as itself is read alone."""
from __future__ import annotations

import json
import threading
import time
import urllib.parse

from cubbyllm.sources import wikidata_parallel as par
from cubbyllm.sources.wikidata import WikidataSource


def ent(qid, label, claims=None):
    return {"id": qid, "labels": {"en": {"language": "en", "value": label}}, "claims": claims or {}}


def item_claim(pid, qid):
    return {pid: [{"rank": "normal", "mainsnak": {"datatype": "wikibase-item",
                                                  "datavalue": {"type": "wikibase-entityid", "value": {"id": qid}}}}]}


class Fake:
    """A Wikidata stand-in: searches by label, entities by id; counts calls and the most in flight."""

    def __init__(self, ents, redirect=None, delay=0.0):
        self.ents, self.redirect, self.delay = ents, redirect or {}, delay
        self.urls, self.now, self.most, self.lock = [], 0, 0, threading.Lock()

    def __call__(self, url):
        with self.lock:
            self.urls.append(url); self.now += 1; self.most = max(self.most, self.now)
        try:
            time.sleep(self.delay)
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
            if q["action"] == "wbsearchentities":
                hits = [{"id": e["id"], "label": e["labels"]["en"]["value"], "match": {"text": q["search"]}}
                        for e in self.ents.values() if e["labels"]["en"]["value"].lower() == q["search"].lower()]
                return json.dumps({"search": hits}).encode()
            out = {}
            for i in q["ids"].split("|"):
                if i in self.redirect:
                    t = self.ents[self.redirect[i]]
                    out[i if "|" not in q["ids"] else t["id"]] = t
                elif i in self.ents:
                    e = self.ents[i]
                    out[i] = {"id": i, "labels": e["labels"]} if q["props"] == "labels" else e
                else:
                    out[i] = {"id": i, "missing": ""}
            return json.dumps({"entities": out, "success": 1}).encode()
        finally:
            with self.lock:
                self.now -= 1


def world(n_targets=120):
    ents = {f"Q{1000 + i}": ent(f"Q{1000 + i}", f"thing {i}") for i in range(n_targets)}
    claims = {}
    for i, q in enumerate(ents):
        claims.setdefault(f"P{10 + i % 3}", []).extend(item_claim(f"P{10 + i % 3}", q)[f"P{10 + i % 3}"])
    ents["Q1"] = ent("Q1", "Ada", claims)
    for p in ("P10", "P11", "P12"):
        ents[p] = ent(p, f"relation {p}")
    return ents


def source(tmp, fake, sleep_s=0.0):
    return WikidataSource(cache_dir=tmp, sleep_s=sleep_s, fetch=fake)


def test_off_the_calls_go_one_after_another_with_the_pause(monkeypatch, tmp_path):
    monkeypatch.delenv("CB_WD_PARALLEL", raising=False)
    fake = Fake(world(), delay=0.01)
    src = source(tmp_path, fake, sleep_s=0.05)
    t = time.perf_counter()
    labels = src._labels_for([f"Q{1000 + i}" for i in range(120)])
    assert len(labels) == 120 and fake.most == 1 and len(fake.urls) == 3
    assert time.perf_counter() - t >= 3 * 0.05 and par.pause(0.2) == 0.2


def test_on_the_same_facts_no_pause_and_at_most_four_in_flight(monkeypatch, tmp_path):
    monkeypatch.delenv("CB_WD_PARALLEL", raising=False)
    off_fake = Fake(world())
    off = source(tmp_path / "off", off_fake).facts("Ada")
    monkeypatch.setenv("CB_WD_PARALLEL", "1")
    # Known under load (Cowork, 2026-12-23): the overlap count and the wall time are measured, and a busy machine
    # (the full suite beside a card run) has failed them about 1 run in 5. Each gets three tries; a real regression
    # (the pause back, or no overlap) fails all three. The cap and the facts stay checked on every try.
    for attempt in range(3):
        fake = Fake(world(n_targets=320), delay=0.05)  # 7 chunks of labels: more than four at once if unbounded
        src = source(tmp_path / f"on{attempt}", fake, sleep_s=1.0)
        src._labels_for([f"Q{1000 + i}" for i in range(320)])
        assert fake.most <= par.IN_FLIGHT and par.pause(0.2) == 0.0
        fake2 = Fake(world())
        t = time.perf_counter()
        on = source(tmp_path / f"on2_{attempt}", fake2, sleep_s=1.0).facts("Ada")
        took = time.perf_counter() - t
        if fake.most > 1 and took < 1.0:                # overlapped, and the 1 s pause after each call is gone
            break
    assert fake.most > 1 and took < 1.0, (fake.most, took)
    assert [repr(x) for x in on] == [repr(x) for x in off] and len(on) == 120
    assert len(fake2.urls) == len(off_fake.urls)         # the same calls, sent together


def test_the_candidates_claims_in_one_call_filed_under_each_items_key(monkeypatch, tmp_path):
    ents = world(3)
    monkeypatch.setenv("CB_WD_PARALLEL", "1")
    fake = Fake(ents)
    src = source(tmp_path, fake)
    got = par.claims_of(src, ["Q1000", "Q1001", "Q1"])
    assert len(fake.urls) == 1 and "Q1000%7CQ1001%7CQ1" in fake.urls[0]
    n = len(fake.urls)
    assert src._claims("Q1") == ents["Q1"]["claims"] and len(fake.urls) == n      # the cache, under Q1's own key
    monkeypatch.delenv("CB_WD_PARALLEL")
    fake_off = Fake(ents)
    assert par.claims_of(source(tmp_path / "off", fake_off), ["Q1000", "Q1001", "Q1"]) == got
    assert len(fake_off.urls) == 3


def test_an_item_the_batch_returns_as_another_is_read_alone(monkeypatch, tmp_path):
    ents = world(2)
    monkeypatch.setenv("CB_WD_PARALLEL", "1")
    fake = Fake(ents, redirect={"Q9": "Q1"})
    src = source(tmp_path, fake)
    got = par.claims_of(src, ["Q9", "Q1000"])
    assert len(fake.urls) == 2                           # the batch, then Q9 alone
    assert got["Q9"] == ents["Q1"]["claims"] and got["Q1000"] == {}


def test_the_stage_times_take_the_calls_sent_together_as_one_stretch(monkeypatch, tmp_path):
    from cubbyllm.reasoning import stage_times as S
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    monkeypatch.setenv("CB_WD_PARALLEL", "1")
    S._wikidata_class()
    fake = Fake(world(n_targets=150), delay=0.02)
    src = source(tmp_path, fake)
    with S.clock(None) as t:
        src._labels_for([f"Q{1000 + i}" for i in range(150)])
    assert t["wikidata"]["fetched"] == 3 and t["wikidata"]["together"] == 3 and t["wikidata"]["n"] == 1
