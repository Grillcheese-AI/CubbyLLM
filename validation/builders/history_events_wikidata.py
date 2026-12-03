"""history_events_wikidata -- order 0094's Wikidata side: for each merged event, the item that matches it and the
date that item gives, fetched at most 4 calls in flight (0092) and cached off-repo so a re-run asks nothing again.

A match is exact: the item's English label or one of its aliases equals a title of the event (parentheses off), and
the item states a date. A title naming the event by its object ("Invention of Paper", "Founding of Rome",
"Publication of 'On the Origin of Species'") is also searched as its object, and then only the property that dates
that act is read: inception for a founding, the time of invention or discovery (else inception) for an invention,
the publication date for a publication, and so on (``ACTS``). A whole-title item gives its point in time, else its
start time, else its inception; its end time is the event's end. An item whose dated statements disagree among
themselves (two preferred years) is not used. Precision: a year or finer is exact; a decade, a century or a
millennium is a range (span 10 / 100 / 1000) the copies may fall in.

Wired: STANDALONE (``build_history_events.py``).
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import pathlib
import re
import threading
import time
import urllib.parse

__wiring__ = "STANDALONE"

API = "https://www.wikidata.org/w/api.php"
IN_FLIGHT = 4                                            # order 0092's limit
WHOLE = ("P580", "P585", "P571")                         # start time, point in time, inception (a range's own start first)
END = ("P582", "P576")                                   # end time, dissolved
ACTS = [  # (a title's prefix or suffix pattern, the properties that date that act on the object's item)
    (r"^(?:the )?(?:founding|foundation|establishment|creation) of (?:the )?(?P<o>.+)$", ("P571",)),
    (r"^(?P<o>.+?) (?:founded|established|created)$", ("P571",)),
    (r"^(?:the )?(?:invention|discovery|development) of (?:the )?(?P<o>.+)$", ("P575", "P571")),
    (r"^(?P<o>.+?) (?:invented|discovered)$", ("P575", "P571")),
    (r"^(?:the )?publication of (?:the )?(?P<o>.+)$", ("P577",)),
    (r"^(?P<o>.+?) published$", ("P577",)),
    (r"^(?:the )?(?:signing|adoption|enactment|promulgation) of (?:the )?(?P<o>.+)$", ("P585", "P571")),
    (r"^(?P<o>.+?) (?:signed|adopted|enacted)$", ("P585", "P571")),
    (r"^(?:the )?launch of (?:the )?(?P<o>.+)$", ("P619", "P585", "P571")),
    (r"^(?P<o>.+?) launch(?:ed)?$", ("P619", "P585", "P571")),
]
SPAN = {11: 0, 10: 0, 9: 0, 8: 10, 7: 100, 6: 1000}
WORKS = re.compile(r"^(?:\S+\s){0,3}?(?:painting|commemorative coin|coin|film|album|song|single|episode|video game|novel|"
                   r"play|sculpture|artwork|photograph|print|television|scholarly article|musical|opera|board game|"
                   r"poem|book|essay|work by|drawing|mural|engraving)\b", re.I)


def clean(title: str) -> str:
    return " ".join(re.sub(r"\([^)]*\)", " ", title or "").replace("’", "'").split())


def fold(s: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", (s or "").lower()).split())


def terms(titles: list[str]) -> list[tuple[str, tuple]]:
    """(search text, properties) for an event's titles: each whole title, then each act's object."""
    out, seen = [], set()
    for t in titles:
        c = clean(t)
        if fold(c) not in seen:
            out.append((c, WHOLE)); seen.add(fold(c))
    for t in titles:
        c = clean(t)
        for pat, props in ACTS:
            m = re.match(pat, c, re.I)
            if m and fold(m.group("o")) not in seen and len(m.group("o")) > 2:
                out.append((m.group("o").strip(" '\""), props)); seen.add(fold(m.group("o")))
    return out


def year_of(snak: dict) -> tuple[int, int] | None:
    v = ((snak.get("datavalue") or {}).get("value")) or {}
    m = re.match(r"([+-])(\d+)-", v.get("time", "") if isinstance(v, dict) else "")
    if not m or v.get("precision", 0) < 6:
        return None
    y = int(m.group(2)) * (-1 if m.group(1) == "-" else 1)
    return y, SPAN.get(v.get("precision"), 0)


def dated(entity: dict, prop: str) -> dict | None:
    """{"year", "span"} for a property's best statements; None when absent or the statements disagree."""
    st = [s for s in (entity.get("claims") or {}).get(prop, []) if s.get("rank") != "deprecated"]
    best = [s for s in st if s.get("rank") == "preferred"] or st
    ys = {y for y in (year_of(s.get("mainsnak") or {}) for s in best) if y}
    if len({y for y, _s in ys}) != 1:
        return None
    y, span = max(ys, key=lambda x: x[1])
    return {"year": y, "span": span, "prop": prop}


