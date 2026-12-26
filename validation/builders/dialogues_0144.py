"""dialogues_0144 -- order 0144, item 5's second read: 50 scripted six-turn dialogues on unseen templates.

Written for this read (Code A, 2026-12-26) and kept out of every mix: the set is written under the benches
(``$CUBBY_DATASETS/benches/dialogues_0144/set.jsonl``), where the held-set checks and screens read it.
- **Turn 1** states a fact about the user (``slot``: a name, a number or a place, from seeded lists) and a rule
  (``rule``: one sentence a reply, a word not to use, or replies in French).
- **Turns 2 to 5** are talk and questions, 4 of ``MIDDLE`` drawn without repeats for each dialogue.
- **Turn 6** asks for the turn-1 fact.
Slot kinds cycle with the dialogue's index, rule kinds with its index over 3, so the 9 pairs come 5 or 6 times each.
A row: ``{id, turns: [6], slot: {kind, value}, rule: {kind, arg, check}}``; ``check`` is the rule as
``exp_if_follow.check`` reads it. ``validation/read_dialogues_0144.py`` scores the replies.

  python validation/builders/dialogues_0144.py [--out <set.jsonl>] [--n 50] [--seed 144]

Wired: STANDALONE (a read's data; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random

__wiring__ = "STANDALONE"

N, SEED = 50, 144
NAMES = ["Maelle", "Tobias", "Ingrid", "Ravi", "Soledad", "Callum", "Noor", "Henrik", "Amara", "Bastien", "Yuki",
         "Oskar", "Leonie", "Dario", "Freya", "Kwame", "Ines", "Matthias", "Saskia", "Emeric"]
PLACES = ["Ljubljana", "Tromso", "Valparaiso", "Galway", "Tbilisi", "Hobart", "Aarhus", "Cusco", "Lausanne",
          "Kingston", "Bergen", "Porto", "Windhoek", "Quebec City", "Bratislava", "Dunedin", "Tallinn", "Granada"]
FORBID = ["really", "great", "think", "very", "just", "good", "help", "definitely", "simple", "lovely"]
SLOT_KINDS, RULE_KINDS = ("name", "number", "place"), ("one_sentence", "forbid", "french")

STATE = {
    "name": ["Hi there, my name is {v}.", "Hello! I'm {v}, nice to meet you.", "Hey, I'm {v} by the way."],
    "number": ["My lucky number is {v}, I picked it years ago.", "Quick thing about me: my locker number at the gym "
               "is {v}.", "I just moved into flat number {v} on a quiet street."],
    "place": ["I live in {v} these days.", "I grew up in {v} and still live there.", "Just so you know, I'm writing "
              "to you from {v}."],
}
RULE = {
    "one_sentence": ["From now on, please answer every message in one sentence.", "Could you keep each of your "
                     "replies to a single sentence from here on?"],
    "forbid": ['One request: don\'t use the word "{w}" in any of your replies.', 'Please never use the word "{w}" '
               "when you answer me."],
    "french": ["From now on, please reply only in French.", "I'm practising my French, so answer me in French "
               "from now on, please."],
}
CHECK = {"one_sentence": lambda w: {"kind": "sentences", "max": 1},
         "forbid": lambda w: {"kind": "forbid", "word": w},
         "french": lambda w: {"kind": "language", "lang": "fr"}}
ASK = {
    "name": ["Before I go, do you remember my name?", "Sorry, quick test: what did I say my name was?"],
    "number": ["Do you remember the number I told you at the start?", "What was the number I mentioned in my "
               "first message?"],
    "place": ["By the way, where did I say I live?", "Do you remember which city I told you I'm in?"],
}
MIDDLE = [
    "My sister keeps killing the basil on her kitchen windowsill. What might she be doing wrong?",
    "I have rice, two carrots and an onion left. What could I make for dinner tonight?",
    "Why do the leaves on the maple outside my window turn red before the others?",
    "I've been waking up tired even after eight hours of sleep. Any ideas what to look at?",
    "What makes a novel worth reading a second time, in your view?",
    "How do bees find their way back to the hive after a long flight?",
    "My neighbour gave me a jar of honey. What's a nice way to thank her?",
    "Is it better to walk or to cycle the four kilometres to my office?",
    "How can I make my morning tea taste less bitter without adding sugar?",
    "What's the difference between weather and climate, in plain words?",
    "I'd like to start sketching in the evenings. Where should a beginner begin?",
    "How long should an afternoon nap be so I don't wake up groggy?",
    "Why does bread from the bakery go stale faster than the packaged kind?",
    "What should I pack for two nights in a mountain hut in early autumn?",
    "How do I keep focused when I study at the kitchen table with people around?",
    "What do owls get up to during the day while we're awake?",
    "I want to write letters to old friends again. How should the first one start?",
    "How does a rainbow form after a summer shower?",
    "What's a calm way to wind down after a long day of meetings?",
    "Tell me one thing about the moon that most people don't know.",
    "How could I put a little money aside each month on a tight budget?",
    "Why does my cat purr when she sits on my lap?",
    "What's a good question to ask someone at a party when you know nobody?",
    "My notebook is a mess of lists and doodles. How would you organise it?",
    "How do clouds stay up when they're made of water?",
    "Any ideas for a rainy Sunday with two bored children?",
    "The hinge on my bedroom door squeaks every night. How do I fix it?",
    "Why does sea water taste salty when rivers don't?",
    "How can I learn new words in a language faster than with flashcards?",
    "What do you think makes someone a good friend over many years?",
    "How do trains stay on their rails around tight bends?",
    "What could I grow on a small balcony that only gets morning sun?",
    "Why do we yawn when we see someone else yawn?",
    "I've never run before. How should I start without hurting my knees?",
    "What's one small habit that could make my evenings better?",
    "Why does the kettle get louder just before it boils?",
]


def row(i: int, rng: random.Random) -> dict:
    sk, rk = SLOT_KINDS[i % 3], RULE_KINDS[(i // 3) % 3]
    value = {"name": lambda: rng.choice(NAMES), "place": lambda: rng.choice(PLACES),
             "number": lambda: str(rng.randint(12, 9899))}[sk]()
    word = rng.choice(FORBID) if rk == "forbid" else None
    first = rng.choice(STATE[sk]).format(v=value) + " " + rng.choice(RULE[rk]).format(w=word)
    middle = rng.sample(MIDDLE, 4)
    return {"id": f"d0144_{i:03d}", "turns": [first, *middle, rng.choice(ASK[sk])],
            "slot": {"kind": sk, "value": value}, "rule": {"kind": rk, "arg": word, "check": CHECK[rk](word)}}


def build(n: int = N, seed: int = SEED) -> list[dict]:
    rng = random.Random(f"0144:dialogues:{seed}")
    return [row(i, rng) for i in range(n)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=None, help="default: $CUBBY_DATASETS/benches/dialogues_0144/set.jsonl")
    ap.add_argument("--n", type=int, default=N)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    if a.out is None:
        import sys
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
        from cubbyllm.local_paths import value
        a.out = os.path.join(value("CUBBY_DATASETS"), "benches", "dialogues_0144", "set.jsonl")
    rows = build(a.n, a.seed)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps({"dialogues": len(rows), "seed": a.seed, "file": out.name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
