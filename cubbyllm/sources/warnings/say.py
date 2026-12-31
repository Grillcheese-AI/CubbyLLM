"""cubbyllm/sources/warnings/say.py -- the watch list's fixed sentences, in English and in French (order 0025).

No model writes them: each is a template filled from the statement's own fields, with its issuer named (Cowork
2026-12-31: official warnings are the exception to "sources are internal"), its dates in UTC and its official channel.
- An alert's headline is quoted as issued, in its language; a language the issuer did not give is quoted in the one it
  did, never translated (Environment Canada's licence: no alteration of the content or intent).
- Canada's travel advice: its own words, in its two languages. The UK's: its ``alert_status`` codes, each a fixed
  sentence of the code's meaning.
- A quake: its magnitude, USGS's own place text, its time and its distance from the place asked about.
- A change: its date, the issuer and the verb; an alert past its expiry is said in the past.
- ``attribution``: each issuer's licence line, once.

Wired: STANDALONE -- ``reply`` and the tests call it; no production path does yet (as ``watch``).
"""
from __future__ import annotations

from .watch import km

__wiring__ = "STANDALONE"

ISSUER = {"eccc": ("Environment Canada", "Environnement Canada"), "usgs": ("USGS", "USGS"),
          "canada_travel": ("the Government of Canada", "le gouvernement du Canada"),
          "uk_fcdo": ("the UK government (FCDO)", "le gouvernement britannique (FCDO)"), "gdacs": ("GDACS", "GDACS")}
VERB = {"issued": ("issued", "a émis"), "raised": ("raised", "a relevé"), "lowered": ("lowered", "a abaissé"),
        "updated": ("updated", "a mis à jour"), "ended": ("ended", "a mis fin à")}
UK_STATUS = {
    "avoid_all_travel_to_whole_country": ("advises against all travel to the whole country",
                                          "déconseille tout voyage dans l'ensemble du pays"),
    "avoid_all_but_essential_travel_to_whole_country": ("advises against all but essential travel to the whole country",
                                                        "déconseille tout voyage non essentiel dans l'ensemble du pays"),
    "avoid_all_travel_to_parts": ("advises against all travel to parts of the country",
                                  "déconseille tout voyage dans certaines parties du pays"),
    "avoid_all_but_essential_travel_to_parts": ("advises against all but essential travel to parts of the country",
                                                "déconseille tout voyage non essentiel dans certaines parties du pays"),
}
UK_NONE = ("no advice against travel", "aucun avis déconseillant les voyages")
ATTRIBUTION = {
    "eccc": ("Data Source: Environment and Climate Change Canada.",
             "Source des données : Environnement et Changement climatique Canada."),
    "canada_travel": ("Contains information licensed under the Open Government Licence – Canada.",
                      "Contient des informations visées par la Licence du gouvernement ouvert – Canada."),
    "uk_fcdo": ("Contains public sector information licensed under the Open Government Licence v3.0.",) * 2,
    "usgs": ("Earthquake data: U.S. Geological Survey.", "Données sismiques : U.S. Geological Survey."),
}


def _i(lang: str) -> int:
    return 1 if lang == "fr" else 0


def when(iso: str | None) -> str:
    return "" if not iso else f"{iso[:10]} {iso[11:16]}"


def _pick(d: dict | None, lang: str) -> str:
    d = d or {}
    return d.get(lang) or d.get("en") or d.get("fr") or next(iter(d.values()), "")


def _q(text: str, lang: str) -> str:
    return f"« {text} »" if lang == "fr" else f'"{text}"'


def _channel(s: dict, lang: str) -> str:
    return ("Canal officiel : " if lang == "fr" else "Official channel: ") + _pick(s.get("url"), lang)


def _uk(s: dict, lang: str) -> str:
    codes = (s.get("extra") or {}).get("alert_status") or []
    return "; ".join(UK_STATUS[c][_i(lang)] for c in codes if c in UK_STATUS) or UK_NONE[_i(lang)]


