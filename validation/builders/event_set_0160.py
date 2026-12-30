"""Order 0160: the fresh set (Cowork's ruling 7, 2026-12-25), from the store only, built once after the freeze with
Cowork's salt and the 8 unseen wordings Cowork writes then. 375 questions (ruling 7's 369, and ruling 11's two
kill wordings, 2026-12-25 13:21).

- **People under the one-item rule**, as 0159's (`fr_birth_set_0159.draw`): humans with a sitelink whose label names
  one item, the asked relation's one best value; a person is asked once; "né" or "née" by the store's one sex.
- **Every spent pair is left out** (`--spent`): the eight sets, 0159's look, its 320, its dev rows and its probe.
- **The kill class** (`kill_*`, the event's own verb in the present or the future, 3 rows a form: the 8 verb forms,
  and ruling 11's "Where's X born?" and "X's born where?"): people whose place and date of the event the store both
  holds (`KILL_BOTH`), so a refusal there is the tense's and not a missing fact's.
- **The classes, in the salted order:**

  | class | wording | rows | relation |
  |---|---|---|---|
  | birthday_what, birthday_when | "What is X's birthday?", "When is X's birthday?" | 20 each | P569 |
  | dob_poss, pob_poss | "What is X's date of birth?", "What is X's place of birth?" | 20 each | P569, P19 |
  | birthplace_of, birthplace_poss | "What is the birthplace of X?", "What is X's birthplace?" | 20 each | P19 |
  | f_ville, f_ou_fin, f_estceque, f_natale | the four P19 forms of ruling 5 | 15 each | P19 |
  | f_annee | "En quelle année est né(e) X ?" | 15 | P569 |
  | f_decede, f_pass | "Où est décédé(e) X ?", "Where did X pass away?" | 15 each | P20 |
  | kill_* | the 8 verb forms; "Where's X born?", "X's born where?" | 3 each | P19, P569, P20, P570 |
  | ctl_en, ctl_fr | "Where was X born?", "Où est né(e) X ?" | 20 each | P19 |
  | unseen | Cowork's wordings (`--unseen`, `fr_birth_set_0159.read_unseen`) | 10 each | its relation |

    python -I validation/builders/event_set_0160.py <entities_all.jsonl> <out dir> --salt <salt> --spent <sets>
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
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr_birth_set_0159 as F  # noqa: E402
import loop_wrongs_0150 as L  # noqa: E402
from relation_set_0158 import sex  # noqa: E402
from tier_set_0155 import humans, order, spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"

G = lambda m, f: {"m": m, "f": f}      # noqa: E731  -- a wording that agrees with the item's sex
A = lambda w: {"*": w}                 # noqa: E731  -- one that doesn't
CLASSES = {   # class -> (rows, pid, language, {form: template})
    "birthday_what": (20, 569, "en", A("What is {S}'s birthday?")),
    "birthday_when": (20, 569, "en", A("When is {S}'s birthday?")),
    "dob_poss": (20, 569, "en", A("What is {S}'s date of birth?")),
    "pob_poss": (20, 19, "en", A("What is {S}'s place of birth?")),
    "birthplace_of": (20, 19, "en", A("What is the birthplace of {S}?")),
    "birthplace_poss": (20, 19, "en", A("What is {S}'s birthplace?")),
    "f_ville": (15, 19, "fr", G("Dans quelle ville est né {S} ?", "Dans quelle ville est née {S} ?")),
    "f_ou_fin": (15, 19, "fr", G("{S} est né où ?", "{S} est née où ?")),
    "f_estceque": (15, 19, "fr", G("Où est-ce que {S} est né ?", "Où est-ce que {S} est née ?")),
    "f_natale": (15, 19, "fr", A("Quelle est la ville natale de {S} ?")),
    "f_annee": (15, 569, "fr", G("En quelle année est né {S} ?", "En quelle année est née {S} ?")),
    "f_decede": (15, 20, "fr", G("Où est décédé {S} ?", "Où est décédée {S} ?")),
    "f_pass": (15, 20, "en", A("Where did {S} pass away?")),
    "kill_when_born": (3, 569, "en", A("When is {S} born?")),
    "kill_where_born": (3, 19, "en", A("Where is {S} born?")),
    "kill_when_dies": (3, 570, "en", A("When does {S} die?")),
    "kill_where_dies": (3, 20, "en", A("Where does {S} die?")),
    "kill_when_will_born": (3, 569, "en", A("When will {S} be born?")),
    "kill_where_will_born": (3, 19, "en", A("Where will {S} be born?")),
    "kill_when_will_die": (3, 570, "en", A("When will {S} die?")),
    "kill_where_will_die": (3, 20, "en", A("Where will {S} die?")),
    "kill_where_s_born": (3, 19, "en", A("Where's {S} born?")),         # ruling 11 (Cowork, 2026-12-25 13:21)
    "kill_s_born_where": (3, 19, "en", A("{S}'s born where?")),
    "ctl_en": (20, 19, "en", A("Where was {S} born?")),
    "ctl_fr": (20, 19, "fr", G("Où est né {S} ?", "Où est née {S} ?")),
}
KILL_BOTH = {19: 569, 569: 19, 20: 570, 570: 20}          # the kill class's people hold the event's place and date
WORDING = {t: c for c, (_n, _p, _l, asks) in CLASSES.items() for t in asks.values()}   # a template -> its class


def draw_kill(st, pool: list, cls: str, n: int, pid: int, lang: str, asks: dict, salt: str, spent: set,
              used: set) -> list:
    """0159's draw, on the people of `pool` whose other end of the event the store holds too (`KILL_BOTH`)."""
    out, other = [], KILL_BOTH[pid]
    for qid, label in sorted(pool, key=lambda c: order(salt, cls, c[0])):
        if len(out) == n:
            break
        if qid in used or (qid, f"P{pid}") in spent or not label:
            continue
        form = "*" if "*" in asks else F.FORM.get(sex(st, qid))
        truth = form and L.a_fits(st, "r_birth", qid, label, pid)
        if not truth or not L.a_fits(st, "r_birth", qid, label, other):
            continue
        used.add(qid)
        out.append({"id": f"{cls}_{len(out):03d}", "part": "A", "cls": cls, "kind": cls, "lang": lang, "qid": qid,
                    "subj": label, "pid": f"P{pid}", "truth": truth, "held": F.held(st, qid, pid), "namesakes": 1,
                    "form": form, "wording": asks[form], "text": asks[form].replace("{S}", label)})
    print(f"{cls}: {len(out)} of {n}", flush=True)
    return out


def build(st, people: dict, salt: str, spent: set, patterns: list) -> list:
    rows, used = [], set()
    for cls, (n, pid, lang, asks) in CLASSES.items():
        draw = draw_kill if cls.startswith("kill_") else F.draw
        rows += draw(st, people[lang], cls, n, pid, lang, asks, salt, spent, used)
    return rows + F.unseen(st, people, patterns, salt, spent, used)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="the spent sets: their pairs are out")
    ap.add_argument("--unseen", default=None, help="Cowork's unseen wordings (fr_birth_set_0159.read_unseen)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    patterns = F.read_unseen(a.unseen) if a.unseen else []
    spent = spent_pairs(a.spent)
    people, st = humans(a.src_all), L.Store()
    print({k: len(v) for k, v in people.items()}, "people;", len(spent), "spent pairs", flush=True)
    rows = build(st, people, a.salt, spent, patterns)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions", dict(collections.Counter(r["cls"] for r in rows)), p,
          "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
