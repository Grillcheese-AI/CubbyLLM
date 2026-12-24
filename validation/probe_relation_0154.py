"""Order 0154: where the asked relation could be placed from the question's own words, against the property table
alone (Wikidata's labels and aliases, English and French, as data). Nothing here is wired; a probe, run by hand:

    python validation/probe_relation_0154.py <set.jsonl> [<set.jsonl> ...]

The subject is given (the set's `subj`, found in the question), so this measures the relation alone.

Version 2 (Cowork's rulings on the proposal, 2026-12-24):
- **The frame comes from the placement:** the run is the longest run the table names that ENDS AT THE JOINT before
  the subject ("of" / "de" ..., 0153's `place_subject.OF`). A question that puts no joint before its subject places
  nothing ("form").
- **One property, by the label first (ruling 2):** a run that is a property's label (either language) is that
  property, whatever it is also an alias of; a run that is no label and exactly one property's alias is that
  property; anything else is "several".
- **A word left over stops it (ruling 3),** read two ways, both counted: (a) any word outside the subject, the run and
  `plan_verify._FRAME_AND_JOINT`; (b) only a left-over digit or a word of some label or alias in the table.

Version 3 (Cowork, 13:55): reading (b) is the rule; and **the word right before the run** has to be an article, a
question word or the copula -- `_FRAME_AND_JOINT` less 0153's joints (`OF`) -- or the run starts the question ("c").
A joint there ("chef DU gouvernement", "pays DE naissance") or any other word ("FORMER capital") stops it. Elided
forms split as words do here: "l'ancienne" is "l" + "ancienne" (so the run's own neighbour is "ancienne"), and
"d'" is "d", a joint. Each rule is counted on the wrong placements it stops and on the right ones it stops.
"""
from __future__ import annotations

import collections
import json
import re
import sys

from cubbyllm.reasoning.place_subject import OF
from cubbyllm.reasoning.plan_verify import _FRAME_AND_JOINT
from cubbyllm.reasoning.planner import normalize
from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE

__wiring__ = "STANDALONE"


def words(s: str) -> list[str]:
    return re.sub(r"[^\w]+", " ", s.lower()).split()     # accents kept: the table's keys keep them


def table():
    t = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))
    label, by_label, by_alias, vocab = {}, collections.defaultdict(set), collections.defaultdict(set), set()
    for pid, p in t["properties"].items():
        label[pid] = p["label"].get("en")
        for lang in ("en", "fr"):
            if p["label"].get(lang):
                by_label[normalize(p["label"][lang])].add(pid)
            for a in p["aliases"].get(lang, []):
                by_alias[normalize(a)].add(pid)
        for text in [*(p["label"].values()), *(a for v in p["aliases"].values() for a in v)]:
            vocab.update(words(text))
    return t, label, by_label, by_alias, vocab


def place(T, text: str, subj: str):
    """{case, pid, run, left} for one question; case: form / none / label / alias / several."""
    _, label, by_label, by_alias, vocab = T
    w, sw = words(text), words(subj)
    at = next((i for i in range(len(w) - len(sw) + 1) if w[i:i + len(sw)] == sw), None)
    if at is None or at == 0 or w[at - 1] not in OF:
        return {"case": "form"}
    j = at - 1                                            # the joint; the run ends right before it
    for n in range(min(6, j), 0, -1):
        run = " ".join(w[j - n:j])
        key = normalize(run)
        lab, ali = by_label.get(key, set()), by_alias.get(key, set())
        if not lab and not ali:
            continue
        if len(lab) == 1:
            case, pid = "label", next(iter(lab))
        elif not lab and len(ali) == 1:
            case, pid = "alias", next(iter(ali))
        else:
            return {"case": "several", "run": run, "props": sorted(lab or ali)}
        rest = w[:j - n] + w[at + len(sw):]               # outside the run, the joint and the subject
        left_a = [x for x in rest if x not in _FRAME_AND_JOINT]
        left_b = [x for x in left_a if x.isdigit() or x in vocab]
        prev = w[j - n - 1] if j - n > 0 else None        # the word right before the run (None: it starts the question)
        stop_c = prev is not None and (prev not in _FRAME_AND_JOINT or prev in OF)
        return {"case": case, "pid": pid, "run": run, "left_a": left_a, "left_b": left_b, "prev": prev, "stop_c": stop_c}
    return {"case": "none"}


def main(paths: list[str]) -> None:
    T = table()
    print(f"property table: {T[0].get('source')}, fetched {T[0].get('fetched')}, {T[0].get('n_properties')} properties")
    for path in paths:
        c, ex, rules = collections.Counter(), {}, collections.Counter()
        for line in open(path, encoding="utf-8"):
            q = json.loads(line)
            r = place(T, q["text"], q["subj"])
            k = r["case"]
            if k in ("label", "alias"):
                ok = r["pid"] == q["pid"]
                b, cc = bool(r["left_b"]), r["stop_c"]
                for name, hit in (("b", b), ("c", cc)):
                    if hit:
                        rules[(name, "right" if ok else "wrong")] += 1
                k += (": right" if ok else f": WRONG ({r['pid']})") + (" -> placed" if not (b or cc) else
                     " -> stopped by " + "+".join(x for x, h in (("b", b), ("c", cc)) if h))
            c[(q["lang"], q["pid"], k)] += 1
            ex.setdefault((q["lang"], q["pid"], k), (q["text"], r))
        print(f"== {path}")
        for key, v in sorted(c.items()):
            print(f"  {v:3d} {key[0]} {key[1]} ({T[1][key[1]]}): {key[2]}")
        print("  by rule: " + ", ".join(f"{x} stops {v} {y}" for (x, y), v in sorted(rules.items())) if rules else "  by rule: none stop")
        for key, (t, r) in sorted(ex.items()):
            if not key[2].endswith("right -> placed"):
                print(f"  e.g. {key}: {t!r} -> {r}")


if __name__ == "__main__":
    main(sys.argv[1:])
