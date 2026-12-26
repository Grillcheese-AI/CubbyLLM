"""validation/lang_0166.py -- order 0166's readers, for its count (item 0) and its scorer: the names taken out of a
text, the question's language read without them, the reply's frame and its language, and the reply's kind.

- **The question's language** is `guess_lang` (the host's own reader, `cubbyllm/speech/identity.py`) on the question
  with its names taken out: the subject's, and any other the row names (the claim's value, the placement's).
- **The reply's language** is read on its frame: the reply with every name and value it shows taken out, and for an
  ask-back, the words before the choices (the first colon). It counts French and English words on each side; a frame
  with as many of each is "unclear", listed.
- **A frame in two languages** ("Yardley était place of death de ...") is counted apart: the frame's language is the
  larger side, and `mixed` lists the other side's words.
- **The reply's kind:** a disagreement (the worlds disagree), an ask-back (a question back, "which one do you mean"),
  an answer (a value said, or a claim's yes, no or "not quite"), a chat turn (the router sent the question to talk) or
  a refusal (anything else).

Wired: STANDALONE (read by `count_0166.py` and order 0166's scorer; never by `cubbyllm/`).
"""
from __future__ import annotations

import re

__wiring__ = "STANDALONE"

FR = frozenset("""je j' ne n' pas sais suis désolé désolée mon ma mes entraînement terminé encore cette information
oui non tout fait selon sources divergent encyclopédie base données référence lequel laquelle lesquels voulez vous
dire quel quelle quels quelles est était sont né née mort morte décédé décédée lieu naissance décès date capitale
père mère le la les de du des d' l' un une et ou à au aux en dans sur pour qui que qu' n'est-ce ce cela pris fin
époque parlez année""".split())
EN = frozenset("""i i'm am sorry my training is not finished do have that information yet yes no quite according
to sources disagree encyclopedia reference database which one you mean the a an of and or in on was were born died
place birth death date capital father mother has more than what who where when has had as at by from it this
for""".split())
FR = FR | {"c'", "s'", "a"}                           # "a": French ("a été") and English, so it counts on neither
EN = EN | {"don'", "i'", "isn'", "wasn'", "doesn'", "didn'", "aren'", "weren'",
           "currency", "point", "instance", "occupation", "country", "citizenship", "member", "genre", "located"}
# the last line: the store's English labels, which a French frame can carry ("a été currency de")
_ACCENT = re.compile(r"[éèêëàâçùûîïôœ]")
_WORD = re.compile(r"[a-zàâçéèêëîïôûùüÿœ]+'|[a-zàâçéèêëîïôûùüÿœ]+")
_ASKBACK = re.compile(r"\b(?:do you mean|voulez-vous dire|veux-tu dire|which one|lequel|laquelle)\b", re.I)


def drop_names(text: str, names) -> str:
    """`text` without each name: whole (any case), then each of its words as written (case kept, so "De La Salle"
    loses its "La" and "la capitale" keeps it)."""
    out = text or ""
    names = sorted({str(n).strip() for n in names or () if n and str(n).strip()}, key=len, reverse=True)
    for n in names:
        out = re.sub(re.escape(n), " ", out, flags=re.I)
    for n in names:
        for w in re.findall(r"[^\s,;:()]+", n):
            if len(w) > 1 and w[:1].isupper():
                out = re.sub(rf"(?<![\w']){re.escape(w)}(?![\w'])", " ", out)
    return re.sub(r"\s+", " ", out).strip()


def question_lang(text: str, names) -> str:
    """The order's reading: the host's `guess_lang` on the question with its names taken out."""
    from cubbyllm.speech.identity import guess_lang
    return guess_lang(drop_names(text, names))


def sides(frame: str) -> tuple[list[str], list[str]]:
    """The frame's French and English words. A word on both lists counts on neither; a word on neither counts
    French if it carries a French accent (a name left in the frame is one word, not one per accent)."""
    fr, en = [], []
    for w in _WORD.findall((frame or "").lower().replace("\u2019", "'")):
        if w in FR and w not in EN:
            fr.append(w)
        elif w in EN and w not in FR:
            en.append(w)
        elif w not in FR and w not in EN and _ACCENT.search(w):
            fr.append(w)
    return fr, en


def frame_of(reply: str, kind: str, names) -> str:
    """The reply with its names and values taken out; an ask-back's choices (after its first colon) left out."""
    r = reply or ""
    if kind == "ask-back" and ":" in r:
        r = r.split(":", 1)[0]
    return drop_names(r, names)


def reply_lang(reply: str, kind: str, names) -> dict:
    """{lang: fr | en | unclear | none, fr: [...], en: [...], mixed: bool} on the reply's frame."""
    if not (reply or "").strip():
        return {"lang": "none", "fr": [], "en": [], "mixed": False, "frame": ""}
    frame = frame_of(reply, kind, names)
    fr, en = sides(frame)
    lang = "fr" if len(fr) > len(en) else "en" if len(en) > len(fr) else "unclear"
    return {"lang": lang, "fr": fr, "en": en, "mixed": bool(fr) and bool(en), "frame": frame}


def kind_of(rec: dict, reply: str, why: str | None = None) -> str:
    """A bench row's `rec` (or a claim row's `why`): disagreement, ask-back, answer or refusal."""
    rec = rec or {}
    if rec.get("kind") == "chat":                       # routed to talk: no fact asked, the model's own words
        return "chat"
    if rec.get("reason") == "worlds_disagree":
        return "disagreement"
    if rec.get("clarify") or why == "ambiguous_entity" or _ASKBACK.search(reply or "") and (reply or "").rstrip().endswith("?"):
        return "ask-back"
    if rec.get("answer") is not None or why in ("certified", "functional_other_value", "other_relation", "x_held"):
        return "answer"
    return "refusal"


BOARD_DONT_KNOW = "I don't know that one yet."       # dashboard/board/chat.js `said`: the board's own line


def board_said(rec: dict) -> tuple[str, str]:
    """(what the board shows for a loop record, from where), as `dashboard/board/chat.js`'s `said` does: the loop's
    reply, else the bare answer, else the ask-back's question and choices, else its own English line (a refusal)."""
    rec = rec or {}
    if rec.get("reply"):
        return str(rec["reply"]), "the loop's reply"
    if rec.get("answer") is not None:
        return str(rec["answer"]), "the bare value"
    cl = rec.get("clarify") or {}
    if cl.get("question"):
        opts = [f"{c.get('label')} ({c.get('detail')})" if c.get("detail") else str(c.get("label") or "")
                for c in cl.get("choices") or []]
        return (f"{cl['question']} " + " · ".join(o for o in opts if o)).strip(), "the ask-back's question"
    return ("" if rec.get("verified") else BOARD_DONT_KNOW), "the board's own line"


def shown_names(rec: dict) -> list[str]:
    """Every value a bench row's reply may show: the answer, the refused values, the branches', the check's shown
    values and the ask-back's choices (labels and details)."""
    rec, out = rec or {}, []
    out += [rec.get("answer")]
    ref = rec.get("refused") or {}
    out += [ref.get("answer")] + list(ref.get("verified_answers") or [])
    out += [b.get("answer") for b in rec.get("branches") or []]
    out += [s.get("value") for s in (rec.get("worlds_agree") or {}).get("shown") or []]
    for c in (rec.get("clarify") or {}).get("choices") or []:
        out += [c.get("label"), c.get("detail")]
    return [str(x) for x in out if x]


__all__ = ["BOARD_DONT_KNOW", "board_said", "drop_names", "frame_of", "kind_of", "question_lang", "reply_lang", "shown_names", "sides"]
