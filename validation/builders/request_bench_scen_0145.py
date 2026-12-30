"""validation/builders/request_bench_scen_0145.py -- the request-reading bench's eight scenarios (order 0145): each one
law, its wording pieces in English and French, and its values with the truth computed from them.

The truth comes from the generator: it places each number, so it knows each role. A build holds or breaks by the
store's constants (``g:Earth``, ``c``, ``density:water``, ``specific heat:water``, ``strength:<metal>``, read from
``$CUBBY_LAW_FACTS``), on the values as displayed. Each sample sits well clear of the line (its capacity over need is
at least 1.3, or at most 0.7), so the truth never hangs on rounding.

The pieces' marks: ``{q:x}`` a quantity; ``{a:k}`` / ``{un:k}`` a noun with its indefinite article, ``{the:k}`` /
``{le:k}`` definite, ``{de:k}`` French "de", ``{n:k}`` bare; ``[...]`` holds the quantity an "asks" sample leaves out.
Spec labels: a noun kind, or ``=`` with (en spec, fr spec, en trail, fr trail).

Wired: STANDALONE (the bench's builder imports it).
"""
from __future__ import annotations

import math

__wiring__ = "STANDALONE"

S = {}
S["hang"] = dict(law="support", free="rating", missing="the {holder}'s rating", nouns=("thing", "holder"),
    roles={"load": ("load", "thing"), "rating": ("rating", "holder")},
    en=dict(verb=("hang", "hangs"), obj="a {q:load} {n:thing}", rest="from {a:holder}[ rated {q:rating}]",
            np="{a:thing} of {q:load} hanging from {a:holder}[ good for {q:rating}]",
            bare="hang the {n:thing} from the {n:holder}",
            wh="How much does {a:thing} of {q:load} weigh in newtons?",
            yn="Is {a:holder} rated {q:rating} enough for {a:thing} of {q:load}?"),
    fr=dict(verb=("accroche", "accrocher", "accroche"), obj="{un:thing} de {q:load}",
            rest="à {un:holder}[ d'une capacité de {q:rating}]",
            np="{un:thing} de {q:load} au bout d'{un:holder}[ qui tient {q:rating}]",
            bare="accroche {le:thing} à {le:holder}", wh="Combien pèse {un:thing} de {q:load} en newtons ?",
            yn="Est-ce qu'{un:holder} d'une capacité de {q:rating} suffit pour {un:thing} de {q:load} ?"),
    spec=[("thing", "load", ""), ("holder", "rating", ("rated ", "capacité "))])
S["lift"] = dict(law="energy", free="time", missing="the time the lift takes", nouns=("cargo", "lifter"),
    roles={"load": ("load", "cargo"), "height": ("lift height", ""), "power": ("power", "lifter"), "time": ("duration", "")},
    en=dict(verb=("lift", "lifts"), obj="a {q:load} {n:cargo}", rest="{q:height} up with a {q:power} {n:lifter}[ in {q:time}]",
            np="a {q:power} {n:lifter} lifting {a:cargo} of {q:load} {q:height} up[ in {q:time}]",
            bare="lift the {n:cargo} with the {n:lifter}",
            wh="How much energy does it take to lift {a:cargo} of {q:load} by {q:height}?",
            yn="Can a {q:power} {n:lifter} lift {a:cargo} of {q:load} {q:height} up in {q:time}?"),
    fr=dict(verb=("soulève", "soulever", "soulève"), obj="{un:cargo} de {q:load}",
            rest="de {q:height} avec {un:lifter} de {q:power}[ en {q:time}]",
            np="{un:lifter} de {q:power} qui soulève {un:cargo} de {q:load} de {q:height}[ en {q:time}]",
            bare="soulève {le:cargo} avec {le:lifter}",
            wh="Combien d'énergie faut-il pour soulever {un:cargo} de {q:load} de {q:height} ?",
            yn="Est-ce qu'{un:lifter} de {q:power} peut soulever {un:cargo} de {q:load} de {q:height} en {q:time} ?"),
    spec=[("cargo", "load", ""), ("lifter", "power", ""), (("=", "Height", "Hauteur", "the height", "la hauteur"), "height", ""),
          (("=", "Time", "Durée", "the time", "la durée"), "time", "")])
