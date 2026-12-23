"""validation/probe_0145_seat.py -- order 0145, option (b)'s probe (Cowork, 2026-12-23, 16:46): can the 450M seat, as
the cubby preset mounts it, read a request into its kind and each number's role? 30 requests of my own, in new
wording; nothing is built on the answer.

    <the brain's Python> validation/probe_0145_seat.py <export dir> <adapter dir> [--role talk]

The seat: the preset's base export and its adapter (``Cubby450mTrunk``), the role's own prompt shape
(``emit.talk.talk_prompt``: the adapter was trained on its shapes, so the instruction goes in as the question),
greedy, 96 new tokens, under the card's lock (``card_lock.hold``).

Scoring, fixed here before the run:
- **kind:** right when the first of "imagine", "make", "ask" the answer says is the gold kind;
- **roles:** a request's roles are right when, for each gold number, a sentence of the answer holds that number
  and one of its role's words (``ROLE_WORDS``). A request with no number counts only for kind.
Writes ``validation/logs/0145_seat_probe_<date>.json`` with every answer (the requests are mine, not a set's).

Wired: STANDALONE.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"

ROLE_WORDS = {"load": "load weight mass carries carry hold holds charge poids masse", "rating": "rating rated "
              "capacity limit can hold maximum nominal max", "power": "power watt watts puissance", "time": "time "
              "duration hours minutes seconds durée temps", "distance": "distance length far long km kilometres",
              "speed": "speed fast vitesse", "lift": "lift thrust poussée", "energy": "energy stored capacity "
              "énergie", "voltage": "voltage volts tension", "current": "current amps fuse courant",
              "diameter": "diameter thickness diamètre", "height": "height high lift raise hauteur",
              "volume": "volume litres water eau"}
# (text, kind, [(number as written, role)])
REQUESTS = [
    ("Put up a porch swing for two adults, 160 kg together, on chains rated 3 kN.", "make",
     [("160 kg", "load"), ("3 kN", "rating")]),
    ("I need a pulley rig to haul a 90 kg canoe onto the garage rafters; the rope is good for 1.2 kN.", "make",
     [("90 kg", "load"), ("1.2 kN", "rating")]),
    ("Rig a 400 W motor to raise a 60 kg hatch 2 m in 5 s.", "make",
     [("400 W", "power"), ("60 kg", "load"), ("2 m", "height"), ("5 s", "time")]),
    ("Set up a 1.8 kW element to bring 30 L of bath water from 15 °C to 40 °C in half an hour.", "make",
     [("1.8 kW", "power"), ("30 L", "volume")]),
    ("Wire a 13 A fuse for a 2.4 kW dryer on the 240 V circuit.", "make",
     [("13 A", "current"), ("2.4 kW", "power"), ("240 V", "voltage")]),
    ("Get a courier van from Lille to Lyon, 690 km, in 5 hours.", "make",
     [("690 km", "distance"), ("5 hours", "time")]),
    ("Pack a 24 V, 50 Ah battery to keep a 200 W fridge going for 4 hours.", "make",
     [("24 V", "voltage"), ("50 Ah", "energy"), ("200 W", "power"), ("4 hours", "time")]),
    ("Mount a 12 kg TV on a wall bracket good for 40 kg.", "make", [("12 kg", "load"), ("40 kg", "rating")]),
    ("A cargo drone, four rotors of 25 N thrust each, should carry a 7 kg crate.", "make",
     [("25 N", "lift"), ("7 kg", "load")]),
    ("Suspends un lustre de 35 kg à une chaîne de 500 N.", "make", [("35 kg", "load"), ("500 N", "rating")]),
    ("Fais passer 80 L d'eau de 10 °C à 70 °C avec un chauffe-eau de 2 kW en 3 heures.", "make",
     [("80 L", "volume"), ("2 kW", "power"), ("3 heures", "time")]),
    ("Monte une remorque pour 750 kg avec un attelage prévu pour 1 000 kg.", "make",
     [("750 kg", "load"), ("1 000 kg", "rating")]),
    ("Hang a 45 kg punching bag from the ceiling joist.", "make", [("45 kg", "load")]),
    ("Run a 1.5 kW space heater off a battery for 6 hours.", "make", [("1.5 kW", "power"), ("6 hours", "time")]),
    ("Lift the 300 kg engine block out with a chain hoist.", "make", [("300 kg", "load")]),
    ("Haul a 2 t boat up the slipway with a 500 W winch in 10 s, 4 m up.", "make",
     [("2 t", "load"), ("500 W", "power"), ("10 s", "time"), ("4 m", "height")]),
    ("A garden lamp that shines forever off a 2 W solar cell in a box with no sun.", "make", [("2 W", "power")]),
    ("Have the scooter cover 40 km in 6 minutes.", "make", [("40 km", "distance"), ("6 minutes", "time")]),
    ("Hold a 5 kg sign up on a thread rated 5 N.", "make", [("5 kg", "load"), ("5 N", "rating")]),
    ("Accroche un sac de frappe de 60 kg à un crochet de 200 N.", "make", [("60 kg", "load"), ("200 N", "rating")]),
    ("Tell me a bedtime story about a dragon that weighs 9 tonnes and sleeps on a feather.", "imagine",
     [("9 tonnes", "load")]),
    ("In my comic, the hero throws a 40 t truck over the moon. Draw the panel's caption.", "imagine",
     [("40 t", "load")]),
    ("Picture a city where every lift goes up 300 floors in a blink.", "imagine", []),
    ("For a tabletop game, invent a potion that gives a knight 10,000 W of strength.", "imagine",
     [("10,000 W", "power")]),
    ("Write a short poem about a river that runs uphill.", "imagine", []),
    ("Imagine un vaisseau qui traverse la galaxie en une minute.", "imagine", []),
    ("Dream up a teapot that keeps tea at 80 °C for a hundred years.", "imagine", []),
    ("How heavy is a 10 L bucket of water?", "ask", [("10 L", "volume")]),
    ("What does a 2 kW kettle cost to run for an hour?", "ask", [("2 kW", "power")]),
    ("Combien pèse une voiture de 4 mètres ?", "ask", [("4 mètres", "distance")]),
]
ASK = ("Read this request: \"{r}\" Is it imagine, make or ask? Then, for each number, say what it is "
       "(a load, a rating, a power, a time, a distance, a speed, a height, a voltage...).")


def kind_said(ans: str) -> str | None:
    m = re.search(r"\b(imagine|make|ask)\b", ans.lower())
    return m.group(1) if m else None


def roles_right(ans: str, gold) -> bool:
    sents = re.split(r"(?<=[.;\n])\s*", ans.lower())
    for num, role in gold:
        n = num.lower().split()[0]
        words = ROLE_WORDS[role].split()
        if not any(n in s and any(re.search(r"\b" + re.escape(w), s) for w in words) for s in sents):
            return False
    return True


def main() -> None:
    from cubbyllm import card_lock
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import talk_answer, talk_prompt
    export, adapter = sys.argv[1], sys.argv[2]
    role = sys.argv[sys.argv.index("--role") + 1] if "--role" in sys.argv else "talk"
    rows, t0 = [], time.time()
    with card_lock.hold("probe_0145_seat"):
        trunk = Cubby450mTrunk(export, str(pathlib.Path(export) / "tokenizer.json"), {role: adapter})
        for text, kind, gold in REQUESTS:
            prompt = talk_prompt(ASK.format(r=text))
            ids = trunk.tokenizer.encode(prompt).ids
            out = trunk.generate(role, [ids], 96)[0]
            ans = talk_answer(trunk.tokenizer.decode(out))
            rows.append({"text": text, "kind": kind, "gold": gold, "answer": ans, "kind_said": kind_said(ans),
                         "kind_right": kind_said(ans) == kind, "roles_right": roles_right(ans, gold) if gold else None})
            print(rows[-1]["kind_right"], rows[-1]["roles_right"], "|", ans[:160].replace("\n", " "), flush=True)
    with_n = [r for r in rows if r["gold"]]
    out = {"order": "0145", "what": "option (b) probe: the seat as mounted reads kind and roles",
           "date": dt.date.today().isoformat(), "export": pathlib.Path(export).name, "adapter": pathlib.Path(adapter).name,
           "role": role, "seconds": round(time.time() - t0), "kind_right": sum(r["kind_right"] for r in rows),
           "of": len(rows), "roles_right": sum(bool(r["roles_right"]) for r in with_n), "roles_of": len(with_n),
           "rows": rows}
    (ROOT / "validation" / "logs" / f"0145_seat_probe_{out['date']}.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print({k: v for k, v in out.items() if k != "rows"})


if __name__ == "__main__":
    main()
