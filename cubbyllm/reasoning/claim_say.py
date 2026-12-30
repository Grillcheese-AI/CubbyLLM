"""cubbyllm/reasoning/claim_say.py -- a claim verdict's reply, EN or FR, in the loop's tier (order 0017; moved out of
``claim_turn`` by 0147 so that file stays under 300 lines). The source is never named.

Wired: WIRED (``claim_turn.verdict``).
"""
from __future__ import annotations

from .premise import _de

__wiring__ = "WIRED"


def _say(out: dict, c: dict, res: dict) -> dict:
    """The verdict's reply, EN or FR, in the loop's tier; the source is never named."""
    from .ask_words import hedged
    fr, past = c["lang"] == "fr", c["time"] == "past"
    x, got, when = res["x"], out["held_value"], out["as_of"]
    subj = res.get("subj_full") or res["subj"]           # 0147 item 4: the item taken, named in full
    rel = (c.get("rel_fr") or res["rel_said"]) if fr else res["rel"]     # a verb frame says its French relation
    cop = ("était" if past else "est") if fr else ("was" if past else "is")
    of = _de(subj) if fr else f"of {subj}"
    kind = out["verdict"]
    if fr:
        lead = {"yes": "Oui", "no": "Non", "not_quite": "Pas tout à fait"}[kind]
        body = {"yes": f"{x} {cop} {rel} {of}",
                "no": f"{rel} {of} {cop} {got}",
                "not_quite": f"{x} {cop} {out['near'][0] if out['near'] else ''} {of} ; {rel} {of} {cop} {got}"}[kind]
        line = f"{lead}{f', en {when}' if when else ''} : {body}."
    else:
        lead = {"yes": "Yes", "no": "No", "not_quite": "Not quite"}[kind]
        body = {"yes": f"{x} {cop} the {rel} {of}",
                "no": f"the {rel} {of} {cop} {got}",
                "not_quite": f"{x} {cop} the {out['near'][0] if out['near'] else ''} {of}; the {rel} {of} {cop} {got}"}[kind]
        line = f"{f'As of {when}, ' + lead.lower() if when else lead}: {body}."
    if out["tier"] == "attributed":                      # one account alone: said as an account
        line = hedged(line.rstrip("."), "fr" if fr else "en")
    return {**out, "reply": line}


def lang_for(out: dict, text: str, c: dict, res: dict | None) -> tuple[dict, dict]:
    """Order 0166 (CB_REPLY_LANG=1): the turn's one reader (the claim's value and subject taken out) on the verdict as
    ``lang``, and on the claim the lines are said from (after the premise's lookup, which reads the claim's own form).
    Off: both as they were."""
    from ..speech import reply_lang
    if not reply_lang.on():
        return out, c
    lang = reply_lang.read(text, [c.get("x"), c.get("subj"), (res or {}).get("subj"), (res or {}).get("x")])
    return {**out, "lang": lang}, {**c, "lang": lang}


def dont_know_for(v: dict, facts: dict, text: str, given: str | None) -> str:
    """The "can't confirm" line. Order 0166 (CB_REPLY_LANG=1): the facts' line in the verdict's ``lang``. Off: the
    caller's, else the facts' line in the text's language, as it was."""
    if "lang" in v:
        from ..speech.reply_lang import dont_know
        return dont_know(v["lang"])
    if given is not None:
        return given
    from ..speech.identity import T
    from ..speech.turn_lang import of                    # order 0173 (CB_TALK_ROUTE=1); off, guess_lang
    return T(facts, "dont_know_line", of(text))


def which_line(v: dict) -> str:
    """The claim's "which" line: the premise's, in the verdict's ``lang`` when it has one (order 0166)."""
    from .premise import line
    return line({**v["premise"], "lang": v["lang"]} if "lang" in v else v["premise"])


__all__ = ["_say", "dont_know_for", "lang_for", "which_line"]
