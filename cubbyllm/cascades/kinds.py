"""cubbyllm/cascades/kinds.py -- an event's kind (order 0134, step 1): CAMEO's names and codes, the actors' groups, and
the web reader's kind.

- ``ROOTS`` / ``BASES``: CAMEO's 20 root kinds and the base kinds a rule is likely to name, by their CAMEO names
  ("protest", "fight", "sign formal agreement"); ``kind_of(text)`` reads a name or ``cameo 145`` as ``cameo:<code>``,
  and raises on anything else: a misspelt kind is an error, never a guess.
- ``GROUPS``: CAMEO's actor types by name ("government" -> GOV).
- ``web_kind(sentence)``: 0093's read keeps claims (names, numbers, dates) but gives them no kind, so a page's sentence
  gets one here from a fixed list of words in English and French, the gravest kind first ("clashes" -> fight, 19;
  "protesters" -> protest, 14). A sentence with none of the words has no kind, and is no event. Word lists, no model.

Wired: STANDALONE (``read_web``, ``seed_rules``).
"""
from __future__ import annotations

import re

from .places import fold

__wiring__ = "STANDALONE"

ROOTS = {
    "01": "make public statement", "02": "appeal", "03": "express intent to cooperate", "04": "consult",
    "05": "engage in diplomatic cooperation", "06": "engage in material cooperation", "07": "provide aid",
    "08": "yield", "09": "investigate", "10": "demand", "11": "disapprove", "12": "reject", "13": "threaten",
    "14": "protest", "15": "exhibit force posture", "16": "reduce relations", "17": "coerce", "18": "assault",
    "19": "fight", "20": "use unconventional mass violence",
}
BASES = {
    "036": "express intent to meet or negotiate", "042": "make a visit", "043": "host a visit",
    "057": "sign formal agreement", "073": "provide humanitarian aid", "0233": "appeal for humanitarian aid",
    "087": "de-escalate military engagement", "0871": "declare truce, ceasefire", "112": "accuse",
    "138": "threaten with military force", "141": "demonstrate or rally", "143": "conduct strike or boycott",
    "145": "protest violently, riot", "152": "increase military alert status", "154": "mobilize armed forces",
    "163": "impose embargo, boycott, or sanctions", "172": "impose administrative sanctions",
    "173": "arrest, detain", "175": "use tactics of violent repression", "180": "use unconventional violence",
    "181": "abduct, hijack, take hostage", "183": "conduct suicide, car, or other non-military bombing",
    "186": "assassinate", "190": "use conventional military force", "193": "fight with small arms and light weapons",
    "194": "fight with artillery and tanks", "195": "employ aerial weapons", "201": "engage in mass expulsion",
    "202": "engage in mass killings",
}
ALIASES = {"mass violence": "20", "riot": "145", "ceasefire": "0871", "truce": "0871", "arrest": "173",
           "sanctions": "163", "aid": "07", "humanitarian aid": "073", "airstrike": "195", "bombing": "183",
           "strike": "143", "demonstration": "141", "assassination": "186", "mass killing": "202"}
_BY_NAME = {fold(n): c for c, n in {**ROOTS, **BASES}.items()} | {fold(n): c for n, c in ALIASES.items()}

GROUPS = {"government": "GOV", "military": "MIL", "rebels": "REB", "police": "COP", "civilians": "CVL",
          "opposition": "OPP", "business": "BUS", "media": "MED", "refugees": "REF", "insurgents": "INS",
          "separatists": "SEP", "judiciary": "JUD", "legislature": "LEG", "labor": "LAB", "labour": "LAB",
          "criminals": "CRM", "intergovernmental": "IGO", "ngo": "NGO", "health": "HLH", "education": "EDU",
          "unaligned armed forces": "UAF", "intelligence": "SPY"}


def kind_of(text: str) -> str:
    """``cameo:<code>`` for a CAMEO name, an alias, or ``cameo 145``; ValueError otherwise."""
    t = fold(text)
    m = re.fullmatch(r"cameo\s*:?\s*(\d{2,4})", t)
    if m:
        return f"cameo:{m.group(1)}"
    if t in _BY_NAME:
        return f"cameo:{_BY_NAME[t]}"
    raise ValueError(f"unknown kind {text!r} (a CAMEO name, an alias, or 'cameo <code>')")


def group_of(text: str) -> str:
    t = fold(text)
    if t in GROUPS:
        return GROUPS[t]
    raise ValueError(f"unknown actor group {text!r}")


def parents(code: str) -> tuple[str, ...]:
    """A CAMEO code and its parents: ``1451`` -> (``1451``, ``145``, ``14``)."""
    out = [code]
    if len(code) == 4:
        out.append(code[:3])
    if len(code) >= 3:
        out.append(code[:2])
    return tuple(dict.fromkeys(out))


# The web reader's words, gravest kind first (the first kind whose words a sentence holds is its kind).
WEB_WORDS = [
    ("20", "massacre massacred massacres genocide ethnic-cleansing génocide"),
    ("19", "clash clashes clashed fighting battle battles shelling shelled airstrike airstrikes air-strike "
           "air-strikes gunfight firefight combats affrontements affrontement bombardement bombardements frappe frappes"),
    ("18", "attack attacked attacks bombing bombings bomber assassinated assassination kidnapped abducted hostage "
           "hostages attentat attentats attaque attaques enlèvement enlevé assassiné"),
    ("17", "arrested arrests detained crackdown curfew martial-law arrêté arrêtés arrestation arrestations "
           "interpellé interpellés couvre-feu répression"),
    ("16", "sanctions embargo expelled severed recalled boycott"),
    ("15", "mobilized mobilised mobilization troops deployed deployment manoeuvres maneuvers mobilisation déploiement"),
    ("14", "protest protests protesters protestors demonstration demonstrations demonstrators rally rallies riot "
           "riots strike strikes manifestation manifestations manifestants grève grèves émeute émeutes"),
    ("13", "threatened threatens threat threats ultimatum menace menaces menacé"),
    ("12", "rejected rejects vetoed refused rejette rejeté"),
    ("11", "condemned condemns criticized criticised accused accuses condamne condamné dénonce accuse"),
    ("10", "demanded demands exige exigé réclame"),
    ("09", "investigation investigating inquiry probe enquête"),
    ("08", "ceasefire cease-fire truce withdrew withdrawal released resigned cessez-le-feu trêve retrait libéré"),
    ("07", "aid relief donated donation aide"),
    ("05", "agreement treaty accord signed accords traité signé"),
    ("04", "talks summit met visited visit sommet pourparlers rencontre visite"),
    ("02", "appealed urged appel appelle"),
]
_WEB = [(code, frozenset(fold(w.replace("-", " ")) for w in words.split())) for code, words in WEB_WORDS]
_TOKEN = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")


def web_kind(sentence: str) -> str | None:
    """The CAMEO root of a sentence by its words, the gravest first; None when it holds none of them."""
    toks = [fold(t.replace("-", " ")) for t in _TOKEN.findall(sentence or "")]
    grams = set(toks) | {f"{a} {b}" for a, b in zip(toks, toks[1:])}
    for code, words in _WEB:
        if grams & words:
            return code
    return None
