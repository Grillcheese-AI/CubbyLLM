"""cubbyllm/reasoning/ask_namesake_answer.py -- how an answer reads when the question's relation decided a shared name
(order 0037; the world's side is ``worlds.hdc_relation``). On by default since 2026-10-27, as the hop is
(``CB_NAMESAKE_RELATION=0`` turns both off).

- The walk reads the question's **cue words** (``cue_words``: its capitalised words, less the name's and the
  relation's): "Nobel" rules out a namesake whose kind never goes with it (a word the world uses rarely rules out
  nothing: ``hdc_cues.CUE_MIN``).
- **One fits:** the answer, then one line naming at most two other namesakes by their kind, with an offer (Nick: "as
  Gemini does"): "Paris. If you meant something else, there is also a constituency of the European Parliament named
  France. Want to know about it?" An item with nothing known of its kind is not named. A value the question's own
  description of its answer rules out is no answer ("What **Nobel** Prize did Marie Curie win?": the one award she holds
  here is another), so the reply says it does not know (``class_words``).
- **Several fit (two of a kind):** each is walked apart (pinned, so every value stays tied to its own item: order
  0033's rule) and answered, labelled by one of its own facts that tells them apart, in their ids' order, never by
  fame: "Steve Mills (occupation: baseball player): 1950; Steve Mills (occupation: politician): 1962." More than three,
  or no fact that tells them apart: the loop asks which, as before.

Wired: WIRED (``ask_namesakes.seed_for`` and ``ask_namesakes.after_walk``).
"""
from __future__ import annotations

import os
import re as _re

from .ask_words import say

__wiring__ = "WIRED"

EACH_MAX = 3                                             # two of a kind answered each; more: asked which
TELLS_APART = ("occupation", "country of citizenship", "country", "located in the administrative territorial entity",
               "country of origin", "genre", "instance of")
QUESTION_WORDS = frozenset("""what which who whom whose where when why how did does do is are was were has have had can
could will would tell me please name give list the a an of in on at to for from by with about""".split())
_DESC = _re.compile(r"^\s*(?:what|which)\s+(?P<desc>.+?)\s+(?:did|does|do|is|was|were|are|has|have|had|can|could|will|would)\b",
                    _re.I)


def on() -> bool:
    """Order 0037's rule: on unless ``CB_NAMESAKE_RELATION=0`` (off until Cowork read the audit, 2026-10-27)."""
    return os.environ.get("CB_NAMESAKE_RELATION") != "0"


def cue_words(question: str, seed: str, rels) -> list[str]:
    """The question's own words that may narrow a shared name: its capitalised words after the first ("Nobel" in
    "What Nobel Prize did Marie Curie win?"), less the name's and the relation's. Not its other words: "flows" and
    "through" in "What river flows through Cairo?" ruled the city out (order 0037's audit), and a head noun names
    the answer's class, which the subject's own values seldom use ("currency" is in no country's values)."""
    from cubbyllm.worlds.hdc_cues import words
    drop = set(words(seed)) | {w for r in rels or () for w in words(r or "")} | QUESTION_WORDS
    caps = " ".join(t for t in _re.findall(r"[\w'-]+", question or "")[1:] if t[:1].isupper())
    return list(dict.fromkeys(w for w in words(caps) if w not in drop))


def class_words(question: str, seed: str) -> list[str]:
    """The capitalised words of the question's own description of its answer ("What Nobel Prize did ..." -> nobel,
    prize), less the name's: a value without them is not what was asked."""
    m = _DESC.match(question or "")
    if not m:
        return []
    name = {w.lower() for w in (seed or "").split()}
    return [w.lower() for w in m.group("desc").split() if w[:1].isupper() and w.lower() not in name]


def _a(word: str) -> str:
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def also_line(named: list[dict], lang: str | None = None) -> str:
    """The line after a one-item answer: the other namesakes, by their kind, and an offer. ``lang`` (order 0166,
    CB_REPLY_LANG=1): the record's; None: English, as it was."""
    from ..speech.reply_lang import line
    if not named:
        return ""
    said = {}                                            # two of one kind and name are said once ("a manga named
    for o in named:                                      #   Japan and a manga named Japan": the audit, 2026-10-24)
        said.setdefault((o["kind"], o["label"]), []).append(o)
    parts = [line("also_one", lang).format(a=_a(k), kind=k, lab=lab, many=line("also_many", lang).format(n=len(os_))
                                           if len(os_) > 1 else "") for (k, lab), os_ in said.items()]
    which = line("also_which", lang)[0 if len(named) == 1 else 1]
    return line("also", lang).format(parts=line("also_and", lang).join(parts), which=which)


def label_for(items: list[str], by: dict, skip=()) -> dict | None:
    """{item: "label (relation: value)"} by the first relation each item holds once, with a value of its own that no
    other item shares; None when no fact tells them all apart. `skip`: the relations asked (a label that is the
    answer says nothing: "Steve Mills (country of citizenship: United Kingdom): United Kingdom")."""
    skip = set(skip)
    for rel in [r for r in TELLS_APART + tuple(sorted({t.rel for q in items for _f, t in by[q]} - set(TELLS_APART)))
                if r not in skip]:
        vals = {q: [t.obj for _f, t in by[q] if t.rel == rel] for q in items}
        if all(len(v) >= 1 for v in vals.values()) and len({v[0] for v in vals.values()}) == len(items):
            return {q: f"{by[q][0][1].subj} ({say(rel)}: {vals[q][0]})" for q in items}
    return None


