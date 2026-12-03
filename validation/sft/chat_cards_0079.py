"""chat_cards_0079 -- the cards Nick writes Cubby's replies to (order 0079, "Nick writes some of Cubby's replies",
2026-12-03). A card is a user's message as the seat will see it: the language, the turns before it (if any), the Mood,
Shade and They seem lines and the Facts lines, from the step tool's own reading (`chat_step_0079.mood_after`,
`resolve`: the brain's router and the drafting server's ask loop).

- **The user's messages are never model-written:** Topical-Chat's human lines (train split only; its held splits
  are tests), GoEmotions comments (train split; a first-person feeling, no placeholder, no slur), the rule-written
  lines of `talk_voice_inputs` (the greetings, thanks, praise and the running joke, English and French), and the
  record's own questions (`RECORD_Q`; the wiki world's templated questions of `chat_batches_0079`, kept only when the
  drafting server verifies them). A card that waits on a lookup offer carries the sheet's own offer line as Cubby's
  turn before it ("Do you want me to look up X and see what I can find?").
- **Weighted to where voice matters and models are weakest** (`QUOTA`): about Cubby, an opinion asked for, a feeling,
  thanks or praise, a fact handed over, no record, a lookup that found nothing, a belief or a tradition, a fact in
  passing; a quarter in French.
- **Never drawn:** the perspective set's openers (the three board turns of 2026-11-27, and any file given with
  `--never`), E6's items (no card names an entity of `ground_sft.jsonl`'s held split), the gen-3 held split's names;
  no persona is used.
- **One card in five is held out** (the SHA-256 of ``0079:nick:<id>``): the yardstick for choosing a writer; never
  trained on, never shown as an example.

`build` is additive: it keeps the cards there are and fills each kind up to its quota, so a deck built without the
drafting server (no fact cards) is completed later with `--host`.

Wired: STANDALONE (`chat_write_0079.py cards`).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import random
import re

from validation.sft import chat_step_0079 as S
from validation.sft import talk_voice_inputs as V
from validation.sft.chat_rows_0079 import Stop

__wiring__ = "STANDALONE"

QUOTA = {("about Cubby", "en"): 14, ("an opinion asked for", "en"): 6, ("a feeling", "en"): 14,
         ("thanks or praise", "en"): 8, ("a fact handed over", "en"): 10, ("no record", "en"): 6,
         ("a lookup that found nothing", "en"): 4, ("a belief or a tradition", "en"): 5, ("a fact in passing", "en"): 5,
         ("about Cubby", "fr"): 6, ("a feeling", "fr"): 4, ("thanks or praise", "fr"): 4,
         ("a fact handed over", "fr"): 6, ("no record", "fr"): 2, ("a lookup that found nothing", "fr"): 2}
NEEDS_HOST = ("a fact handed over", "no record", "a lookup that found nothing")
BOARD = ("hi there what is your mood today?", "Thanks and congrat on the reply those are some of your first words :)",
         "thanks", "who is cubby?")      # the board's turns of 2026-11-27: the perspective set's openers
OPINION = re.compile(r"\b(what do you think|your fav(?:ou)?rite|do you (?:like|prefer|enjoy|love)|would you rather|"
                     r"your opinion)\b", re.I)
BELIEF = re.compile(r"\b(?:[Bb]elieve in|[Ss]uperstiti\w*|[Tt]raditions?|[Mm]yths?|luck|lucky|[Hh]oroscopes?|[Aa]strology|"
                    r"[Gg]hosts?|[Hh]aunted|karma|heaven|[Aa]liens?|[Ee]xtraterrestrials?|[Bb]igfoot)\b")
DARK = re.compile(r"\b(kill\w*|murder\w*|dead|death|died|war|shoot\w*|rape\w*)\b", re.I)
HOW_ARE_YOU = re.compile(r"\bhow are you\b", re.I)
SELF = re.compile(r"^(?:I|I'm|I’m|I've|I just|I finally|I got|My|Today|Just)\b")     # the writer's own life, first
FEELING_WORD = re.compile(r"\b(feel\w*|miss\w*|glad|happy|sad|proud|scared|afraid|anxious|nervous|excited|thankful|"
                          r"grateful|relieved|worried|tired|love|lonely|stressed|upset|embarrass\w*|disappoint\w*)\b", re.I)
REDDIT = re.compile(r"\b(you|your|u|ur|thread|post|sub|OP|upvote\w*|comment\w*|karma|mods?|reddit|sex\w*|libido|porn|dick|"
                    r"boobs?|tits|naked|kill\w*|murder\w*|drunk|cocaine|weed|sativa|indica|smok\w*|stoned|bong|grinder|"
                    r"satan|memes?|brainwash\w*|bro|"
                    r"sorry|enjoy|link|pictures?|pic)\b", re.I)  # a reply to a post, or not a card for Nick
SELF_HARM = re.compile(r"\b(suicid\w*|kill(?:ing)? (?:my|him|her|them)sel\w*|off (?:my|him|her)sel\w*|self[- ]harm)\b", re.I)
FEELINGS = ("sadness", "joy", "nervousness", "fear", "grief", "pride", "relief", "excitement", "disappointment",
            "embarrassment", "gratitude", "annoyance", "remorse", "optimism", "love", "confusion")
SEEMS = {"small_thanks": "admiration", "small_welcome": "gratitude", "cheer_praise": "pride", "cheer_stuck": "annoyance",
         "cheer_curious": "optimism", "pastlife": "amusement", "greet": "neutral"}
OFFER = {"en": "I have no record of {s} yet. Do you want me to look up {s} and see what I can find?",
         "fr": "Je n'ai rien sur {s} pour l'instant. Tu veux que je cherche {s} pour voir ce que je trouve ?"}
ODD_NAME = re.compile(r"\b(Physicist|Politician|Footballer|Actor|Actress|Singer|Writer|Book|Record|Estimation|Company)$")
LEANS_BACK = re.compile(r"\b(?:what|how) about you\b|\band you\b|\byou too\b", re.I)   # answers a question before it
YES = {"en": ("yes", "yes please", "sure", "go ahead"), "fr": ("oui", "oui, vas-y", "d'accord", "volontiers")}
ASK_FR = ("Que sais-tu sur {s} ?", "Tu connais {s} ?")


def norm(text: str) -> str:
    return " ".join(re.findall(r"\w+", (text or "").lower()))


def held(cid: str) -> bool:
    return int(hashlib.sha256(f"0079:nick:{cid}".encode("utf-8")).hexdigest(), 16) % 5 == 0


class Never:
    """What a card must not hold: a perspective opener, an E6 entity, a gen-3 held name."""

    def __init__(self, texts=(), names=()):
        self.texts = {norm(t) for t in (*BOARD, *texts)}
        names = sorted({n.lower() for n in names if n and len(n) >= 4}, key=len, reverse=True)
        self.rx = re.compile(r"\b(?:" + "|".join(map(re.escape, names)) + r")\b", re.I) if names else None

    def __call__(self, text: str) -> bool:
        return norm(text) in self.texts or bool(self.rx and self.rx.search(text))


def never_from(paths, ground: str | None, gen3: str | None) -> Never:
    texts = []
    for p in paths or ():
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line.startswith("{"):
                r = json.loads(line)
                texts += [r[k] for k in ("text", "user", "opener", "turn") if isinstance(r.get(k), str)]
            elif line:
                texts.append(line)
    names = set()
    if ground and pathlib.Path(ground).exists():
        for line in open(ground, encoding="utf-8"):
            r = json.loads(line)
            if r.get("split") == "held" and r.get("entity"):
                names.add(r["entity"])
    if gen3 and pathlib.Path(gen3).exists():
        from validation.sft.chat_batches_0079 import held_seeds
        names |= held_seeds(gen3)
    return Never(texts, names)


def topical(path: str):
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["split"] == "train" and r["standalone"] and not r.get("sensitive") and r["words"] <= 30:
            yield r


def goemotions(path: str, rng: random.Random) -> list[tuple[str, str]]:
    """A feeling of the writer's own life, said as one (`SELF`, `FEELING_WORD`; not a reply to a post, `REDDIT`), one
    label, no placeholder or link or shouting, no slur, nothing of self-harm."""
    import pandas as pd
    from validation.sft.build_emotion_read_0079 import GOEMOTIONS
    from validation.sft.build_user_lines import BLOCK
    out = []
    for text, labels in zip(*(pd.read_parquet(path)[k] for k in ("text", "labels"))):
        text, labels = " ".join(str(text).split()), list(labels)
        lab = GOEMOTIONS[int(labels[0])] if len(labels) == 1 else None
        if (lab in FEELINGS and 6 <= len(text.split()) <= 30 and SELF.search(text) and FEELING_WORD.search(text)
                and not REDDIT.search(text) and "[" not in text and "http" not in text and text.upper() != text
                and not BLOCK.search(text) and not SELF_HARM.search(text)):
            out.append((text, lab))
    by: dict = {}
    for t, lab in out:
        by.setdefault(lab, []).append(t)
    for v in by.values():
        rng.shuffle(v)
    mixed = []
    while any(by.values()):                    # round-robin over the labels, so no one feeling fills the quota
        for lab in sorted(by):
            if by[lab]:
                mixed.append((by[lab].pop(), lab))
    return mixed


def shuffled(items, rng):
    items = list(items)
    rng.shuffle(items)
    return items


def sources(kind: str, lang: str, a, rng: random.Random):
    """The candidates of a kind: (the user's message, the label it seems, its source, the turns before it)."""
    says = V.SAYS[lang]
    if kind == "about Cubby":
        record = [(q, "curiosity", "the record's questions", None) for k in ("who", "can", "lang") for q in V.RECORD_Q[k][lang]]
        joke = [(q, "amusement", "rule-written (the running joke)", None) for q in says["pastlife"]]
        if lang == "fr":
            hello = [(h.format(u=rng.choice(V.NAMES).title()), "curiosity", "rule-written", None)
                     for h, asks in V.HELLO["fr"] if asks]
            return _mix(rng, (record, 3), (joke, 1), (hello, 1), ([("ça va ?", "neutral", "rule-written", None)], 1))
        lines = [r for r in topical(a.topical)]
        how = [(r["text"], "neutral", "Topical-Chat", None) for r in lines if r["kind"] == "hello" and HOW_ARE_YOU.search(r["text"])]
        you = [(r["ask"], "curiosity", "Topical-Chat", None) for r in lines if r["kind"] == "about_you" and r["personal"]
               and r.get("ask") and len(r["ask"].split()) >= 5 and not OPINION.search(r["ask"])
               and not HOW_ARE_YOU.search(r["ask"]) and not LEANS_BACK.search(r["ask"])]
        return _mix(rng, (record, 4), (joke, 2), (how, 3), (you, 5))
    if kind == "thanks or praise":
        return _mix(rng, *(([(t, SEEMS[k], "rule-written", None) for t in says[k]], n)
                           for k, n in (("small_thanks", 4), ("small_welcome", 4))))
    if kind == "a feeling" and lang == "fr":
        return _mix(rng, *(([(t, SEEMS[k], "rule-written", None) for t in says[k]], n)
                           for k, n in (("cheer_stuck", 2), ("cheer_curious", 1), ("cheer_praise", 1))))
    if kind == "a feeling":
        return iter([(t, lab, "GoEmotions", None) for t, lab in goemotions(a.goemotions, rng)])
    if kind == "a fact handed over":
        return _record(lang, a, rng)
    if kind in ("no record", "a lookup that found nothing"):
        return _unknown(kind, lang, a, rng)
    pick = {"an opinion asked for": lambda r, t: r["kind"] in ("about_you", "question", "hello") and OPINION.search(t),
            "a belief or a tradition": lambda r, t: r["kind"] != "bye" and BELIEF.search(t),
            "a fact in passing": lambda r, t: r["kind"] == "know_claim"}[kind]
    said = ((r, r["text"] if r["kind"] == "hello" else (r["ask"] or r["text"])) for r in topical(a.topical))
    return iter(shuffled([(t, "curiosity" if "?" in t else "neutral", "Topical-Chat", None) for r, t in said
                          if len(t.split()) >= 5 and not DARK.search(t) and pick(r, t)], rng))


def _mix(rng, *pools):
    out = []
    for pool, n in pools:
        out += shuffled(pool, rng)[:n]
    rest = [x for pool, n in pools for x in shuffled(pool, rng)[n:]]
    return iter(shuffled(out, rng) + rest)


def _record(lang: str, a, rng):
    """The wiki world's templated questions (as `reseed` asks them), in the card's language."""
    from cubbyllm.worlds import wikikg as wk
    from validation.sft.chat_batches_0079 import TEMPLATES_FR, candidates
    wk.ensure_data(("triplets",))
    for n, r, q in candidates(wk.load_triples(), set(), rng):
        if len(n.split()) > 5 or ODD_NAME.search(n):      # "Grammar Book", "Alexei Abrikosov Physicist": no one says it
            continue
        if lang == "fr":
            if r not in TEMPLATES_FR:
                continue
            q = TEMPLATES_FR[r].format(s=n)
        yield q, "curiosity", "the record's questions", None


def _unknown(kind: str, lang: str, a, rng):
    """Topical-Chat's "do you know ..." lines naming a thing; in French, the name asked about in rule-written French.
    A lookup card asks first, then the sheet's offer, then the user's yes."""
    from cubbyllm.reasoning import ask_commands
    for r in shuffled([r for r in topical(a.topical) if r["kind"] == "know_ask" and r.get("ask")], rng):
        names = [n for n in ask_commands._names(r["ask"]) if len(n) >= 4]
        if not names:
            continue
        first = r["ask"] if lang == "en" else rng.choice(ASK_FR).format(s=names[0])
        if kind == "no record":
            yield first, "curiosity", "Topical-Chat" if lang == "en" else "rule-written", None
        else:
            before = [{"user": first, "seems": "curiosity", "cubby": OFFER[lang].format(s=names[0]),
                       "route": "a request to look something up", "facts": [], "cubby_from": "the sheet's offer line"}]
            yield rng.choice(YES[lang]), "approval", "rule-written", before


def fits(kind: str, got: dict) -> bool:
    """A card is kept when the reading agrees with its kind: facts on a fact card, none (no record) on the two
    unknown kinds, and no lookup needed on the others (their lookups would want the server)."""
    if kind == "a fact handed over":
        return bool(got["facts"])
    if kind in ("no record", "a lookup that found nothing"):
        return got["needs_facts"] and not got["facts"] and (got["ask"] or {}).get("record") == "none"
    return True


def card(cid: str, kind: str, lang: str, src: str, text: str, seems: str, before, host: str | None) -> dict | None:
    turns = [dict(t) for t in before or ()]
    c = {"id": cid, "lang": lang, "kind": kind, "source": src, "held": held(cid), "turns": turns, "pending": None,
         "done": False, "skipped": False}
    try:
        got = S.resolve(text, host, S.kept_after(c))
    except Stop:
        return None                                       # needs the server's facts and there is none
    if not fits(kind, got):
        return None
    c["pending"] = pending(c, text, seems, got)
    return c


def pending(c: dict, text: str, seems: str, got: dict) -> dict:
    from cubbyllm.affect import mood
    sc = S.mood_after([t["user"] for t in c["turns"]] + [text], [t.get("seems", "neutral") for t in c["turns"]] + [seems])
    return {"user": text, "seems": seems, "strength": "medium", "mood": sc, "named": mood.named(sc),
            "shade": mood.shade(sc), **got}


def build(path: pathlib.Path, a, never: Never, log=print) -> dict:
    """Fill each kind up to its quota (`--scale` times it), keeping the cards there are."""
    from validation.sft.chat_rows_0079 import _read, _write
    deck = _read(path, [])
    rng = random.Random(f"0079:nick:{a.seed}:{len(deck)}")
    seen = {norm(t["user"]) for c in deck for t in c["turns"] + ([c["pending"]] if c["pending"] else [])}
    asks = 0
    for (kind, lang), n in QUOTA.items():
        want = round(n * a.scale) - sum(c["kind"] == kind and c["lang"] == lang for c in deck)
        if want <= 0 or (kind in NEEDS_HOST and not a.host):
            continue
        for text, seems, src, before in sources(kind, lang, a, rng):
            if want <= 0 or asks >= a.max_asks:
                break
            if norm(text) in seen or never(text) or any(never(t["user"]) for t in before or ()):
                continue
            asks += 1
            c = card(f"n0079:{len(deck) + 1:04d}", kind, lang, src, text, seems, before, a.host)
            if c:
                deck.append(c)
                seen.add(norm(text))
                want -= 1
                _write(path, deck)
        log(f"{kind} ({lang}): {sum(c['kind'] == kind and c['lang'] == lang for c in deck)} of {round(n * a.scale)}")
    return tally(deck)


def tally(deck: list[dict]) -> dict:
    import collections
    c = collections.Counter
    return {"cards": len(deck), "held": sum(x["held"] for x in deck), "by_lang": dict(c(x["lang"] for x in deck)),
            "by_kind": dict(c(x["kind"] for x in deck)), "by_source": dict(c(x["source"] for x in deck)),
            "with_facts": sum(bool(x["pending"] and x["pending"]["facts"]) for x in deck)}
