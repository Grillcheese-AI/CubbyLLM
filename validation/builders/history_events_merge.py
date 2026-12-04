"""history_events_merge -- order 0094's merge of the history events file: the copies of one event clustered into one
record, its dates decided, its tradition flagged, every decision written as a change-list row.

The source (``historical_facts.jsonl``: id, text, title, year_start, year_end, region, actors, categories, impact)
holds rewrites of one event under one or several titles. Here, with no I/O:

- ``clusters(rows)``: exact titles first (case, punctuation and a leading "the" off), then near titles joined: one
  title's core words (stop words and "begins" / "era" off, a light stem) inside the other's, the start years within
  the age's tolerance, no word that names another phase on one side only ("end", "fall", "first", ...), and the
  actors or the region shared. A Wikidata item two clusters match joins them too (``join_by_item``). ``near_misses``
  lists the pairs that look alike and were not joined, for the reader of the cluster list.
- ``decide(values, wd)``: one year from the copies' years. The event's own Wikidata item decides when no copy falls
  inside one of its dates (a sign error included), and picks among the copies inside them; an object's item only
  breaks a tie. Without an item: the copies agree, else their majority, else their range, flagged ``approx``.
- ``tradition(texts, titles)``: an event a copy dates "according to tradition", calls legendary or mythical, or whose
  historicity is disputed (``DISPUTED``), with the words that flagged it.

``impact`` and ``categories`` are not facts: they are never copied into a record.

Wired: STANDALONE (``build_history_events.py``).
"""
from __future__ import annotations

import collections
import re

__wiring__ = "STANDALONE"

_PUNCT = re.compile(r"[^\w\s]")
STOP = {"the", "of", "a", "an", "in", "by", "to", "and", "s", "at", "on", "for", "from", "into", "under"}
GENERIC = {"begins", "beginning", "begin", "began", "start", "starts", "starting", "started", "outbreak", "onset",
           "era", "age", "period", "takes", "place", "event", "occurs", "legendary", "traditional", "date", "ad", "bc",
           "bce", "ce"}
PHASE = {"end", "ends", "ended", "fall", "falls", "collapse", "death", "dies", "assassination", "abolition",
         "dissolution", "defeat", "surrender", "first", "second", "third", "fourth", "fifth", "last", "final",
         "partition", "reunification", "restoration", "decline", "sack", "siege", "treaty", "crowned", "coronation",
         "birth", "born", "crucifixion", "independence", "declaration", "peak", "completion", "completed",
         "i", "ii", "iii", "dutch", "british", "english", "french", "spanish", "portuguese",
         "complete", "succeed", "intensify"}             # a later phase joined with its start (Cowork, 2026-12-04)
STEM = {"foundation": "found", "founding": "found", "founded": "found", "founds": "found", "invention": "invent",
        "invented": "invent", "invents": "invent", "established": "establish", "establishment": "establish",
        "construction": "construct", "constructed": "construct", "built": "construct", "building": "construct",
        "publication": "publish", "published": "publish", "publishes": "publish", "unified": "unify",
        "unification": "unify", "unifies": "unify", "unites": "unify", "conquest": "conquer", "conquests": "conquer", "conquered": "conquer",
        "discovery": "discover", "discovered": "discover", "discovers": "discover", "voyages": "voyage",
        "pandemic": "plague", "crusades": "crusade", "wars": "war", "revolutions": "revolution",
        "emergence": "rise", "rises": "rise", "development": "develop", "developed": "develop",
        "completes": "complete", "succeeds": "succeed", "intensifies": "intensify", "intensified": "intensify"}
DISPUTED = {"exodus": "the Exodus's historicity is disputed", "trojan war": "the Trojan War's historicity is disputed",
            "xia dynasty": "the Xia dynasty's historicity is disputed"}
_TRAD = re.compile(r"according to (?:tradition|legend)|traditionally (?:dated|founded|held|said|believed|given)|"
                   r"semi-legendary|legendary (?:founding|founder|origin)|historicity", re.I)


def norm_title(t: str) -> str:
    w = _PUNCT.sub(" ", (t or "").lower()).split()
    return " ".join(w[1:] if w[:1] == ["the"] else w)


