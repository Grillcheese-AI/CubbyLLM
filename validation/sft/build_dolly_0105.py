"""build_dolly_0105 -- order 0105's change before any training (Cowork, 2026-12-05): Dolly-15k fills the human part.

    python validation/sft/build_dolly_0105.py [--src $CUBBY_DATASETS/hf_0105/databricks-dolly-15k]
        [--slice $CUBBY_DATASETS/hf_0105/slice] [--manifest validation/logs/build_dolly_0105_<date>.json]

The rules, fixed by the order before the fetch: the rows with an empty ``context`` only (no passage to read), every
category that remains, counted by category; then HelpSteer3's slice rules as they now stand (``build_hs3_0105.passes``:
the screen, the form, the length limit (``hs.LIMIT``), the denials and names, nothing held), one row an instruction, the talk shape. The
human part's words (``CAP_WORDS``) are split in half (Cowork's rule after the recount at 512 tokens, 2026-12-05):
HelpSteer3's edits (``hs3_human_0105.jsonl``, built at the same limit) in the order of their own draw
(``hs.draw_key``) and Dolly's rows in the order of the SHA-256 of ``0105:dolly:<the instruction>``, each until its half
would be passed; a source whose rows hold fewer words than its half leaves the rest to the other. Dolly's
``classification`` rows are out (a fixed short answer is the shape the order takes out of the talk seat). Writes ``dolly_human_0105.jsonl`` and ``human_part_0105.jsonl`` (both off the repo, each row tagged by its
source); the manifest holds counts, the licence and the share-alike terms only.

Wired: STANDALONE (a data builder).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cubbyllm.emit import talk_format  # noqa: E402
from validation.sft import build_hs3_0105 as hs  # noqa: E402

__wiring__ = "STANDALONE"
REVISION = "bdd27f4d94b9c1f951818a7da7fd7aeea5dbff1a"
LICENCE = ("CC BY-SA 3.0 (its card: 'This dataset was developed at Databricks (https://www.databricks.com) and its use "
           "is subject to the CC BY-SA 3.0 license'), databricks/databricks-dolly-15k, revision bdd27f4d. Share-alike: "
           "a copy or an adaptation of these rows that is shared carries the same licence; the card names Wikipedia "
           "among the sources of some categories' material, under CC BY-SA 3.0.")


OUT_CATEGORIES = {"classification"}


def draw_key(instruction: str) -> str:
    return hashlib.sha256(f"0105:dolly:{instruction}".encode("utf-8")).hexdigest()


def candidates(rows, tok, held: set[str], limit: int = hs.LIMIT) -> tuple[list[dict], list[str], dict]:
    n, deny_n, form_n = collections.Counter(), collections.Counter(), collections.Counter()
    by_cat, kept_cat, kept, never, seen = collections.Counter(), collections.Counter(), [], [], set()
    for i, r in enumerate(rows):
        n["read"] += 1
        if (r.get("context") or "").strip():
            n["has_a_context"] += 1
            continue
        cat = r.get("category") or "?"
        by_cat[cat] += 1
        if cat in OUT_CATEGORIES:
            n["category_out"] += 1
            continue
        user, answer, rid = (r.get("instruction") or "").strip(), (r.get("response") or "").strip(), f"dolly:{i}"
        if not (user and answer):
            n["empty"] += 1
            continue
        if not hs.passes(user, answer, tok, held, limit, n, deny_n, form_n):
            if n.pop("_never", 0):
                never.append(rid)
            continue
        if hs.fold(user) in seen:
            n["same_instruction"] += 1
            continue
        seen.add(hs.fold(user))
        lists = bool(hs.LIST.search(answer))
        n["with_a_list"] += lists
        kept_cat[cat] += 1
        kept.append({"id": rid, "family": "dolly_human", "split": "train", "user": user, "answer": answer,
                     "prompt": talk_format.render("", {"question": user}), "format": 2, "lang": "en",
                     "category": cat, "source": f"databricks/databricks-dolly-15k@{REVISION[:8]}",
                     "licence": "CC BY-SA 3.0", "list": lists, "writer": "a Databricks employee"})
    stats = {**dict(n), "empty_context_by_category": dict(by_cat.most_common()), "form_out": dict(form_n),
             "denials_by_pattern": dict(deny_n.most_common()), "passed_rules": len(kept),
             "passed_by_category": dict(kept_cat.most_common()), "never_list": len(never)}
    return kept, never, stats


def words(rows) -> int:
    return sum(len(r["answer"].split()) for r in rows)


def fill(hs3_rows: list[dict], dolly: list[dict], cap: int = hs.CAP_WORDS) -> tuple[list[dict], list[dict]]:
    """The human part: (HelpSteer3's edits, Dolly's rows), each drawn by its own key up to half of ``cap`` words; a
    source with fewer words than its half leaves the rest to the other."""
    half = cap // 2
    e_budget = d_budget = half
    if words(hs3_rows) < half:
        d_budget = cap - words(hs3_rows)
    elif words(dolly) < half:
        e_budget = cap - words(dolly)
    edits = hs.capped(hs3_rows, "human", e_budget)
    out, w = [], 0
    for r in sorted(dolly, key=lambda r: draw_key(r["user"])):
        n = len(r["answer"].split())
        if w + n > d_budget:
            break
        out.append(r)
        w += n
    return edits, out


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import data_dir, expand
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", default=expand("$CUBBY_DATASETS/hf_0105/databricks-dolly-15k"))
    ap.add_argument("--slice", default=expand("$CUBBY_DATASETS/hf_0105/slice"))
    ap.add_argument("--limit", type=int, default=hs.LIMIT)
    ap.add_argument("--manifest", default="")
    a = ap.parse_args(argv)
    a.manifest = a.manifest or str(ROOT / "validation" / "logs" /
                                   f"build_dolly_0105_{a.limit}_half_{datetime.date.today().isoformat()}.json")
    t = Tokenizer.from_file(expand("$CUBBY_MODELS/base450m_cont/grilly/tokenizer.json"))
    tok = lambda s: t.encode(s, add_special_tokens=False).ids                     # noqa: E731
    held = hs.held_folds([data_dir(h) for h in hs.HELD])
    rows = (json.loads(x) for x in open(pathlib.Path(a.src) / "databricks-dolly-15k.jsonl", encoding="utf-8"))
    dolly, never, stats = candidates(rows, tok, held, a.limit)
    sl = pathlib.Path(a.slice)
    hs3 = [json.loads(x) for x in open(sl / "hs3_human_0105.jsonl", encoding="utf-8") if x.strip()]
    edits, drawn = fill(hs3, dolly)
    for name, part in (("dolly_human_0105.jsonl", drawn), ("human_part_0105.jsonl", edits + drawn)):
        with open(sl / name, "w", encoding="utf-8") as fh:
            for r in part:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    (sl / "dolly_human_0105.never.txt").write_text("\n".join(never) + "\n", encoding="utf-8")
    man = {"order": "0105", "what": "Dolly-15k into the human part (the change before any training)",
           "revision": REVISION, "licence": LICENCE, "limit": a.limit, "cap_words": hs.CAP_WORDS,
           "rule": "half the words each, edits and Dolly; a short source leaves the rest; classification out",
           "dolly": {**stats, "drawn": len(drawn), "drawn_words": words(drawn),
                     "drawn_by_category": dict(collections.Counter(r["category"] for r in drawn).most_common()),
                     "drawn_with_a_list": sum(r["list"] for r in drawn)},
           "human_part": {"rows": len(edits) + len(drawn), "answer_words": words(edits) + words(drawn),
                          "helpsteer3_edits": len(edits), "helpsteer3_words": words(edits),
                          "helpsteer3_edits_by_lang": dict(collections.Counter(r["lang"] for r in edits)),
                          "dolly": len(drawn), "dolly_words": words(drawn),
                          "mean_words_a_row": {"edits": round(words(edits) / max(1, len(edits)), 1),
                                               "dolly": round(words(drawn) / max(1, len(drawn)), 1)}}}
    pathlib.Path(a.manifest).write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in man.items() if k != "licence"}, indent=1), "->", a.manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