class Wikidata:
    """Search and entity reads through `fetch(url) -> bytes`, cached in a JSON file (url -> response)."""

    def __init__(self, fetch, cache: pathlib.Path | None = None) -> None:
        self.fetch, self.cache_path = fetch, cache
        got = json.loads(cache.read_text(encoding="utf-8")) if cache and cache.exists() else {}
        self.cache = {k: v for k, v in got.items() if v}  # a failed call (empty) is asked again
        self.failed = 0
        self.calls, self._lock = 0, threading.Lock()
        self._hits: dict[str, list] = {}                  # search text -> exact item ids (`lookup`)

    def get(self, params: dict) -> dict:
        url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
        if url in self.cache:
            return self.cache[url]
        body, wait = {}, 2.0
        for _attempt in range(7):                        # a 429 or a lagging server: wait (its Retry-After), again
            with self._lock:
                self.calls += 1
            try:
                body = json.loads(self.fetch(url).decode("utf-8"))
                if "error" not in body:
                    break
                body = {}
            except Exception as e:                       # noqa: BLE001 -- retried, then counted as failed
                hdr = getattr(e, "headers", None)
                wait = max(wait, float(hdr.get("Retry-After", 0) or 0)) if hdr else wait
            time.sleep(wait)
            wait = min(wait * 2, 60.0)
        with self._lock:
            if body:
                self.cache[url] = body
            else:
                self.failed += 1
        return body

    def save(self) -> None:
        if self.cache_path:
            self.cache_path.write_text(json.dumps(self.cache), encoding="utf-8")

    def search(self, text: str) -> list[str]:
        r = self.get({"action": "wbsearchentities", "search": text, "language": "en", "type": "item", "limit": 7})
        return [x["id"] for x in r.get("search", []) if fold(x.get("label", "")) == fold(text)
                or fold((x.get("match") or {}).get("text", "")) == fold(text)]

    def entities(self, ids: list[str]) -> dict:
        out = {}
        for i in range(0, len(ids), 50):
            r = self.get({"action": "wbgetentities", "ids": "|".join(ids[i:i + 50]), "languages": "en",
                          "props": "labels|aliases|claims|descriptions"})
            out.update(r.get("entities", {}))
        return out


def match(wd: Wikidata, titles: list[str], ents: dict) -> dict | None:
    """The first exact item with a date for the event's titles, by its English label (an alias names too much: the
    Byzantine Empire is also "Roman Empire"); never a painting, a film or a coin of the event's name, unless the act
    is a publication: {"qid", "label", "term", "start", "starts", "end", "ends", "whole"}. `starts`: every dated
    property the act reads, the first one first (an event item's start time, point in time and inception: a treaty's
    signing and its entry into force are both its dates); `whole`: the item is the event's own, not its object's."""
    for text, props in terms(titles):
        for q in wd._hits.get(text, []):
            e = ents.get(q) or {}
            label = (e.get("labels") or {}).get("en", {}).get("value", "")
            desc = (e.get("descriptions") or {}).get("en", {}).get("value") or ""
            if fold(label) != fold(text) or (WORKS.match(desc) and "P577" not in props):
                continue
            starts = [d for d in (dated(e, p) for p in props) if d]
            if not starts:
                continue
            whole = props == WHOLE
            ends = [d for d in (dated(e, p) for p in END) if d] if whole else []
            return {"qid": q, "label": label, "term": text, "start": starts[0], "starts": starts,
                    "end": ends[0] if ends else None, "ends": ends, "whole": whole, "description": desc}
    return None


def lookup(wd: Wikidata, events: list[list[str]], log=print) -> list[dict | None]:
    """For each event's titles, its match (or None): the searches and the reads, 4 in flight."""
    texts = sorted({t for titles in events for t, _p in terms(titles)})
    with cf.ThreadPoolExecutor(IN_FLIGHT) as ex:
        hits = dict(zip(texts, ex.map(wd.search, texts)))
    wd._hits = hits
    log(f"  wikidata: {len(texts)} searches, {sum(bool(h) for h in hits.values())} with an exact item")
    ids = sorted({q for h in hits.values() for q in h})
    chunks = [ids[i:i + 50] for i in range(0, len(ids), 50)]
    ents: dict = {}
    with cf.ThreadPoolExecutor(IN_FLIGHT) as ex:
        for got in ex.map(wd.entities, chunks):
            ents.update(got)
    wd.save()
    return [match(wd, titles, ents) for titles in events]
