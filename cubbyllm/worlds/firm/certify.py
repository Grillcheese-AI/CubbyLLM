"""cubbyllm/worlds/firm/certify.py -- the VM decides what the typed binder proposed (order 0139 step 3).

The binder (``binder.bind``) proposes a plan and its triple; this decides, in order (Cowork, 2026-12-23):
1. **Disagreement:** when the files hold two values for the bound key and header, the outcome is ``disagree`` with
   both values and both places, never an answer picked between them.
2. **The VM certifies** the triple: its chain program (``programs.build_chain_program``) runs on the CubeLang VM, and
   the value must come back at the one-hop threshold. Certified is not correct: the VM says the fact is held, not that
   the plan fits the question.
3. **The kind, on the VM's side:** the certified value's type must be the kind asked. With the binder's "no word left
   over", this is what stands against a wrong bind, the one way left to a wrong answer.
4. **The place is read again** (``check.holds``): the cell, or the fact's line, must still hold the value.
Every outcome names its proposer ("the typed binder (rules)"). ``run_fn(source, fn) -> dict`` is the VM: the resident
CubeLang session by default, a stand-in in tests.

Wired: STANDALONE (order 0139 step 3, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import os

from . import check
from . import words as W

__wiring__ = "STANDALONE"

TAU_1HOP = 1.0                                           # exp_r11's one-hop threshold (ask_forms.TAU_VM[1])


def _place_for_check(idx, cell: dict) -> dict | None:
    """The cited place as ``check.holds`` reads it."""
    place = cell["place"]
    row = idx.db.execute("SELECT id FROM files WHERE path=? AND retired IS NULL", (place["file"],)).fetchone()
    if not row:
        return None
    if "cell" in place:
        sheet, ref = place["cell"].split("!", 1) if "!" in place["cell"] else ("", place["cell"])
        return {"file": row[0], "path": place["file"], "kind": "cell", "sheet": sheet, "ref": ref, "value": cell["value"]}
    unit = idx.db.execute("SELECT text FROM units WHERE id=?", (place.get("unit"),)).fetchone()
    return {"file": row[0], "path": place["file"], "kind": "fact", "page": place.get("page"),
            "text": unit[0] if unit else ""}


def certify(idx, typed, bound: dict, run_fn) -> dict:
    """The outcome of a binder's proposal: ``answer``, ``disagree`` or ``dont_know`` (with why), and its proposer."""
    from cubbyllm.reasoning.planner import normalize
    from cubbyllm.reasoning.programs import build_chain_program
    out = {"proposer": bound.get("proposer"), "kind": "dont_know", "why": bound.get("why"), "places": []}
    if not bound.get("bound"):
        return out
    t, cell, row = bound["triple"], bound["cell"], bound["row"]
    same = bound.get("rows") or [row]                    # the thing's own rows only: one a file, or the one named
    vals = [c for r in same for c in r["cells"] if W.fold(c["header"]) == W.fold(cell["header"])]
    if len({W.fold(v["value"]) for v in vals}) > 1:
        return {**out, "kind": "disagree", "why": "the files disagree",
                "values": [{"value": v["value"], "place": v["place"]} for v in vals],
                "places": [v["place"] for v in vals]}
    hops = bound.get("chain") or [(t, row, cell)]       # a join: every hop certified and its place read again
    sim = None
    for ht, _hr, hc in hops:
        source, fns = build_chain_program([ht], [ht.rel])
        got = run_fn(source, fns[0]) or {}
        sim = got.get("similarity")
        if sim is None or sim < TAU_1HOP or normalize(str(got.get("result") or "")) != normalize(ht.obj):
            return {**out, "why": "vm_not_certified", "similarity": sim}
        if hc is not cell:
            x = _place_for_check(idx, hc)
            if x is None or not check.holds(idx, x):
                return {**out, "why": "place_not_held", "certified": True}
    want = bound.get("kind")
    if want and cell["type"] not in want:
        return {**out, "why": "kind_not_asked", "certified": True}
    if _echo(bound.get("question") or "", cell["value"], want):
        return {**out, "why": "echo", "certified": True}
    x = _place_for_check(idx, cell)
    if x is None or not check.holds(idx, x):
        return {**out, "why": "place_not_held", "certified": True}
    from . import across
    other = [o for o in across.others(typed, row, cell)       # a document giving another value (across.py)
             if (y := _place_for_check(idx, o)) is not None and check.holds(idx, y)]
    if other:
        vals = [{"value": cell["value"], "place": cell["place"]}] + [{"value": o["value"], "place": o["place"]}
                                                                       for o in other]
        src = _named_source(bound.get("question") or "", vals)
        if src is not None:                              # "according to the rate card": that one first, the other said
            vals.insert(0, vals.pop(src))
        return {**out, "kind": "disagree", "why": "the files disagree", "across": True, "certified": True,
                "values": vals, "places": [v["place"] for v in vals], "source": src is not None}
    if len(hops) == 1 and "cell" in cell["place"]:     # several fit, never one (0149): every binding that certifies
        from . import several
        q = bound.get("question") or ""
        if several.names_another(row, cell, q, want):
            return {**out, "why": "names_another_column", "certified": True}
        if os.environ.get(GUARD) == "all" and _header(q, cell)["widened"]:   # the fallback: no widened answer
            return {**out, "why": "widened", "certified": True}
        if os.environ.get(GUARD) == "1" and (alike := _widened_alike(typed, row, cell, q)):
            return {**out, "why": "widened_ambiguous", "certified": True, "headers": alike}
        got = several.candidates(typed, row, cell, q, want)
        if got is None:                                  # a twin table with no single column of the kind
            return {**out, "why": "twin_unmatched", "certified": True}
        cands = [rc for i, rc in enumerate(got)
                 if i == 0 or _holds_alone(idx, rc[0], rc[1], q, want, run_fn)]
        left = several.separate(q, cands, want)
        if several.elsewhere(typed, q, left, want):
            return {**out, "why": "points_elsewhere", "certified": True}
        if len({W.fold(c["value"]) for _r, c in left}) > 1:
            vals = [{"value": c["value"], "place": c["place"]} for _r, c in left]
            return {**out, "kind": "several", "why": "several fit", "certified": True, "values": vals,
                    "places": [v["place"] for v in vals]}
        if left[0][1] is not cell or len(left) > 1:      # one value: said once, every place named
            cell = left[0][1]
            return {**out, "kind": "answer", "why": None, "value": cell["value"], "type": cell["type"],
                    **_header(q, cell),
                    "certified": True, "similarity": sim, "places": [c["place"] for _r, c in left],
                    "fact": f"{cell['value']} is the {cell['header'].lower()} of {left[0][0]['key']}"}
    places = [hc["place"] for _ht, _hr, hc in hops if hc is not cell] + [cell["place"]]
    return {**out, "kind": "answer", "why": None, "value": cell["value"], "type": cell["type"], "certified": True,
            **_header(bound.get("question") or "", cell),
            "similarity": sim, "places": places, "fact": f"{t.obj} is the {t.rel} of {t.subj}"}


