"""validation/mix2_0191.py -- order 0191, items 3 and 4: the second version of the 1B's mix, as numbers only, and the
check that no held or test set is in it. `mix_0144.json` is read, never written.

    python validation/mix2_0191.py <out.json> <inventory_0191 json> [--recount <screens_0191 log>]

- **Each new source** of `PROPOSE` takes its side's tokens (`inventory_0191`'s `tokens_est`, or its measured
  count) at `PASSES` (2) passes or fewer: share = passes x tokens / the budget (`mix_0144.json`'s 15.05B example).
- **What the 13 give up:** option b's sources keep their shares, but the 13 of the pinned cache, which take what the
  fixed shares leave, give up the new sources' total, each scaled by the same factor.
- **The held check:** every file a proposal reads, by name, against `mix_0144.json`'s `kept_out` and the held sides
  the inventory names (a file whose name is a held split's is refused); and by SHA-256 against every hash the held
  and test entries' manifests give and the kept-out orders name (a 16-hex one as a prefix). A hash taken over a
  set's ids, not a file, is caught only by a verbatim copy: the screens (item 4) are what read the rows. A split read out of a file that holds a held split names the splits it excludes.
- **The recount** (Cowork, 2026-12-31 02:49, ruling 5): with `--recount`, HelpSteer3 takes the screens log's
  `hs3.kept_tokens` (the answer the annotators preferred, or the edit, with its prompt, after screen 4).
- **A condition** (`CONDITIONS`): a source Nick opened under terms that bind the base carries them beside its share.

Wired: STANDALONE (order 0191's proposal; nothing imports it).
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

__wiring__ = "STANDALONE"
PASSES = 2.0
HELD_NAME = re.compile(r"(^|[_/.-])(test|held|dev|val|valid|validation|holdout|read_rows|never)([_/.-]|$)", re.I)
# (the inventory's row, the files it reads under the row's root, the splits it excludes by name, a word)
PROPOSE = [
    ("dolly15k", ["databricks-dolly-15k.jsonl"], ["0077's dev_real, test_real, test_dolly prompts, by text"], ""),
    ("gsm8k", ["train.jsonl"], ["0078's 329 dev problems, by id"], ""),
    ("rule_rows_0067_v4_asked", ["rows.jsonl"], ["dev", "new_wording", "natural_test", "none_test", "asked_test"],
     "one build of the seven"),
    ("long_rows_0074", ["rows.jsonl", "pair_rows.jsonl"], ["dev", "test", "test_long", "test_longer"], "the largest"),
    ("view_programs_0067", ["rows.jsonl"], [], ""),
    ("cubelang_curriculum_0067", ["programs.jsonl"], [], ""),
    ("unimorph_fra", ["fra"], [], ""),
    ("hf/Nemotron-Personas-France", ["data/*.parquet"], [], ""),
    ("hf_0105/HelpSteer3", ["*/train.jsonl.gz"], [], ""),
    ("MELD", ["train_sent_emo.csv"], ["dev", "test"], ""),
    ("chatbot_arena", ["chatbot_arena.jsonl"], ["the models' turns"], "the people's turns"),
    ("conversations_svc", ["conversations_svc_semantic.jsonl"], [], "Nick's turns"),
    ("EM-DAT", ["public_emdat_incl_hist_2026-12-21.xlsx"], [], "Nick's personal licence"),
    ("historical/epub_pdf_consolidated", ["epub_pdf_consolidated.json"], ["its model-written fields"], ""),
    ("nyt_data", ["*_*.json"], ["2026 (never held)"], "the headlines and abstracts only"),
]

# a source Nick opened for this prototype (0191's Why) under terms that bind the base: its share is proposed, and
# the condition goes with it (the prototype's weights stay internal, 0144; re-checked before the base serves anyone else)
CONDITIONS = {
    "EM-DAT": "Nick's own licence: non-commercial, non-transferable, his own research; never in the product",
    "nyt_data": "the Times' terms, as Nick knew them when he put it in (0144); the API key ends 2027-01-04",
    "MELD": "GPL-3.0 over a TV show's dialogue",
    "historical/epub_pdf_consolidated": "the books' rights (the tracker): internal MVP only (Nick)",
}


def tokens_of(row: dict) -> int:
    """The side's tokens as the inventory measured them."""
    m = row.get("measured") or {}
    if row["name"] == "nyt_data":
        return int(m["tokens_est"]["headline.main"] + m["tokens_est"]["abstract"])
    if row["name"] == "EM-DAT":                      # the file with the history holds the public one's records
        f = next(x for x in m["files"] if x["file"].startswith("public_emdat_incl_hist"))
        return int(m["sample"]["tokens"] / m["sample"]["records"] * f["rows"])
    if row["name"] == "historical/epub_pdf_consolidated":
        return int(m["tokens_est_rule_parsed"])
    if row["name"] == "conversations_svc":
        f = next(x for x in m["files"] if x["file"] == "conversations_svc_semantic.jsonl")
        s = f.get("sample", {})
        side = s.get("user") or s.get("all") or {}
        return int(side.get("tokens", 0) / max(1, side.get("records", 1)) * f["roles"].get("user", f["rows"]))
    if "tokens_est" in m:
        return int(m["tokens_est"])
    return int(row.get("tokens_est") or 0)


