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


__all__ = ["_say"]
