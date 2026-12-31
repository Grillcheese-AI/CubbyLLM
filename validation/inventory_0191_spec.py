"""validation/inventory_0191_spec.py -- order 0191's list: each entry's place, state and reading, as Code C judged it
from the orders that made or used it (the evidence is each row's `of`). Measured by `inventory_0191.py`.

A row: `name`, `root` (a folder's name, `$CUBBY_*`), `files` (globs under it: the data files counted), `state` (one of
STATES), `of` (the order or source it belongs to), `what`, and as they apply: `by` (the split field counted), `cls`
(0144's classes), `who` (who wrote it), `lic` (the card to quote, under the root, or `repo:` a repo file), `read`
(the fields sampled; [] for every string), `where` (the side that may go in), `key` (a JSON file's list), `held`
(the side kept out, and by which order), `split_in`. A held or test set is never read for a sample.

Wired: STANDALONE (read by `inventory_0191.py`).
"""
__wiring__ = "STANDALONE"
STATES = ("in already", "held or test", "benchmark split", "new")
DS, TD, WD = "$CUBBY_DATASETS", "$CUBBY_TRAINING_DATA", "$CUBBY_WORLDS"
L67 = "0067 (its manifest: train, dev, new_wording and the *_test splits)"


def E(name, root, files, state, of, what, **kw):
    assert state in STATES, state
    return dict(name=name, root=root, files=files, state=state, of=of, what=what, **kw)


def rr(v):                                  # the seven builds of 0067's rule rows
    return E(f"rule_rows_0067{v}", f"{DS}/rule_rows_0067{v}", ["rows.jsonl"], "new", L67,
             "0067's rule rows (an instruction and its plan), one build of the templates", by="split", cls="own",
             who="our templates; v4's builds add 2,5xx Alpaca instructions (CC BY-NC 4.0) with Nick's annotations",
             read=["instruction"], where={"split": ["train"]}, split_in="train only (the builds overlap: one at most)",
             held="dev, new_wording and every *_test split (0067)")


def lr(o, split):                           # the long rows of 0067, 0073, 0074 and 0077
    return E(f"long_rows_{o}", f"{DS}/long_rows_{o}", ["rows.jsonl"], "new", f"{o} (its manifest's splits)",
             f"{o}'s long instructions with their checks and replies", by="split", cls="own",
             who="our builder (0067's reply pools: written here)", read=["instruction", "replies[].text"],
             where={"split": [split]}, split_in=f"{split} (and its pair rows)",
             held="dev and every test split (" + o + ("; 0077's test_real and test_dolly" if o == "0077" else "") + ")")