def one_fits(loop, rec: dict, seed: str, d: dict, by: dict) -> None:
    """The record of a walk on the one item that fit: its answer checked against the question's own description of
    it, then the other namesakes named."""
    from cubbyllm.worlds.hdc_relation import others
    item = d["fit"][0]
    named = others(d, by, getattr(loop.world, "_kinds", None) or _kinds_of(loop.world))
    rec["namesakes"] = {"rule": "one fits", "item": item, "others": named, "kinds": d["kinds"], "cues": d["cues"]}
    if not rec.get("verified"):
        return                                           # the item holds no such fact: the reply says it does not know
    want = class_words(rec.get("question") or "", seed)
    if want and not all(w in str(rec.get("answer") or "").lower() for w in want):
        rec.update(answer=None, verified=False, reason="not_what_was_asked",
                   refused={"answer": rec.get("answer"), "why": f"the question asks for a {' '.join(want)}"})
        return
    from ..speech.reply_lang import of                   # order 0166 (CB_REPLY_LANG=1): the record's `lang`; off: None
    line = also_line(named, of(rec))
    if line:
        rec["namesakes"]["also"] = line                  # said once the loop's checks have shaped the reply (`also`)


def also(rec: dict) -> None:
    """The line naming the other namesakes, after the answer as the loop's checks left it ("As of 2019, Paris."), and
    only while it is still said."""
    line = (rec.get("namesakes") or {}).get("also")
    if line and rec.get("verified"):
        rec["reply"] = f"{str(rec.get('reply') or rec['answer']).rstrip('.')}. {line}"


def several_fit(loop, rec: dict, seed: str, d: dict, by: dict, learn) -> bool:
    """Each item that fit walked apart and answered, labelled; False (the loop asks which) when there are more than
    EACH_MAX, no walk to make, or no fact that tells them apart."""
    items = list(d["fit"])
    if len(items) > EACH_MAX or learn is None:
        return False
    labels = label_for(items, by, d.get("rels") or ()) or {q: by[q][0][1].subj for q in items}   # (no fact tells them
    answers = []                                     #   apart: walked all the same, for namesakes that agree)
    from ..speech.reply_lang import line, of             # order 0166 (CB_REPLY_LANG=1): the turn's `lang`, on each
    lang = of(rec)                                       #   item's walk too; off: None, English, as it was
    for q in items:
        def walk(q=q):                                   # this item's own walk (and once more, should the source be
            with loop._lock, loop.world.pinned(seed, by[q][0][1].subj, q):    # asked for today's value: ask_source_first)
                return learn()
        lr = walk()
        ok = bool(lr.result.verified)
        one = {"answer": lr.result.answer if ok else None, "verified": ok, "reason": None if ok else lr.result.reason,
               **({"lang": lang} if lang else {})}
        if hasattr(loop, "_checked"):                    # the checks any walk passes: an ended value is not said
            loop._checked(rec.get("question") or "", lr, one, again=walk)
        ok = bool(one["verified"])
        answers.append({"item": q, "label": labels[q], "answer": one["answer"], "verified": ok, "reason": one["reason"],
                        "said": str(one.get("reply") or one["answer"]).rstrip(".") if ok else None,
                        "trace": [h.fact for h in lr.result.trace if h.fact] if ok else []})
    if not any(a["verified"] for a in answers):
        return False
    if all(a["verified"] for a in answers) and len({normalize_value(a["answer"]) for a in answers}) == 1:
        a = answers[0]                               # namesakes that agree (order 0043, item 6): said once, no offer
        rec.update(answer=a["answer"], reply=f"{a['said']}.", verified=True, reason=None, answers=answers, trace=a["trace"],
                   namesakes={"rule": "agree", "items": items, "kinds": d["kinds"], "cues": d["cues"]})
        rec.pop("clarify", None), rec.pop("candidates", None), rec.pop("refused", None)
        return True
    if len(set(labels.values())) < len(items):
        return False                                 # they differ and nothing tells them apart: the loop asks which
    no = line("dont_know_item", lang)
    said = "; ".join(f"{a['label']}: {a['said'] if a['verified'] else no}" for a in answers)
    rec.update(answer=said, reply=f"{said}.", verified=True, reason=None, answers=answers,
               trace=[f for a in answers for f in a["trace"]],
               namesakes={"rule": "several fit", "items": items, "kinds": d["kinds"], "cues": d["cues"]})
    rec.pop("clarify", None), rec.pop("candidates", None), rec.pop("refused", None)
    return True


def normalize_value(v) -> str:
    """A value as compared between namesakes' answers: the world holds labels, so the same literal is the same value
    (an item's id, where the source links one: `ask_source_namesakes`)."""
    return " ".join(str(v or "").lower().split())


def _kinds_of(world):
    return next((o._kinds for o in getattr(world, "others", []) if getattr(o, "_kinds", None) is not None), None)


__all__ = ["also", "also_line", "class_words", "cue_words", "label_for", "on", "one_fits", "several_fit"]
