"""cubbyllm/reasoning/worlds_agree_rules.py -- whether a name-keyed world's value and the Wikidata store's value for one
subject and one property disagree (order 0163, items 2, 2b, 2c and 2d). The census's rules (`validation/census_0163.py`,
`census_places_0163.py`), moved here so the walk can use them, with the spelling rule 2d added.

The store handle `st` offers ``items(text)`` (the ids its name index names by ``text`` exactly or with punctuation
folded) and ``entity(qid)`` (the item's record: ``names`` as ``[lang, rank, text]``, ``statements``, ``nodes``), as
`cubby_serve.board.store_client.relation_store` gives them.

- **Items** (`item_kind`), one world's value against the store's values for the property:
  - `same`: the value's words equal one of a store value's EN, FR or mul labels or aliases (`norm`); or begin with
    one and go on with its containers' names only, its P131 chain or its P17 (`contained`);
  - `spelling` (2d): the same once case, spaces, hyphens and apostrophes are taken out, against the store item's own
    labels and aliases only, after its containers' names are taken off the end ("Mc Keesport Pennsylvania");
  - `more words`: begins with a store value's name and goes on with words the store does not confirm, and those words
    are no other place's whole name. No conflict until a ruling (Cowork, 03:25);
  - for places (2b): `the store's name, then another place` (the words left name a place outside the chain:
    "Kennington Surrey England"); `nested` (a place the value names lies inside the store's in its P131 chain, or
    the other way: no conflict); `side by side`; `unresolved` (the value names no place in the store);
  - for an item that is no place: `differ`.
- **Dates** (`date_kind`): `same` at the store's precision as the walk says it (`say_time`: a Julian date as its
  year), `coarser` when the world gives fewer parts and those agree (no conflict), else `differ`. Order 0169
  (``CB_DATE_PRECISION=1``): the store's date at its own precision, a century included, and the two met at the
  coarser precision (`worlds_agree_precision`; `finer`, the world's inside the store's, is no conflict).
- **The subject in doubt** (2c, `doubt`): the store item and the world's subject disagree on another identifying
  property both hold: for an item value, the date of birth, else of death; for a date, the place of birth, else of
  death. Place against place takes nesting as agreement.

Wired: WIRED (`worlds_agree.check`).
"""
from __future__ import annotations

import re
import unicodedata

__wiring__ = "WIRED"

AGREE = ("same", "spelling", "more words", "nested", "coarser", "finer")    # "finer": order 0169's flag only
CONSTRAINTS = {"Q19474404": "single value", "Q52060874": "single best value"}
IDENT = {"item": ("P569", "P570"), "date": ("P19", "P20")}
ISO = re.compile(r"^(-?\d{1,4})(?:-(\d{2}))?(?:-(\d{2}))?$")
SAID = re.compile(r"^(?:(?:(\d{1,2}) )?([A-Z][a-z]+) )?(\d{1,4})( BC)?$")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
_NON = re.compile(r"[^a-z0-9]+")


def norm(s) -> str:
    """Accents to ascii, lower case, every run of other characters one space (the scorer's `norm`)."""
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(_NON.sub(" ", t).split())


def squash(s) -> str:
    """2d: `norm` with its spaces taken out (hyphens and apostrophes are spaces there already)."""
    return norm(s).replace(" ", "")


def ent(s: dict) -> str | None:
    """A statement's item value; None for a date, a string, or a bare "somevalue" / "novalue"."""
    v = s.get("value")
    return v.get("entity") if isinstance(v, dict) else None


def truthy(st, qid: str, pid: str) -> list:
    n = int(pid[1:])
    return [s for s in (st.entity(qid) or {}).get("statements") or [] if s.get("pid") == n and s.get("rank") != 0]


def names(st, qid: str) -> list:
    return sorted({t for lang, rank, t in (st.entity(qid) or {}).get("names") or [] if lang in ("en", "fr", "mul") and rank < 2})


def single(st, pid: str) -> bool:
    """Item 2: the property carries the single-value or the single-best-value constraint in the store."""
    return any(ent(s) in CONSTRAINTS for s in truthy(st, pid, "P2302"))


def as_date(text) -> tuple | None:
    """(year, month or None, day or None) of a date as a world writes it ("1848-03-10") or as one is said
    ("16 April 1635", "86 BC")."""
    t = str(text or "").strip()
    m = ISO.match(t)
    if m:
        return int(m.group(1)), int(m.group(2)) if m.group(2) else None, int(m.group(3)) if m.group(3) else None
    m = SAID.match(t)
    if not m or (m.group(2) and m.group(2) not in MONTHS):
        return None
    return (int(m.group(3)) * (-1 if m.group(4) else 1), MONTHS.index(m.group(2)) + 1 if m.group(2) else None,
            int(m.group(1)) if m.group(1) else None)