def core(t: str) -> frozenset:
    return frozenset(STEM.get(w, w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
                     for w in norm_title(t).split() if w not in STOP and w not in GENERIC)


def tolerance(year: int) -> int:
    """How far apart two copies' start years may be and still name one event: wider the older it is."""
    return max(5, round(0.08 * (2000 - year)))


def _actors(rs) -> set:
    return {a.strip().lower() for r in rs for a in (r.get("actors") or []) if a and a.strip()}


def _regions(rs) -> set:
    return {x.strip().lower() for r in rs for x in (r.get("region") or "").split(",") if x.strip()}


def near(a: list[dict], b: list[dict]) -> tuple[bool, str]:
    """Do two exact-title groups name one event? (yes / no, and why)."""
    ca, cb = core(a[0]["title"]), core(b[0]["title"])
    if not ca or not cb or not (ca <= cb or cb <= ca):
        return False, "titles"
    if (ca ^ cb) & PHASE:
        return False, "phase word " + ",".join(sorted((ca ^ cb) & PHASE))
    ya, yb = [r["year_start"] for r in a], [r["year_start"] for r in b]
    if min(abs(x - y) for x in ya for y in yb) > tolerance(min(ya + yb)):
        return False, "years"
    shared = (_actors(a) & _actors(b)) or (_regions(a) & _regions(b)) or not _actors(a) or not _actors(b)
    return (True, "near title") if shared else (False, "neither actors nor region shared")


def clusters(rows: list[dict], join=(), split=()) -> list[dict]:
    """[{"rows": [...], "titles": [...], "why": [...]}], one per event, in the source's order. Complete linkage: two
    clusters join only when every title of one is near every title of the other (a chain through a short title,
    "Roman Empire" between Pax Romana and Trajan's peak, joins nothing). `join` / `split`: title pairs the reader
    of the cluster list decided (normalized titles), applied over the rule."""
    exact: dict[str, list] = collections.OrderedDict()
    for r in rows:
        exact.setdefault(norm_title(r["title"]), []).append(r)
    groups = list(exact.values())
    keys = list(exact)
    joined = {frozenset((norm_title(a), norm_title(b))) for a, b in join}
    apart = {frozenset((norm_title(a), norm_title(b))) for a, b in split}
    ok: dict[tuple, bool] = {}

    def pair(i, j):
        k = (min(i, j), max(i, j))
        if k not in ok:
            ks = frozenset((keys[i], keys[j]))
            ok[k] = False if ks in apart else True if ks in joined else near(groups[i], groups[j])[0]
        return ok[k]
    by_word: dict[str, list] = collections.defaultdict(list)
    for i, g in enumerate(groups):
        for w in core(g[0]["title"]):
            by_word[w].append(i)
    cands = sorted({(len(core(groups[i][0]["title"]) ^ core(groups[j][0]["title"])), i, j)
                    for i in range(len(groups)) for w in core(groups[i][0]["title"]) for j in by_word[w] if j > i})
    cands += sorted((0, *sorted((keys.index(a), keys.index(b)))) for a, b in (tuple(s) for s in joined)
                    if a in exact and b in exact)
    member = list(range(len(groups)))
    of: dict[int, list] = {i: [i] for i in range(len(groups))}
    why: dict[int, list] = collections.defaultdict(list)
    for _d, i, j in cands:
        a, b = member[i], member[j]
        if a == b or not pair(i, j) or not all(pair(x, y) for x in of[a] for y in of[b]):
            continue
        why[a] += [f"{groups[i][0]['title']!r} ~ {groups[j][0]['title']!r}"] + why.pop(b, [])
        for x in of[b]:
            member[x] = a
        of[a] += of.pop(b)
    out = []
    for a in sorted(of, key=lambda k: min(of[k])):
        idx = sorted(of[a])
        out.append({"rows": [r for i in idx for r in groups[i]], "titles": [groups[i][0]["title"] for i in idx],
                    "why": why.get(a, [])})
    return out


def near_misses(cs: list[dict], limit: int = 400) -> list[dict]:
    """Pairs of clusters whose titles share most core words but were not joined, with the reason."""
    out = []
    cores = [core(c["titles"][0]) for c in cs]
    by_word: dict[str, list] = collections.defaultdict(list)
    for i, k in enumerate(cores):
        for w in k:
            by_word[w].append(i)
    for i, k in enumerate(cores):
        for j in sorted({j for w in k for j in by_word[w] if j > i}):
            inter = len(k & cores[j])
            if inter >= 2 and inter / len(k | cores[j]) >= 0.5:
                out.append({"a": cs[i]["titles"][0], "b": cs[j]["titles"][0], "why": near(cs[i]["rows"], cs[j]["rows"])[1]})
    return out[:limit]


def join_by_item(cs: list[dict], found: list[dict | None], split=()) -> tuple[list[dict], list[dict | None]]:
    """Clusters that match one Wikidata item (the event's own, by its label) become one, when their start years are
    within the tolerance: the Great Wall's Qin and Ming phases share an item and stay two. `found`: each cluster's
    Wikidata match (None, or {"qid", "whole", ...}); only a match of the whole title joins; never a pair the reader
    split (Cowork, 2026-12-04: "Haitian Revolution Completes" shares the revolution's item)."""
    apart = {frozenset((norm_title(a), norm_title(b))) for a, b in split}
    first: dict[str, list[int]] = {}
    keep, keep_items = [], []

    def may(c, k) -> bool:
        return not any(frozenset((norm_title(a), norm_title(b))) in apart
                                                     for a in c["titles"] for b in k["titles"])
    for c, m in zip(cs, found):
        q = m["qid"] if m and m.get("whole") else None
        ys = [r["year_start"] for r in c["rows"]]
        into = next((i for i in first.get(q, []) if min(abs(x - y) for x in ys for y in
                     (r["year_start"] for r in keep[i]["rows"])) <= tolerance(min(ys)) and may(c, keep[i])),
                    None) if q else None
        if into is not None:
            k = keep[into]
            k["rows"] += c["rows"]; k["titles"] += c["titles"]
            k["why"] = k["why"] + [f"{c['titles'][0]!r} ~ {k['titles'][0]!r}: one Wikidata item {q}"] + c["why"]
            continue
        if q:
            first.setdefault(q, []).append(len(keep))
        keep.append(c); keep_items.append(m)
    return keep, keep_items


def _among(distinct: list[int], vals: list[int], how_one: str, first: dict | None = None) -> dict:
    """One of several copies' years: the only one; the one inside the item's own date (`first`); the majority -- more
    than half, or two thirds when the years lie further apart than one event's tolerance (the Great Wall's 700 or 220
    BC is a range, not a vote); else the range, flagged approx."""
    if first is not None:
        own = [v for v in distinct if first["year"] - first["span"] <= v <= first["year"] + first["span"]]
        distinct = own if len(own) == 1 else distinct
    if len(distinct) == 1:
        return {"year": distinct[0], "approx": False, "range": None, "how": how_one}
    n = collections.Counter(v for v in vals if v in distinct).most_common()
    total = sum(c for _v, c in n)
    need = 2 / 3 if max(distinct) - min(distinct) > tolerance(min(distinct)) else 1 / 2
    if n[0][1] > need * total:
        return {"year": n[0][0], "approx": False, "range": None, "how": "majority"}
    return {"year": min(distinct), "approx": True, "range": [min(distinct), max(distinct)], "how": "range"}


def decide(values: list[int | None], wd: dict | None = None) -> dict:
    """One year from the copies' years (None: a copy that gives none) and a matching Wikidata item's dates
    (wd = {"dates": [{"year", "span"}, ...], the first the item's own; "whole": the item is the event's}; span 0 for a
    year or finer, 10 / 100 / 1000 for a decade / century / millennium) -> {"year", "approx", "range", "how"}.

    - the event's own item: a copy inside one of its dates agrees (the copies inside it decide among themselves); no
      copy inside any: its first date decides (a sign error, a contradiction), approx when imprecise;
    - an object's item ("Invention of Paper" -> paper): its date may be the thing's, not the event's, so it only
      breaks a tie: copies that agree or a majority are kept, else the copies inside its date;
    - no item: the copies agree, else their majority, else their range, flagged approx.
    how: agree | wikidata | majority | range | none."""
    vals = [v for v in values if v is not None]
    dates = (wd or {}).get("dates") or []
    if not vals:
        d = dates[0] if dates and wd.get("whole") else None
        return {"year": d["year"], "approx": d["span"] > 0, "range": None, "how": "wikidata"} if d else             {"year": None, "approx": False, "range": None, "how": "none"}
    distinct = sorted(set(vals))
    inside = [v for v in distinct if any(d["year"] - d["span"] <= v <= d["year"] + d["span"] for d in dates)]
    if dates and wd.get("whole"):
        if not inside:
            d = dates[0]
            return {"year": d["year"], "approx": d["span"] > 0, "range": None, "how": "wikidata"}
        out = _among(inside, vals, "agree" if len(distinct) == 1 else "wikidata", dates[0])
        loose = all(d["span"] > 0 for d in dates if d["year"] - d["span"] <= out["year"] <= d["year"] + d["span"])
        return {**out, "approx": out["approx"] or (loose and len(distinct) > 1)}
    if len(distinct) > 1 and inside:
        out = _among(distinct, vals, "agree")
        return out if out["how"] == "majority" else _among(inside, vals, "wikidata")
    return _among(distinct, vals, "agree")


def tradition(texts: list[str], titles: list[str]) -> str | None:
    """Why an event is spoken "according to tradition", or None."""
    for t in titles:
        k = norm_title(t)
        for key, why in DISPUTED.items():
            if key in k:
                return why
    for x in list(titles) + list(texts):
        m = _TRAD.search(x or "")
        if m:
            return f"a copy says {m.group(0).lower()!r}"
    return None


def canonical(titles: list[str], rows: list[dict]) -> str:
    """The title most copies use (ties: the shorter), its first spelling."""
    n = collections.Counter(norm_title(r["title"]) for r in rows)
    best = min(n, key=lambda k: (-n[k], len(k), k))
    return next(r["title"] for r in rows if norm_title(r["title"]) == best)


def union(rows: list[dict]) -> tuple[list[str], list[str]]:
    """(regions, actors): the copies' union, in first-seen order, one spelling each."""
    reg, act = {}, {}
    for r in rows:
        for x in (r.get("region") or "").split(","):
            if x.strip():
                reg.setdefault(x.strip().lower(), x.strip())
        for a in r.get("actors") or []:
            if a and a.strip():
                act.setdefault(a.strip().lower(), a.strip())
    return list(reg.values()), list(act.values())
