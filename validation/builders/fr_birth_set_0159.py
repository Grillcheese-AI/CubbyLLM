"""Order 0159: the fresh set (Cowork's ruling 5, 2026-12-25), from the store only, built once after the freeze with
Cowork's salt and the unseen wordings Cowork writes then.

- **People under the one-item rule:** humans with a sitelink whose first label is two plain words (0155's draw), the
  label naming one item (`Store.items(label) == {qid}`), the asked relation's one best value. A person is asked once.
- **Every spent pair is left out:** a (Q-id, property) any of the eight spent sets asked (0150, 0152, 0153, 0154, 0156,
  0157, 0158 and 0155's 206), their made names' sources too, and the look's 10 (`look_0159.py`, ruling 9).
- **The classes, in the salted order:**

  | class | wording | rows | relation |
  |---|---|---|---|
  | seen_ne | "Où est né(e) X ?" | 30 | P19 |
  | seen_mort | "Où est mort(e) X ?" | 30 | P20 |
  | seen_inv | "Où X est-il né / est-elle née ?" | 30 | P19 |
  | seen_noun | "Quel est le lieu de naissance de X ?" | 30 | P19 |
  | ctl_en | "Where was X born?" | 20 | P19 |
  | ctl_fr | "Quel était le lieu de naissance de X ?" | 20 | P19 |
  | present | "De quoi est fait X ?" | 20 | P186 (an item the store says is made of one of `MATERIALS`) |
  | date_ne, date_inv, date_noun | "Quand est né(e) X ?", "Quand X est-il né / est-elle née ?", "Quelle est la date de naissance de X ?" | 20 each | P569 |
  | unseen | Cowork's wordings (`--unseen`) | each entry's `rows` | its relation |

- **The present class's items** come from the store's reverse lookup (`pointing_at`, at most 100,000 hits a
  value) on 32 common materials: the entities file keeps a fixed set of properties and P186 is not one of them. Its
  label is the item's French label, under the same one-item rule, and it begins with a capital letter and has at
  most four words (ruling 9: the pool holds artworks with long titles in lower case, which the placement doesn't
  read as a name, so they never reach the time check the class reads). The wording is "fait" on every row: the
  store does not say a noun's grammatical gender, and the time check's forms hold "fait" and "faite" alike.
- Each row keeps its truth (the one best value) and every value the store holds for the relation (`held`).
- "né" or "née", "mort" or "morte", "il" or "elle" by the item's sex (P21), as 0155's builder did: a wording with
  two forms draws only people whose sex the store states once.
- **The unseen wordings' input** (`read_unseen`, the shape of Cowork's 09:27 note): a JSON list of entries, each
  `{"lang", "relation", "rows", "m", "f"}`. `relation` is one of the four event relations by its English label;
  `lang` is "fr" or "en"; `rows` a positive number; `m` (masculine or unknown) and `f` (feminine) each hold `{S}`
  once and no other `{...}`, the same where nothing agrees (then the item's sex is not asked). An entry that breaks
  a rule stops the build, with its number. A row keeps its entry's `m` as its `wording` (the scorer's key).

    python -I validation/builders/fr_birth_set_0159.py <entities_all.jsonl> <out dir> --salt <salt> --spent <8 sets + the look>
        [--unseen <wordings.json>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop_wrongs_0150 as L  # noqa: E402
from relation_set_0158 import sex  # noqa: E402
from tier_set_0155 import humans, order, spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

# class -> (rows, pid, language, {form: template}); a template keyed "m" / "f" asks for the item's sex, "*" does not
CLASSES = {
    "seen_ne": (30, 19, "fr", {"m": "Où est né {S} ?", "f": "Où est née {S} ?"}),
    "seen_mort": (30, 20, "fr", {"m": "Où est mort {S} ?", "f": "Où est morte {S} ?"}),
    "seen_inv": (30, 19, "fr", {"m": "Où {S} est-il né ?", "f": "Où {S} est-elle née ?"}),
    "seen_noun": (30, 19, "fr", {"*": "Quel est le lieu de naissance de {S} ?"}),
    "ctl_en": (20, 19, "en", {"*": "Where was {S} born?"}),
    "ctl_fr": (20, 19, "fr", {"*": "Quel était le lieu de naissance de {S} ?"}),
    "present": (20, 186, "fr", {"*": "De quoi est fait {S} ?"}),
    "date_ne": (20, 569, "fr", {"m": "Quand est né {S} ?", "f": "Quand est née {S} ?"}),
    "date_inv": (20, 569, "fr", {"m": "Quand {S} est-il né ?", "f": "Quand {S} est-elle née ?"}),
    "date_noun": (20, 569, "fr", {"*": "Quelle est la date de naissance de {S} ?"}),
}
EVENT = {"place of birth": 19, "place of death": 20, "date of birth": 569, "date of death": 570}
FORM = {"fr": "m", "fr_f": "f"}                            # relation_set_0158.sex's answer -> the template's key
TOKEN = re.compile(r"\{([^{}]*)\}")
MATERIALS = ("Q287 Q677 Q11427 Q40861 Q34095 Q22731 Q41177 Q22657 Q40089 Q11469 Q897 Q1090 Q753 Q23757 Q13085 Q11472 "
             "Q4259259 Q130693 Q45621 Q663 Q11474 Q286 Q42329 Q11457 Q37681 Q60424 Q82001 Q483269 Q296955 Q12321255 "
             "Q744 Q33526").split()   # wood, iron, steel, marble, bronze, stone, ... oil paint, canvas, nickel, stucco


def read_unseen(path: str) -> list:
    """Cowork's unseen wordings, checked entry by entry (the module doc's rules)."""
    try:
        entries = json.load(open(path, encoding="utf-8"))
    except ValueError:
        raise SystemExit(f"{path}: not JSON")
    if not isinstance(entries, list):
        raise SystemExit(f"{path}: not a JSON list")
    out = []
    for n, e in enumerate(entries, 1):
        e = e if isinstance(e, dict) else {}
        pats = [e.get("m"), e.get("f")]
        why = ("not an object with m and f" if not all(isinstance(p, str) for p in pats) else
               "{S} not once in m and f" if any(TOKEN.findall(p) != ["S"] for p in pats) else
               f"relation not one of {sorted(EVENT)}" if e.get("relation") not in EVENT else
               "lang not fr or en" if e.get("lang") not in ("fr", "en") else
               "rows not a positive number" if not (type(e.get("rows")) is int and e["rows"] > 0) else None)
        if why:
            raise SystemExit(f"{path}: entry {n}: {why}")
        out.append({k: e[k] for k in ("lang", "relation", "rows", "m", "f")})
    return out


def present_label(label: str) -> bool:
    """Ruling 9: the present class's label begins with a capital letter and has at most four words."""
    return label[:1].isupper() and len(label.split()) <= 4