def held_hashes(inv_rows: list[dict], expand) -> set[str]:
    """Every SHA-256 the held and test entries' manifests give."""
    out = set()
    for r in inv_rows:
        if r["state"] in ("held or test", "benchmark split"):
            root = expand(r["root"])
            for p in glob.glob(os.path.join(root, "**", "*manifest*.json"), recursive=True) + \
                    glob.glob(os.path.join(root, "**", "MANIFEST*.json"), recursive=True):
                out.update(re.findall(r"\b[0-9a-f]{64}\b", open(p, encoding="utf-8", errors="replace").read()))
    return out

# fewer passes: model-written text, which 0144 keeps low (4.6% in option b; no fact from a model)
PASSES_OF = {"hf/Nemotron-Personas-France": 1.0, "hf_0105/HelpSteer3": 1.0}
# the new rows the proposal leaves out, and why (their tokens are given beside, for a ruling)
NOT_PROPOSED = {
    "wikidata_query_logs": "SPARQL query logs (CC0): code-like, not language; 0055 read them for which properties "
                           "are asked. A ruling: a lot of tokens for one skill",
    "hf_0105/Nemotron-RL-IF-Structured-v2": "RL prompts with formatting checks, written by a model: for a later stage",
    "hf_0105/Nemotron-RL-IF-Free-Form-v1": "the same, free-form",
    "hf_0105/databricks-dolly-15k": "a copy of dolly15k", "hf_0105/slice": "0105's slices of rows proposed above",
    "Dolly-15k": "dolly15k's row", "rule_say_0067": "a review sample of rule rows",
    "rule_rows_0067": "one build of the seven at most (they overlap): v4_asked is proposed; Cowork's pick",
    "rule_rows_0067_v2": "the same", "rule_rows_0067_v3": "the same", "rule_rows_0067_v4": "the same",
    "rule_rows_0067_v4b": "the same", "rule_rows_0067_v4_asked_real": "the same (its real-asked rows: a ruling)",
    "long_rows_0067": "one long-rows build: 0074's is the largest", "long_rows_0073": "the same",
    "long_rows_0077": "the same (and 0077's train_real sits beside its held test_real: a screen first)",
    "cheez_records_0076": "0076's records: what they are for in a base, a ruling",
    "Mitchell's book": "its series are numbers 0134 reads; the PDF's text has no builder",
    "historical/arkona_intermediate_3000_detailed": "a model's student and expert lines (0144: no fact from a model)",
    "historical/events_1800-1850": "a model's analyses", "historical/events_1800-1900": "a model's analyses",
    "historical/train_augmented": "half its periods a teacher model's",
    "historical/high_confidence_831": "templated questions over an unnamed source: who wrote it, first",
    "historical/modern_history_771": "the same", "historical/wars_conflicts_648": "the same",
    "historical/inventions": "one book's events: whether verified_facts holds the book, first (a screen)",
}


