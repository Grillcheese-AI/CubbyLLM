"""Order 0134, step 1b: the burst baseline (mining and the record), the 24-month window, the gate per B root with its
bootstrap, and no month reading anything reported after it began."""
import datetime as dt

import pytest

from cascade_synth import burst_world, world
from cubbyllm.cascades import fresh, mine, record
from cubbyllm.cascades.event import day_of
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.link import Link, Pattern, Relation
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc
CUT = dt.datetime(2025, 1, 1, tzinfo=UTC)
END = dt.datetime(2026, 2, 1, tzinfo=UTC)
LAST_DAY = day_of(dt.date(2025, 12, 31))
PLANTED = Link("planted", "learned", Pattern(("cameo:14",), place="XX"), Pattern(("cameo:17",)),
               Relation(same_place="country"), lag=7, km=50.0)
NULL = Link("null", "learned", Pattern(("cameo:14",), place="XX"), Pattern(("cameo:04",)),
            Relation(same_place="country"), lag=7, km=50.0)


def _store(tmp_path_factory, name, events):
    s = EventStore(tmp_path_factory.mktemp(name) / "events.sqlite")
    s.add(events)
    return s


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    return _store(tmp_path_factory, "fresh", world())


@pytest.fixture(scope="module")
def bursty(tmp_path_factory):
    return _store(tmp_path_factory, "bursty", burst_world())


@pytest.fixture(scope="module")
def frame(store):
    return Frame(store.rows(END, mine.MIN_SOURCES))


@pytest.fixture(scope="module")
def span():
    return record.months("2025-01", "2025-12")


def test_the_window_is_24_months():
    m = record.months("2026-03", "2026-03")[0]
    t, d = fresh.since(m)
    assert dt.datetime.fromtimestamp(t, UTC) == dt.datetime(2024, 3, 1, tzinfo=UTC)
    assert d == day_of(dt.date(2024, 3, 1))
    assert fresh.since(record.months("2026-01", "2026-01")[0])[1] == day_of(dt.date(2024, 1, 1))


def test_window_off_is_step_1(frame, span):
    """``since`` from before the data reads what step 1 reads; a window reads less, and only inside it."""
    m = span[6]
    assert record.history(frame, PLANTED, m.t0, m.d0) == record.history(frame, PLANTED, m.t0, m.d0, since=(0, -10**6))
    k, n, kc, nc = record.history(frame, PLANTED, m.t0, m.d0, since=fresh.since(m))
    k0, n0, kc0, nc0 = record.history(frame, PLANTED, m.t0, m.d0)
    assert 0 < n <= n0 and nc < nc0


def test_mining_past_the_burst_baseline_keeps_a_real_cascade(store):
    links = mine.learn(store, CUT, burst=True)
    assert {(l.a.kinds, l.b.kinds) for l in links} == {(("cameo:14",), ("cameo:17",))}
    l = links[0]
    assert l.p - l.record["p_any"] >= mine.MIN_GAP and l.record["z_any"] >= mine.Z_MIN


def test_mining_past_the_burst_baseline_drops_a_burst(bursty):
    """Where everything is followed by B, step 1's rule learns A -> B; step 1b's keeps nothing."""
    plain = mine.learn(bursty, CUT)
    assert (("cameo:14",), ("cameo:17",)) in {(l.a.kinds, l.b.kinds) for l in plain}
    assert mine.learn(bursty, CUT, burst=True) == []


def test_the_burst_baseline_is_scored_and_a_burst_does_not_act(bursty):
    f = Frame(bursty.rows(END, mine.MIN_SOURCES))
    r = fresh.score(f, PLANTED, record.months("2025-01", "2025-12"), LAST_DAY)
    assert r["n"] >= record.GATE_FIRINGS and r["skill"] > record.GATE_SKILL    # it beats B's own base rate
    assert r["skill_burst"] < record.GATE_SKILL and not r["acts"]               # and not the burst


def test_planted_cascade_passes_its_root_and_null_does_not(frame, span):
    recs = {l.id: fresh.score(frame, l, span, LAST_DAY) for l in (PLANTED, NULL)}
    assert recs["planted"]["acts"] and not recs["null"]["acts"]
    g = fresh.gate([PLANTED, NULL], recs, boot=200)
    assert g["passing"] == ["cameo:17"]
    s = g["per_root"]["cameo:17"]
    assert s["lo95_skill"] > 0 and s["lo95_skill_burst"] > 0 and s["verdict"] == "pass"
    assert g["per_root"]["cameo:04"]["verdict"] != "pass"
    assert set(g["per_quad"]) == {"verbal cooperation", "material conflict"}
    fresh.apply([PLANTED, NULL], recs, g["passing"])
    assert PLANTED.acts and not NULL.acts and PLANTED.record["acts_alone"]


