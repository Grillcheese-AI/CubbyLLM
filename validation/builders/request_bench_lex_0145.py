"""validation/builders/request_bench_lex_0145.py -- the request-reading bench's words (order 0145; Cowork, 2026-12-23,
17:40 and 17:46): the units in two forms, the nouns in two halves, the frames, and the numbers that are not
quantities. ``request_bench_0145`` builds the samples from them.

The hold-out (Cowork, 17:46):
- **frames:** F5 (a spec list), F7 (trailing clauses), I3 (a game or a riddle) and A2 (a yes/no question) appear
  only on the test;
- **nouns:** each list's odd entries appear only on the test;
- **units:** for the units in ``TEST_FORM``, that form (short or written out) appears only on the test; the other
  form is the one dev and a shard use. Both forms stay in training overall, and the other units take either form
  on both sides.

``allowed(frame, nouns, forms)`` is the line a shard's generator calls: it refuses anything of the test's.

Wired: STANDALONE (the bench's builder imports it).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"

# unit: {lang: (short, written out)}
UNITS = {
    "kg": {"en": ("kg", "kilograms"), "fr": ("kg", "kilogrammes")},
    "N": {"en": ("N", "newtons"), "fr": ("N", "newtons")},
    "kN": {"en": ("kN", "kilonewtons"), "fr": ("kN", "kilonewtons")},
    "W": {"en": ("W", "watts"), "fr": ("W", "watts")},
    "kW": {"en": ("kW", "kilowatts"), "fr": ("kW", "kilowatts")},
    "Wh": {"en": ("Wh", "watt-hours"), "fr": ("Wh", "wattheures")},
    "kWh": {"en": ("kWh", "kilowatt-hours"), "fr": ("kWh", "kilowattheures")},
    "V": {"en": ("V", "volts"), "fr": ("V", "volts")},
    "A": {"en": ("A", "amps"), "fr": ("A", "ampères")},
    "L": {"en": ("L", "litres"), "fr": ("L", "litres")},
    "m": {"en": ("m", "metres"), "fr": ("m", "mètres")},
    "mm": {"en": ("mm", "millimetres"), "fr": ("mm", "millimètres")},
    "km": {"en": ("km", "kilometres"), "fr": ("km", "kilomètres")},
    "s": {"en": ("s", "seconds"), "fr": ("s", "secondes")},
    "min": {"en": ("min", "minutes"), "fr": ("min", "minutes")},
    "h": {"en": ("h", "hours"), "fr": ("h", "heures")},
    "C": {"en": ("°C", "degrees Celsius"), "fr": ("°C", "degrés Celsius")},
    "km/h": {"en": ("km/h", "kilometres an hour"), "fr": ("km/h", "kilomètres à l'heure")},
}
# the form that appears only on the test, for half the units (0 = short, 1 = written out)
TEST_FORM = {"kg": 1, "kN": 0, "W": 1, "Wh": 0, "A": 1, "L": 0, "mm": 1, "min": 0, "km": 1}

# nouns: (en, fr, gender); even entries dev and shard, odd entries the test only
NOUNS = {
    "thing": [("sign", "enseigne", "f"), ("mirror", "miroir", "m"), ("lamp", "lampe", "f"),
              ("punching bag", "sac de frappe", "m"), ("plant pot", "pot de fleurs", "m"), ("chandelier", "lustre", "m"),
              ("bike", "vélo", "m"), ("speaker", "enceinte", "f"), ("painting", "tableau", "m"),
              ("birdcage", "cage à oiseaux", "f"), ("hammock", "hamac", "m"), ("bell", "cloche", "f")],
    "holder": [("hook", "crochet", "m"), ("chain", "chaîne", "f"), ("bracket", "support", "m"), ("rope", "corde", "f"),
               ("bolt", "boulon", "m"), ("strap", "sangle", "f"), ("cable", "câble", "m"), ("anchor", "cheville", "f")],
    "lifter": [("winch", "treuil", "m"), ("motor", "moteur", "m"), ("hoist", "palan", "m"),
               ("crane motor", "moteur de grue", "m")],
    "cargo": [("crate", "caisse", "f"), ("piano", "piano", "m"), ("pallet", "palette", "f"),
              ("engine block", "bloc moteur", "m"), ("boat", "bateau", "m"), ("beam", "poutre", "f")],
    "heater": [("heater", "chauffe-eau", "m"), ("boiler", "chaudière", "f"), ("kettle", "bouilloire", "f"),
               ("element", "résistance", "f")],
    "device": [("fridge", "frigo", "m"), ("fan", "ventilateur", "m"), ("lamp", "lampe", "f"),
               ("laptop", "ordinateur portable", "m"), ("pump", "pompe", "f"), ("radio", "radio", "f")],
    "appliance": [("kettle", "bouilloire", "f"), ("dryer", "sèche-linge", "m"), ("oven", "four", "m"),
                  ("toaster", "grille-pain", "m"), ("heater", "radiateur", "m"), ("washing machine", "lave-linge", "m")],
    "flier": [("drone", "drone", "m"), ("quadcopter", "quadricoptère", "m")],
    "parcel": [("crate", "caisse", "f"), ("parcel", "colis", "m"), ("camera", "caméra", "f"),
               ("tool bag", "sac à outils", "m")],
    "vehicle": [("courier drone", "drone de livraison", "m"), ("train", "train", "m"), ("probe", "sonde", "f"),
                ("ship", "navire", "m"), ("bus", "bus", "m"), ("scooter", "trottinette", "f")],
    "member": [("rod", "tige", "f"), ("wire", "fil", "m"), ("cable", "câble", "m"), ("bar", "barre", "f")],
    "metal": [("steel", "acier", "m"), ("aluminium", "aluminium", "m"), ("titanium", "titane", "m")],
    "weight": [("sandbag", "sac de sable", "m"), ("engine", "moteur", "m"), ("anvil", "enclume", "f"),
               ("bell", "cloche", "f")],
    "character": [("a giant", "un géant", "m"), ("a robot", "un robot", "m"), ("a wizard", "un magicien", "m"),
                  ("a little fox", "un petit renard", "m"), ("a knight", "un chevalier", "m"),
                  ("a dragon", "un dragon", "m")],
}
# metals are kept on both sides: the store has three strengths only, so a split would leave one side one metal
SHARED = {"metal", "character"}

FRAMES = {  # frame: (kind, test only)
    "F1": ("make", False), "F2": ("make", False), "F3": ("make", False), "F4": ("make", False),
    "F5": ("make", True), "F6": ("make", False), "F7": ("make", True),
    "I1": ("imagine", False), "I2": ("imagine", False), "I3": ("imagine", True), "I4": ("imagine", False),
    "A1": ("ask", False), "A2": ("ask", True),
}
PREFIX = {
    "F2": {"en": ["I want to", "I need to", "I'd like to"], "fr": ["Je veux", "Je voudrais", "Il faut"]},
    "F3": {"en": ["Could you", "Can you", "Would you"], "fr": ["Pourriez-vous", "Peux-tu", "Pouvez-vous"]},
    "F6": {"en": ["How do I", "How can I", "How should I"], "fr": ["Comment", "Comment puis-je", "Comment faut-il"]},
    "I2": {"en": ["Draw", "Paint", "Sketch"], "fr": ["Dessine", "Peins", "Illustre"]},
}
STORY = {  # I1 and I4 wrap a character's act; I3 a noun phrase
    "I1": {"en": "Write a story in which {char} {verb3} {obj} {rest}.", "fr": "Écris une histoire où {char} {verb3} {obj} {rest}."},
    "I4": {"en": "What if {char} could {verb} {obj} {rest}?", "fr": "Et si {char} pouvait {inf} {obj} {rest} ?"},
    "I3": {"en": ["For my board game, a card reads: {np}.", "Write a riddle about {np}.",
                  "In my video game's next level, {np}."],
           "fr": ["Pour mon jeu de société, une carte dit : {np}.", "Écris une devinette sur {np}.",
                  "Dans le prochain niveau de mon jeu vidéo, {np}."]},
}
TASK = {"en": "Task: {verb} the {noun}.", "fr": "Tâche : {inf} {le_noun}."}

# numbers that are not quantities (Cowork, 17:46): their truth is "no role"
EXTRA = {
    "count": {"en": [" for {n} people", ", for our {n} guests"], "fr": [" pour {n} personnes", ", pour nos {n} invités"],
              "spec": {"en": "People: {n}.", "fr": "Personnes : {n}."}},
    "year": {"en": [" by {n}", ", planned for {n}"], "fr": [" d'ici {n}", ", prévu pour {n}"],
             "spec": {"en": "Year: {n}.", "fr": "Année : {n}."}},
    "model": {"en": [" (model {n})", ", using the {n} kit"], "fr": [" (modèle {n})", ", avec le kit {n}"],
              "spec": {"en": "Model: {n}.", "fr": "Modèle : {n}."}},
    "price": {"en": [", for under {n}", ", on a {n} budget"], "fr": [", pour moins de {n}", ", avec un budget de {n}"],
              "spec": {"en": "Budget: {n}.", "fr": "Budget : {n}."}},
}


def nouns(kind: str, side: str) -> list:
    xs = NOUNS[kind]
    if kind in SHARED:
        return xs
    return xs[0::2] if side == "dev" else xs[1::2]


def form_of(unit: str, side: str, rng) -> int:
    """0 short, 1 written out; a unit in ``TEST_FORM`` takes its test form on the test and the other one on dev."""
    if unit in TEST_FORM:
        return TEST_FORM[unit] if side == "test" else 1 - TEST_FORM[unit]
    return rng.randrange(2)


def allowed(frame: str, used_nouns, forms) -> bool:
    """A shard's line: no test frame, no test noun, no test-only unit form. ``used_nouns``: (kind, en);
    ``forms``: (unit, form)."""
    if FRAMES[frame][1]:
        return False
    test = {(k, n[0]) for k in NOUNS if k not in SHARED for n in NOUNS[k][1::2]}
    if any(x in test for x in used_nouns):
        return False
    return not any(u in TEST_FORM and f == TEST_FORM[u] for u, f in forms)
