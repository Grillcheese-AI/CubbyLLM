"""cubbyllm/reasoning/claim_turn.py -- a claim's verdict: yes, no, not quite or can't confirm (order 0017).

``claim.read`` gives the claim (X, the R of S, its time). Each reading (split) is asked to the ask loop, "What was / is
the R of S?" in the claim's own tense, and the first it certifies is the claim's reading; its certified answer decides
(Cowork, 2026-12-23). 0135's ``premise.screen`` adds what a world with ``lookup()`` holds:

- **yes:** the loop certifies X. It is said in the loop's tier: "as of <year>" for a value that changes, hedged when
  one account alone holds it. A present-tense claim on a relation whose value changes (a world's ``time_sensitive``)
  is "yes" only when the loop said it "as of" its date; else it stays "can't confirm".
- **no:** the loop certifies another value, R takes one value at a time (Wikidata's single-value constraint,
  ``claim_relations.json``), X is none of the values held for R of S (every value the loop's last hop found,
  ``hop_values``, plus ``premise.screen``'s; a record that lists none: no "no" at all), and the tense allows it: the
  present, or the past on a relation fixed in time (``FIXED``: a birthplace, an author). "Was Melbourne the capital of
  Australia?" is never a "no": the capital changes, and it was.
- **not quite:** a "no" whose X the worlds hold for S under another relation (Paris is where Napoleon died, not where
  he was born). The reply gives both. Only a "no" can become a "not quite": X held under another relation says
  nothing against R when R takes several values. The office case (emperor for king) is left out.
- **can't confirm:** everything else. Absence is never a "no", and nothing here is ever a "yes" without the loop.

``verdict`` returns the verdict and its reply (None for "can't confirm": the caller says its own don't-know line, with
the lookup offer). Wired: WIRED (``CubbyBrain._turn`` and ``post._board_rec`` call ``turn``, behind ``CB_CLAIM_CHECK=1``).
"""
from __future__ import annotations

import contextlib
import functools
import json
import pathlib
import re

from . import claim, premise
from . import claim_items as CI
from .claim_say import _say, dont_know_for, lang_for, which_line
from .claim_store import _subject_items, store_ids, store_values, store_within  # noqa: F401  (re-exported)
from .planner import normalize

__wiring__ = "WIRED"

RELATIONS = pathlib.Path(__file__).with_name("claim_relations.json")
# Relations whose value is fixed in time: a past-tense claim on one can be a "no" (Code A's hand list, Cowork 2026-12-23)
FIXED = {normalize(r) for r in (
    "date of birth", "place of birth", "date of death", "place of death", "place of burial", "cause of death",
    "father", "mother", "sex or gender", "author", "director", "composer", "creator", "screenwriter", "lyrics by",
    "librettist", "illustrator", "developer", "designed by", "architect", "founded by", "publication date",
    "inception", "date of official opening", "country of origin", "original language of film or TV show",
    "language of work or name", "first performance", "discoverer or inventor", "time of discovery or invention",
    "point in time", "start time", "end time", "follows", "followed by", "named after", "parent taxon",
    "taxon rank", "taxon name", "basionym", "dissolved, abolished or demolished date")}


# The loop's tiers a present claim may be a "yes" in (0147, Cowork 21:56): every other one, "at_one_point", 0152's
# "ended", "event", "reported" and any tier added later, reads as not now, so a new tier never gives a "yes" by default
NOW_TIERS = frozenset({None, "as_of", "attributed"})


