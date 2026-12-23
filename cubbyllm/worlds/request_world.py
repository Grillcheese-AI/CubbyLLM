"""cubbyllm/worlds/request_world.py -- a make request checked against the reality world's laws (order 0145).

Read only with ``CB_REQUEST_KIND=1`` (``request_kind``); off, ``turn`` is never called and no turn changes. The turn
asks ``at_turn(brain, text, feedback, maths)`` once, before 0135's premise check, and gets ``(kind, rec)``:

- **imagine:** ``rec`` is None: the turn goes on as today, labelled ``request_kind: imagine``, and 0135's premise
  check does not run (an imagined world's premises are its axioms, not claims to check);
- **ask:** ``rec`` is None, today's path, unchanged;
- **make:** the request's numbers go to the reality world's law checks (MoWM's ``mowm.laws.checks.check``, which
  the host mounts as ``brain.laws``: a callable ``(text, facts, body) -> {"verdict", "laws", "need"}``; the
  dependency runs mowm -> cubbyllm, never the reverse). The facts are the checker's own (the SI's defined
  constants) plus what the host's ``brain.law_facts(body)`` returns from the store, each with its source. Then:
  - a law broken: refused, naming the law, the numbers and what would make it hold when that can be computed;
  - every law that applies holds: "it holds under these checks" (a scope, never "safe");
  - anything else (a value missing, no checker mounted): "I can't check this yet: I need X", never a pass.

Wired: STANDALONE until ``CubbyBrain._turn`` reads it behind its flag (order 0145).
"""
from __future__ import annotations

from . import request_kind

__wiring__ = "STANDALONE"

on = request_kind.on

_LAW = {"en": {"support": "support (what has mass must be held or lifted)",
               "energy": "energy (nothing gives out more than goes in)",
               "materials": "materials (the load's stress within the material's strength)",
               "units": "units (the quantities' dimensions must agree)",
               "speed": "speed (nothing with mass at or beyond the speed of light)"},
        "fr": {"support": "le support (ce qui a une masse doit être tenu ou soulevé)",
               "energy": "l'énergie (rien ne rend plus que ce qu'il reçoit)",
               "materials": "les matériaux (la contrainte sous la résistance du matériau)",
               "units": "les unités (les dimensions doivent concorder)",
               "speed": "la vitesse (rien qui a une masse à la vitesse de la lumière ou au-delà)"}}
_LINES = {"en": {"breaks": "I can't make that as asked: it breaks {law}{nums}.{fix}",
                 "holds": "It holds under these checks: {laws}{where}.",
                 "cant": "I can't check this yet: I need {need}."},
          "fr": {"breaks": "Je ne peux pas le faire ainsi : cela enfreint {law}{nums}.{fix}",
                 "holds": "Cela tient selon ces vérifications : {laws}{where}.",
                 "cant": "Je ne peux pas encore le vérifier : il me faut {need}."}}


def _nums(v) -> str:
    n = v.numbers or {}
    if v.law == "support" and "W_N" in n:
        held = f", held by {n['holds_N']:.1f} N" if "holds_N" in n else ", and nothing holds it"
        return f" ({n['m_kg']:g} kg weighs {n['W_N']:.1f} N{held})"
    if v.law == "energy" and "out" in n:
        return f" ({n['out']:g} out for {n['in']:g} in)"
    if v.law == "materials" and "stress_Pa" in n:
        grade = f", taken as {n['grade']}" if n.get("grade") else ""
        return f" ({n['stress_Pa']:.3g} Pa on {n['material']}{grade}, whose strength is {n['strength_Pa']:.3g} Pa)"
    if v.law == "speed" and "v_over_c" in n:
        return f" ({n['v_over_c']:g} times the speed of light)"
    if v.law == "units" and "given" in n:
        return f" (a {n['said']} given as {n['given']})"
    return ""


def _taken(laws, lang: str) -> str:
    """For a plain material word: the grade it was taken as (the weakest on record) and, for a breaking stress
    such as wood's modulus of rupture, that holding means not breaking (Cowork, 2026-12-23, 12:46)."""
    n = next((x.numbers for x in laws if x.law == "materials" and x.status == "holds" and (x.numbers or {}).get("grade")),
             None)
    if not n:
        return ""
    rupture = n.get("basis", "").startswith("modulus of rupture")
    if lang == "fr":
        return (f" Matériau pris comme {n['grade']}, le plus faible de mes relevés."
                + (" Pour le bois, « tenir » veut dire ne pas casser ; il peut encore plier." if rupture else ""))
    return (f" The {n['material']} is taken as {n['grade']}, the weakest on record."
            + (" For wood, holding means it would not break; it may still bend." if rupture else ""))


def line(result: dict, lang: str) -> str:
    """The reply for one checked make request."""
    lang = "fr" if lang == "fr" else "en"
    L, law = _LINES[lang], _LAW[lang]
    if result["verdict"] == "breaks":
        v = next(x for x in result["laws"] if x.status == "breaks")
        fix = f" To hold, {v.fix}." if v.fix and lang == "en" else (f" Pour tenir : {v.fix}." if v.fix else "")
        return L["breaks"].format(law=law[v.law], nums=_nums(v) if lang == "en" else "", fix=fix)
    if result["verdict"] == "holds":
        held = [law[x.law].split(" (")[0] for x in result["laws"] if x.status == "holds"]
        where = "" if result.get("body", "Earth") == "Earth" else f" ({result['body']})"
        return L["holds"].format(laws=", ".join(held), where=where) + _taken(result["laws"], lang)
    return L["cant"].format(need=", ".join(result.get("need") or ["a quantity a law can check"]))


def check(brain, text: str, body: str) -> dict:
    laws = getattr(brain, "laws", None)
    if laws is None:
        return {"verdict": "cant_check", "laws": [], "body": body, "need": ["the reality world's law checks"]}
    facts = dict(getattr(laws, "facts", {}) or {})
    extra = getattr(brain, "law_facts", None)
    if extra is not None:
        facts.update(extra(body) or {})
    return laws(text, facts or None, body)


def at_turn(brain, text: str, feedback=None, maths=None) -> tuple[str | None, dict | None]:
    """The turn's call: (None, None) with the flag off or when the turn is mathematics, else ``turn``'s."""
    return turn(brain, text, feedback) if on() and maths is None else (None, None)


def turn(brain, text: str, feedback=None) -> tuple[str, dict | None]:
    """(the request's kind, the turn's record for a make request, else None)."""
    k = request_kind.kind_of(text)
    if k.kind != "make":
        return k.kind, None
    from ..speech.identity import T, guess_lang
    lang = guess_lang(text)
    res = check(brain, text, k.body or "Earth")
    said = line(res, lang)
    dont_know = T(brain.facts, "dont_know_line", lang)
    rec = brain.chat.mediate(text, [said, dont_know], rejected=[], feedback=feedback)
    rec.update({"kind": "make", "laws": {"verdict": res["verdict"], "body": res.get("body"),
                                         "need": res.get("need"), "cues": list(k.cues),
                                         "each": [{"law": v.law, "status": v.status, "numbers": v.numbers,
                                                   "axiom": v.axiom, "need": v.need, "fix": v.fix,
                                                   "sources": list(v.sources)} for v in res["laws"]]},
                "task": {"speak_ok": True, "vm_answer": said, "verdict": res["verdict"]}})
    return "make", rec
