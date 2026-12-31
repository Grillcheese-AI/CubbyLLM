"""cubbyllm/sources/warnings/eccc.py -- Environment Canada's CAP alerts, one statement an area (order 0025).

The Datamart (``dd.weather.gc.ca/<date>/WXO-DD/alerts/cap/<date>/<office>/<hour>/``, 30 days; ``today/`` shows only the
current one) holds each alert file once, CAP 1.2, with English and French blocks for each set of areas. A statement is one alert at one area: its ``sid`` is the event,
the alert type and the area's location code, so each re-issue of the alert is a new version of the same statement.

- **As issued:** the headline and the area's name by language, never reworded (the Data Services End-use Licence
  v2.1: a warning is reproduced "with no alteration of the content or intent of the alert").
- **The change is the issuer's:** ``Cancel``, or the area's status ``ended``, is ``ended``; ``Alert`` is ``issued``;
  an ``Update`` whose colour differs from its previous colour is ``raised`` or ``lowered``, else ``updated``.
- **Level:** the colour (yellow 1, orange 2, red 3); a statement without one has none.

Wired: WIRED (``poll``).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from .statement import utc

__wiring__ = "WIRED"

CAP = "{urn:oasis:names:tc:emergency:cap:1.2}"
COLOURS = {"yellow": 1, "orange": 2, "red": 3, "jaune": 1, "rouge": 3}   # each language's info names its own colour
EN_COLOUR = {"jaune": "yellow", "rouge": "red"}
EVENT_CODE = "profile:CAP-CP:Event"


def _event_code(info) -> str:
    """The event's code, the same in every language (the ``event`` element is the language's own word)."""
    for ec in info.findall(CAP + "eventCode"):
        if (ec.findtext(CAP + "valueName") or "").startswith(EVENT_CODE):
            return ec.findtext(CAP + "value") or ""
    return ""
LAYER = "layer:EC-MSC-SMC:"


def folders(page: str, pat: str) -> list[str]:
    """The names a Datamart listing links to that match ``pat`` (its sort links left out)."""
    return re.findall(r'href="(' + pat + r')/?"', page)


def _params(info) -> dict[str, str]:
    out = {}
    for p in info.findall(CAP + "parameter"):
        name, val = p.findtext(CAP + "valueName") or "", p.findtext(CAP + "value") or ""
        if name.startswith(LAYER):
            out[name.rsplit(":", 1)[1]] = val
    return out


def _polygons(area) -> list[list[list[float]]]:
    out = []
    for poly in area.findall(CAP + "polygon"):
        pts = [[float(x) for x in pair.split(",")] for pair in (poly.text or "").split()]
        if len(pts) >= 4:
            out.append(pts)
    return out


def _change(msg_type: str, ended: bool, colour: str, previous: str) -> str:
    if msg_type == "Cancel" or ended:
        return "ended"
    if msg_type == "Alert":
        return "issued"
    a, b = COLOURS.get(previous), COLOURS.get(colour)
    if a is not None and b is not None and a != b:
        return "raised" if b > a else "lowered"
    return "updated"


def parse(body: bytes) -> list[dict]:
    """The statements of one CAP file, an area each, with both languages' words joined."""
    root = ET.fromstring(body)
    msg_type, sent = root.findtext(CAP + "msgType") or "", utc(root.findtext(CAP + "sent"))
    by_sid: dict[str, dict] = {}
    for info in root.findall(CAP + "info"):
        lang = (info.findtext(CAP + "language") or "en").split("-")[0]
        p = _params(info)
        status = p.get("Alert_Location_Status", "")
        ended = status == "ended" or info.findtext(CAP + "urgency") == "Past" and status != "active"
        colour, previous = p.get("Colour", ""), p.get("Previous_Colour", "")
        event, kind = _event_code(info) or info.findtext(CAP + "event") or "", p.get("Alert_Type", "")
        for area in info.findall(CAP + "area"):
            codes = [g.findtext(CAP + "value") for g in area.findall(CAP + "geocode")
                     if (g.findtext(CAP + "valueName") or "").endswith(":CLC")]
            sid = f"{event}|{kind}|{','.join(codes) or area.findtext(CAP + 'areaDesc')}"
            s = by_sid.setdefault(sid, {
                "issuer": "eccc", "sid": sid, "kind": "weather_alert", "version": sent, "hazard": event,
                "alert_type": kind, "level": COLOURS.get(colour), "level_name": EN_COLOUR.get(colour, colour) or None, "headline": {},
                "area": {"countries": ["CA"], "names": {}, "codes": codes, "polygons": _polygons(area)},
                "issued": None, "effective": utc(info.findtext(CAP + "effective")),
                "expires": utc(info.findtext(CAP + "expires")), "ended": ended, "url": {},
                "change": _change(msg_type, ended, colour, previous),
                "extra": {"identifier": root.findtext(CAP + "identifier"), "msg_type": msg_type,
                          "previous_colour": EN_COLOUR.get(previous, previous) or None, "event_end": utc(p.get("Event_End_Time"))}})
            s["headline"][lang] = info.findtext(CAP + "headline") or ""
            s["area"]["names"][lang] = area.findtext(CAP + "areaDesc") or ""
            if info.findtext(CAP + "web"):
                s["url"][lang] = info.findtext(CAP + "web")
    return list(by_sid.values())
