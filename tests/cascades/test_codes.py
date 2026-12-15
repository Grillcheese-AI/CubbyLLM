"""Order 0134, step 1: block codes narrow the links a new event is checked against, and never drop a true match."""
import datetime as dt

import numpy as np
import pytest

from cascade_synth import world
from cubbyllm.cascades import codes
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.link import Link, Pattern, matches
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc


def test_binding_adds_coordinates():
    a, d = np.array([100.0, -40.0, 7.0]), np.array([-30.0, 55.0, 2.0])
    s = lambda p: codes.fpe(p, codes.SCALE_KM, codes._PH3)
    assert codes.similarity(codes.unit(codes.bind(s(a), s(d))), s(a + d)) == pytest.approx(1.0, abs=1e-9)
    t = lambda x: codes.time_code(x)
    assert codes.similarity(codes.unit(codes.bind(t(10), t(5))), t(15)) == pytest.approx(1.0, abs=1e-9)


def test_place_similarity_is_a_kernel_of_distance():
    here = codes.place_code(48.0, 2.0)
    sims = [codes.similarity(here, codes.place_code(48.0, 2.0 + dlon)) for dlon in (0, 1, 3.4, 13.5)]   # 0..1000 km
    assert sims[0] == pytest.approx(1.0) and sims[0] > sims[1] > sims[2]
    assert abs(sims[3]) < 0.2


def test_atoms_unbind_exactly():
    r, f = codes.ROLES["kind"], codes.atom("cameo:14")
    assert codes.similarity(codes.unbind(codes.bind(r, f), r), f) == pytest.approx(1.0)


@pytest.fixture(scope="module")
def happenings(tmp_path_factory):
    s = EventStore(tmp_path_factory.mktemp("codes") / "events.sqlite")
    s.add(world(first=dt.date(2024, 1, 1), last=dt.date(2024, 6, 30)))
    return Frame(s.rows(dt.datetime(2025, 1, 1, tzinfo=UTC))).h


PATTERNS = [Pattern(("cameo:14",)), Pattern(("cameo:17",), actor="COP"), Pattern(("cameo:04",), place="XX"),
            Pattern(("cameo:141",), actor="CVL", place="XX01"), Pattern(("cameo:19",)), Pattern(("cameo:17",), actor="GOV"),
            Pattern(("cameo:14",), place="YY")]


def test_codes_never_drop_a_true_match_and_narrow_the_rest(happenings):
    kept = dropped = 0
    for h in happenings:
        code = codes.event_code(h)
        for p in PATTERNS:
            fit, match = codes.fits(code, p), matches(h, p)
            assert fit or not match                              # recall 1: every true match fits
            if not match:
                kept += fit; dropped += not fit
    assert dropped / (kept + dropped) > 0.95


def test_link_index_fires_exactly_the_symbolic_matches(happenings):
    links = [Link(f"l{i}", "learned", p, Pattern(("cameo:17",))) for i, p in enumerate(PATTERNS)]
    idx = codes.LinkIndex(links)
    for h in happenings[:200]:
        assert [l.id for l in idx.fired(h)] == [l.id for l in links if matches(h, l.a)]
