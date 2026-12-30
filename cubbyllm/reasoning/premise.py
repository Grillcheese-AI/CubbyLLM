"""cubbyllm/reasoning/premise.py -- a stated premise checked against the store before the turn (order 0135).

``CB_PREMISE_CHECK=1`` (off by default; off, no turn changes and nothing here runs). A question that opens with a
stated premise, "given that / if / suppose / assuming X is the R of S, ...?" (EN) or "étant donné que / si /
supposons que / en supposant que X est le R de S, ...?" (FR), has (S, R) looked up in the world the turn reads,
before anything answers:

- S a name several items share (the world's ``namesakes``): asked back first, as the ask loop does today
  (``ambiguous_entity``, a choice each), before any check;
- (S, R) held and X among its values: the premise agrees; the turn goes on as today (with ``CB_PREMISE_HANDOFF=1``,
  order 0137, it reads only its question: ``premise_handoff``);
- (S, R) held and X not among them: refused, ``premise_not_held``, the reply naming both. It never says the premise
  is false: a many-valued fact may be incomplete in the store;
- (S, R) held by none of the worlds, or not readable: refused, ``premise_unchecked``.

The lookup is the walk's own (``world.lookup(plan, 0, None)``: the exact tail, then the paraphrase tier, every tier a
world reads), in the world the turn routes to and then each other world the brain holds: X agrees when any of them
holds it for (S, R), and the reply names the routed world's values first. Only the routed world's shared names are
asked back. A
French R is read by the property table's French labels (``worlds.hdc_world.properties``), exact label only; a word
no label is, or a label two properties share, is not read (``premise_unchecked``). X a pronoun ("if it is the end
of the world") is no premise form; anything else that does not read goes on as today.

Wired: WIRED (``CubbyBrain._turn``, the harness's path; ``cubby_serve/post._board_rec``, the ask loop's).
"""
from __future__ import annotations

import contextlib
import functools
import os
import re

from .planner import normalize, parse_question

__wiring__ = "WIRED"

FLAG = "CB_PREMISE_CHECK"
HELD_MAX = 5                                             # the values a reply names, at most
_PRONOUNS = {"it", "this", "that", "he", "she", "they", "you", "i", "we", "there", "il", "elle", "ce", "cela", "ça",
             "on", "ils", "elles", "tu", "vous", "je", "nous"}
_EN = re.compile(r"^\s*(?:given\s+that|if|suppose(?:\s+that)?|assuming(?:\s+that)?)\s+(?P<x>.+?)\s+is\s+the\s+"
                 r"(?P<tail>.+?\s+of\s+.+)\s*,\s*(?P<rest>[^,]+\?)\s*$", re.I | re.S)
_FR = re.compile(r"^\s*(?:étant\s+donné\s+qu(?:e\s+|['’])|en\s+supposant\s+qu(?:e\s+|['’])|supposons\s+qu(?:e\s+|['’])"
                 r"|si\s+)(?P<x>.+?)\s+est\s+(?P<art>le\s+|la\s+|les\s+|l['’])(?P<tail>.+)\s*,\s*(?P<rest>[^,]+\?)\s*$",
                 re.I | re.S)
_FR_OF = re.compile(r"\s(?:de|du|des)\s|\sd['’]", re.I)
_FR_ART = re.compile(r"^(?:le|la|les)\s+|^l['’]", re.I)


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def _fr_key(s: str) -> str:
    return " ".join(s.replace("’", "'").lower().split())


@functools.lru_cache(maxsize=1)
def fr_relations() -> dict[str, str | None]:
    """French property label -> its English label (None when two properties share it). {} when the table is absent."""
    try:
        from cubbyllm.worlds.hdc_world import properties
        table = properties()
    except (OSError, ValueError, KeyError):
        return {}
    out: dict[str, str | None] = {}
    for en, fr in table.values():
        if en and fr:
            k = _fr_key(fr)
            en = re.sub(r"\s+of$", "", en.strip())        # "X is the instance of S": the label's "of" is the tail's
            out[k] = en if k not in out or out[k] == en else None
    return out


