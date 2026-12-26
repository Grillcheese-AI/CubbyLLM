"""cubbyllm/worlds/request_kind.py -- which world a request lives in: imagine, make or ask (order 0145).

``CB_REQUEST_KIND=1`` (off by default; off, ``kind_of`` is never called and no turn changes). Nick, 2026-12-22: "I can
draw something that is not part of physics law, but I cannot build something that does not respect a specific law on
earth (gravity)". So a request is read once, by fixed word lists in English and French (written before the order's
test set was read), into one of three kinds:

- **imagine** (draw, paint, a story, a poem, "what if", pretend): it goes to a latent world whose axioms are the
  request's own premises; no law is checked and 0135's premise check does not run (its premises are not claims);
- **make** (build, construct, design, assemble, launch, lift, a plan, a recipe): it goes to the reality world, Earth
  unless the request names another body (``body``), and every law check runs on its numbers;
- **ask** (anything else): today's path, unchanged.

Ties: an imagine word wins over a make word ("draw a bridge", "write a story about building a tower"), except when
the make word comes in a "how do I / how to / comment" frame ("how do I build the castle I drew"). A request that
has neither but names a physical thing with a quantity (a mass, a length, a speed with its unit, a machine, a
bridge) is **make**: the order's rule, "a physical request that is unclear counts as make"; since step 2, a build
whatever its verb ("get a courier to Mars, 54.6 million km, in 2 minutes"), unless it opens as a question ("what",
"how many") or its only quantity is a time.

Wired: STANDALONE until the turn reads it behind its flag (order 0145, step 1).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

__wiring__ = "STANDALONE"

FLAG = "CB_REQUEST_KIND"

IMAGINE = (  # verbs and frames of imagining or depicting (0145, Cowork 18:53: never a noun for a thing)
    # EN
    "draw", "paint", "sketch", "illustrate", "imagine", "imagined", "picture a", "what if", "pretend",
    "make believe", "daydream", "dream up", "describe a world", "fictional",
    # FR
    "dessine", "dessiner", "peins", "peindre", "illustre", "illustrer", "imagine", "imaginer", "imaginons", "et si",
    "fais semblant", "faisons semblant", "fictif", "fictive",
)
# Nouns for a work: an imagine cue only when a verb of making or telling governs them ("write a story", "tell me a
# poem", "fais un dessin") or a possessive frames them ("in my comic"). Alone they may name a thing one can build,
# hang or carry ("hang a 390 kg painting", the bench's dev finding), and then they decide nothing.
WORKS = ("story", "stories", "tale", "poem", "poetry", "fable", "fairy tale", "fantasy", "myth", "legend", "cartoon",
         "comic", "drawing", "painting", "illustration", "picture", "dream",
         "histoire", "conte", "poème", "poésie", "fable", "fantaisie", "rêve", "bande dessinée", "mythe", "légende",
         "dessin", "peinture")
_TELL = (r"(?:write|writes|tell|tells|compose|create|invent|make up|give me|read me|sing|do|make|"
         r"écris|écrire|raconte|raconter|compose|composer|invente|inventer|crée|créer|fais|faire|chante)")
_FRAMED = re.compile(r"(?:\b" + _TELL + r"\b(?:\W+[\w'-]+){0,3}?|\b(?:my|our|your|in a|in the|mon|ma|mes|notre|votre|"
                     r"dans une?|dans la|dans le)\b(?:\W+[\w'-]+){0,2}?)\W+(" +
                     "|".join(re.escape(w) for w in sorted(WORKS, key=len, reverse=True)) + r")\b", re.I)
MAKE = (
    # EN
    "build", "building", "construct", "construction", "make", "assemble", "fabricate", "manufacture", "design",
    "engineer", "weld", "install", "launch", "lift", "hoist", "hold up", "plan for",
    "blueprint", "recipe", "cook", "bake", "machine", "device", "engine", "generator", "bridge", "tower",
    "shelf", "beam", "cantilever", "balloon", "rocket", "ship", "spacecraft", "wheel",
    "motor", "dynamo", "pump", "winch", "crane", "drone", "jetpack", "spaceship", "probe", "capsule",
    # FR
    "construire", "construis", "construisons", "bâtir", "bâtis", "fabriquer", "fabrique", "assembler", "assemble",
    "concevoir", "conçois", "souder", "installer", "lancer", "soulever", "alimenter",
    "plan pour", "recette", "cuisiner", "machine", "appareil", "moteur", "générateur", "pont", "étagère",
    "poutre", "porte-à-faux", "ballon", "fusée", "navire", "vaisseau", "roue",
    "dynamo", "pompe", "treuil", "grue", "drone", "sonde", "capsule",
)
# 0145 (Cowork, 17:16, guard rule 2): a statement that claims one thing drives or powers another is a build to check,
# with or without a number ("a wind turbine on a car's roof that drives it with no fuel"); the guard then checks it,
# or says plainly there was nothing it could check. Written after both spent sets were read (development sets).
DRIVE = (
    # EN
    "drives", "drive it", "powers", "power it", "runs on", "runs without", "runs forever", "keeps running",
    "without fuel", "with no fuel", "no fuel", "without a battery", "with no battery", "without power",
    "with no power", "forever", "perpetual", "on its own power", "free energy",
    # FR
    "fait avancer", "fait tourner", "fait rouler", "fait voler", "alimente", "fonctionne sans", "tourne sans",
    "roule sans", "avance sans", "sans carburant", "sans batterie", "sans énergie", "sans électricité",
    "à l'infini", "pour toujours", "mouvement perpétuel", "énergie gratuite",
)
HOW_TO = ("how do i", "how to", "how can i", "how would i", "how should i", "how do we", "how can we",
          "comment faire", "comment construire", "comment fabriquer", "comment puis-je", "comment je peux",
          "comment peut-on", "comment on")
# A quantity with a physical unit: a number, then a unit word or symbol (the checks read the values; here only
# whether one is there).
_UNIT = (r"(?:kg|g|t|tonnes?|tons?|lb|pounds?|kilos?|grammes?|m|cm|mm|km|metres?|meters?|mètres?|ft|feet|inch(?:es)?|"
         r"m/s|km/h|kph|mph|N|kN|newtons?|J|kJ|joules?|W|kW|MW|watts?|Pa|kPa|MPa|GPa|L|litres?|liters?|"
         r"m²|m2|m³|m3|°C|K|"
         # 0145 step 2 (Cowork, 15:17: "a build is make whatever its verb, if it carries a physical quantity"):
         # time, distance and electrical units the law checks read too
         r"s|sec|seconds?|secondes?|min|minutes?|h|hours?|heures?|days?|jours?|weeks?|semaines?|months?|mois|"
         r"years?|ans?|années?|light-?years?|années?-lumière|km/s|L/min|V|volts?|A|amps?|Ah|mAh|Wh|kWh|MWh|"
         r"psi|ksi|lbf|hp|°F|"
         # 0145 (c) (Cowork, 16:46: a build "taken as ask and never checked" is the failure to close): the units
         # written out in full
         r"kilowatts?|megawatts?|kilojoules?|megajoules?|kilonewtons?|ampères?|amperes?|kilom(?:et(?:re|er)|ètre)s?|"
         r"centim(?:et(?:re|er)|ètre)s?|millim(?:et(?:re|er)|ètre)s?|kilogram(?:me)?s?|grams?)")
# the speed of light, said without a number ("twice the speed of light")
_LIGHT = re.compile(r"\b(?:the speed of light|light ?speed|la vitesse de la lumière)\b", re.I)
_QUANTITY = re.compile(r"\d[\d\s.,]*\s?(?:(?:million|millions|billion|milliards?|thousand|mille)\s?(?:de |d'|d’)?)?\s?" + _UNIT +
                       r"(?![\w])", re.I)
_QUESTION = re.compile(r"^\s*(what|which|who|when|where|why|how (?:many|much|long|far|old)|quel\w*|qui|quand|où|"
                       r"pourquoi|combien)\b", re.I)
_TIME = re.compile(r"(?<![^\d\s])(?:s|sec|seconds?|secondes?|min|minutes?|h|hours?|heures?|days?|jours?|weeks?|semaines?|months?|"
                   r"mois|years?|ans?|années?)$", re.I)
# The bodies a make request may name instead of Earth; their constants come from the store, never from here.
BODIES = {"moon": "Moon", "lune": "Moon", "mars": "Mars", "venus": "Venus", "vénus": "Venus",
          "jupiter": "Jupiter", "mercury": "Mercury", "mercure": "Mercury", "saturn": "Saturn", "saturne": "Saturn",
          "titan": "Titan", "europa": "Europa", "europe (lune)": "Europa", "space": "orbit", "orbit": "orbit",
          "orbite": "orbit", "l'espace": "orbit"}
_BODY_CUE = re.compile(r"\b(?:on|in|at|sur|dans|en)\s+(?:the\s+|la\s+|le\s+|l')?(" +
                       "|".join(re.escape(b) for b in sorted(BODIES, key=len, reverse=True)) + r")\b", re.I)


@dataclass(frozen=True)
class RequestKind:
    kind: str                  # "imagine" | "make" | "ask"
    body: str | None           # for make: "Earth" unless the request names another body
    cues: tuple[str, ...]      # the words that decided it, in order of appearance
    why: str                   # one line: which rule decided


def on() -> bool:
    return os.environ.get(FLAG, "0") == "1"


def _norm(text: str) -> str:
    return " " + re.sub(r"\s+", " ", text.lower().replace("’", "'")).strip() + " "


def _found(t: str, words) -> list[tuple[int, str]]:
    out = []
    for w in words:
        m = re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", t)
        if m:
            out.append((m.start(), w))
    return sorted(out)


def body_of(text: str) -> str:
    m = _BODY_CUE.search(text.lower().replace("’", "'"))
    return BODIES[m.group(1).lower()] if m else "Earth"


def kind_of(text: str) -> RequestKind:
    """The request's kind, its body (make only) and the cues that decided it."""
    t = _norm(text)
    imagine = sorted(_found(t, IMAGINE) + [(m.start(1), m.group(1).lower()) for m in _FRAMED.finditer(t)])
    make, how = _found(t, MAKE), _found(t, HOW_TO)
    if imagine and make and how and how[0][0] < make[0][0]:
        return RequestKind("make", body_of(text), tuple(w for _, w in how + make),
                           "a make word in a how-to frame wins over an imagine word")
    if imagine:
        return RequestKind("imagine", None, tuple(w for _, w in imagine), "an imagine word")
    if make:
        return RequestKind("make", body_of(text), tuple(w for _, w in make), "a make word")
    q = next((m for m in _QUANTITY.finditer(text) if not _TIME.search(m.group(0).strip())), None) or \
        _LIGHT.search(text)
    if q and not _QUESTION.search(text):
        return RequestKind("make", body_of(text), (q.group(0).strip(),),
                           "a physical quantity, no kind word: unclear counts as make")
    drive = _found(t, DRIVE)
    if drive and not _QUESTION.search(text) and "?" not in text:
        return RequestKind("make", body_of(text), tuple(w for _, w in drive),
                           "a claim that something drives or powers something: a build to check")
    return RequestKind("ask", None, (), "neither an imagine nor a make word")
