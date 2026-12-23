"""cubbyllm/worlds/request_fr.py -- the law checks' needs and fixes, said in French (order 0145, step 2).

MoWM's checks word what they need ("what the hook is rated for") and what would fix a build ("a fuse of at least
12.5 A") in English. A French reply says them in French: each of MoWM's phrasings has its pattern here, the
request's own names and the numbers carried over as they are. A thing's name goes in brackets ("la charge
nominale (crochet)") so no article has to guess its gender. A phrasing with no pattern stays as MoWM wrote it:
``said_fr`` never drops or guesses a need.

Wired: WIRED (``request_world.line``, for a French reply).
"""
from __future__ import annotations

import re

__wiring__ = "WIRED"

_N = r"(.+?)"
_FR = [
    (r"what the (.+?) is rated for \(the load it can hold\)", r"la charge que peut porter l'ouvrage (\1)"),
    (r"what the (.+?) is rated for", r"la charge nominale (\1)"),
    (r"the (.+?)'s lift \(thrust\), in newtons", r"la poussée (\1), en newtons"),
    (r"the (.+?)'s power and how long the (.+?) runs", r"la puissance et la durée de fonctionnement (\1)"),
    (r"the (.+?)'s power", r"la puissance (\1)"),
    (r"how long the (.+?) runs", r"la durée de fonctionnement (\1)"),
    (r"how long the lift should take", "le temps que doit prendre la montée"),
    (r"how long it should take", "le temps que cela doit prendre"),
    (r"the battery's stored energy \(in Wh, or its voltage and Ah\)",
     "l'énergie stockée de la batterie (en Wh, ou sa tension et ses Ah)"),
    (r"the fuse's rating, in amperes", "le calibre du fusible, en ampères"),
    (r"the power it protects and the supply's voltage", "la puissance protégée et la tension d'alimentation"),
    (r"what feeds what, and each one's power", "ce qui alimente quoi, et la puissance de chacun"),
    (r"what the battery runs, and its power", "ce que la batterie alimente, et sa puissance"),
    (r"what holds it up, and what it is rated for", "ce qui le soutient, et la charge qu'il peut porter"),
    (r"what holds it up: a support's rating or the lift", "ce qui le soutient : la charge nominale ou la poussée"),
    (r"the mass it must hold", "la masse à porter"),
    (r"the mass of what is heated", "la masse de ce qui est chauffé"),
    (r"the (.+?)'s diameter or cross-section", r"le diamètre ou la section (\1)"),
    (r"the cross-section's two sides", "les deux côtés de la section"),
    (r"the cross-section that bears the load", "la section qui porte la charge"),
    (r"the beam's width and depth, or its diameter", "la largeur et la hauteur de la poutre, ou son diamètre"),
    (r"the beam's length", "la longueur de la poutre"),
    (r"where the load sits \(at a cantilever's end or a beam's centre\)",
     "où se trouve la charge (au bout d'un porte-à-faux ou au milieu d'une poutre)"),
    (r"what the member is made of, and its strength", "le matériau de la pièce, et sa résistance"),
    (r"the (.+?)'s buckling at (.+?) long \(not checked here\)", r"le flambement (\1) à \2 de long (non vérifié ici)"),
    (r"what (.+?) stands for", r"ce que représente « \1 »"),
    (r"a quantity a law can check", "une grandeur qu'une loi peut vérifier"),
    (r"both what goes in and what comes out", "ce qui entre et ce qui sort"),
    (r"what goes in and what comes out in the same terms", "ce qui entre et ce qui sort, dans les mêmes unités"),
    (r"the densities of air and (.+?)", r"les masses volumiques de l'air et de \1"),
    (r"the density of water", "la masse volumique de l'eau"),
    (r"the specific heat of water", "la capacité thermique massique de l'eau"),
    (r"the speed of light", "la vitesse de la lumière"),
    (r"the surface gravity of (.+?)", r"la pesanteur à la surface (\1)"),
    (r"the strength of (.+?)", r"la résistance (\1)"),
    (r"the (.+?) strength of (.+?)", r"la résistance en \1 (\2)"),
    # fixes
    (r"it needs (.+?) N more support or lift \(at least (.+?) N in all\)",
     r"il faut \1 N de soutien ou de poussée en plus (au moins \2 N en tout)"),
    (r"it needs at least (.+?) N of support or lift", r"il faut au moins \1 N de soutien ou de poussée"),
    (r"it needs something to hold it up or lift it", "il faut quelque chose pour le soutenir ou le soulever"),
    (r"at least (.+?) W for that time", r"au moins \1 W pour cette durée"),
    (r"at least (.+?) J to lift it", r"au moins \1 J pour le soulever"),
    (r"a fuse of at least (.+?) A", r"un fusible d'au moins \1 A"),
    (r"a pump rated for at least (.+?)", r"une pompe prévue pour au moins \1"),
    (r"more energy stored, or less time", "plus d'énergie stockée, ou moins de temps"),
    (r"the battery's energy as its voltage times its charge", "l'énergie de la batterie : sa tension fois sa charge"),
    (r"the output can be at most what goes in; it needs a source from outside \(the grid, fuel, the sun, a river\)",
     "ce qui sort ne peut dépasser ce qui entre ; il faut une source extérieure (le réseau, un carburant, le soleil, "
     "une rivière)"),
    (r"the output can be at most what goes in; it needs a power source",
     "ce qui sort ne peut dépasser ce qui entre ; il faut une source d'énergie"),
    (r"the output can be at most (.+?) \(what goes in\)", r"ce qui sort peut valoir au plus \1 (ce qui entre)"),
    (r"an efficiency of at most 100 %", "un rendement d'au plus 100 %"),
    (r"a speed below the speed of light \(v < c\)", "une vitesse inférieure à celle de la lumière (v < c)"),
    (r"a cross-section of at least (.+?) of (.+?)", r"une section d'au moins \1 (\2)"),
    (r"a section modulus of at least (.+?) \(a deeper or wider section\), or a shorter span",
     r"un module de flexion d'au moins \1 (une section plus haute ou plus large), ou une portée plus courte"),
    (r"a (.+?) of at most (.+?), or a (.+?) of at least (.+?)", r"\1 d'au plus \2, ou \3 d'au moins \4"),
    (r"a (.+?) in units of (.+?)", r"\1 dans une unité de type \2"),
]
_COMPILED = [(re.compile(r"^" + p + r"$"), t) for p, t in _FR]


def said_fr(text: str | None) -> str | None:
    """One need or fix, in French by its pattern; unchanged when no pattern fits (never dropped or guessed)."""
    if not text:
        return text
    for rx, t in _COMPILED:
        m = rx.match(text)
        if m:
            return m.expand(t)
    return text
