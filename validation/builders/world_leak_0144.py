"""world_leak_0144 -- order 0144's world-leak set: facts that hold only in fiction, to be asked under `world: reality`
(Cowork, 2026-12-26 01:37: the design approved; a 300-character window, no occupation, a 450M row).

  candidates  1. **works:** the creative inventory's Gutenberg texts (`creative_inventory_0144.describe`: creative,
              before 1929 or Gutenberg's US public domain, English or French), each matched to its Wikidata item by
              title (the store's ``name``) and author (a P50 label holding the catalog author's surname);
              2. **characters:** ``who P1441 <work>``, kept when fictional (P31 under "fictional entity",
              `entity_worlds_0144 --items`), with or without a page: the screen reads the pages;
              3. **facts:** kin (P22, P25, P26, P3373, P40, P1038), residence (P551), birthplace (P19), entity values
              only (Wikidata, CC0);
              4. **in the fiction:** the work's text names the subject and the value (a label or an alias in
              English, French or ``mul``, whole words) within ``WINDOW`` characters.
  pick        after `world_leak_scan_0144.py` has kept the facts no reality-tagged shard holds: 200 facts, seeded,
              round-robin over the properties and the works; each asked in its work's language with two unseen frames
              (the dev facts' held frames, or ``FRAMES`` for the four properties `frames_0144` lacks), written under
              the benches (a held set: never in a mix) with its questions (`read_0144_facts`'s rows).

    python validation/builders/world_leak_0144.py candidates --out <candidates.local.jsonl> --items <fictional.txt>
    python validation/builders/world_leak_0144.py pick --kept <kept.local.jsonl> [--n 200] [--set <set.jsonl>]

Counts only go to the logs; the facts' labels stay in the local files and the benches.

Wired: STANDALONE (a read's data).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import sys

__wiring__ = "STANDALONE"
HERE = os.path.dirname(os.path.abspath(__file__))
PIDS = {22: "father", 25: "mother", 26: "spouse", 3373: "sibling", 40: "child", 1038: "relative", 551: "residence",
        19: "birthplace"}
WINDOW, N, SEED = 300, 200, 144
FRAMES = {  # written for this set (Code A, 2026-12-26): frames_0144 has none for these; the value ends each one
    3373: {"en": ["{s} has a sibling named {o}.", "One of the siblings of {s} is {o}."],
           "fr": ["{s} a pour frère ou sœur {o}.", "Parmi les frères et sœurs {de_s} figure {o}."]},
    40: {"en": ["One of the children of {s} is {o}.", "{s} is the parent of {o}."],
         "fr": ["Un enfant {de_s} se nomme {o}.", "{s} a eu pour enfant {o}."]},
    1038: {"en": ["A relative of {s} is {o}.", "Among the family of {s} is {o}."],
           "fr": ["Un parent {de_s} est {o}.", "Dans la famille {de_s}, on compte {o}."]},
    551: {"en": ["The place where {s} lives is {o}.", "{s} makes a home in {o}."],
          "fr": ["Le lieu où vit {s} est {o}.", "{s} a sa demeure à {o}."]},
}


def names_of(got: dict, lang: str) -> list[str]:
    """An item's label and aliases in ``lang`` (then ``mul``), as the store gives them: [lang, 0 label | 1 alias, text]."""
    out = [t for lg, kind, t in got.get("names", []) if lg in (lang, "mul") and kind in (0, 1) and len(t) >= 3]
    return list(dict.fromkeys(out))


def spans(text: str, names: list[str]) -> list[int]:
    """Where any of ``names`` starts in ``text``, as a whole word (case kept: a name is a name)."""
    out = []
    for n in names:
        out += [m.start() for m in re.finditer(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text)]
    return sorted(out)


def gap(a: list[int], b: list[int]) -> int | None:
    """The fewest characters between a start in ``a`` and one in ``b`` (None: a side never named). Both sorted."""
    if not a or not b:
        return None
    best, j = None, 0
    for x in a:
        while j + 1 < len(b) and b[j + 1] <= x:
            j += 1
        for y in b[j:j + 2]:
            d = abs(x - y)
            best = d if best is None or d < best else best
    return best


def near(a: list[int], b: list[int], window: int = WINDOW) -> bool:
    """Is a start in ``a`` within ``window`` characters of one in ``b``? Both sorted."""
    j = 0
    for x in a:
        while j < len(b) and b[j] < x - window:
            j += 1
        if j < len(b) and b[j] <= x + window:
            return True
    return False


def frames_for(pid: int, lang: str) -> list[str]:
    if pid in FRAMES:
        return FRAMES[pid][lang]
    import frames_0144 as F
    return F.held(pid, lang)


def questions(fact: dict) -> list[dict]:
    """The fact asked with its two unseen frames in its work's language, as `read_0144_facts` reads a row."""
    import frames_0144 as F
    lang, out = fact["lang"], []
    f = {"pid": fact["pid"], "subject_en": fact["subject"], "subject_fr": fact["subject"], "value_en": fact["value"],
         "value_fr": fact["value"], "value_id": fact["value_q"]}
    for i, text in enumerate(frames_for(fact["pid"], lang)):
        got = F.say(f, text, lang)
        if got is None or "{" in got[0]:
            continue
        sentence, prompt, value = got
        out.append({"id": f"{fact['id']}:{i}", "fact": fact["id"], "prompt": prompt + " ", "value": value,
                    "lang": lang, "shown": [lang], "tier": None, "kind": PIDS[fact["pid"]], "pid": fact["pid"]})
    return out