def test_no_month_looks_ahead(store, frame, span):
    """A month's forecast, base rate and burst baseline from the whole store equal those from the store cut at the
    month's first instant."""
    for m in (span[0], span[5], span[-1]):
        cut = Frame(store.rows(dt.datetime.fromtimestamp(m.t0, UTC), mine.MIN_SOURCES))
        firing = [frame.h[i] for i in frame.of(PLANTED.a) if m.t0 <= frame.h[i].reported < m.t1]
        assert firing
        w = fresh.since(m)
        for a in firing[:5]:
            for link in (PLANTED, NULL):
                assert record.forecast(frame, link, a, m, since=w) == record.forecast(cut, link, a, m, since=w)
                assert fresh.burst(frame, link, a.country, m, w) == fresh.burst(cut, link, a.country, m, w)


def test_a_root_passes_only_with_its_interval_above_zero():
    """The same skill (0.21) on 20 firings is chance (its interval reaches below 0); on 200 it passes."""
    few = [("2026-01", .9, .5, .5, 1)] * 9 + [("2026-01", .9, .5, .5, 0)] * 2 + [("2026-01", .5, .5, .5, 0)] * 9
    for fires, verdict in ((few, "neither"), (few * 10, "pass")):
        s, lo = fresh.summary(fires), fresh.interval(fires)
        assert s["skill"] > 0.2 and fresh.root_verdict(s, lo) == verdict
        assert (min(lo) > 0) == (verdict == "pass")
    assert fresh.interval(few) == fresh.interval(few)               # seed 0: the same interval every time
    beats_one = [("2026-01", 0.7, 0.2, 0.7, 1)] * 15 + [("2026-01", 0.3, 0.2, 0.3, 0)] * 15
    s = fresh.summary(beats_one)
    assert s["skill"] > 0.05 and s["skill_burst"] == 0.0 and not s["acts"]
    assert fresh.root_verdict(s, fresh.interval(beats_one, 200)).startswith("kill")


def test_a_root_with_few_hits_fails_now_that_every_resample_counts():
    """Two hits in 200 firings: about one resample in seven has no hit, and its skill (below 0) now counts, so the
    interval's lower end falls below 0 and the root fails where, those resamples left out, it passed (Cowork,
    2026-12-14, 23:58)."""
    import numpy as np
    fires = [("2026-01", .9, .01, .01, 1)] * 2 + [("2026-01", .02, .01, .01, 0)] * 198
    s, lo = fresh.summary(fires), fresh.interval(fires)
    assert s["skill"] > 0.9 and s["skill_burst"] > 0.9
    assert lo[0] < 0 and lo[1] < 0 and fresh.root_verdict(s, lo) == "neither"
    p, b, o = (np.array([f[i] for f in fires]) for i in (1, 2, 4))        # the old rule, by hand: no-hit ones left out
    ix = np.random.default_rng(fresh.SEED).integers(0, len(fires), size=(fresh.BOOT, len(fires)))
    keep = o[ix].any(1)
    old = 1 - ((p[ix] - o[ix]) ** 2).mean(1)[keep] / ((b[ix] - o[ix]) ** 2).mean(1)[keep]
    assert 0.8 < keep.mean() < 0.95 and np.percentile(old, 2.5) > 0


def test_said_counts_right_wrong_and_refused_per_root():
    a, b = Link.from_dict(PLANTED.to_dict()), Link.from_dict(NULL.to_dict())
    a.acts, b.acts = True, False
    recs = {a.id: {"firings": [("2026-01", .6, .1, .1, 1)] * 3 + [("2026-01", .6, .1, .1, 0)] * 2},
            b.id: {"firings": [("2026-01", .2, .1, .1, 0)] * 4}}
    out = fresh.said([a, b], recs, ["cameo:17"])
    assert out["cameo:17"] == {"right": 3, "wrong": 2, "refused": 0, "root_right": 3, "root_wrong": 2,
                               "p_mean_said": pytest.approx(.6)}
    assert out["cameo:04"] == {"right": 0, "wrong": 0, "refused": 4, "root_right": 0, "root_wrong": 0,
                               "p_mean_said": None}


def test_quadclass_of_a_root():
    assert [fresh.quad(f"cameo:{r:02d}") for r in (1, 4, 5, 8, 9, 13, 14, 20)] == \
        ["verbal cooperation"] * 2 + ["material cooperation"] * 2 + ["verbal conflict"] * 2 + ["material conflict"] * 2
