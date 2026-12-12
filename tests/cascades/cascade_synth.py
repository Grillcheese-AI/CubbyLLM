"""A synthetic world for order 0134's tests: dated events with one planted cascade and one kind that follows nothing.

Country X (FIPS "XX", region "XX01") holds protests (CAMEO 14) at random places in a 20-degree box; each protest is
followed by an arrest (CAMEO 17) 1-3 days later within ~30 km with probability ``P_FOLLOW``; arrests and consultations
(CAMEO 04) also happen at random at ``BASE_PER_DAY`` a day each. Every event is reported the next day at 00:15 UTC,
except ``late`` ones (reported 40 days after they happened), which exercise the no-look-ahead rule.
"""
from __future__ import annotations

import datetime as dt

import numpy as np

from cubbyllm.cascades.event import Actor, Event, Kind, Place, When

P_FOLLOW = 0.6
BASE_PER_DAY = 0.04
A_PER_DAY = 0.25


def ev(i, code, day: dt.date, lat, lon, reported: dt.datetime, country="XX", region="XX01", actors=("CVL",),
       n_sources=2, host="a.example"):
    return Event(id=f"syn:{i:06d}", kind=Kind("cameo", code, code, code[:2]),
                 when=When(start=day.isoformat(), tz="unknown", precision="day"), reported=reported.isoformat(),
                 place=Place(precision="city", lat=lat, lon=lon, country=country, region=region, name=f"P{i}, X"),
                 actors=tuple(Actor(code=f"XXX{g}", country="XXX", group=g) for g in actors),
                 sources=(host,), n_sources=n_sources, provenance={"feed": "synthetic"})


def world(first=dt.date(2019, 1, 1), last=dt.date(2025, 12, 31), seed=0, late_share=0.05):
    rng = np.random.default_rng(seed)
    out, i = [], 0
    d = first
    while d <= last:
        rep = dt.datetime(d.year, d.month, d.day, 0, 15, tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
        for _ in range(rng.poisson(A_PER_DAY)):
            lat, lon = 10 + 20 * rng.random(), 20 + 20 * rng.random()
            r = rep + dt.timedelta(days=39) if rng.random() < late_share else rep
            out.append(ev(i, "141", d, lat, lon, r, host=f"h{i % 3}.example")); i += 1
            if rng.random() < P_FOLLOW:
                lag = int(rng.integers(1, 4))
                bd = d + dt.timedelta(days=lag)
                out.append(ev(i, "173", bd, lat + 0.1 * rng.standard_normal(), lon + 0.1 * rng.standard_normal(),
                              rep + dt.timedelta(days=lag), actors=("COP",), host=f"h{i % 4}.example")); i += 1
        for code in ("173", "040"):
            for _ in range(rng.poisson(BASE_PER_DAY)):
                out.append(ev(i, code, d, 10 + 20 * rng.random(), 20 + 20 * rng.random(), rep,
                              actors=("COP",) if code == "173" else ("GOV",), host=f"h{i % 5}.example")); i += 1
        d += dt.timedelta(days=1)
    return out