def store_values(st, qid: str, pid: str) -> list:
    """The item's truthy values of the property: ``{"id", "names"}`` for an item, ``{"date", "said"}`` for a date."""
    from ..worlds.wd_store_values import say_time
    from . import worlds_agree_precision as P            # order 0169 (CB_DATE_PRECISION=1): at the store's precision
    out, nodes = [], (st.entity(qid) or {}).get("nodes") or {}
    for s in truthy(st, qid, pid):
        v = s.get("value") if isinstance(s.get("value"), dict) else {}
        if "entity" in v:
            out.append({"id": v["entity"], "names": names(st, v["entity"])})
        elif "typed" in v and v["typed"][1:] == ["xsd:dateTime"] and P.on():
            got = P.store_value(v["typed"][0], nodes.get(s.get("value_node") or ""))
            out += [got] if got else []
        elif "typed" in v and v["typed"][1:] == ["xsd:dateTime"]:
            said = say_time(v["typed"][0], nodes.get(s.get("value_node") or ""))
            if said and as_date(said):
                out.append({"date": as_date(said), "said": said})
    return out


def date_kind(value, store: list) -> str:
    from . import worlds_agree_precision as P            # order 0169 (CB_DATE_PRECISION=1): met at the coarser
    if P.on():
        return P.meet(value, store)
    w = as_date(value)
    if w is None:
        return "differ"
    out = []
    for s in store:
        parts = [i for i in range(3) if s["date"][i] is not None]
        if any(w[i] is None for i in parts):
            out.append("coarser" if all(w[i] == s["date"][i] for i in parts if w[i] is not None) else "differ")
        else:
            out.append("same" if all(w[i] == s["date"][i] for i in parts) else "differ")
    return "same" if "same" in out else "coarser" if "coarser" in out else "differ"


def chain(st, qid: str, depth: int = 12) -> set:
    """The items above one in the store's P131 chain."""
    out, todo = set(), [qid]
    for _ in range(depth):
        todo = [c for q in todo for s in truthy(st, q, "P131") if (c := ent(s)) and c not in out]
        out.update(todo)
    return out


def containers(st, qid: str, depth: int = 8) -> tuple:
    """(names, ids) of an item's P131 chain and the P17 of each item in it."""
    out, seen, todo = [], {qid}, [qid]
    for _ in range(depth):
        nxt = []
        for q in todo:
            for s in truthy(st, q, "P131") + truthy(st, q, "P17"):
                c = ent(s)
                if c and c not in seen:
                    seen.add(c)
                    out += names(st, c)
                    nxt += [c] if s.get("pid") == 131 else []
        todo = nxt
    return out, seen - {qid}


def contained(rest: list, cnames: list) -> bool:
    """Whether the words are, whole, a run of the containers' names."""
    cut = [n.split() for n in {norm(x) for x in cnames} - {""}]

    def at(i: int) -> bool:
        return i == len(rest) or any(rest[i:i + len(c)] == c and at(i + len(c)) for c in cut)
    return at(0)


def is_place(st, qid: str) -> bool:
    return bool(truthy(st, qid, "P131") or truthy(st, qid, "P17"))


def places_of(st, value: str) -> list:
    """The places a value names: its whole name's, else its longest leading run's that names any."""
    words = str(value).split()
    for k in range(len(words), 0, -1):
        got = [q for q in st.items(" ".join(words[:k])) if is_place(st, q)]
        if got:
            return got
    return []


def item_kind(st, value: str, store: list) -> str:
    """One world's item value against the store's item values (the module doc's kinds)."""
    v = norm(value)
    words, starts, other = v.split(), False, False
    for s in store:
        own = {norm(x) for x in s["names"]} - {""}
        if v in own:
            return "same"
        cnames, cids = containers(st, s["id"])
        flat = {squash(x) for x in own}
        for k in range(len(words), 0, -1):              # the containers' names off the end, then each head (2d)
            if contained(words[k:], cnames) and (" ".join(words[:k]) in own or "".join(words[:k]) in flat):
                return "same" if " ".join(words[:k]) in own else "spelling"
        for n in own:
            if v.startswith(n + " "):
                starts = True
                rest = v[len(n) + 1:]
                other = other or any(is_place(st, q) for q in set(st.items(rest)) - cids)
    if starts:                                           # the words left: another place's whole name, else unconfirmed
        return "the store's name, then another place" if other else "more words"
    if not all(is_place(st, s["id"]) for s in store):
        return "differ"
    found = places_of(st, value)
    if any(p == s["id"] or s["id"] in chain(st, p) or p in chain(st, s["id"]) for p in found for s in store):
        return "nested"
    return "side by side" if found else "unresolved"


def kind(st, value: str, store: list) -> str:
    if not store:
        return "not compared"
    return date_kind(value, store) if "date" in store[0] else item_kind(st, value, store)


def doubt(st, qid: str, facts: dict, what: str) -> str:
    """2c: "in doubt", "agrees" or "not both held", on the first identifying property both hold. `facts`: the
    world's values for the subject by property id; `what`: "item" or "date", the kind of the property asked."""
    for pid in IDENT[what]:
        theirs, ours = facts.get(pid) or [], store_values(st, qid, pid)
        if theirs and ours:
            return "agrees" if any(kind(st, w, ours) in AGREE for w in theirs) else "in doubt"
    return "not both held"


__all__ = ["AGREE", "as_date", "doubt", "kind", "norm", "single", "squash", "store_values"]