def read(text: str, fr_table: dict | None = None) -> dict | None:
    """The premise a question opens with: {"lang", "x", "subj", "subj_said", "rel", "rel_said", "tail", "question"},
    or None (no premise form). ``tail`` is "<R> of <S>" in the store's wording, or None when the French relation is
    not read; ``question`` is what follows the premise."""
    m = _EN.match(text or "")
    if m:
        x, tail = m.group("x").strip(), m.group("tail").strip()
        if x.lower() in _PRONOUNS:
            return None
        cut = tail.lower().find(" of ")                  # the message's split; the lookup reads the whole tail
        s = tail[cut + 4:].strip()
        return {"lang": "en", "x": x, "rel": tail[:cut], "rel_said": tail[:cut], "subj": s, "subj_said": s,
                "tail": tail, "question": m.group("rest").strip()}
    m = _FR.match(text or "")
    if not m:
        return None
    x, art, tail = m.group("x").strip(), m.group("art"), m.group("tail").strip()
    if x.lower() in _PRONOUNS:
        return None
    table = fr_relations() if fr_table is None else fr_table
    splits = [(tail[:c.start()], tail[c.end():].strip()) for c in _FR_OF.finditer(tail)]
    if not splits:
        return None
    read_as = [(r, s, table.get(_fr_key(r))) for r, s in splits]
    known = [(r, s, en) for r, s, en in read_as if en]
    r, s, en = max(known, key=lambda k: len(k[0])) if known else (read_as[0][0], read_as[0][1], None)
    s = _FR_ART.sub("", s)
    return {"lang": "fr", "x": x, "rel": en or r, "rel_said": art + r, "subj": s, "subj_said": s,
            "tail": f"{en} of {s}" if en else None, "question": m.group("rest").strip()}


def _lookup(world, tail: str | None) -> list:
    plan = parse_question(f"What is the {tail}?") if tail else None
    if plan is None or plan.n_hop != 1:
        return []
    look = getattr(world, "lookup", None) or getattr(getattr(world, "raw", None), "lookup", None)
    return list(look(plan, 0, None) or []) if look is not None else []


def _split(tail: str, worlds) -> dict:
    """The message's (R, S) for an unheld EN tail: the longest relation before an " of " that a world states."""
    known: set[str] = set()
    for w in worlds:
        rels = getattr(getattr(w, "index", None), "relations", None)
        known |= set(rels()) if callable(rels) else set()
    cuts = [i for i in range(len(tail)) if tail.lower().startswith(" of ", i)]
    for i in sorted(cuts, reverse=True):
        if normalize(tail[:i]) in known:
            return {"rel": tail[:i], "rel_said": tail[:i], "subj": tail[i + 4:].strip()}
    return {}


def screen(worlds, text: str, fr_table: dict | None = None, pin=None) -> dict | None:
    """The premise's verdict against ``worlds`` (one world, or a list: the routed one first), or None when the text
    states none (module doc). ``pin`` (order 0137, a namesake the asker chose): S -> a context pinning S to that item;
    then S is not asked back and the lookups run pinned."""
    p = read(text, fr_table)
    if p is None:
        return None
    worlds = [w for w in (worlds if isinstance(worlds, (list, tuple)) else [worlds]) if w is not None]
    if p["lang"] == "en" and p.get("tail"):              # the subject after the longest relation a world states, not
        p = {**p, **_split(p["tail"], worlds)}           # the first " of " ("place of birth of S": S, not "birth of S")
    names = getattr(worlds[0], "namesakes", None) if worlds else None
    by = names(p["subj"]) if callable(names) and p["subj"] else {}
    if by and len(by) > 1 and pin is None:
        from .ask_namesakes import choices
        return {**p, "code": "ambiguous_entity", "choices": choices(by), "of": len(by)}
    with pin(p["subj"]) if pin is not None else contextlib.nullcontext():
        hits = [h for w in worlds for h in _lookup(w, p["tail"])]   # every world's values, the routed world's first
    if not hits and p["lang"] == "en":
        p = {**p, **_split(p["tail"], worlds)}
    held: list[str] = []
    for _f, t in hits:
        if t.obj not in held:
            held.append(t.obj)
    if not held:
        return {**p, "code": "premise_unchecked", "held": []}
    if p["lang"] == "en":                                # the store's own wording, when it holds the pair
        p = {**p, "subj": hits[0][1].subj, "rel": hits[0][1].rel, "rel_said": hits[0][1].rel}
    agrees = normalize(p["x"]) in {normalize(v) for v in held}
    return {**p, "code": "premise_agrees" if agrees else "premise_not_held", "held": held}


