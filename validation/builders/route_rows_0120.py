"""Order 0120's rows: requests whose route is known by construction, labelled by rule (no model writes a label or a
request), for the emitter seat's route role, plus a held set per menu item that nothing trains on.

    python validation/builders/route_rows_0120.py [--seed 120] [--out <folder>]   (default: $CUBBY_DATASETS/route_0120)

The label is the route program the seat learns to write (`think_route.program`): the item first, then, for the
checked items with a neighbour, that neighbour (a word problem: plans then math; a calculation: math then plans).

| item | train | held |
|---|---|---|
| facts | gen 3's rule-written plan questions (train), WebQuestions train, NQ train | gen 3's held, WebQuestions test, NQ validation |
| plans | GSM8K train, without the 329 dev problems | the 329 dev problems |
| math | 0119's generator, seed 1200 | 0119's generator, seed 1201 (text not in train) |
| talk | Topical-Chat's user lines (train rows, not sensitive) | its valid_freq lines |
| memory | statements to keep, from templates and value lists | the same templates on held-only relations and values |

``web`` and ``record`` get no rows: 0093's news questions and 0110's watch questions are not on disk (the Report).
No train text is in a held set, nor in 0097's routing never-list (folded as 0097 folds it). Writes ``train.jsonl``,
``held_<item>.jsonl``, ``emitter_route_0120.jsonl`` (the train rows in `train_emitter_torch.py`'s form, 1 in 64 its
val split) and ``manifest.json`` (counts, sources and their licences, sha256s).

Wired: STANDALONE (order 0120's rows).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT / "validation" / "builders"))

from cubbyllm.reasoning import think_route as TR  # noqa: E402

__wiring__ = "STANDALONE"
TRAIN_CAPS = {"facts": 6000, "plans": 6000, "math": 4500, "talk": 6000, "memory": 3000}
HELD_N = 300
LABELS = {"facts": ["facts"], "plans": ["plans", "math"], "math": ["math", "plans"], "talk": ["talk"],
          "memory": ["memory"]}
LICENCES = {"gen3-rule": "CubbyLLM's own rule-written questions over Wikidata (CC0 facts)",
            "webquestions": "CC BY 4.0", "nq": "CC BY-SA 3.0", "gsm8k": "MIT", "math-0119": "generated here (0119)",
            "topical-chat": "CDLA-Sharing-1.0 (Amazon's Topical-Chat)", "memory-templates": "written here (templates and value lists)"}

# statements a user asks Cubby to keep: who x what x value, under a "remember" lead. Train and held share no value
# (and the held set has people of its own), so the held read is on statements the seat never saw.
KEEP_EN = ["remember that {s}", "please remember that {s}", "note that {s}", "remember: {s}", "remember {s}"]
KEEP_FR = ["retiens que {s}", "souviens-toi que {s}", "note que {s}", "rappelle-toi que {s}"]
WHO_EN = ["my sister", "my brother", "my mother", "my father", "my aunt", "my uncle", "my cousin", "my friend Sam",
          "my neighbour", "my boss", "my son", "my daughter", "my wife", "my husband"]
WHO_EN_HELD = ["my grandmother", "my roommate", "my teacher"]
WHAT_EN = {"'s name is": ["Ana", "Lea", "Maya", "Ines", "Clara", "Sofia", "Omar", "Theo", "Nina", "Jules", "Hugo",
                          "Zoe", "Iris", "Paul", "Rosa", "Liam"],
           " lives in": ["Lyon", "Halifax", "Porto", "Oslo", "Denver", "Nantes", "Kyoto", "Leeds", "Ghent", "Perth"],
           " works at": ["the bakery", "a hospital", "the library", "a garage", "the post office", "a school"],
           "'s birthday is on": ["March 3", "July 21", "May 9", "December 1", "April 14", "June 30", "October 2"],
           "'s favourite food is": ["ramen", "lasagna", "tacos", "curry", "paella", "dumplings"]}
WHAT_EN_HELD = {"'s name is": ["Ivy", "Felix", "Ada"], " lives in": ["Quito", "Tartu"],
                " works at": ["a florist"], "'s birthday is on": ["August 8"], "'s favourite food is": ["pho"]}
WHO_FR = ["ma soeur", "mon frère", "ma mère", "mon père", "ma tante", "mon oncle", "mon ami Sam", "mon voisin"]
WHO_FR_HELD = ["ma grand-mère", "mon colocataire"]
WHAT_FR = {"s'appelle": ["Ana", "Lea", "Maya", "Ines", "Omar", "Theo", "Nina", "Jules"],
           "habite à": ["Lyon", "Nantes", "Québec", "Liège", "Genève", "Montréal"],
           "travaille à": ["la boulangerie", "l'hôpital", "la bibliothèque", "la poste"]}
WHAT_FR_HELD = {"s'appelle": ["Ivy", "Félix"], "habite à": ["Tartu"], "travaille à": ["la mairie"]}
SEP = {"en": "", "fr": " "}


def fold(text: str) -> str:
    """0097's fold for its never-list: case, punctuation (apostrophes kept, curly made straight), spacing."""
    return " ".join(re.sub(r"[^\w\s']|_", " ", text.lower().replace("’", "'")).split())


