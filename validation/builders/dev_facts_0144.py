"""dev_facts_0144 -- order 0144, step 2: the small session's development facts (approved, Cowork 2026-12-25 22:43).

  python validation/builders/dev_facts_0144.py draw --out <draw.txt>
  python validation/builders/core_facts_0144.py --entities <draw.txt> --pilot 26000 --out <facts.local.jsonl>
  python validation/builders/dev_facts_0144.py labels --facts <facts.local.jsonl> --out <labels.json>
  python validation/builders/articles_0144.py --labels <labels.json> --text <wiki_en.txt> --text-fr <wiki_fr.txt> \
      --gb 8 [--langs en|fr] --out <articles_dev.local.json>       (all the text; one language a process)
  python validation/builders/dev_facts_0144.py build --facts <facts.local.jsonl> --tokenizer <tokenizer.json> \
      --work <folder> --articles <table.local.json> [<table>...] [--eval <file> ...]   (tables merged)

- **draw:** the top 200,000 of the sitelinks ranking, ordered by SHA-256 of ``0144:dev:144:<Q>``, without 0109's
  held entities (SHA-256 of ``0109:entity:<Q>`` starts ``00``). The facts builder walks it by the main set's rules.
- **build:** the first 21,500 entities with a fact, in the draw's order. A fact whose text names another model
  (``shard_0109.OTHERS``) is left out first, and so is a shown fact with a training sentence that shares a held
  set's n-gram (``dev_facts_checks_0144.grams_of``): a test's answer can be an entity's name.
  - Position i < 19,500 is shown: ``TIERS[i % 3]`` exposures a fact, in ``ARMS[(i // 3) % 4]`` (half both
    languages, a quarter English only, a quarter French only). A French-only entity with a fact lacking a French
    label goes to English only. A fact with one language's label alone is shown in that language alone (one with
    no English label in an English-only entity is not shown, and counted).
  - The last 2,000 entities are never shown.
  - A fact's exposures split evenly over its languages. An entity's document j in a language holds each of its
    facts that has an exposure j there, one a line, in a seeded order. Fact k uses training frame (j + k) mod the
    frames it can be said in, so the frames cycle. The documents are shuffled across entities.
  - The questions: every kept fact, shown or never shown, in each language it can be said in, in its property's 2
    held-out frames (``read_0144_facts.py`` reads them). A question whose sentence is also a trained line is left
    out and counted, and so is a never-shown fact a namesake's shown fact says word for word.
  - The checks (``dev_facts_checks_0144``) run on the written text and stop the build on a failure.
  - ``dev_facts_fill_0144``: an uncovered subject of a class measured to take no article (persons; Latin taxon names)
    takes none, counted; the shard's held-out tail holds only the entities past the first 21,500.
- Writes ``dev_facts.u32`` (each document ended by ``</s>``). The world line is added at staging
  (``world_lines_0144``, source ``dev_facts``). Also ``dev_facts_questions.local.jsonl`` and ``dev_facts_meta.json``
  (counts only).

Wired: STANDALONE (the 0144 shard build; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev_facts_fill_0144 as G  # noqa: E402
import frames_0144 as F  # noqa: E402

__wiring__ = "STANDALONE"

TOP, N_ENT, N_SHOWN, SEED = 200_000, 21_500, 19_500, 144
TIERS = (30, 60, 100)
ARMS = (("en", "fr"), ("en", "fr"), ("en",), ("fr",))


def dev_key(q: str, seed: int = SEED) -> str:
    return hashlib.sha256(f"0144:dev:{seed}:{q}".encode()).hexdigest()


def held_0109(q: str) -> bool:
    return hashlib.sha256(f"0109:entity:{q}".encode()).hexdigest().startswith("00")


def draw(wp, top: int = TOP, seed: int = SEED) -> list[str]:
    """The top ``top`` items by Wikipedias, 0109's held ones out, in the seeded hash's order."""
    import numpy as np
    qs = [f"Q{int(i)}" for i in np.argsort(-np.asarray(wp), kind="stable")[:top]]
    return sorted((q for q in qs if not held_0109(q)), key=lambda q: dev_key(q, seed))


def said(f: dict, text: str, lang: str, arts) -> tuple[str, str, str] | None:
    """(sentence, the sentence up to the value with its separator, value), or None when it can't be said."""
    if not f.get(f"value_{lang}") or not (f.get("subject_en") or lang == "fr" and f.get("subject_fr")):
        return None                                  # no label to say it with (a French one falls back to English)
    got = F.say(f, text, lang, arts, G.bare_subject(f, lang, arts))
    if got is None:
        return None
    sentence, _p, value = got
    if "{" in sentence or "}" in sentence:          # a slot left unfilled ({un} without the article table)
        return None
    cut = sentence.rfind(value)
    return (sentence, sentence[:cut], value) if cut > 0 else None