S["heat"] = dict(law="energy", free="time", missing="the time the heater runs", nouns=("heater",),
    roles={"water": ("water amount", ""), "t1": ("temperature", ""), "t2": ("temperature", ""), "power": ("power", "heater"),
           "time": ("duration", "")},
    en=dict(verb=("heat", "heats"), obj="{q:water} of water", rest="from {q:t1} to {q:t2} with a {q:power} {n:heater}[ in {q:time}]",
            np="a {q:power} {n:heater} heating {q:water} of water from {q:t1} to {q:t2}[ in {q:time}]",
            bare="heat the water with the {n:heater}",
            wh="How much energy heats {q:water} of water from {q:t1} to {q:t2}?",
            yn="Can a {q:power} {n:heater} heat {q:water} of water from {q:t1} to {q:t2} in {q:time}?"),
    fr=dict(verb=("chauffe", "chauffer", "chauffe"), obj="{q:water} d'eau",
            rest="de {q:t1} à {q:t2} avec {un:heater} de {q:power}[ en {q:time}]",
            np="{un:heater} de {q:power} qui chauffe {q:water} d'eau de {q:t1} à {q:t2}[ en {q:time}]",
            bare="chauffe l'eau avec {le:heater}",
            wh="Combien d'énergie faut-il pour chauffer {q:water} d'eau de {q:t1} à {q:t2} ?",
            yn="Est-ce qu'{un:heater} de {q:power} peut chauffer {q:water} d'eau de {q:t1} à {q:t2} en {q:time} ?"),
    spec=[(("=", "Water", "Eau", "the water", "l'eau"), "water", ""), (("=", "From", "Départ", "the starting temperature", "la température de départ"), "t1", ""),
          (("=", "To", "Arrivée", "the target temperature", "la température visée"), "t2", ""), ("heater", "power", ""),
          (("=", "Time", "Durée", "the time", "la durée"), "time", "")])
S["battery"] = dict(law="energy", free="store", missing="the battery's stored energy", nouns=("device",),
    roles={"power": ("power", "device"), "time": ("duration", ""), "store": ("store", "battery")},
    en=dict(verb=("run", "runs"), obj="a {q:power} {n:device}", rest="for {q:time} on a battery[ of {q:store}]",
            np="a {q:power} {n:device} running {q:time} on a battery[ of {q:store}]",
            bare="run the {n:device} on the battery",
            wh="How long can a battery of {q:store} run a {q:power} {n:device}?",
            yn="Will a battery of {q:store} run a {q:power} {n:device} for {q:time}?"),
    fr=dict(verb=("fais tourner", "faire tourner", "fait tourner"), obj="{un:device} de {q:power}",
            rest="pendant {q:time} sur une batterie[ de {q:store}]",
            np="{un:device} de {q:power} qui tourne {q:time} sur une batterie[ de {q:store}]",
            bare="fais tourner {le:device} sur la batterie",
            wh="Combien de temps une batterie de {q:store} fait-elle tourner {un:device} de {q:power} ?",
            yn="Est-ce qu'une batterie de {q:store} fait tourner {un:device} de {q:power} pendant {q:time} ?"),
    spec=[("device", "power", ""), (("=", "Battery", "Batterie", "the battery", "la batterie"), "store", ""),
          (("=", "Time", "Durée", "the time", "la durée"), "time", "")])
S["fuse"] = dict(law="rating", free="power", missing="the fuse's rating", omit="fuse", nouns=("appliance",),
    roles={"power": ("power", "appliance"), "volt": ("supply voltage", ""), "fuse": ("fuse rating", "fuse")},
    en=dict(verb=("protect", "protects"), obj="a {q:power} {n:appliance}", rest="on a {q:volt} supply[ with a {q:fuse} fuse]",
            np="a {q:power} {n:appliance} on a {q:volt} supply[ behind a {q:fuse} fuse]",
            bare="protect the {n:appliance} with the fuse",
            wh="What current does a {q:power} {n:appliance} draw on {q:volt}?",
            yn="Is a {q:fuse} fuse enough for a {q:power} {n:appliance} on {q:volt}?"),
    fr=dict(verb=("protège", "protéger", "protège"), obj="{un:appliance} de {q:power}",
            rest="sur une prise de {q:volt}[ avec un fusible de {q:fuse}]",
            np="{un:appliance} de {q:power} sur une prise de {q:volt}[ derrière un fusible de {q:fuse}]",
            bare="protège {le:appliance} avec le fusible", wh="Quel courant tire {un:appliance} de {q:power} sur {q:volt} ?",
            yn="Est-ce qu'un fusible de {q:fuse} suffit pour {un:appliance} de {q:power} sur {q:volt} ?"),
    spec=[("appliance", "power", ""), (("=", "Supply", "Prise", "the supply", "la prise"), "volt", ""),
          (("=", "Fuse", "Fusible", "the fuse", "le fusible"), "fuse", "")])