def memory_rows(held: bool, rng: random.Random, n: int) -> list[str]:
    """Statements to keep. Train: the train people and values; held: every statement with a held person or value
    (and none of the train ones), so no held statement is a train one."""
    pool = []
    for lang, who_tr, who_he, what_tr, what_he, keeps in (("en", WHO_EN, WHO_EN_HELD, WHAT_EN, WHAT_EN_HELD, KEEP_EN),
                                                          ("fr", WHO_FR, WHO_FR_HELD, WHAT_FR, WHAT_FR_HELD, KEEP_FR)):
        for who in who_tr + who_he:
            for rel in what_tr:
                for v in what_tr[rel] + what_he.get(rel, []):
                    is_held = who in who_he or v in what_he.get(rel, [])
                    if is_held == held:
                        s = f"{who}{SEP[lang]}{rel} {v}"
                        pool += [t.format(s=s) for t in keeps]
    pool = sorted(set(pool))
    return rng.sample(pool, min(n, len(pool)))


def pools(seed: int) -> tuple[dict, dict]:
    """(train pools, held pools): item -> [(source, text)]."""
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import data_dir, expand
    from math_set_0119 import rows as math_rows
    rng = random.Random(seed)
    train: dict[str, list] = {k: [] for k in TRAIN_CAPS}
    held: dict[str, list] = {k: [] for k in TRAIN_CAPS}
    g3 = [json.loads(x) for x in open(data_dir("gen3_free_text.jsonl"), encoding="utf-8")]
    first = lambda r: r["prompt"].split("\n", 1)[0]
    wq = pathlib.Path(expand("$CUBBY_DATASETS")) / "webquestions"
    col = lambda f: [r["question"] for r in pq.read_table(wq / f, columns=["question"]).to_pylist()]
    train["facts"] = ([("gen3-rule", first(r)) for r in g3 if r["task"] == "plan" and r["split"] == "train"]
                      + [("webquestions", q) for q in col("train.parquet")] + [("nq", q) for q in col("nq_train.parquet")])
    held["facts"] = (rng.sample([("gen3-rule", first(r)) for r in g3 if r["task"] == "plan" and r["split"] == "held"], 150)
                     + rng.sample([("webquestions", q) for q in col("test.parquet")], 75)
                     + rng.sample([("nq", q) for q in col("nq_validation.parquet")], 75))
    gsm = [json.loads(x) for x in open(pathlib.Path(expand("$CUBBY_DATASETS")) / "gsm8k" / "train.jsonl", encoding="utf-8")]
    train["plans"] = [("gsm8k", r["question"]) for r in gsm if not r.get("dev")]
    held["plans"] = [("gsm8k", r["question"]) for r in gsm if r.get("dev")]
    train["math"] = [("math-0119", r["q"]) for r in math_rows(500, 1200)]
    held["math"] = [("math-0119", r["q"]) for r in math_rows(34, 1201)]
    tc = [json.loads(x) for x in (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl").open(encoding="utf-8")]
    train["talk"] = [("topical-chat", r["text"]) for r in tc if r.get("pool") == "rows" and r.get("split") == "train"
                     and not r.get("sensitive")]
    held["talk"] = rng.sample([("topical-chat", r["text"]) for r in tc if r.get("split") == "valid_freq"
                               and not r.get("sensitive")], HELD_N)
    train["memory"] = [("memory-templates", t) for t in memory_rows(False, rng, 10 ** 6)]
    held["memory"] = [("memory-templates", t) for t in memory_rows(True, rng, HELD_N)]
    return train, held


def build(seed: int = 120) -> tuple[list[dict], dict[str, list[dict]], dict]:
    from cubbyllm.local_paths import data_dir
    rng = random.Random(seed)
    train_pools, held_pools = pools(seed)
    never = {x.strip() for x in open(data_dir("routing_0097_held") / "routing_never.txt", encoding="utf-8") if x.strip()}
    held = {item: [{"item": item, "source": s, "text": t.strip(), "items": LABELS[item]}
                   for s, t in dict.fromkeys((s, t) for s, t in pool if t and t.strip())] for item, pool in held_pools.items()}
    held_folds = {fold(r["text"]) for rows in held.values() for r in rows}
    train, dropped = [], {}
    for item, pool in train_pools.items():
        ok = sorted({(s, t.strip()) for s, t in pool if t and t.strip()})
        keep = [(s, t) for s, t in ok if fold(t) not in held_folds and fold(t) not in never]
        dropped[item] = len(ok) - len(keep)
        for s, t in rng.sample(keep, min(TRAIN_CAPS[item], len(keep))):
            train.append({"item": item, "source": s, "text": t, "items": LABELS[item], "program": TR.program(LABELS[item])})
    rng.shuffle(train)
    assert not {fold(r["text"]) for r in train} & held_folds, "a train text is in a held set"
    manifest = {"order": "0120", "seed": seed, "labels": LABELS, "licences": LICENCES, "dropped_as_held_or_never": dropped,
                "train": {k: sum(r["item"] == k for r in train) for k in TRAIN_CAPS},
                "held": {k: len(v) for k, v in held.items()},
                "no_rows": {"web": "0093's news questions are not on disk", "record": "0110's watch questions do not exist"}}
    return train, held, manifest


def trainer_rows(train: list[dict], seed: int, val_every: int = 64) -> list[dict]:
    """The rows in `train_emitter_torch.py`'s form: the emitter's own prompt (``Question:`` / ``Program:``) and the
    route program; 1 in ``val_every`` of the TRAIN rows is its val split (the held sets stay out of training)."""
    from cubbyllm.emit.format import PROMPT_HEAD, PROMPT_TAIL
    out = []
    for i, r in enumerate(train):
        out.append({"id": f"0120:{i:05d}", "task": r["item"], "subtype": r["source"],
                    "split": "val" if i % val_every == seed % val_every else "train",
                    "prompt": PROMPT_HEAD + r["text"] + PROMPT_TAIL, "program": r["program"], "spans": [],
                    "question": r["text"], "reference": r["program"], "gold": None, "repeat": 1})
    return out


def write(out: pathlib.Path, train, held, manifest) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    files = {"train.jsonl": train, **{f"held_{k}.jsonl": v for k, v in held.items()},
             "emitter_route_0120.jsonl": trainer_rows(train, manifest["seed"])}
    for name, rows in files.items():
        (out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    manifest["sha256"] = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=120)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import expand
    out = pathlib.Path(a.out) if a.out else pathlib.Path(expand("$CUBBY_DATASETS")) / "route_0120"
    m = write(out, *build(a.seed))
    print(json.dumps({k: m[k] for k in ("train", "held", "dropped_as_held_or_never")}))
    return m


if __name__ == "__main__":
    main()