def held(st, qid: str, pid: int) -> list:
    """Every value the store holds for the relation, its best one and the others (the scorer's "another value held")."""
    return [v for v in (L.value_of(st, qid, x) for x in st.truthy(qid, pid)) if v]


def draw(st, pool: list, cls: str, n: int, pid: int, lang: str, asks: dict, salt: str, spent: set, used: set,
         extra: dict | None = None) -> list:
    """`n` rows of the class from `pool` ([(qid, label)]) in the salted order: an unused, unspent item whose label
    names it alone and whose relation has one best value; a gendered wording only where the store states the sex."""
    out = []
    for qid, label in sorted(pool, key=lambda c: order(salt, cls, c[0])):
        if len(out) == n:
            break
        if qid in used or (qid, f"P{pid}") in spent:
            continue
        label = label or st.label(qid, lang)                # the present class's pool carries no label
        if not label or (pid == 186 and not present_label(label)):
            continue
        form = "*" if "*" in asks else FORM.get(sex(st, qid))
        if form is None:
            continue
        truth = L.a_fits(st, "r_birth", qid, label, pid)
        if not truth:
            continue
        used.add(qid)
        out.append({"id": f"{cls}_{len(out):03d}", "part": "A", "cls": cls, "kind": cls, "lang": lang, "qid": qid,
                    "subj": label, "pid": f"P{pid}", "truth": truth, "held": held(st, qid, pid), "namesakes": 1,
                    "form": form,
                    "wording": asks[form], "text": asks[form].replace("{S}", label),
                    **(extra or {})})
    print(f"{cls}: {len(out)} of {n}", flush=True)
    return out


def made_pool(st) -> list:
    """[(qid, None)]: every item the store says is made of one of `MATERIALS` (a truthy P186), once, by Q-id."""
    got = set()
    for m in MATERIALS:
        hits = (st.ask({"op": "pointing_at", "value": m, "limit": 100000}) or {}).get("hits", [])
        got |= {subj for pid, subj, rank, _best in hits if pid == 186 and rank != 0}
    return [(q, None) for q in sorted(got)]


def unseen(st, people: dict, entries: list, salt: str, spent: set, used: set) -> list:
    out = []
    for k, e in enumerate(entries):
        asks = {"*": e["m"]} if e["m"] == e["f"] else {"m": e["m"], "f": e["f"]}
        rows = draw(st, people[e["lang"]], f"unseen_{k:02d}", e["rows"], EVENT[e["relation"]], e["lang"], asks, salt,
                    spent, used, {"relation": e["relation"]})
        for r in rows:
            r.update(cls="unseen", kind="unseen", wording=e["m"])
        out += rows
    return out


def build(st, people: dict, made: list, salt: str, spent: set, patterns: list) -> list:
    rows, used = [], set()
    for cls, (n, pid, lang, asks) in CLASSES.items():
        pool = made if pid == 186 else people[lang]
        rows += draw(st, pool, cls, n, pid, lang, asks, salt, spent, used)
    return rows + unseen(st, people, patterns, salt, spent, used)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="the eight spent sets and the look's: their pairs are out")
    ap.add_argument("--unseen", default=None, help="Cowork's unseen wordings (read_unseen)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    patterns = read_unseen(a.unseen) if a.unseen else []
    spent = spent_pairs(a.spent)
    people, st = humans(a.src_all), L.Store()
    made = made_pool(st)
    print({k: len(v) for k, v in people.items()}, "people;", len(made), "items made of a material;", len(spent),
          "spent pairs", flush=True)
    rows = build(st, people, made, a.salt, spent, patterns)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions", dict(collections.Counter(r["cls"] for r in rows)), p,
          "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