ROWS = [
    E("wikidata_query_logs", f"{DS}/wikidata_query_logs", ["raw/organic.jsonl"], "new", "0055 (a count of query shapes)",
      "Wikidata's organic SPARQL query log", cls="open", who="Wikidata's users (queries)",
      lic="repo:docs/orders/0055-full-knowledge-base.md", lic_grep="logs are CC0", read=[], split_in="all (no order holds any of it)"),
    E("qawiki", f"{DS}/qawiki", ["raw/*.json", "*.tsv", "*.txt"], "benchmark split", "0055 (gold ids resolved)",
      "WikiKGQA's questions and SPARQL, its 2026 test files, 0055's resolved ids", held="its test files (a benchmark)"),
    E("ifeval", f"{DS}/ifeval", ["ifeval_input_data.jsonl"], "benchmark split", "0067 (spent)",
      "IFEval's prompts and its checker", lic="README.md"),
    rr(""), rr("_v2"), rr("_v3"), rr("_v4"), rr("_v4b"), rr("_v4_asked"), rr("_v4_asked_real"),
    E("ifbench", f"{DS}/ifbench", ["ifbench_test.parquet"], "benchmark split", "0067 (spent)", "IFBench's test",
      lic="checker/LICENSE"),
    E("dolly15k", f"{DS}/dolly15k", ["databricks-dolly-15k.jsonl"], "new", "Nick 2026-12-31 (Dolly in, tests out)",
      "Dolly-15k's instructions, contexts and responses", cls="share-alike", who="people (Databricks' staff)",
      lic="README.md", read=["instruction", "context", "response"], split_in="all but 0077's held prompts",
      held="0077's dev_real, test_real and test_dolly prompts (by text)"),
    E("oasst1", f"{DS}/oasst1", ["*.jsonl.gz"], "in already", "0144's conversation_new (OASST2's train, by text)",
      "OASST1's messages and trees", cls="open", who="people", lic="README.md", held="0077's test_real (by text)"),
    E("_discard", f"{DS}/_discard", ["*/*.jsonl"], "held or test", "0171 (an unread count set), 0067 and 0077",
      "builds moved aside: 0171's first count set (unread), older builds with their test splits"),
    E("unimorph_fra", f"{DS}/unimorph_fra", ["fra"], "new", "none (no order reads it)",
      "UniMorph's French inflection table (lemma, form, features)", cls="share-alike",
      who="people (UniMorph, from Wiktionary)", lic="README.md", read=[], split_in="all",
      langs_note="French word forms in a table: the reader finds no sentence, so all of it reads as other"),
    E("view_programs_0067", f"{DS}/view_programs_0067", ["rows.jsonl"], "new", "0067 (no split; held forms never drawn)",
      "0067's view programs, each with its replies, run by the VM", cls="own", who="our generator",
      read=["body", "replies[].text"], split_in="all"),
    lr("0067", "train"),
    E("cubelang_curriculum_0067", f"{DS}/cubelang_curriculum_0067", ["programs.jsonl"], "new", "0067 (no split)",
      "CubeLang programs, each compiled", by="kind", cls="own", who="ours (CubeLang's programs)", read=["text"],
      split_in="all"),
    E("rule_say_0067", f"{DS}/rule_say_0067", ["*.jsonl"], "new", "0067 (a review sample of its rule rows)",
      "a sample of rule rows with their said text", cls="own", who="our templates",
      split_in="none (its rows are rule_rows_0067's)"),
    lr("0073", "train"), lr("0074", "train"), lr("0077", "train_real"),
    E("cheez_records_0076", f"{DS}/cheez_records_0076", ["records.jsonl"], "new", "0076 (records of real runs)",
      "CheezML's certificates and refusals (JSON-LD)", cls="own", who="our programs", read=["record"],
      split_in="all"),
    E("tinygsm", f"{DS}/tinygsm", ["data/*.parquet"], "in already", "0115's plans (through the VM)",
      "TinyGSM's problems and programs", cls="model-written", who="a model (TinyGSM)", lic="README.md"),
    E("gsm8k", f"{DS}/gsm8k", ["train.jsonl", "test.jsonl"], "new", "0078 (test held; 329 train problems its dev)",
      "GSM8K's problems and solutions", cls="open", who="people (crowd)", lic="README.md",
      read=["question", "answer"], files_read=["train.jsonl"], side_rows=7473 - 329,
      split_in="train less 0078's 329 dev problems",
      held="test (1,319) and the 329 dev (0078/0086/0115/0121)"),
    E("hf/Nemotron-CC-Math-v1", f"{DS}/hf/nvidia__Nemotron-CC-Math-v1", ["**/*.parquet"], "in already",
      "0109's math shard (share 0 in option b, 0115)", "NVIDIA's maths pages", cls="agreement", lic="LICENSE.md"),
    E("hf/Nemotron-Personas-France", f"{DS}/hf/nvidia__Nemotron-Personas-France", ["data/*.parquet"], "new",
      "0079 (seeds for its chats)", "synthetic French personas (one shard of 12 on disk)", cls="model-written",
      who="a model (its card: personas generated synthetically)",
      lic="README.md", read=[], split_in="all"),
    E("hf/Nemotron-SFT-IF-Chat-v3", f"{DS}/hf/nvidia__Nemotron-SFT-Instruction-Following-Chat-v3", ["**/*.parquet",
      "**/*.jsonl"], "in already", "0109's chat shard", "NVIDIA's instruction-following chats", cls="model-written",
      lic="README.md"),
    E("blimp", f"{DS}/blimp", ["blimp.jsonl"], "benchmark split", "0100 (English grammar, all pairs)", "BLiMP's pairs"),
    E("xnli", f"{DS}/xnli", ["*/*.parquet"], "benchmark split", "0100 (test, evaluation only)", "XNLI's test, en and fr"),
    E("multiblimp", f"{DS}/multiblimp", ["fra/*.tsv"], "benchmark split", "0100", "MultiBLiMP's French pairs"),
    E("qfrblimp", f"{DS}/qfrblimp", ["*.jsonl"], "benchmark split", "0100", "QFrBLiMP's pairs", lic="README.md"),
    E("MANIFEST_0100.json", f"{DS}/MANIFEST_0100.json", [], "benchmark split", "0100",
      "the manifest of 0100's four benchmark sets (no row of its own)"),
    E("hf_0105/HelpSteer3", f"{DS}/hf_0105/HelpSteer3", ["*/*.jsonl.gz"], "new", "0105 (its slice screened)",
      "HelpSteer3's prompts, responses and preferences", cls="model-written",
      who="people (prompts, preferences) and models (responses)", lic="README.md", read=[], split_in="train"),
    E("hf_0105/Nemotron-RL-IF-Free-Form-v1", f"{DS}/hf_0105/Nemotron-RL-Instruction-Following-Free-Form-Formatting-v1",
      ["*.jsonl"], "new", "0105", "instructions with formatting checks", cls="open", who="a model (NVIDIA's)",
      lic="README.md", read=[], split_in="all"),
    E("hf_0105/Nemotron-RL-IF-Structured-v2", f"{DS}/hf_0105/Nemotron-RL-Instruction-Following-Structured-Outputs-v2",
      ["*/*.parquet"], "new", "0105", "instructions for structured outputs", cls="open", who="a model (NVIDIA's)",
      lic="README.md", read=[], split_in="all"),
    E("hf_0105/databricks-dolly-15k", f"{DS}/hf_0105/databricks-dolly-15k", ["*.jsonl"], "new",
      "a copy of dolly15k", "Dolly-15k again", cls="share-alike", lic="README.md", split_in="none (dolly15k's row)"),
    E("hf_0105/slice", f"{DS}/hf_0105/slice", ["*.jsonl"], "new", "0105's arms V2h and V2g",
      "0105's slices of Dolly and HelpSteer3, and their never-lists", cls="mixed",
      split_in="none (their sources' rows)", lic_note="its sources' cards: Dolly-15k CC BY-SA 3.0, HelpSteer3 CC BY 4.0 (their rows above)"),
    E("wikidata_0109", f"{DS}/wikidata_0109", ["entities_all.jsonl"], "in already", "0109's entities shard",
      "Wikidata's entities as lines", cls="open", held="0109's held-out tail (about 105,689 entities)"),
    E("shards_0109", f"{DS}/shards_0109", ["*.u32", "_entities_only/*.u32"], "in already", "0109 (entities, chat, "
      "convs, math)", "0109's shards and their build files", held="each shard's held-out tail"),
    E("shards_0115", f"{DS}/shards_0115", ["part0/*.u32"], "in already", "0115's plans", "0115's plans shard",
      held="its held-out tail"),
    E("route_0120", f"{DS}/route_0120", ["train.jsonl", "emitter_route_0120.jsonl", "held_*.jsonl",
      "mixed_0120.jsonl"], "in already", "0144's route source (planned, 0.5%)", "0120's route rows",
      held="held_*.jsonl and mixed_0120.jsonl (0120)", split_in="train.jsonl"),
    E("premise_0135", f"{DS}/premise_0135", ["**/*.jsonl"], "held or test", "0135 (spent)", "0135's premise questions"),
    E("crows_pairs", f"{DS}/crows_pairs", ["*.csv"], "benchmark split", "none named (a bias test)",
      "CrowS-Pairs, English and French"),
    E("wiki_new_0100", f"{DS}/wiki_new_0100", ["*.jsonl"], "held or test", "0100 (bits a byte on new text)",
      "articles created in the 30 days before 0100's read, and their pieces"),
    E("_colab_0100", f"{DS}/_colab_0100", ["*.zip"], "held or test", "0100", "0100's sets, zipped for Colab"),
    E("benches", f"{DS}/benches", ["**/*.jsonl"], "held or test", "every order's sealed sets (spent or held)",
      "the person-question, date, event and other sets of 0150 to 0181"),
    E("schema_plan_0144", f"{DS}/schema_plan_0144", ["*.jsonl", "_before_0149/*.jsonl"], "in already",
      "0144's schema_plan source (dev side)", "0144's schema plans", held="test.jsonl (0144); read1 seeds 3 and 4 "
      "(0149, spent)", split_in="dev.jsonl"),
    E("hendrycks_math", f"{DS}/hendrycks_math", ["*/*.parquet"], "benchmark split", "0144's screen (MATH test)",
      "MATH's test", lic="README.md"),
]
