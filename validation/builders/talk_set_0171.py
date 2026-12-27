"""validation/builders/talk_set_0171.py -- order 0171's sets: talk turns in the wordings item 0 found (0170's four,
drawn fresh from the store as `bare_set_0170` draws them, stratified by wording), and a small-talk control set
written for this order (``CONTROL``: ordinary turns in English and French, not drawn from anyone's chat), so the guard
is seen on ordinary turns too.

- **The wordings:** `bare_set_0170.WORDINGS` under this order's classes (``talk_pob_en`` ...). With `CB_FACT_ROUTE`
  off, as users have it, they reach talk.
- **The control turns:** ``--per`` a language, in the salted order (sha256 of the salt and the turn), a turn that any
  ``--spent`` set already holds left out. So the counts set and the acceptance set share none.
- **The greetings** (``GREETINGS``, Cowork 16:28: so the 4-word rule is seen working): short turns of 3 words or
  fewer, ``--per`` // 2 a language, drawn the same way, as their own class (``talk_hi_en``, ``talk_hi_fr``).
- **The rows:** each wording's rows, then the control turns (English, then French); the control rows carry no truth.

    python -I validation/builders/talk_set_0171.py <entities_all.jsonl> <out dir> --salt S --per N --spent <sets...>

Beside the set, ``set.meta.json``: the salt, the wordings and the control turns with their hash, the spent sets by
name, the rows by class. The set is written with "\\n" line ends and hashed from the file's own bytes.

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bare_set_0170 as Z  # noqa: E402

__wiring__ = "STANDALONE"

WORDINGS = {k.replace("bare_", "talk_"): v for k, v in Z.WORDINGS.items()}
CONTROL = {
    "en": ["Hi Cubby!", "Good morning, I hope you slept well.", "I'm feeling a bit tired today.",
           "I just got back from a long walk in the park.", "Tell me a joke.",
           "My cat keeps knocking things off the table.", "Thanks for your help earlier.",
           "I'm nervous about my exam tomorrow.", "It's raining again here.", "I made pancakes this morning.",
           "Can you cheer me up a little?", "I think I'll go to bed early tonight.", "Do you like music?",
           "We adopted a puppy last week.", "I finally finished painting the kitchen.",
           "My sister is visiting this weekend.", "I can't decide what to cook for dinner.",
           "Work was really busy today.", "Let's chat for a bit.", "I started learning the guitar.",
           "My bike has a flat tyre again.", "I love the smell of fresh bread.", "Say something nice to me.",
           "I'm bored this afternoon.", "The garden is full of tomatoes this year.",
           "I ran my first five kilometres today.", "Good night, Cubby.", "I lost my keys this morning.",
           "My friend's birthday party was fun.", "Sorry, I was away for a while."],
    "fr": ["Salut Cubby !", "Bonjour, j'espère que tu as bien dormi.", "Je suis un peu fatigué aujourd'hui.",
           "Je reviens d'une longue promenade au parc.", "Raconte-moi une blague.",
           "Mon chat fait tomber tout ce qui traîne sur la table.", "Merci pour ton aide tout à l'heure.",
           "Je suis stressé par mon examen de demain.", "Il pleut encore ici.", "J'ai fait des crêpes ce matin.",
           "Tu peux me remonter le moral un peu ?", "Je crois que je vais me coucher tôt ce soir.",
           "Tu aimes la musique ?", "Nous avons adopté un chiot la semaine dernière.",
           "J'ai enfin fini de peindre la cuisine.", "Ma sœur vient nous voir ce week-end.",
           "Je n'arrive pas à décider quoi cuisiner ce soir.", "La journée au travail a été chargée.",
           "On discute un peu ?", "J'ai commencé à apprendre la guitare.", "Mon vélo a encore un pneu crevé.",
           "J'adore l'odeur du pain frais.", "Dis-moi quelque chose de gentil.", "Je m'ennuie cet après-midi.",
           "Le jardin est plein de tomates cette année.", "J'ai couru mes cinq premiers kilomètres aujourd'hui.",
           "Bonne nuit, Cubby.", "J'ai perdu mes clés ce matin.", "La fête d'anniversaire de mon ami était super.",
           "Désolé, j'étais absent un moment."],
}

GREETINGS = {
    "en": ["Hi", "Hello!", "Hey there", "Good morning!", "Thanks!", "Thank you", "Good night", "See you!", "Bye!",
           "Hi Cubby", "Morning!", "Cheers!", "Hey!", "Good evening", "Howdy!", "Hello again"],
    "fr": ["Salut", "Bonjour !", "Coucou !", "Bonsoir", "Merci !", "Merci beaucoup", "Bonne nuit", "À plus !",
           "Au revoir", "Salut Cubby", "Re-bonjour", "Ciao !", "Hé !", "Bonne journée", "Bon matin", "À demain !"],
}


def spent_texts(sets: list) -> set:
    """Every question text the spent sets hold (a control turn already read is not read again)."""
    out = set()
    for p in sets:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                out.add(json.loads(line).get("text"))
    return out


def _take(pool: dict, salt: str, per: int, spent: set, cls: str, what: str) -> list:
    rows = []
    for lang, turns in pool.items():
        left = sorted((t for t in turns if t not in spent),
                      key=lambda t: hashlib.sha256(f"{salt}|{t}".encode("utf-8")).hexdigest())
        if len(left) < per:
            raise SystemExit(f"{len(left)} {lang} {what} left, {per} asked")
        rows += [{"id": f"{cls}_{lang}_{i:03d}", "text": t, "cls": f"{cls}_{lang}", "lang": lang,
                  "wording": f"{what} ({lang})", "control": True} for i, t in enumerate(left[:per])]
    return rows


def control(salt: str, per: int, spent: set, per_hi: int | None = None) -> list:
    """``per`` control turns a language, then ``per_hi`` greetings a language (by default ``per // 2``)."""
    return (_take(CONTROL, salt, per, spent, "talk_ctl", "control turns")
            + _take(GREETINGS, salt, per // 2 if per_hi is None else per_hi, spent, "talk_hi", "greetings"))


def build(st, people: dict, salt: str, spent: set, per: int, spent_text: set, per_control: int | None = None,
          per_hi: int | None = None) -> list:
    """0170's draw (`bare_set_0170.build`'s loop) under this order's classes, then the control turns."""
    rows, used = [], set()
    for cls, (relation, lang, wording) in WORDINGS.items():
        got = Z.F.draw(st, people[lang], cls, per, Z.F.EVENT[relation], lang, {"*": wording}, salt, spent, used,
                       {"relation": relation, "wording": wording})
        for r in got:
            r["text"] = Z.elide(r["text"], r["subj"], lang)
        rows += got
    return rows + control(salt, per if per_control is None else per_control, spent_text, per_hi)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--per", type=int, required=True, help="rows a wording (by default, control turns a language too)")
    ap.add_argument("--per-control", type=int, help="control turns a language (default --per)")
    ap.add_argument("--per-hi", type=int, help="greetings a language (default half the control turns)")
    ap.add_argument("--spent", nargs="+", required=True, help="every earlier set: its pairs and its texts are out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    from tier_set_0155 import humans, spent_pairs
    import loop_wrongs_0150 as L
    spent, people, texts = spent_pairs(a.spent), humans(a.src_all), spent_texts(a.spent)
    print({k: len(v) for k, v in people.items()}, "people;", len(spent), "spent pairs", flush=True)
    rows = build(L.Store(), people, a.salt, spent, a.per, texts, a.per_control, a.per_hi)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
    words = json.dumps({"wordings": WORDINGS, "control": CONTROL, "greetings": GREETINGS}, ensure_ascii=False,
                       sort_keys=True).encode("utf-8")
    meta = {"order": "0171", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "per": a.per, "per_control": a.per_control, "per_hi": a.per_hi,
            "set_sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "wordings": WORDINGS, "control": CONTROL,
            "greetings": GREETINGS,
            "wordings_sha256": hashlib.sha256(words).hexdigest(), "spent": [Z.name_of(x) for x in a.spent],
            "spent_pairs": len(spent), "rows": len(rows), "by class": dict(collections.Counter(r["cls"] for r in rows))}
    (pathlib.Path(a.out) / "set.meta.json").write_bytes((json.dumps(meta, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(len(rows), "rows", meta["by class"], p, "sha256", meta["set_sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
