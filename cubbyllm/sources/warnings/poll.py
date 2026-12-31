"""cubbyllm/sources/warnings/poll.py -- the warnings' poll, run inside the news collector's (order 0025, step A).

``poll_all(root, archive, now)`` reads each active source through the collector's archive: its robots, read every poll
and obeyed (a refusal is never worked around), its crawl delay, and its fetch, always as ``CubbyLLM/0.1``. A source's
``Visit-time`` (GDACS: 04:00 to 06:45 UT) is obeyed too, and a daily source is read once a UTC day. The collector calls
it only when ``CUBBY_WARNINGS_ARCHIVE`` names a folder (Cowork, 2026-12-31: a key in the pinned worktree's
``paths.local.json``, no second task); absent, nothing of this runs.

Step A's sources (Cowork 2026-12-31 04:02): Environment Canada, Canada's travel advice, the United Kingdom's, USGS,
and GDACS once its terms are read in its window. WHO, the United States and France are not polled.

Wired: WIRED (``cubbyllm.sources.news.archive.Archive.poll_all``).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import time
import urllib.parse

from ..news.source import UA
from ..robots import refuses
from . import eccc, quakes, travel
from .store import Store

__wiring__ = "WIRED"

ECCC = "https://dd.weather.gc.ca/"


def eccc_day(day: str) -> str:
    """A UTC day's alert files: the Datamart keeps 30 days here (``today/`` shows only the current one)."""
    return f"{ECCC}{day}/WXO-DD/alerts/cap/{day}/"

SOURCES = {
    "eccc": {"status": "active", "url": ECCC},
    "canada_travel": {"status": "active", "url": "https://www.international.gc.ca/opendata/data/v2/countries"},
    "uk_fcdo": {"status": "active", "url": "https://www.gov.uk/api/content/foreign-travel-advice"},
    "usgs": {"status": "active",
             "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"},
    "gdacs": {"status": "held", "daily": True, "url": "https://www.gdacs.org/xml/rss.xml",
              "why": "held: its terms are read first, in its visit time"},
}
UK_GAP_S = 0.5                                                # between two country items: GOV.UK asks no delay


def in_window(robots: str | None, now: dt.datetime) -> bool:
    """Whether ``now`` (UT) is inside the robots file's ``Visit-time`` (any hour when it gives none)."""
    m = re.search(r"(?im)^\s*visit-time\s*:\s*(\d{4})\s*-\s*(\d{4})", robots or "")
    if not m:
        return True
    hhmm = now.astimezone(dt.timezone.utc).strftime("%H%M")
    return m.group(1) <= hhmm <= m.group(2)


def _state(root: pathlib.Path) -> dict:
    p = root / "_state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(root: pathlib.Path, st: dict) -> None:
    tmp = root / "_state.json.tmp"
    tmp.write_text(json.dumps(st, sort_keys=True), encoding="utf-8")
    tmp.replace(root / "_state.json")


def _get(arc, url: str) -> bytes | None:
    code, body = arc.polite(url)
    return body if code == 200 else None


def _folder(arc, url: str, row: dict) -> str:
    """A folder's listing; a 404 is a folder not there (a day with no alert yet), any other failure an error."""
    code, body = arc.polite(url)
    if code == 200:
        return body.decode()
    if code != 404:
        row["errors"] = row.get("errors", 0) + 1
    return ""


