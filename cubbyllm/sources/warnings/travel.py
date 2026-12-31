"""cubbyllm/sources/warnings/travel.py -- Canada's and the United Kingdom's travel advice, one statement a country
(order 0025).

- **Canada** (``international.gc.ca/opendata/data/v2/countries``, the Open Government Licence - Canada): its level
  0 to 3 and its own words in English and French, the date it was published or changed, the regional-advisory flag.
  The older index (``data.international.gc.ca``) stopped being regenerated on 2026-12-09, so it is not read.
- **The United Kingdom** (GOV.UK's content API, the Open Government Licence v3.0): the index gives each country's last
  update; a country's own item gives its ``alert_status``, read in this order: none 0, against all but essential
  travel to parts 1, against all travel to parts 2, against all but essential travel to the whole country 3, against
  all travel to the whole country 4. Its change note is kept in ``extra``, as published.

Both are snapshots: the store compares a country's versions, so their first read is a baseline.

Wired: WIRED (``poll``).
"""
from __future__ import annotations

import json

from .statement import utc
from .uk_slugs import SLUGS

__wiring__ = "WIRED"

UK_ORDER = {"avoid_all_but_essential_travel_to_parts": 1, "avoid_all_travel_to_parts": 2,
            "avoid_all_but_essential_travel_to_whole_country": 3, "avoid_all_travel_to_whole_country": 4}


def canada(body: bytes) -> list[dict]:
    out = []
    for iso, c in json.loads(body)["data"].items():
        en, fr = c.get("eng") or {}, c.get("fra") or {}
        out.append({
            "issuer": "canada_travel", "sid": iso, "kind": "travel_advice",
            "version": utc((c.get("date-published") or {}).get("asp")), "level": c.get("advisory-state"),
            "level_name": None, "hazard": None,
            "headline": {k: v for k, v in (("en", en.get("advisory-text")), ("fr", fr.get("advisory-text"))) if v},
            "area": {"countries": [c.get("country-iso") or iso], "names": {"en": en.get("name"), "fr": fr.get("name")}},
            "issued": None, "effective": None, "expires": None, "ended": False,
            "url": {"en": f"https://travel.gc.ca/destinations/{en.get('url-slug')}",
                    "fr": f"https://voyage.gc.ca/destinations/{fr.get('url-slug') or en.get('url-slug')}"},
            "extra": {"regional": bool(c.get("has-regional-advisory")), "warning": bool(c.get("has-advisory-warning")),
                      "update_type": c.get("recent-updates-type")}})
    return out


def uk_index(body: bytes) -> dict[str, str]:
    """Each country's slug and its last public update, from the index."""
    return {c["details"]["country"]["slug"]: utc(c["public_updated_at"])
            for c in json.loads(body)["links"]["children"]}


def uk_country(body: bytes) -> dict:
    d = json.loads(body)
    det = d["details"]
    status = [s for s in det.get("alert_status") or []]
    slug = det["country"]["slug"]
    return {
        "issuer": "uk_fcdo", "sid": slug, "kind": "travel_advice", "version": utc(d.get("public_updated_at")),
        "level": max((UK_ORDER.get(s, 0) for s in status), default=0), "level_name": ",".join(status) or None,
        "hazard": None, "headline": {},
        "area": {"countries": SLUGS.get(slug, "").split(), "names": {"en": det["country"].get("name")}},
        "issued": None, "effective": None, "expires": None, "ended": False,
        "url": {"en": "https://www.gov.uk" + d["base_path"]},
        "extra": {"change_note": det.get("change_description"), "alert_status": status}}