GUARD = "CB_FIRM_WIDEN_GUARD"   # 0149: "1" a widened bind gives no value beside another column of its kind;
                                # "all": no widened answer at all (the fallback); off: unchanged


def _widened_alike(typed, row: dict, cell: dict, question: str) -> list[str]:
    """The headers that could hold a widened bind's value: the bound one and every other column of the row of the
    same kind (not the key, not the thing's own name); empty when the bind isn't widened or none is alike."""
    from . import twins
    from .binder import _own_names
    if not _header(question, cell)["widened"]:
        return []
    k = twins.fine_kind(typed, row, cell)
    names = _own_names(row)
    alike = [c["header"] for c in row["cells"][1:] if c is not cell and c["header"] != cell["header"]
             and W.fold(c["value"]) not in names and twins.fine_kind(typed, row, c) == k]
    return [cell["header"]] + alike if alike else []


def _header(question: str, cell: dict) -> dict:
    """The header a reply answers from, and whether it was widened to (no word of the question is in it): a widened
    reply names its header, so what it says is what the file says under that header (Cowork 19:52)."""
    from . import several
    head = several.tokens(cell["header"])
    return {"header": cell["header"], "widened": not (head & several.tokens(question))}


def _holds_alone(idx, r: dict, c: dict, question: str, want, run_fn) -> bool:
    """Another candidate certified as the first was: the VM's hop, the kind, no echo, its place read again (0149)."""
    from cubbyllm.reasoning.planner import Triple, normalize
    from cubbyllm.reasoning.programs import build_chain_program
    t = Triple(obj=c["value"], rel=c["header"].lower(), subj=r["key"])
    source, fns = build_chain_program([t], [t.rel])
    got = run_fn(source, fns[0]) or {}
    if got.get("similarity") is None or got["similarity"] < TAU_1HOP or normalize(str(got.get("result") or "")) != normalize(t.obj):
        return False
    if (want and c["type"] not in want) or _echo(question, c["value"], want):
        return False
    x = _place_for_check(idx, c)
    return x is not None and check.holds(idx, x)


def _named_source(question: str, vals: list[dict]) -> int | None:
    """The one value whose file the question names by at least two of its name's words ("the rate card")."""
    f = W.bag(question)
    hits = []
    for i, v in enumerate(vals):
        name = v["place"]["file"].rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")
        words = {w for w in W.bag(name) if not w.isdigit()}
        if len(words & f) >= 2:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


def _echo(question: str, value: str, want) -> bool:
    """No echo (Cowork 17:04, r6-010): a value the question itself names is no answer, a yes or no aside."""
    from .binder import YESNO, _named
    v = W.fold(value or "").strip()
    return bool(question) and want != sorted(YESNO) and len(v) >= 3 and _named(W.fold(question), v)