def _eccc(store: Store, arc, now: dt.datetime, st: dict, row: dict) -> list[dict]:
    """Yesterday's and today's hour folders not yet closed (UTC days); each file fetched once."""
    closed, out = set(st.get("eccc_closed", [])), []
    days = sorted((now - dt.timedelta(days=d)).strftime("%Y%m%d") for d in (0, 1))
    for day in days:
        base = eccc_day(day)
        for off in eccc.folders(_folder(arc, base, row), r"[A-Z]{4}"):
            for hh in eccc.folders(_folder(arc, f"{base}{off}/", row), r"\d\d"):
                key = f"{day}/{off}/{hh}"
                if key in closed:
                    continue
                listing, missed = _get(arc, f"{base}{off}/{hh}/"), row.get("errors", 0)
                if listing is None:
                    row["errors"] = row.get("errors", 0) + 1
                    continue
                for name in eccc.folders(listing.decode(), r"[^\"/?]+\.cap"):
                    if store.has_name("eccc", name):
                        continue
                    body = _get(arc, f"{base}{off}/{hh}/{name}")
                    row["fetched"] += 1
                    if body is None:
                        row["errors"] = row.get("errors", 0) + 1
                        continue
                    try:
                        got = eccc.parse(body)                # parsed before it is kept: a file the poll holds is
                    except Exception:                         # noqa: BLE001 -- never read again, so a bad one stays out
                        row["parse_errors"] = row.get("parse_errors", 0) + 1
                        continue
                    row["raw_kept"] += store.keep_raw("eccc", name, body, now.isoformat(timespec="seconds"))
                    out += got
                end = dt.datetime.strptime(f"{day}{hh}", "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)
                if now - end > dt.timedelta(hours=1, minutes=10) and row.get("errors", 0) == missed:
                    closed.add(key)                            # over, read after it, every file got: done
    st["eccc_closed"] = sorted(k for k in closed if k[:8] in days)
    return out


def _single(name: str, parse, store: Store, arc, now: dt.datetime, row: dict) -> list[dict]:
    body = _get(arc, SOURCES[name]["url"])
    row["fetched"] += 1
    if body is None:
        row["error"] = "not 200"
        return []
    row["raw_kept"] += store.keep_raw(name, f"{now:%H%M}.json", body, now.isoformat(timespec="seconds"))
    return parse(body)


def _uk(store: Store, arc, now: dt.datetime, row: dict, sleep=time.sleep) -> list[dict]:
    """The index, then only the countries whose last update is not the version held."""
    idx = _single("uk_fcdo", travel.uk_index, store, arc, now, row)
    out, cur = [], store.current()
    for slug, updated in sorted(idx.items()) if isinstance(idx, dict) else []:
        held = cur.get(("uk_fcdo", slug))
        if held and held.get("version") == updated:
            continue
        body = _get(arc, f"{SOURCES['uk_fcdo']['url']}/{slug}")
        row["fetched"] += 1
        if body is None:
            row["errors"] = row.get("errors", 0) + 1
            continue
        try:
            s = travel.uk_country(body)
        except Exception:                                     # noqa: BLE001 -- one country's item; the others go on
            row["parse_errors"] = row.get("parse_errors", 0) + 1
            continue
        row["raw_kept"] += store.keep_raw("uk_fcdo", f"{slug}.{now:%H%M}.json", body, now.isoformat(timespec="seconds"))
        row["no_country"] = row.get("no_country", 0) + (not s["area"]["countries"])
        out.append(s)
        sleep(UK_GAP_S)
    return out


def poll_source(name: str, root, arc, now: dt.datetime | None = None, sleep=time.sleep) -> list[dict]:
    now = now or dt.datetime.now(dt.timezone.utc)
    src, feed = SOURCES[name], f"warnings:{name}"
    if src["status"] != "active":
        return [{"feed": feed, "skipped": src.get("why", "held")}]
    root = pathlib.Path(root)
    url = src["url"]
    txt = arc.robots(urllib.parse.urlsplit(url).netloc)
    if txt and refuses(txt, UA, url):
        return [{"feed": feed, "skipped": "refused"}]
    if not in_window(txt, now):
        return [{"feed": feed, "skipped": "outside its visit time"}]
    st = _state(root)
    if src.get("daily") and st.get(f"{name}_day") == now.strftime("%Y-%m-%d"):
        return [{"feed": feed, "skipped": "read today"}]
    store, row = Store(root), {"feed": feed, "fetched": 0, "raw_kept": 0}
    if name == "eccc":
        got = _eccc(store, arc, now, st, row)
    elif name == "uk_fcdo":
        got = _uk(store, arc, now, row, sleep)
    else:
        from importlib import import_module
        parse = {"canada_travel": travel.canada, "usgs": quakes.usgs}.get(name) or import_module(
            f"{__package__}.{name}").parse
        got = _single(name, parse, store, arc, now, row)
    before = store.n_versions
    row["changes"] = len(store.add(got, now.isoformat(timespec="seconds")))
    row["new_versions"] = store.n_versions - before
    if src.get("daily"):
        st[f"{name}_day"] = now.strftime("%Y-%m-%d")
    if not any(k in row for k in ("error", "errors", "parse_errors")):
        st.setdefault("last_poll", {})[name] = now.isoformat(timespec="seconds")   # a whole read: what a reply trusts
    _save(root, st)
    return [{k: row[k] for k in ("feed", "fetched", "raw_kept", "new_versions", "changes")} |
            {k: v for k, v in row.items() if k in ("error", "errors", "parse_errors", "no_country")}]


def poll_all(root, arc, now: dt.datetime | None = None) -> list[dict]:
    """Every source, one row each; one that fails is a row with its error, and the others still run."""
    rows = []
    for name in SOURCES:
        try:
            rows += poll_source(name, root, arc, now)
        except Exception as e:                                # noqa: BLE001 -- the collector's run still counts
            rows.append({"feed": f"warnings:{name}", "error": f"{type(e).__name__}: {str(e)[:100]}"})
    return rows