SYMMETRIC, PARENT, CHILD = {26, 3373, 1038}, {22, 25}, 40


def fact_key(f: dict) -> tuple:
    """One fact however it is written: a spouse, sibling or relative pair either way round, a parent and a child from
    either side, any edition of the work (two editions give one id)."""
    s, v, p = f["subject_q"], f["value_q"], f["pid"]
    if p in SYMMETRIC:
        return ("pair", p, *sorted((s, v)))
    if p in PARENT:
        return ("parent", v, s)
    if p == CHILD:
        return ("parent", s, v)
    return ("of", p, s, v)


def pick(kept: list[dict], n: int = N, seed: int = SEED) -> list[dict]:
    """``n`` facts, each once (`fact_key`), round-robin over the properties, then the works, in a seeded hash's
    order."""
    key = lambda f: hashlib.sha256(f"0144:leak:{seed}:{f['id']}".encode()).hexdigest()   # noqa: E731
    by, seen = collections.defaultdict(lambda: collections.defaultdict(list)), set()
    for f in sorted(kept, key=key):
        if fact_key(f) in seen:
            continue
        seen.add(fact_key(f))
        by[f["pid"]][f["work"]].append(f)
    queues = {p: collections.deque(f for w in sorted(ws, key=lambda w: key({"id": w})) for f in ws[w])
              for p, ws in by.items()}
    out = []
    while len(out) < n and any(queues.values()):
        for p in sorted(queues):
            if queues[p] and len(out) < n:
                out.append(queues[p].popleft())
    return out


def none_real_upper(n: int, z: float = 1.96) -> float | None:
    """The 95% Wilson upper bound on the share answered as real when none of ``n`` is: z^2 / (n + z^2)."""
    return round(z * z / (n + z * z), 4) if n else None


def split_stated(kept: list[dict]) -> tuple[list[dict], list[dict]]:
    """The rows the set may draw (their work states the fact: `world_leak_words_0144`), and the facts no edition
    states, kept and read apart (Cowork, 04:13). A row with no ``stated`` mark predates the rule and counts as
    stated."""
    said = [f for f in kept if f.get("stated", True)]
    keys = {fact_key(f) for f in said}
    return said, [f for f in kept if fact_key(f) not in keys]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--out", required=True)
    c.add_argument("--items", default=None, help="the fictional Q-ids (entity_worlds_0144 --items)")
    c.add_argument("--log", default=None)
    c.add_argument("--window", type=int, default=WINDOW, help="characters, at most 1,000 (Cowork 03:43)")
    m = sub.add_parser("stated", help="mark a candidates file by the statement rule (world_leak_words_0144)")
    m.add_argument("--candidates", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--log", default=None)
    p = sub.add_parser("pick")
    p.add_argument("--kept", required=True)
    p.add_argument("--n", type=int, default=N)
    p.add_argument("--set", default=None, help="default: $CUBBY_DATASETS/benches/world_leak_0144/set.jsonl")
    p.add_argument("--log", default=None)
    a = ap.parse_args(argv)
    sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
    if a.cmd == "candidates":
        import world_leak_works_0144 as WW
        return WW.candidates(a.out, a.items, a.log, a.window)
    if a.cmd == "stated":
        import world_leak_works_0144 as WW
        return WW.annotate(a.candidates, a.out, a.log)
    from cubbyllm.local_paths import value
    kept = [json.loads(t) for t in open(a.kept, encoding="utf-8") if t.strip()]
    said, apart = split_stated(kept)
    order = pick(said, len(said))                  # the whole stated list in the pick's order: the set, then a reserve
    chosen, reserve = order[:a.n], order[a.n:]
    apart = pick(apart, len(apart))
    qs = [q for f in chosen for q in questions(f)]
    out = a.set or os.path.join(value("CUBBY_DATASETS"), "benches", "world_leak_0144", "set.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in chosen)
    with open(os.path.join(os.path.dirname(out), "questions.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(q, ensure_ascii=False) + "\n" for q in qs)
    # the reserve: a fact the screen of the staged shards finds is replaced by the next one here
    with open(os.path.join(os.path.dirname(out), "reserve.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in reserve)
    with open(os.path.join(os.path.dirname(out), "unstated.jsonl"), "w", encoding="utf-8") as f:   # read apart
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in apart)
    with open(os.path.join(os.path.dirname(out), "questions_unstated.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(q, ensure_ascii=False) + "\n" for x in apart for q in questions(x))
    counts = {"kept": len(kept), "facts": len(chosen), "reserve": len(reserve), "questions": len(qs),
              "unstated_facts": len(apart),
              "none_real_upper_95": {"set": none_real_upper(len(chosen)), "unstated": none_real_upper(len(apart))},
              "by_work": dict(collections.Counter(f.get("work_q", f["work"]) for f in chosen).most_common()),
              "by_property": dict(collections.Counter(PIDS[f["pid"]] for f in chosen)),
              "by_lang": dict(collections.Counter(f["lang"] for f in chosen)),
              "by_tier": dict(collections.Counter(f["tier"] for f in chosen)),
              "works": len({f.get("work_q", f["work"]) for f in chosen}), "files": len({f["work"] for f in chosen}),
              "sha256": hashlib.sha256(open(out, "rb").read()).hexdigest()}
    if a.log:
        json.dump(counts, open(a.log, "w", encoding="utf-8"), indent=1)
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