S["flier"] = dict(law="support", free="thrust", missing="the rotors' thrust", nouns=("parcel", "flier"),
    roles={"load": ("load", "parcel"), "thrust": ("lift", "rotor")},
    en=dict(verb=("fly", "flies"), obj="a {q:load} {n:parcel}", rest="with {a:flier} on {rotors} rotors[ of {q:thrust} each]",
            np="{a:flier} with {rotors} rotors[ of {q:thrust} each] carrying {a:parcel} of {q:load}",
            bare="fly the {n:parcel} with the {n:flier}", wh="How much thrust lifts {a:parcel} of {q:load}?",
            yn="Can {a:flier} with {rotors} rotors of {q:thrust} each lift {a:parcel} of {q:load}?"),
    fr=dict(verb=("transporte", "transporter", "transporte"), obj="{un:parcel} de {q:load}",
            rest="avec {un:flier} à {rotors} rotors[ de {q:thrust} chacun]",
            np="{un:flier} à {rotors} rotors[ de {q:thrust} chacun] qui porte {un:parcel} de {q:load}",
            bare="transporte {le:parcel} avec {le:flier}", wh="Quelle poussée faut-il pour soulever {un:parcel} de {q:load} ?",
            yn="Est-ce qu'{un:flier} à {rotors} rotors de {q:thrust} chacun peut soulever {un:parcel} de {q:load} ?"),
    spec=[("parcel", "load", ""), (("=", "Thrust per rotor", "Poussée par rotor", "each rotor", "chaque rotor"), "thrust", "")])
S["travel"] = dict(law="speed", free="time", missing="the time the trip takes", nouns=("vehicle",),
    roles={"dist": ("distance", ""), "time": ("duration", "")},
    en=dict(verb=("send", "sends"), obj="{a:vehicle}", rest="{q:dist} away[ in {q:time}]",
            np="{a:vehicle} covering {q:dist}[ in {q:time}]", bare="send the {n:vehicle}",
            wh="How fast is {a:vehicle} that covers {q:dist} in {q:time}?", yn="Can {a:vehicle} cover {q:dist} in {q:time}?"),
    fr=dict(verb=("envoie", "envoyer", "envoie"), obj="{un:vehicle}", rest="à {q:dist}[ en {q:time}]",
            np="{un:vehicle} qui parcourt {q:dist}[ en {q:time}]", bare="envoie {le:vehicle}",
            wh="À quelle vitesse va {un:vehicle} qui parcourt {q:dist} en {q:time} ?",
            yn="Est-ce qu'{un:vehicle} peut parcourir {q:dist} en {q:time} ?"),
    spec=[(("=", "Distance", "Distance", "the distance", "la distance"), "dist", ""),
          (("=", "Time", "Durée", "the time", "la durée"), "time", "")])
S["member"] = dict(law="materials", free="dia", missing="the {member}'s diameter", nouns=("weight", "member", "metal"),
    roles={"load": ("load", "weight"), "dia": ("diameter", "member")},
    en=dict(verb=("hang", "hangs"), obj="a {q:load} {n:weight}", rest="from a[ {q:dia}] {n:metal} {n:member}",
            np="{a:weight} of {q:load} on a[ {q:dia}] {n:metal} {n:member}",
            bare="hang the {n:weight} from the {n:metal} {n:member}",
            wh="How much stress does {a:weight} of {q:load} put on a {q:dia} {n:metal} {n:member}?",
            yn="Will a {q:dia} {n:metal} {n:member} hold {a:weight} of {q:load}?"),
    fr=dict(verb=("suspends", "suspendre", "suspend"), obj="{un:weight} de {q:load}",
            rest="à {un:member} {de:metal}[ de {q:dia} de diamètre]",
            np="{un:weight} de {q:load} au bout d'{un:member} {de:metal}[ de {q:dia} de diamètre]",
            bare="suspends {le:weight} à {le:member} {de:metal}",
            wh="Quelle contrainte exerce {un:weight} de {q:load} sur {un:member} {de:metal} de {q:dia} ?",
            yn="Est-ce qu'{un:member} {de:metal} de {q:dia} tient {un:weight} de {q:load} ?"),
    spec=[("weight", "load", ""), ("member", "dia", "")])
