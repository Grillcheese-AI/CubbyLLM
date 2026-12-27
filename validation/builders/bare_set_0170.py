"""validation/builders/bare_set_0170.py -- order 0170's sets: fresh subjects asked in the wordings whose reply was the
bare name (item 0's count), in both languages, stratified by wording, from the store only.

**The wordings** (``WORDINGS``, written before any draw, at the freeze): the two that item 0 found bare, 0162's
``unseen_03`` and ``unseen_02``, and one French form of each in the same frame (0170's acceptance: both languages).
No French wording was read bare; the French two are asked because the route misreads them the same way (off, "Pourrais-tu
me donner le lieu de naissance de X ?" is "about Cubby himself" and "Dis-moi la date de naissance de X." small talk).
A French name that starts with a vowel takes "d'" ("d'Elke Blumenthal"); the row keeps its wording.

**The draw** (0159's ``draw``, as 0162's unseen rows were drawn): in each wording, 0109's humans with a sitelink and
a two-word first label in the row's language, in the salted order (`tier_set_0155.order`), the first that fit taken:
the label names the item alone, the property has one best value in the store (the row's ``truth``, frozen), the item
unused in this set and the (item, property) pair unspent (``--spent``: every earlier set). Each subject once.

    python -I validation/builders/bare_set_0170.py <entities_all.jsonl> <out dir> --salt S --per N --spent <sets...>

Beside the set, ``set.meta.json``: the salt, the wordings and their hash, the spent sets by name, the rows by wording.
The set is written with "\\n" line ends and hashed from the file's own bytes.

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr_birth_set_0159 as F  # noqa: E402

__wiring__ = "STANDALONE"

WORDINGS = {   # class -> (property, language, wording); the order is the read order
    "bare_pob_en": ("place of birth", "en", "Could you give me {S}'s place of birth?"),
    "bare_dob_en": ("date of birth", "en", "Tell me {S}'s birthday."),
    "bare_pob_fr": ("place of birth", "fr", "Pourrais-tu me donner le lieu de naissance de {S} ?"),
    "bare_dob_fr": ("date of birth", "fr", "Dis-moi la date de naissance de {S}."),
}
VOWELS = tuple("AEIOUYÀÂÄÉÈÊËÎÏÔÖÙÛÜŸaeiouy")


def elide(text: str, label: str, lang: str) -> str:
    """French "de X" -> "d'X" before a name that starts with a vowel; anything else as handed."""
    if lang == "fr" and label.startswith(VOWELS):
        return text.replace(f"de {label}", f"d'{label}")
    return text


def build(st, people: dict, salt: str, spent: set, per: int) -> list:
    rows, used = [], set()
    for cls, (relation, lang, wording) in WORDINGS.items():
        got = F.draw(st, people[lang], cls, per, F.EVENT[relation], lang, {"*": wording}, salt, spent, used,
                     {"relation": relation, "wording": wording})
        for r in got:
            r["text"] = elide(r["text"], r["subj"], lang)
        rows += got
    return rows


def name_of(path: str) -> str:
    """A set by its last three parts (`event_0162/acceptance/set.jsonl`): no drive in the meta."""
    return "/".join(pathlib.Path(path).parts[-3:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--per", type=int, required=True, help="rows a wording")
    ap.add_argument("--spent", nargs="+", required=True, help="every earlier set: its (item, property) pairs are out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    from tier_set_0155 import humans, spent_pairs
    import loop_wrongs_0150 as L
    spent, people = spent_pairs(a.spent), humans(a.src_all)
    print({k: len(v) for k, v in people.items()}, "people;", len(spent), "spent pairs", flush=True)
    rows = build(L.Store(), people, a.salt, spent, a.per)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
    words = json.dumps(WORDINGS, ensure_ascii=False, sort_keys=True).encode("utf-8")
    meta = {"order": "0170", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "per": a.per,
            "set_sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "wordings": WORDINGS,
            "wordings_sha256": hashlib.sha256(words).hexdigest(), "spent": [name_of(x) for x in a.spent],
            "spent_pairs": len(spent), "rows": len(rows), "by wording": dict(collections.Counter(r["cls"] for r in rows)),
            "row_order": list(WORDINGS)}
    (pathlib.Path(a.out) / "set.meta.json").write_bytes((json.dumps(meta, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(len(rows), "questions", meta["by wording"], p, "sha256", meta["set_sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
