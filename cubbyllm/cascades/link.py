"""cubbyllm/cascades/link.py -- a link (order 0134, step 1): "an event like A is followed by an event like B within L
days and within D km".

- ``Pattern``: the kinds (any of them, at any level: ``cameo:14`` matches 141, 145 and 1451), and optionally an actor
  (a CAMEO group such as ``GOV``, a country such as ``RUS``, or an actor's code) and a place (a country code, a
  first-level region's code). An empty field matches anything.
- ``Relation``: what B shares with A -- ``same_actors`` (an actor's code in common) and ``same_place`` (``country``,
  ``region`` or ``""``).
- ``Link``: A's pattern, B's pattern, the relation, ``lag`` (L, days: B happens 1 to L days after A; GDELT's days
  cannot order two events of one day), ``km`` (D; None when place does not matter), the direction (``harm`` or
  ``good``) and for whom, where it came from (``seed:nick`` or ``learned``), and what it was learned on: the
  probability, the base rate, the distinct episodes, the lags and distances seen. ``record`` is its score on months it
  never saw (``record.py``); ``acts`` is the gate's answer and nothing else sets it.

``follows(a, b, link)`` is the symbolic check every match ends with, distance and lag included; ``codes`` only
narrows the links a new event is checked against.

Wired: STANDALONE (``seed_rules``, ``mine``, ``record``).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

__wiring__ = "STANDALONE"


@dataclass(frozen=True)
class Pattern:
    kinds: tuple[str, ...]
    actor: str = ""
    place: str = ""

    def text(self) -> str:
        out = "/".join(self.kinds)
        if self.actor:
            out += f" by {self.actor}"
        if self.place:
            out += f" in {self.place}"
        return out


@dataclass(frozen=True)
class Relation:
    same_actors: bool = False
    same_place: str = ""            # "", "country", "region"


@dataclass
class Link:
    id: str
    origin: str                     # "seed:nick" | "learned"
    a: Pattern
    b: Pattern
    rel: Relation = Relation()
    lag: int = 7
    km: float | None = None
    direction: str = "harm"         # "harm" | "good"
    whom: str = ""
    why: str = ""
    p: float | None = None          # learned on: P(B within L and D | A)
    base: float | None = None       # learned on: B's base rate in A's place and season
    episodes: int = 0
    lags: tuple = ()
    dists: tuple = ()
    record: dict = field(default_factory=dict)
    acts: bool = False

    def __post_init__(self):
        if self.direction not in ("harm", "good"):
            raise ValueError(f"direction {self.direction!r}")
        if self.rel.same_place not in ("", "country", "region"):
            raise ValueError(f"same_place {self.rel.same_place!r}")
        if self.lag < 1:
            raise ValueError("a link's lag is at least one day")

    def text(self) -> str:
        where = "anywhere" if self.km is None else f"{self.km:g} km"
        same = [w for w, on in (("same actors", self.rel.same_actors), (f"same {self.rel.same_place}",
                                                                         bool(self.rel.same_place))) if on]
        return (f"{self.a.text()} -> {self.b.text()}{' (' + ', '.join(same) + ')' if same else ''} within "
                f"{self.lag} days, {where} [{self.direction}{', ' + self.whom if self.whom else ''}; {self.origin}]")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Link":
        d = dict(d)
        d["a"], d["b"] = Pattern(tuple(d["a"]["kinds"]), d["a"]["actor"], d["a"]["place"]), \
            Pattern(tuple(d["b"]["kinds"]), d["b"]["actor"], d["b"]["place"])
        d["rel"] = Relation(**d["rel"])
        d["lags"], d["dists"] = tuple(d.get("lags", ())), tuple(d.get("dists", ()))
        return cls(**d)


def kind_matches(levels, pattern: Pattern) -> bool:
    return bool(set(levels) & set(pattern.kinds))


def actor_matches(tokens, pattern: Pattern) -> bool:
    return not pattern.actor or pattern.actor in tokens


def place_matches(country: str, region: str, pattern: Pattern) -> bool:
    return not pattern.place or pattern.place in (country, region)


def matches(ev, pattern: Pattern) -> bool:
    """``ev`` is anything with ``levels``, ``actor_tokens``, ``country`` and ``region`` (a ``frame.Happening``)."""
    return (kind_matches(ev.levels, pattern) and actor_matches(ev.actor_tokens, pattern)
            and place_matches(ev.country, ev.region, pattern))


def related(a, b, rel: Relation) -> bool:
    if rel.same_actors and not (set(a.actor_codes) & set(b.actor_codes)):
        return False
    if rel.same_place == "country" and not (a.country and a.country == b.country):
        return False
    if rel.same_place == "region" and not (a.region and a.region == b.region):
        return False
    return True


def follows(a, b, link: Link, km_between) -> bool:
    """B follows A under the link: B's pattern, 1 <= lag <= L, within D km (when D is set), the relation held."""
    lag = b.day - a.day
    if not (1 <= lag <= link.lag) or not matches(b, link.b) or not related(a, b, link.rel):
        return False
    return link.km is None or km_between(a, b) <= link.km