def order_hashes(kept_out: list[dict]) -> set[str]:
    """Every hash (16 to 64 hex) the kept-out orders' files name beside "sha"/"hash", and kept_out's own."""
    out = set(re.findall(r"\b[0-9a-f]{16,64}\b", json.dumps(kept_out)))
    for o in sorted({o for k in kept_out for o in re.findall(r"\d{4}", k["order"])}):
        for p in glob.glob(os.path.join(ROOT, "docs", "orders", f"{o}-*.md")):
            out.update(re.findall(r"(?i)(?:sha(?:-?256)?|hash)[^\n]{0,60}?\b([0-9a-f]{16,64})\b",
                                  open(p, encoding="utf-8").read()))
    return out


def sha256(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def check(name: str, root: str, files: list[str], kept_out: list[dict], hashes: set[str]) -> dict:
    """The proposal's files against the held sets: by name, then by hash."""
    paths = sorted({p for g in files for p in glob.glob(os.path.join(root, g))})
    bad_name = [os.path.relpath(p, root) for p in paths if HELD_NAME.search(os.path.relpath(p, root))]
    named = [k["order"] for k in kept_out if re.search(rf"\b{re.escape(name.split('/')[-1])}\b", k["what"], re.I)]
    sums = {p: sha256(p) for p in paths if os.path.getsize(p) < (4 << 30)}
    hashed = [os.path.relpath(p, root) for p, h in sums.items() if any(h.startswith(x) for x in hashes)]
    return {"files": [os.path.relpath(p, root).replace("\\", "/") for p in paths][:8], "n_files": len(paths),
            "held_names": bad_name, "kept_out_naming_it": named, "held_hashes": hashed,
            "ok": not bad_name and not hashed}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    a = list(sys.argv[1:] if argv is None else argv)
    recount = {}
    if "--recount" in a:
        i = a.index("--recount")
        recount = {"hf_0105/HelpSteer3": json.load(open(a[i + 1], encoding="utf-8"))["screens"]["hs3"]["kept_tokens"]}
        del a[i:i + 2]
    mix = json.load(open(os.path.join(ROOT, "validation", "builders", "mix_0144.json"), encoding="utf-8"))
    inv = json.load(open(a[1], encoding="utf-8"))["rows"]
    by = {r["name"]: r for r in inv}
    B = float(mix["budget_tokens_example"])
    hashes = held_hashes(inv, expand) | order_hashes(mix["kept_out"])
    rows, total = [], 0.0
    for name, files, excl, word in PROPOSE:
        r = by[name]
        t = int(recount.get(name, tokens_of(r)))
        passes = PASSES_OF.get(name, PASSES)
        sh = passes * t / B
        total += sh
        rows.append({"source": name, "class": r.get("cls"), "tokens": t, "passes": passes, "share": round(sh, 5),
                     "condition": CONDITIONS.get(name), "excludes": excl,
                     "note": word + ("; recounted (ruling 5)" if name in recount else ""),
                     "check": check(name, expand(r["root"]), files, mix["kept_out"], hashes)})
    thirteen = [s for s in mix["sources"] if s["group"].startswith("the 13")]
    t13 = sum(s["b"]["share"] for s in thirteen)
    f = (t13 - total) / t13
    out = {"order": "0191", "budget_tokens": B, "passes": PASSES, "new_total_share": round(total, 5),
           "thirteen_share_b": round(t13, 5), "thirteen_share_v2": round(t13 - total, 5), "thirteen_factor": round(f, 5),
           "thirteen_v2": {s["name"]: round(s["b"]["share"] * f, 5) for s in thirteen}, "new": rows,
           "not_proposed": {k: {"why": v, "tokens": tokens_of(by[k]), "state": by[k]["state"]}
                            for k, v in NOT_PROPOSED.items()},
           "new_rows_unplaced": sorted(r["name"] for r in inv if r["state"] == "new" and r["name"] not in NOT_PROPOSED
                                       and r["name"] not in {p[0] for p in PROPOSE}),
           "held_hashes_known": len(hashes), "all_checks_ok": all(x["check"]["ok"] for x in rows)}
    with open(a[0], "w", encoding="utf-8") as fo:
        json.dump(out, fo, indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k not in ("new", "thirteen_v2")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
