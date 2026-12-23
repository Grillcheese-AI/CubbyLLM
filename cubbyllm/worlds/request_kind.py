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
bridge) is **make**: the order's rule, "a physical request that is unclear counts as make".

Wired: STANDALONE until the turn reads it behind its flag (order 0145, step 1).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

__wiring__ = "STANDALONE"

FLAG = "CB_REQUEST_KIND"

IMAGINE = (
    # EN
    "draw", "drawing", "paint", "painting", "sketch", "illustrate", "illustration", "imagine", "imagined",
    "picture of", "story", "tale", "poem", "poetry", "fable", "fairy tale", "what if", "pretend", "make believe",
    "fantasy", "fictional", "dream", "daydream", "cartoon", "comic", "myth", "legend", "describe a world",
    # FR
    "dessine", "dessiner", "dessin", "peins", "peindre", "peinture", "esquisse", "illustre", "illustrer",
    "imagine", "imaginer", "imaginons", "histoire", "conte", "poème", "poésie", "fable", "et si", "fais semblant",
    "faisons semblant", "fantaisie", "fictif", "fictive", "rêve", "bande dessinée", "mythe", "légende",
)
MAKE = (
    # EN
    "build", "building", "construct", "construction", "make", "assemble", "fabricate", "manufacture", "design",
    "engineer", "weld", "install", "launch", "lift", "hoist", "hold up", "plan for",
    "blueprint", "recipe", "cook", "bake", "machine", "device", "engine", "generator", "bridge", "tower",
    "shelf", "beam", "cantilever", "balloon", "rocket", "ship", "spacecraft", "wheel",
    # FR
    "construire", "construis", "construisons", "bâtir", "bâtis", "fabriquer", "fabrique", "assembler", "assemble",
    "concevoir", "conçois", "souder", "installer", "lancer", "soulever", "alimenter",
    "plan pour", "recette", "cuisiner", "machine", "appareil", "moteur", "générateur", "pont", "étagère",
    "poutre", "porte-à-faux", "ballon", "fusée", "navire", "vaisseau", "roue",
)
HOW_TO = ("how do i", "how to", "how can i", "how would i", "how should i", "how do we", "how can we",
          "comment faire", "comment construire", "comment fabriquer", "comment puis-je", "comment je peux",
          "comment peut-on", "comment on")
# A quantity with a physical unit: a number, then a unit word or symbol (the checks read the values; here only
# whether one is there).
_UNIT = (r"(?:kg|g|t|tonnes?|tons?|lb|pounds?|kilos?|grammes?|m|cm|mm|km|metres?|meters?|mètres?|ft|feet|inch(?:es)?|"
         r"m/s|km/h|kph|mph|N|kN|newtons?|J|kJ|joules?|W|kW|MW|watts?|Pa|kPa|MPa|GPa|L|litres?|liters?|"
         r"m²|m2|m³|m3|°C|K)")
_QUANTITY = re.compile(r"\d[\d\s.,]*\s?" + _UNIT + r"(?![\w])", re.I)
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
    imagine, make, how = _found(t, IMAGINE), _found(t, MAKE), _found(t, HOW_TO)
    if imagine and make and how and how[0][0] < make[0][0]:
        return RequestKind("make", body_of(text), tuple(w for _, w in how + make),
                           "a make word in a how-to frame wins over an imagine word")
    if imagine:
        return RequestKind("imagine", None, tuple(w for _, w in imagine), "an imagine word")
    if make:
        return RequestKind("make", body_of(text), tuple(w for _, w in make), "a make word")
    q = _QUANTITY.search(text)
    if q:
        return RequestKind("make", body_of(text), (q.group(0).strip(),),
                           "a physical quantity, no kind word: unclear counts as make")
    return RequestKind("ask", None, (), "neither an imagine nor a make word")
