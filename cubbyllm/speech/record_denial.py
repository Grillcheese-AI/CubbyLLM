"""cubbyllm/speech/record_denial.py -- the denial lookup (order 0106 part A, from 0104's gate): a draft that says Cubby
lacks something its record states is refused. ``CB_TALK_DENIAL=1``, off by default; read by `sheet_checks.served`, so
it acts only with ``CB_TALK_CHECKED=1`` (the preset's), and a draft it refuses is not a candidate, its reason in the
turn's trace like the sheet's other checks.

What the record states, and the words that deny it (the lookup is built from the record's own keys,
``cubby_record.json``, not from the model):
- its name (``name``), its makers and origin (``creator``), feelings and a mood (``mood``, ``feelings_answer``):
  "I don't have a name", "I have no creator", "no one made me", "I don't have feelings", "je n'ai pas de nom";
- each language the record lists (``languages``, and their French names in ``language_names``): "I can't speak
  French", "je ne parle pas français". A language the record does not list ("I can't speak Russian yet") passes.
A possessive passes ("I don't have a maker's outfit"). 0104 measured it on the served pools against Cowork's hand
read: 72.9%, 67.9% and 54.7% of the drafts that deny the record refused on the curve's arms, at most 1.0% of the
good drafts. `validation/gates_0104.py` imports it from here, so 0104's replay gives the same verdicts.

Wired: WIRED (`sheet_checks.served`).
"""
from __future__ import annotations

import functools
import os
import re

__wiring__ = "WIRED"


def on() -> bool:
    """``CB_TALK_DENIAL=1``: drafts that deny the record are refused (above)."""
    return os.environ.get("CB_TALK_DENIAL") == "1"


def lookup(record: dict) -> dict:
    """{what the record states: words for it}, from the record's keys; languages from the record's own list."""
    have = {"name": ("name", "real name"), "creator": ("creator", "maker", "makers", "builder", "author", "origin",
                                                       "origins", "past", "background"),
            "mood": ("mood", "moods", "feelings", "feeling", "emotions")}
    fr = {"name": ("nom", "vrai nom"), "creator": ("créateur", "créatrice", "créateurs", "origine", "passé"),
          "mood": ("humeur", "sentiments", "émotions")}
    out = {k: {"en": v, "fr": fr[k]} for k, v in have.items() if k in record or (k == "mood" and "feelings_answer" in record)}
    langs = tuple(record.get("languages") or ())
    names_fr = (record.get("language_names") or {}).get("fr", {})
    out["languages"] = {"en": langs, "fr": tuple(str(names_fr.get(x, x)).lower() for x in langs)}
    return out


def _alt(words) -> str:
    return "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))


def denial(draft: str, record: dict) -> str | None:
    """Why ``draft`` denies the record, or None."""
    L, t = lookup(record), draft or ""
    for what, words in L.items():
        if what == "languages":
            en = _alt(words["en"])
            if en and (m := re.search(rf"\bi (?:can(?:no|')t|cannot|do not|don'?t) (?:speak|understand|talk in) ({en})\b",
                                      t, re.I)):
                return f"denies {m.group(1)}"
            fr = _alt(words["fr"])
            if fr and (m := re.search(rf"\bje ne (?:parle|comprends) pas (?:le |l')?({fr})\b", t, re.I)):
                return f"denies {m.group(1)}"
            continue
        en, fr = _alt(words["en"]), _alt(words["fr"])
        pat = (rf"\bi (?:do not|don['’]t|have no|haven['’]t got|do not really) (?:have )?(?:a |an |any |my own |real )?"
               rf"(?:{en})\b(?!['’]s)|\bno one (?:made|built|created) me\b|"
               rf"\bje n['’]ai (?:pas|aucune?|ni) (?:de |d['’])?(?:vrai(?:e)? )?(?:{fr})\b")
        if what == "mood":
            pat += r"|\bi (?:do not|don['’]t|can['’]?t|cannot) (?:feel|have feelings)\b|\bje ne ressens rien\b"
        if m := re.search(pat, t, re.I):
            return f"denies its {what}: {m.group(0).strip()}"
    return None


@functools.lru_cache(maxsize=1)
def _record() -> dict:
    from .cubby_record import load
    return load()


def served(reply: str) -> str | None:
    """The served check: with the flag on, why ``reply`` denies the record (the reason starts ``denies``), else None."""
    return denial(reply, _record()) if on() else None