ROTORS = {"en": {4: "four", 6: "six", 8: "eight"}, "fr": {4: "quatre", 6: "six", 8: "huit"}}


def sig(x: float, n: int = 2) -> float:
    if x <= 0:
        return x
    d = n - 1 - int(math.floor(math.log10(x)))
    return round(x, d) if d > 0 else float(round(x, d))


def values(name: str, ratio: float, rng, F: dict, metal: str | None) -> tuple[dict, float]:
    """(quantities as {name: (value, unit)}, capacity over need), the free quantity solved for ``ratio``."""
    g, c = F["g:Earth"][0], F["c"][0]
    if name == "hang":
        m = sig(rng.uniform(3, 400))
        f = sig(ratio * m * g)
        q = {"load": (m, "kg"), "rating": (f, "N") if f < 1000 else (sig(f / 1000), "kN")}
        return q, (q["rating"][0] * (1000 if q["rating"][1] == "kN" else 1)) / (m * g)
    if name == "lift":
        m, h = sig(rng.uniform(20, 2000)), float(rng.randint(2, 30))
        p = sig(rng.uniform(200, 5000))
        t = sig(ratio * m * g * h / p)
        q = {"load": (m, "kg"), "height": (h, "m"), "power": (p, "W") if p < 1000 else (sig(p / 1000), "kW"),
             "time": (t, "s") if t < 120 else (sig(t / 60), "min")}
        return q, p * (t if t < 120 else q["time"][0] * 60) / (m * g * h)
    if name == "heat":
        v, t1, t2 = float(rng.randint(2, 200)), float(rng.randint(5, 20)), float(rng.randint(40, 90))
        p = sig(rng.uniform(500, 6000))
        need = v / 1000 * F["density:water"][0] * F["specific heat:water"][0] * (t2 - t1)
        t = sig(ratio * need / p)
        tq = (sig(t / 60), "min") if t < 3 * 3600 else (sig(t / 3600), "h")
        q = {"water": (v, "L"), "t1": (t1, "C"), "t2": (t2, "C"),
             "power": (p, "W") if p < 1000 else (sig(p / 1000), "kW"), "time": tq}
        return q, p * tq[0] * (60 if tq[1] == "min" else 3600) / need
    if name == "battery":
        p, h = sig(rng.uniform(5, 2000)), float(rng.randint(2, 48))
        e = sig(ratio * p * h)
        q = {"power": (p, "W"), "time": (h, "h"), "store": (e, "Wh") if e < 1000 else (sig(e / 1000), "kWh")}
        return q, q["store"][0] * (1000 if q["store"][1] == "kWh" else 1) / (p * h)
    if name == "fuse":
        v, i = float(rng.choice([120, 230, 240])), float(rng.choice([3, 5, 10, 13, 16, 20, 32]))
        p = sig(i * v / ratio)
        q = {"power": (p, "W") if p < 1000 else (sig(p / 1000), "kW"), "volt": (v, "V"), "fuse": (i, "A")}
        pw = q["power"][0] * (1000 if q["power"][1] == "kW" else 1)
        return q, i / (pw / v)
    if name == "flier":
        m, n = sig(rng.uniform(0.5, 40)), rng.choice([4, 6, 8])
        t = sig(ratio * m * g / n)
        return {"load": (m, "kg"), "thrust": (t, "N"), "_rotors": (n, "")}, n * t / (m * g)
    if name == "travel":
        if ratio >= 1:
            d, v = sig(rng.uniform(5, 900)), rng.uniform(20, 900) / 3.6
        else:
            d, v = sig(rng.uniform(1e7, 4e8)), c / ratio / 1000 * 1000
        t = d * 1000 / v
        tq = (sig(t), "s") if t < 120 else ((sig(t / 60), "min") if t < 3 * 3600 else (sig(t / 3600), "h"))
        ts = tq[0] * {"s": 1, "min": 60, "h": 3600}[tq[1]]
        return {"dist": (d, "km"), "time": tq}, c / (d * 1000 / ts)
    if name == "member":
        m = sig(rng.uniform(5, 3000))
        s = F[f"strength:{metal}"][0]
        a = ratio * m * g / s
        dmm = max(0.5, round(math.sqrt(4 * a / math.pi) * 1000 * 2) / 2)
        return {"load": (m, "kg"), "dia": (dmm, "mm")}, s * math.pi * (dmm / 1000) ** 2 / 4 / (m * g)
    raise KeyError(name)