def _de(s: str) -> str:
    return ("d'" if s[:1].lower() in "aeiouhéèêàâîôû" else "de ") + s


def _join(vals: list[str], lang: str) -> str:
    vals = vals[:HELD_MAX]
    if len(vals) < 2:
        return "".join(vals)
    return ", ".join(vals[:-1]) + (" et " if lang == "fr" else " and ") + vals[-1]


def line(res: dict) -> str:
    """The reply for a premise that does not agree (EN/FR)."""
    fr, code = res["lang"] == "fr", res["code"]
    if code == "ambiguous_entity":
        opts = [f"{c[1]} ({c[2]})" if c[2] else c[1] for c in res["choices"]]
        return (f"Lequel voulez-vous dire : {_join(opts, 'fr').replace(' et ', ' ou ')} ?" if fr else
                f"Which one do you mean: {_join(opts, 'en').replace(' and ', ' or ')}?")
    if code == "premise_not_held":
        return (f"Votre question dit {res['x']} ; pour {res['rel_said']} {_de(res['subj'])}, j'ai {_join(res['held'], 'fr')}."
                if fr else f"Your question says {res['x']}; for {res['subj']}'s {res['rel_said']}, I hold "
                           f"{_join(res['held'], 'en')}.")
    return (f"Je ne peux pas vérifier votre prémisse sur {res['rel_said']} {_de(res['subj'])}." if fr else
            f"I cannot check your premise about {res['subj']}'s {res['rel_said']}.")


def turn(brain, text: str, route: dict | None, feedback: str | None = None, world=None, pin=None) -> dict | None:
    """The turn's record when its premise does not agree (refused, or the name asked back), else None: the turn goes
    on as today. ``world``: the world the turn reads (default: the brain's routed world), the brain's others after it.
    With ``CB_PREMISE_HANDOFF=1`` (order 0137) an agreeing premise returns the hand-off instead (``handoff`` set: the
    caller reads only its question); ``pin`` as ``screen``'s, read only then."""
    held_by = getattr(brain, "worlds", None) or {}
    first = world if world is not None else held_by.get((route or {}).get("world") or "facts")
    from . import premise_handoff
    res = screen([first] + [w for w in held_by.values() if w is not first], text,
                 pin=pin if premise_handoff.on() else None)
    if res is None:
        return None
    getattr(brain, "trace", lambda kind, **d: None)("premise", code=res["code"], subj=res["subj"], rel=res["rel"],
                                                    held=res.get("held"))
    if res["code"] == "premise_agrees":
        return premise_handoff.agreed(res, text) if premise_handoff.on() else None
    from ..speech import reply_lang                      # order 0166 (CB_REPLY_LANG=1): the turn's one reader, the
    res = {**res, "lang": reply_lang.read(text, [res["subj"], res.get("x")])} if reply_lang.on() else res   # names out
    rec = brain.chat.mediate(text, [line(res)], rejected=[], feedback=feedback)
    rec.update({"kind": "refused", "reason": res["code"], "premise": res, "spoke_safe": True,
                "task": {"speak_ok": False, "vm_answer": None, "verdict": res["code"]}})
    if res["code"] == "ambiguous_entity":
        from .ask_namesakes import refuse
        refuse(rec, res["choices"], res["of"])
        if reply_lang.on() and res["lang"] == "fr":
            rec["clarify"]["question"] = reply_lang.line("which_one", "fr")
    if reply_lang.on():
        rec["lang"] = res["lang"]
    return rec