def entities(rows, others=None) -> tuple[dict, collections.Counter]:
    """q -> its facts, in the facts file's order, a fact naming another model left out."""
    by, n = {}, collections.Counter()
    for r in rows:
        text = " ".join(str(r.get(k) or "") for k in ("value_en", "value_fr", "subject_en", "subject_fr"))
        if others is not None and others.search(text):
            n["left_out_other_model"] += 1
            continue
        by.setdefault(r["q"], []).append(r)
    return by, n


def assign(by: dict, n_ent: int = N_ENT, n_shown: int = N_SHOWN) -> dict:
    """q -> (tier, languages); a never-shown entity's tier is None."""
    plan = {}
    for i, (q, fs) in enumerate(list(by.items())[:n_ent]):
        if i >= n_shown:
            plan[q] = (None, ())
            continue
        langs = ARMS[(i // 3) % 4]
        if langs == ("fr",) and not all(f.get("value_fr") for f in fs):
            langs = ("en",)
        plan[q] = (TIERS[i % 3], langs)
    return plan


def fkey(q: str, k: int) -> str:
    return f"{q}:{k}"


def lines_of(by: dict, plan: dict, arts, banned=None) -> tuple[dict, dict, collections.Counter, set]:
    """(q, lang) -> [(fact key, exposures, its training sentences)], the exposures by (key, lang), counts, and the
    facts left out because a training sentence of theirs is ``banned`` (it shares a held set's n-gram)."""
    per, expo, n, out = {}, {}, collections.Counter(), set()
    for q, (tier, langs) in plan.items():
        if tier is None:
            continue
        for k, f in enumerate(by[q]):
            fl = [lang for lang in langs if f.get(f"value_{lang}")]
            if banned is not None and any(banned(s[0]) for lang in fl for t in F.train(f["pid"], lang)
                                          for s in [said(f, t, lang, arts)] if s):
                n["left_out_held_set_text"] += 1
                out.add(fkey(q, k))
                continue
            for lang in fl:
                ss = [s[0] for s in (said(f, t, lang, arts) for t in F.train(f["pid"], lang)) if s]
                if not ss:
                    n[f"unsayable_{lang}"] += 1
                    continue
                e = tier // len(fl)
                per.setdefault((q, lang), []).append((fkey(q, k), e, ss))
                expo[(fkey(q, k), lang)] = e
    return per, expo, n, out


def units(per: dict, seed: int = SEED) -> list[tuple[str, str, int]]:
    """Every document as (entity, language, j), shuffled across entities."""
    out = [(q, lang, j) for (q, lang), fs in per.items() for j in range(max(e for _, e, _ in fs))]
    random.Random(seed).shuffle(out)
    return out


def lines_keys(per: dict, q: str, lang: str, j: int, seed: int = SEED) -> list[tuple[str, str]]:
    """The document's (line, fact key) pairs, in its seeded order."""
    fs = per[(q, lang)]
    pairs = [(ss[(j + i) % len(ss)], key) for i, (key, e, ss) in enumerate(fs) if j < e]
    random.Random(f"{seed}:{q}:{lang}:{j}").shuffle(pairs)
    return pairs


def document(per: dict, q: str, lang: str, j: int, seed: int = SEED) -> str:
    return "\n".join(line for line, _k in lines_keys(per, q, lang, j, seed))


def questions(by: dict, plan: dict, expo: dict, trained: set, arts, skip=frozenset()) -> tuple:
    out, n = [], collections.Counter()
    for q, (tier, _langs) in plan.items():
        for k, f in enumerate(by[q]):
            key = fkey(q, k)
            if key in skip:                          # left out for a held set's text: not read either
                continue
            shown = [lang for lang in ("en", "fr") if expo.get((key, lang))]
            if tier is not None and not shown:
                n["shown_entity_fact_never_said"] += 1
                continue
            for lang in ("en", "fr"):
                for h, t in enumerate(F.held(f["pid"], lang)):
                    s = said(f, t, lang, arts)
                    if s is None:
                        n["held_unsayable"] += bool(f.get(f"value_{lang}"))
                        continue
                    if s[0] in trained:
                        n["held_is_a_trained_line"] += 1
                        continue
                    out.append({"fact": key, "q": q, "pid": f["pid"], "kind": f["kind"], "lang": lang, "frame": h,
                                "shown": shown, "tier": tier, "ended": bool(f.get("ended")),
                                "sentence": s[0], "prompt": s[1], "value": s[2]})
    return out, n


def build(rows, arts, others=None, n_ent: int = N_ENT, n_shown: int = N_SHOWN, seed: int = SEED,
          banned=None, drop=frozenset()) -> dict:
    """``drop``: entities left out before the tiers are drawn (fictional ones, `fiction_in_reality_0144`: the shard
    is tagged reality), so the next in the draw's order take their places."""
    by, n = entities(rows, others)
    n["left_out_dropped_entities"] = sum(q in drop for q in by)
    by = {q: fs for q, fs in by.items() if q not in drop}
    arts, art_rep = G.with_defaults(by, arts)
    plan = assign(by, n_ent, n_shown)
    per, expo, n2, out = lines_of(by, plan, arts, banned)
    G.added(per, by, arts, art_rep)
    trained = {s for fs in per.values() for _k, _e, ss in fs for s in ss}
    qs, n3 = questions(by, plan, expo, trained, arts, out)
    never = {}                                       # a never-shown fact -> its training sentences
    for q, (t, _l) in plan.items():
        if t is None:
            for k, f in enumerate(by[q]):
                never[fkey(q, k)] = {s[0] for lang in ("en", "fr") for x in F.train(f["pid"], lang)
                                     for s in [said(f, x, lang, arts)] if s}
    same = {key for key, ss in never.items() if ss & trained}   # a namesake's shown fact says it word for word
    n3["never_shown_said_by_a_namesake"] = len(same)
    qs = [q for q in qs if q["fact"] not in same]
    never = set().union(*(ss for key, ss in never.items() if key not in same)) if never else set()
    avoid = trained | never | {q["sentence"] for q in qs}
    tail, n4 = G.tail_per(by, list(by)[n_ent:], arts, said, avoid, banned)
    return {"by": by, "plan": plan, "per": per, "expo": expo, "units": units(per, seed), "questions": qs,
            "never_train_sentences": never, "tail": tail, "default_article": art_rep, "counts": n + n2 + n3 + n4}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw")
    d.add_argument("--out", required=True)
    d.add_argument("--counts", default=None, help="wikipedias_per_item.npy (default: beside the store)")
    lb = sub.add_parser("labels")
    lb.add_argument("--facts", required=True)
    lb.add_argument("--out", required=True)
    b = sub.add_parser("build")
    for k in ("--facts", "--tokenizer", "--work"):
        b.add_argument(k, required=True)
    b.add_argument("--articles", nargs="*", default=[], help="counted tables (articles_0144.py --out), merged")
    b.add_argument("--eval", nargs="*", default=[], help="held and test sets whose text no line may share")
    b.add_argument("--n-ent", type=int, default=N_ENT)
    b.add_argument("--n-shown", type=int, default=N_SHOWN)
    b.add_argument("--drop", default=None, help="Q-ids left out, one a line (fiction_in_reality_0144 --drop-out)")
    a = ap.parse_args(argv)
    import dev_facts_write_0144 as W
    if a.cmd == "labels":
        rows = (json.loads(t) for t in open(a.facts, encoding="utf-8") if t.strip())
        got = W.labels(rows, 10 ** 9)                # every entity's: the held-out tail's too
        pathlib.Path(a.out).write_text(json.dumps(got, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({lang: len(v) for lang, v in got.items()}))
        return 0
    if a.cmd == "draw":
        import numpy as np
        from cubbyllm.local_paths import value
        store = value("CUBBY_WD_STORE")
        counts = a.counts or os.path.join(os.path.dirname(os.path.normpath(store)), "wikidata_sitelinks",
                                          "wikipedias_per_item.npy")
        qs = draw(np.load(counts))
        pathlib.Path(a.out).write_text("".join(q + "\n" for q in qs), encoding="utf-8")
        print(json.dumps({"drawn": len(qs), "top": TOP, "seed": SEED}))
        return 0
    return W.run(a)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[1]))
    raise SystemExit(main())