@functools.lru_cache(maxsize=1)
def functional() -> frozenset:
    """The relations that take one value at a time (labels, normalized), from the fetched list; none without it, so
    no claim is ever a "no" then."""
    try:
        got = json.loads(RELATIONS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return frozenset()
    return frozenset(normalize(r) for r in got.get("single_value", {}).values())


def _same(a, b) -> bool:
    return a is not None and b is not None and normalize(str(a)) == normalize(str(b))


def _about(world, subj: str) -> list:
    """Every (fact, Triple) a world holds about ``subj``."""
    idx = getattr(world, "index", None)
    if idx is not None and hasattr(idx, "about"):
        return list(idx.about(subj) or [])
    rows = getattr(world, "_by_subj", None)                # the store worlds (``hdc_store._Rows``)
    return list(rows.get(normalize(subj)) or []) if rows is not None else []


def _settle(c: dict, worlds, ask, fr_table, pin, pick=None) -> tuple:
    """(the claim's reading, the loop's record on it): each split asked to the loop in turn, the first it certifies
    an answer for (Cowork, 2026-12-23). ``premise.screen`` adds what a world with ``lookup()`` holds (its values, a
    name several items share); on the served brain most worlds have none, so the loop settles the reading."""
    first = None
    for split in c["splits"]:
        p = premise.read(claim.as_premise(c, split), fr_table)
        if p is None or not p.get("tail"):
            continue
        took, at = None, pin                             # 0147 item 4 (CB_CLAIM_PROMINENT): a shared name taken
        scr = premise.screen(worlds, claim.as_premise(c, split), fr_table, at) if worlds else None
        if scr is not None and scr["code"] == "ambiguous_entity" and at is None:
            took = _taken(worlds, scr["subj"], pick, c["lang"])
            at = took[2] if took else None
            scr = premise.screen(worlds, claim.as_premise(c, split), fr_table, at) if took else scr
        if scr is not None and scr["code"] == "ambiguous_entity":
            return {**scr, "x": split[0]}, None
        held = scr if scr is not None and scr["code"] in ("premise_agrees", "premise_not_held") else {}
        res = {**p, **_relation(p), **held, "x": split[0], "held": held.get("held", []), "code": held.get("code", "loop")}
        names = getattr(worlds[0], "namesakes", None) if worlds else None   # the name asked back, on the subject as
        by = names(res["subj"]) if callable(names) and at is None else {}   # _relation reads it (0135's reader cut
        if by and len(by) > 1:                                              # "place of birth of S" at "birth of S")
            took = _taken(worlds, res["subj"], pick, c["lang"])
            if not took:
                from .ask_namesakes import choices
                return {**res, "code": "ambiguous_entity", "choices": choices(by), "of": len(by)}, None
            at = took[2]
        if took:
            res = {**res, "item": took[0], "subj_full": took[1]}
        with at(res["subj"]) if at is not None else contextlib.nullcontext():   # a namesake chosen stays chosen
            rec = ask(question(res, c["time"])) or {}
        if rec.get("verified") and rec.get("answer") is not None:
            return res, rec
        first = first or (res, rec)
    return first or (None, None)


def _relation(p: dict) -> dict:
    """R and S of an English tail cut at the " of " whose relation is the longest one known ("place of birth of
    Mozart": R "place of birth", not "place"); 0135's reader cuts at the first. French: the reader's own (its table)."""
    if p.get("lang") != "en" or not p.get("tail"):
        return {}
    tail = p["tail"]
    known = functional() | FIXED
    cuts = [i for i in range(len(tail)) if tail.lower().startswith(" of ", i)]
    for i in sorted(cuts, reverse=True):
        if normalize(tail[:i]) in known:
            return {"rel": tail[:i], "rel_said": tail[:i], "subj": tail[i + 4:].strip()}
    return {}


def hop_values(rec: dict) -> list | None:
    """Every value the loop's last hop held (``hop_values.record``: ``[{"value": ...}]``), or None when the record
    lists none (a hop found by search, or ``CB_CLAIM_CHECK`` off when the loop asked): then there is no "no"."""
    got = rec.get("hop_values")
    if not isinstance(got, (list, tuple)):
        return None
    return [g.get("value") if isinstance(g, dict) else g for g in got]


def _match(a, b, ids) -> bool | None:
    """Do ``a`` and ``b`` name one item? True or False by their items when ``ids`` resolves both; else None."""
    if ids is None:
        return None
    ia, ib = ids(a), ids(b)
    return bool(ia & ib) if ia and ib else None


def question(res: dict, time: str) -> str:
    """The loop's question for the claim's (R, S), in the claim's tense, in the store's English wording."""
    return f"What {'was' if time == 'past' else 'is'} the {res['rel']} of {res['subj']}?"


def _year(rec: dict) -> str | None:
    m = re.match(r"\s*(?:As of (\S+?),|En date de (\S+?) :)", rec.get("reply") or "")    # 0166: either language
    return (m.group(1) or m.group(2)) if m and rec.get("tier") == "as_of" else None


def by_store(res: dict, got, ids, store_vals) -> list | None:
    """Guard 1's fallback: S's one item (exactly one item holds the name, label or alias, either language), the store's
    own values of R for it, and the loop's certified answer among them; then those values (as items) count as held.
    None otherwise: then there is no "no"."""
    if store_vals is None or ids is None:
        return None
    items = ids(res["subj"])
    if len(items) != 1:
        return None
    held = store_vals(next(iter(items)), res["rel"])
    if not held or not ids(got) & held:
        return None
    return sorted(held)


def _taken(worlds, subj, pick, lang):
    """(item, full label, pin) when ``pick`` takes the shared name's one far-ahead item (``claim_prominent``)."""
    by = worlds[0].namesakes(subj) if pick is not None and hasattr(worlds[0], "namesakes") else {}
    return pick(subj, set(by), lang) if len(by) > 1 else None


def verdict(text: str, worlds, ask, fr_table: dict | None = None, pin=None, ids=None, within=None,
            store_vals=None, pick=None) -> dict | None:
    """The claim's verdict (module doc), or None when ``text`` states no claim. ``worlds``: the routed world first;
    ``ask(question) -> record``: the ask loop (its ``answer``, ``verified``, ``tier``, ``reply``, ``hop_values``);
    ``ids(text) -> {item ids}`` (``store_ids``): X matched by item and alias; None: "yes" by the words, and no "no".
    ``within(item) -> {items}`` (``store_within``): what an item lies in; None: no "no" (no containment check).

    {"claim", "verdict" (yes, no, not_quite, cant_confirm, which), "why", "premise", "asked", "loop", "held_value",
    "near" (not quite: (relation, X)), "as_of", "tier", "reply"}"""
    c = claim.read(text)
    if c is None:
        return None
    worlds = [w for w in (worlds if isinstance(worlds, (list, tuple)) else [worlds]) if w is not None]
    out = {"claim": c, "verdict": "cant_confirm", "why": "not_held", "premise": None, "asked": None, "loop": None,
           "held_value": None, "near": None, "as_of": None, "tier": None, "reply": None}
    res, rec = _settle(c, worlds, ask, fr_table, pin, pick)
    out, c = lang_for(out, text, c, res)                 # order 0166 (CB_REPLY_LANG=1): the turn's one reader; off: as was
    if res is None:
        return out
    out["premise"] = res
    if res["code"] == "ambiguous_entity":
        return {**out, "verdict": "which", "why": "ambiguous_entity"}
    x, rel = res["x"], normalize(res["rel"])
    out["asked"] = question(res, c["time"])
    got = rec.get("answer") if rec.get("verified") else None
    out.update(loop={k: rec.get(k) for k in ("answer", "verified", "tier", "reason")}, tier=rec.get("tier"),
               as_of=_year(rec))
    changes = any(rel in getattr(w, "time_sensitive", ()) for w in worlds)
    if got is None or (rec.get("loose_date") or {}).get("mark"):   # 0167: a loose date is never confirmed as exact
        return {**out, "why": rec.get("reason") or "loop_refused"} if got is None else {**out, "why": "loose_date"}
    out["held_value"] = got
    by_items = CI.recorded(rec)                          # 0147: the loop's record holds its facts' items (CB_FACT_ITEMS)
    names = {res["item"]} if res.get("item") else (ids(res["subj"]) if ids else None)
    if by_items and CI.subject_ok(rec, names) is False:
        return {**out, "why": "other_subject_recorded"}  # item 3: answered about an item the subject can't name
    m = CI.value_match(rec, ids(x) if ids else None) if by_items else _match(got, x, ids)
    if m or (not by_items and m is None and _same(got, x)):    # item 2: by item; with the record, never by spelling
        if c["time"] == "present" and ((changes and out["as_of"] is None) or out["tier"] not in NOW_TIERS):
            return {**out, "why": "changes_undated"}        # the loop holds it true at one point, not now
        return _say({**out, "verdict": "yes", "why": "certified"}, c, res)
    if by_items and m is None:
        return {**out, "why": "value_unresolved"}
    values = hop_values(rec)
    if values is None:                                   # the loop's record lists no hop values: no "no" (module doc)
        return {**out, "why": "no_off_hop_values_unlisted"}
    if ids is None:                                      # no item lookup: never a "no" from the words alone
        return {**out, "why": "no_off_no_item_lookup"}
    held = list(dict.fromkeys([str(v) for v in list(res.get("held") or ()) + values + [got]]))
    if rel not in functional():
        return {**out, "why": "several_values"}
    if c["time"] == "past" and rel not in FIXED:
        return {**out, "why": "past_changes"}
    xs = ids(x)
    held_sets = [ids(v) for v in held] if not by_items else CI.held_items(rec) + [CI.value_items(rec)]
    if not xs or not all(held_sets):                     # X or a held value names no item the lookup knows
        return {**out, "why": "no_off_unresolved"}
    if any(xs & h for h in held_sets):
        return {**out, "why": "x_held"}
    last = (rec.get("trace") or [None])[-1]              # guard 1 (Cowork): the loop's subject is the claim's S
    subj = (CI.subject_items(rec) if by_items else set()) or (_subject_items(worlds, last) if last else set())
    if len(subj) != 1:                                   # no item recorded: the store's own R of S's one item, when the
        store = by_store(res, got, ids, store_vals)      # name is one item's and the store holds the loop's answer
        if store is None:
            return {**out, "why": "no_off_subject_unrecorded"}
        out["subject_by"] = "store"
        if xs & set(store):
            return {**out, "why": "x_held"}
        held_sets += [{q} for q in store]
    elif not subj & (names or set()):
        return {**out, "why": "no_off_other_subject"}
    why = CI.namesake_holds(ids(res["subj"]), subj, res["rel"], xs, store_vals)   # 0147: a namesake's X: no "no"
    if why:
        return {**out, "why": why}
    if within is None:                                   # guard 2: no "no" across containment (Malaga in Spain)
        return {**out, "why": "no_off_no_containment_check"}
    for vs in held_sets:
        if any(a in within(b) for a in xs for b in vs) or any(b in within(a) for a in xs for b in vs):
            return {**out, "why": "containment"}
    for w in worlds:                                     # a "no" whose X is S's under another relation: not quite
        for _f, t in _about(w, res["subj"]):
            if _same(t.obj, x) and normalize(t.rel) != rel:
                return _say({**out, "verdict": "not_quite", "why": "other_relation", "near": (t.rel, t.obj)}, c, res)
    return _say({**out, "verdict": "no", "why": "functional_other_value"}, c, res)


def on() -> bool:
    return claim.on()


def turn(brain, text: str, route: dict | None, feedback: str | None, dont_know: str | None, world=None, ask=None,
         pin=None) -> dict | None:
    """The turn's record for a claim (``CB_CLAIM_CHECK=1``), or None: no claim, or no ask loop to certify it (the
    turn goes on as today). ``world``: the turn's world (default: the routed one), the brain's others after it;
    ``ask``: the loop's ``ask`` (default: the brain's ``ask_loop``); ``dont_know``: the line for "can't confirm"
    (default: the brain's own, in the text's language)."""
    loop = getattr(brain, "ask_loop", None)
    ask = ask or (loop.ask if loop is not None else None)
    if ask is None or claim.read(text) is None:
        return None
    held_by = getattr(brain, "worlds", None) or {}
    # the loop's world first, whichever path calls (c130, 2026-12-23): the talk route handed the routed "facts" world
    # first, whose screen saw no namesakes, so a tag phrasing went to the loop while the neutral one asked "which"
    first = world if world is not None else getattr(loop, "world", None) or held_by.get((route or {}).get("world") or "facts")
    ws = [first] + [w for w in held_by.values() if w is not first]
    ws = [w for w in ws if w is not None]
    from .ask_namesakes import seed_for
    from .claim_prominent import picker
    pick = picker(ws, (lambda q: (lambda s: seed_for(loop, s, q))) if loop is not None else None)
    v = verdict(text, ws, ask, pin=pin, ids=store_ids(ws), within=store_within(ws), store_vals=store_values(ws),
                pick=pick)
    getattr(brain, "trace", lambda kind, **d: None)("claim", verdict=v["verdict"], why=v["why"], asked=v["asked"])
    dont_know = dont_know_for(v, brain.facts, text, dont_know)    # 0166 (CB_REPLY_LANG=1): in the verdict's `lang`
    said = which_line(v) if v["verdict"] == "which" else v["reply"]
    rec = brain.chat.mediate(text, [said, dont_know] if said else [dont_know], rejected=[], feedback=feedback)
    spoke = v["verdict"] in ("yes", "no", "not_quite")
    rec.update({"kind": "claim", "claim": {k: v[k] for k in v if k != "claim"}, "reason": v["why"],
                "spoke_safe": not spoke, "task": {"speak_ok": spoke, "vm_answer": v["reply"], "verdict": v["verdict"]},
                **({"lang": v["lang"]} if "lang" in v else {})})
    return rec