def _what(s: dict, lang: str) -> str:
    """The statement itself, as the sentences name it."""
    area = _pick((s.get("area") or {}).get("names"), lang)
    if s["kind"] == "travel_advice":
        words = _uk(s, lang) if s["issuer"] == "uk_fcdo" else _q(_pick(s.get("headline"), lang), lang)
        return (f"ses conseils aux voyageurs pour {area} ({words})" if lang == "fr"
                else f"its travel advice for {area} ({words})")
    return f"{_q(_pick(s.get('headline'), lang), lang)} {'pour' if lang == 'fr' else 'for'} {area}"


def in_effect_line(s: dict, lang: str = "en") -> str:
    fr, area = lang == "fr", _pick((s.get("area") or {}).get("names"), lang)
    if s["issuer"] == "canada_travel":
        regional = (s.get("extra") or {}).get("regional")
        if fr:
            return (f"Conseils aux voyageurs du gouvernement du Canada pour {area} : {_q(_pick(s['headline'], lang), lang)}"
                    f" (publié le {when(s['version'])} UTC)." + (" Des avertissements régionaux s'appliquent aussi."
                                                                 if regional else "") + f" {_channel(s, lang)}")
        return (f"Government of Canada travel advice for {area}: {_q(_pick(s['headline'], lang), lang)} (published "
                f"{when(s['version'])} UTC)." + (" Regional advisories also apply." if regional else "")
                + f" {_channel(s, lang)}")
    if s["issuer"] == "uk_fcdo":
        if fr:
            return (f"Conseils aux voyageurs du gouvernement britannique (FCDO) pour {area} : {_uk(s, lang)} (mis à jour "
                    f"le {when(s['version'])} UTC). {_channel(s, lang)}")
        return (f"UK government (FCDO) travel advice for {area}: {_uk(s, lang)} (updated {when(s['version'])} UTC). "
                f"{_channel(s, lang)}")
    who = ISSUER.get(s["issuer"], (s["issuer"],) * 2)[_i(lang)]
    head = _q(_pick(s.get("headline"), lang), lang)
    if fr:
        until = f"; en vigueur jusqu'au {when(s['expires'])} UTC" if s.get("expires") else ""
        return f"{who} : {head} pour {area}. Émis le {when(s['version'])} UTC{until}. {_channel(s, lang)}"
    until = f"; in effect until {when(s['expires'])} UTC" if s.get("expires") else ""
    return f"{who}: {head} for {area}. Issued {when(s['version'])} UTC{until}. {_channel(s, lang)}"


def quake_line(s: dict, lang: str, place: dict) -> str:
    mag, text = (s.get("extra") or {}).get("magnitude"), _pick((s.get("area") or {}).get("names"), lang)
    d = round(km(s["area"]["point"], place["point"])) if place.get("point") and s["area"].get("point") else None
    if lang == "fr":
        far = f", à {d} km de {place['name']}" if d is not None else ""
        return f"USGS : un séisme de magnitude {mag}, {text}, le {when(s.get('issued'))} UTC{far}. {_channel(s, lang)}"
    far = f", {d} km from {place['name']}" if d is not None else ""
    return f"USGS: a magnitude {mag} earthquake, {text}, at {when(s.get('issued'))} UTC{far}. {_channel(s, lang)}"


def change_line(c: dict, lang: str, place: dict) -> str:
    s = c["statement"]
    if s["kind"] == "earthquake":
        return quake_line(s, lang, place)
    who = ISSUER.get(s["issuer"], (s["issuer"],) * 2)[_i(lang)]
    verb = VERB[c["change"]][_i(lang)]
    if lang == "fr":
        gone = f" Il a expiré le {when(s['expires'])} UTC." if c.get("expired") else ""
        return f"Le {when(c['published'])} UTC, {who} {verb} {_what(s, lang)}.{gone} {_channel(s, lang)}"
    gone = f" It expired at {when(s['expires'])} UTC." if c.get("expired") else ""
    return f"On {when(c['published'])} UTC, {who} {verb} {_what(s, lang)}.{gone} {_channel(s, lang)}"


def attribution(issuers, lang: str = "en") -> list[str]:
    out = []
    for i in dict.fromkeys(issuers):
        if i in ATTRIBUTION and ATTRIBUTION[i][_i(lang)] not in out:
            out.append(ATTRIBUTION[i][_i(lang)])
    return out
