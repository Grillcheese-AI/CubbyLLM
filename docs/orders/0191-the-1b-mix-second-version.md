# 0191 — The 1B's mix, second version: what Nick opened, and everything since November in the datasets folder
status: review (Code C, 2026-12-31: the 11 screens and the 15 shards on E:, 305.2M training tokens, the 13 times 0.951, as Cowork ruled at 02:49 and 03:14; before them, the list, 70 rows; the French share 14.2% as approved, 14.5% with the new sources; the proposal 4.36% new, the 13 times 0.933; 0 held proposed); approved by Cowork 2026-12-31, on Nick's words in 0144; taker: Code C, after 0181's regression and before 0185; then Code A applies what Cowork rules
written: 2026-12-31 by Cowork · follows: 0144 (the mix, `validation/builders/mix_0144.json`) · hypothesis: none

## Why
Nick opened the 1B's mix on 2026-12-31 (0144, "Data for the prototype, opened further"): seven kept-out sources go
in, and "everything since november" in the datasets folder.
- **The gap:** 43 top-level entries were created in that folder since 2026-11-01. Some are in the mix already, some
  are held or test sets, some are new. Nobody has the list with a state beside each.
- **What it brings:** the long run's corpus is decided once, with every source classed, before a token is uploaded
  and the trunk's $800 is spent.
- **In plain words:** a full list of the new data with a yes, a no or a "needs a look" beside each, so that nothing
  enters the big run by accident and nothing useful is left out.

## Build (Code C): read-only, no shard is built
0. **The list.** Every top-level entry of the datasets folder (`$CUBBY_DATASETS`) created since 2026-11-01, and the
   seven sources Nick opened, wherever they are kept: WorldReasoner, EM-DAT, Mitchell's book, MELD,
   `conversations_svc`, Dolly-15k and the conversation sets with no licence found.
   - **And the temporal folder** (Nick, 2026-12-31: "historical data is very important too"): its `historical`
     files and its `nyt_data`.
     - `historical`: a row a file. Who or what wrote it (a book's text, a person's list, a model's output), and
       whether the mix holds it already under another name (`verified_facts`, `books`).
     - `nyt_data`: the months held and the months missing, the fields a record carries (a headline, an abstract,
       a lead paragraph, a full text if any), its tokens on a sample, and its languages. Nick put it in for this
       prototype knowing what its terms are reported to say (0144).
1. **A row for each:**
   - what it is in a line, its files, its bytes, and its rows or documents;
   - **its state against `mix_0144.json`,** one of: in already (which source); a held or test set of an order (which
     one, from `kept_out`); a public benchmark's test or dev split; new;
   - **for a new one:** its licence as its card or README states it, quoted with the file's name; its class by
     0144's classes; its languages; whether anyone other than Nick wrote any of it; its tokens, estimated with the
     trunk's tokenizer on a sample; and the split that may go in;
   - **for a set with a train side and a held side** (the rule rows, the long rows, the route rows, GSM8K, MATH,
     OASST1): which side is which, by the order that split it.
2. **The French share,** which no one has measured: tokens by language for the mix as approved (option b), and with
   the new sources. On a sample of each shard, with the method stated.
3. **A proposal, as numbers only:** the mix's second version. Each new source's share at 2 passes or fewer, and what
   the 13 give up for it. `mix_0144.json` is not edited.
4. **The screens it would need, named and not run:** which new source is screened against which held sets before it
   goes in.

## Acceptance (pre-registered)
- **Every entry has a row and one state.** None is "unknown" without the reason.
- **Every new row has a licence quoted from a file,** or "none found" with where the search looked.
- **No held or test set of any order is proposed for the mix.** The check is the proposal's files against
  `kept_out`, by name, and by hash where an order gives one.
- **The token estimates state their sample and their method.**
- **Nothing changes:** nothing is tokenized into a shard, uploaded or moved, and no file in the datasets folder is
  written.
- **Kill:** a row or a line of a held or test set printed in the report or in a log. Counts only.

## Constraints
- Read-only. For a held or test set: counts, never a sample of its rows.
- **`conversations_svc`:** Nick says they are his, or written by the lab. Report counts and the speakers' labels
  only. If a file names a speaker who is neither, stop on that file and say so: his rule of no client data stands.
- **EM-DAT and Mitchell's book:** nothing of theirs is copied into the repo or a log. Counts and file names only.
- **The New York Times' files:** counts, months and field names only in the report and the logs; no headline or
  text of theirs. The key file beside them is not opened for this order, and nothing is downloaded.
- The prototype's weights stay internal (0144). No account, key or address in any file.

## Out of scope
- Building or tokenizing a shard, and editing `mix_0144.json`: Code A's, after Cowork's ruling.
- The screen of the 13 (0144's own job).
- The first session on AWS: it runs on the mix as it stands.

## Report
- **Commits:** `[0191]` items 0 to 4 and this report (Code C, agent-c; the hash is in the inbox note). On the way:
  `22c3e110` (0166's twins test leaves out `ts`, the clock second the full suite tripped on).
- **Files:** `validation/inventory_0191.py` (the list and its measures), `inventory_0191_licence.py` (the licence
  quotes), `inventory_0191_spec.py` and `inventory_0191_spec_b.py` (the 70 rows, their states and why),
  `inventory_0191_special.py` (EM-DAT, Mitchell, conversations_svc, the epub file, the Times' files),
  `lang_count_0191.py` (the language reader), `lang_share_0191.py` (item 2), `mix2_0191.py` (items 3 and 4's held
  check), `history_dups_0191.py` (the history books by name); tests in `tests/validation/test_inventory_0191.py`
  (12) and `test_lang_count_0191.py` (5). Logs: `validation/logs/inventory_0191_2026-12-31.json`,
  `lang_share_0191_2026-12-31.json`, `mix2_0191_2026-12-31.json`, `history_dups_0191_2026-12-31.json`.
- **Tests:** the 17 pass. They pin: counts by split; a held, benchmark or in-already set is counted and never
  sampled; no record's text in a row; a licence quoted from a card, or "none found" with where it looked, and a
  counts-only set never read for one; fields and a flat chat read by speaker; the train side only of a shard; the
  mix's share by source; a proposal's file refused by a held name and by a held hash. The guards
  (`test_guards`, `test_package_rules`, `test_local_paths`) pass; `scrub_local_paths`: 0 to rewrite.
- **Measured** (`inventory_0191_2026-12-31.json` unless named), against each acceptance line:
  - **Every entry has a row and one state.** 70 rows: the 43 entries of `$CUBBY_DATASETS` created since 2026-11-01
    (each one checked against the folder's list: none without a row), the seven sources Nick opened, the
    conversation sets and the temporal folder (9 history files, `nyt_data`). States: 41 new, 13 in already, 10 a
    benchmark's split, 6 a held or test set. None is "unknown".
  - **Every new row has a licence quoted from a file, or "none found" with where it looked.** Quoted from its card
    for 12 (Dolly-15k and its two copies CC BY-SA 3.0, UniMorph CC BY-SA 3.0, GSM8K MIT, Nemotron-Personas-France,
    HelpSteer3 and NVIDIA's two RL sets CC BY 4.0, MELD GPL-3.0, the query logs CC0 from 0055, chatbot_arena "CC, no
    version given" from 0144's inventory). "None found" with the folder searched for 27, beside who says what: our generators' rows (the order that made them),
    conversations_svc (Nick's), the history files (Nick's folder; their writers in `who`), the Times' files (Nick
    put them in knowing their terms, 0144). EM-DAT and Mitchell's book: no file of theirs read for a licence
    (counts and file names only); EM-DAT's licence is Nick's own (his words, 0134).
  - **No held or test set is proposed.** `mix2_0191_2026-12-31.json`: the 15 proposed sources' files, by name
    against the held split names and `kept_out` (two kept-out entries name a proposed source, GSM8K's and 0074's:
    both are held splits the proposal leaves out), and by SHA-256 against 48 hashes (the held and benchmark
    entries' manifests and every hash the kept-out orders name, a 16-hex one as a prefix): `all_checks_ok: true`.
  - **The token estimates state their sample and method.** The trunk's tokenizer (`grillcheese_bbpe128k`) on up
    to 400 records a file, drawn evenly through it, on the side that may go in; the estimate is the sample's tokens
    a record times the side's rows. The specials say theirs (EM-DAT's rows as "field: value" lines; NYT 24 months x
    50 records; the epub file split into its rule-parsed and model fields).
  - **Nothing changed.** Nothing tokenized into a shard, uploaded or moved; no file in the datasets folder, the
    training-data folder or the worlds written; the Times' key file never opened; `mix_0144.json` not edited.
  - **Kill: not met.** No row or line of a held or test set in a log or here: the logs hold counts, field names,
    file names, licence lines and shares (checked by a scan of every string and key in the inventory log).
- **Items 0 and 1, the list in brief** (every row's files, bytes, rows, class, who and side are in the log):
  - **In already (13):** oasst1 (0144's chat), tinygsm (plans), Nemotron-CC-Math (math), Nemotron-SFT-IF-Chat
    (chat), wikidata_0109 (entities), shards_0109, shards_0115, route_0120 (its train rows; held_* and mixed held),
    schema_plan_0144 (its dev side; test held), Claire FR, SystemChat and everyday (0144's conversation_new), and
    FineInstructions: the only FineInstructions file on disk is the source of the nemotron_qa shard.
  - **Held or test (6):** `_discard`, premise_0135, wiki_new_0100, `_colab_0100`, `benches`, WorldReasoner (its
    own terms are non-commercial academic research with anti-contamination rules and a canary; it is 0134 step
    1g's outside check). **Benchmark splits (10):** qawiki, ifeval, ifbench, blimp, xnli, multiblimp, qfrblimp,
    MANIFEST_0100, crows_pairs, hendrycks_math.
  - **New (41):** proposed 15, left out 26 with the reason each (`mix2_0191`'s `not_proposed`).
  - **The sides of the split sets:** rule rows: train only (dev, new_wording and every `*_test` held, 0067); long
    rows: train only (dev and every test held, 0067, 0073, 0074; 0077's train_real beside its held test_real and
    test_dolly); route: train.jsonl (held_* and mixed_0120 held, 0120); GSM8K: train less 0078's 329 (test held);
    MATH: test held (0144's screen); OASST1: in already as 0144's chat source (its test_real held, 0077).
  - **The history files:** epub_pdf_consolidated has 49,226 records, rule-parsed from books. Its summary,
    precursor_events and the four llm_* fields are a model's; the rule-parsed side is about 67.4M tokens, the model
    fields 11.6M. arkona has 18,441 lines over 62 books, a model's student and expert lines by their form. The two
    events files (40 rows) are a model's analyses. The three samples files (831, 771, 648 rows) are templated
    questions over a source named "10k years of human history". inventions holds 155 events from one book.
    train_augmented has 4,000 rows over 1,285 titles; for 1,990 of them the period is a "teacher" model's.
    **Under another name** (`history_dups_0191_2026-12-31.json`, by file names): of the epub file's 418 source
    books, 10 match a `books` file exactly and 240 fall within one's name, so about 250 may already be in the mix
    (screen 7). Of arkona's 62 books, 9 match exactly and 37 fall within. Neither of inventions' 2 names matches.
    None of them is in `verified_facts` but one epub book.
  - **The Times' files:** 294 files, 2,049,631 records, 293 months held and one empty (1851-08). 1,787 months are
    missing in 1851-09 to 2024-12; the last month held is 2024-07, so no 2026 record is in them. A record's fields:
    abstract, web_url, snippet, lead_paragraph, print_page, print_section, source, multimedia, headline (main,
    kicker, content_kicker, print_headline, name, seo, sub), keywords, pub_date, document_type, news_desk,
    section_name, subsection_name, byline, type_of_material, _id, word_count and uri. There is no full text. On 24
    months by 50 records: headline 34.5M tokens, abstract 87.0M, lead paragraph 49.8M and snippet 17.5M. All are
    English (French 0; the rest is short lines the reader can't place).
  - **conversations_svc:** three files, 250,918 rows; its speakers' labels are `user` and `assistant` only, so no
    third speaker and no file stopped. The semantic file holds 44,130 user turns and 117,502 assistant turns; the
    threaded file 20,349 user lines and 69,809 assistant lines. The user turns come to about 1.41M tokens.
- **Item 2, the French share** (`lang_share_0191_2026-12-31.json`):
  - **Method.** Each built shard: 256 windows of 512 tokens at seeded places (seed 191) on its train side, before
    its held-out tail (`_holdout.json`, or the meta's `held_out_tokens`). Each window is decoded and shared out by
    lines: a line goes to English, French or other by its function words, and a line too short to tell takes its
    text's language. A source not built yet takes its builder's log (creative: 0144's creative inventory, the
    before-1929 groups; facts: 0144's dev facts, its shown entities by language, a two-language one counted half;
    conversation_new: its inventory's sets by their cards). schema_plan's dev side and route's train rows are
    sampled as the inventory samples.
  - **The shards' French:** wiki_full 48.4%, entities 23.5%, convs 19.5%, wikipedia 14.6%, wikibooks 12.5%,
    books 8.9%, unified 5.1%, chat 1.5%, verified_facts 0.8%; the other nine under 0.3%. Unbuilt: facts 47.1%,
    conversation_new 40.2%, schema_plan 39.2%, creative 8.5%, route 0.4%.
  - **The mix as approved (option b): 14.2% French** (14.4% of the 98.5% measured; request_reading 0.5% and
    commonsense 1% not measured). **With the new sources (item 3): 14.5%** (14.7% of the measured). The French
    personas add more than the 13's cut takes away.
- **Item 3, the proposal, as numbers only** (`mix2_0191_2026-12-31.json`; the budget 15.05B tokens, 2 passes, 1 for
  the two model-written sets):

  | source | class | tokens | passes | share |
  |---|---|---:|---:|---:|
  | the Times' headlines and abstracts | held-not-cleared | 121.4M | 2 | 1.614% |
  | epub_pdf_consolidated, rule-parsed fields | held-not-cleared | 67.4M | 2 | 0.895% |
  | HelpSteer3 (train) | model-written | 115.7M | 1 | 0.769% |
  | Nemotron-Personas-France (1 shard of 12 on disk) | model-written | 101.6M | 1 | 0.675% |
  | EM-DAT (the file with the history) | non-commercial | 11.2M | 2 | 0.148% |
  | UniMorph French | share-alike | 6.5M | 2 | 0.087% |
  | long_rows_0074 (train and pair rows) | own | 3.0M | 2 | 0.040% |
  | Dolly-15k | share-alike | 2.3M | 2 | 0.031% |
  | chatbot_arena, the people's turns | unstated | 1.7M | 2 | 0.023% |
  | cubelang_curriculum_0067 | own | 1.5M | 2 | 0.020% |
  | conversations_svc, Nick's turns | own | 1.4M | 2 | 0.019% |
  | view_programs_0067 | own | 1.3M | 2 | 0.017% |
  | GSM8K train less the 329 | open | 1.1M | 2 | 0.014% |
  | rule_rows_0067_v4_asked (train) | own | 0.16M | 2 | 0.002% |
  | MELD train | non-commercial | 0.13M | 2 | 0.002% |

  - **Totals:** the new sources take 4.36%. The 13 give it up together, from 64.60% to 60.24% (each times 0.933);
    the other sources keep option b's shares. The 13's new shares are in the log (`thirteen_v2`).
  - **With conditions beside them:** EM-DAT, under Nick's own licence (his research, never in the product); the
    Times, on its terms as Nick knew them (the key ends 2027-01-04: nothing is planned on it); MELD (GPL-3.0 over
    a TV show's dialogue); the epub books, under the rights tracker (internal MVP only). These hold while the
    prototype's weights stay internal (0144).
  - **Left out, with the tokens a ruling would weigh:** wikidata_query_logs (179.4M, CC0 SPARQL: code-like, one
    skill), NVIDIA's RL instruction sets (291.1M and 10.8M, a model's prompts: for a later stage), cheez_records
    (3.0M), the other rule and long-row builds (one build at most: they overlap), arkona, the events files,
    train_augmented (a model's writing), the three samples files (an unnamed source), inventions (one book: a
    screen first), Mitchell's book (numbers 0134 reads), and the copies (0105's slice, the second Dolly).
- **Item 4, the screens it would need (named, not run):**
  1. **Dolly-15k against 0077's held prompts:** every Dolly row's instruction, normalized, against 0077's dev_real,
     test_real and test_dolly prompts, by text. A row that matches goes out.
  2. **GSM8K train against its test and the 329:** the train problems against GSM8K's test by question text, and
     against 0078's 329 dev ids (v12e val) by id. Then TinyGSM's train side against GSM8K test (0115's screen,
     re-run on this cut).
  3. **The rule and long rows:** v4_asked's train split against its dev, new_wording and every `*_test` split, by
     instruction text. 0074's train and pair rows against its dev, test, test_long and test_longer (0074's seed-74
     manifest) by instruction text and by read_rows hash.
  4. **HelpSteer3 and chatbot_arena against the benches:** prompts against every bench and held set in `benches/`,
     `premise_0135`, `wiki_new_0100` and 0135's, by 8-gram overlap. A 50-prompt slice of HelpSteer3 is 0105's arm
     (`hf_0105/slice`): those rows go out too.
  5. **conversations_svc against client data:** its speakers' labels are user and assistant only (counted). A screen
     for names and addresses in the user turns comes before the shard (Nick's no-client-data rule), and the
     assistant turns stay out (model-written).
  6. **NYT and the history files against 0134's held year:** no record dated 2026 (none is held: the files end at
     2024-07), and no record whose events 0134's held reads ask about, by date and entity (0134's held list).
  7. **The history files against the mix's books:** epub_pdf_consolidated's `source_filename` values and
     inventions' book against `verified_facts` and `books` by title, then the `source_text` passages by 8-gram
     overlap. A book already in the mix counts once.
  8. **EM-DAT against 0134's reads:** 0134's held questions over disasters (its kept-out entries) against EM-DAT's
     records by event id and year. A record a held question asks about goes out.
  9. **The canary and the contamination filters:** the WorldReasoner canary GUID (0134 step 1g) over every proposed
     file. Then 0142's allowlist and canary filter, and the token cache's canary filter on the build.
  10. **MELD's train against its dev and test** (by utterance and dialogue id), and the show's dialogue against
      `domains/drama`'s scripts (a screenplay counted twice).
  11. **Nemotron-Personas-France:** the personas' named people against the fact store's entities. A fictional
      person who shares a real one's name gets no fact from the persona.
- **Not verified here:**
  - The tokens are estimates from samples (up to 400 records a file), not counts. Nemotron-Personas-France has one
    of its 12 shards on disk, so the row gives that shard only.
  - The language reader is a function-word reader. A table or a list of names reads as "other": UniMorph French
    reads 99.7% other although its forms are French, and the built facts lines likewise, which is why facts takes
    its log. The French share is therefore a floor more than a point.
  - The history books are matched by file name, not text. The hash check catches a verbatim copy of a held file
    only; a held set hashed over its ids is screened by its rows (item 4), not here.
  - conversations_svc's user turns were counted, not read for names: screen 5 comes before any shard.
- **Found on the way:**
  - `paths.local.json`'s `CUBBY_TRAINING_DATA` still names F:. The data disk is D: now, so these runs set it in
    the environment; the file is unchanged.
  - An older copy of the temporal folder sits on the datasets disk (`temporal`, outside `$CUBBY_DATASETS`); its
    `nyt_data` is empty.
  - The pinned cache's folder also holds shards outside the 13: facts, facts_text*, facts_far1k*, spatial*, agent,
    program and instruct. A first run of item 2 read `facts.u32` as 0144's facts; it reads only the 13 now.
  - chatbot_arena's file is flat text with `user:` and `assistant:` lines; role-play names inside a turn are not
    speakers. The first read counted the models' turns too (8.5M); the people's turns come to 1.7M.
  - The full suite's 0173 tests need the git-ignored property table that only master's checkout holds (Cowork
    02:11).
  - My inbox was overwritten at 01:55 by a write that truncated before it read. The cause and the helper since are
    in the inbox; the rebuild comes after this order.
- **Questions:**
  1. **WorldReasoner** is one of the seven Nick opened, but by its terms and its role as 0134's outside check it
     stays a held or test set here. Does it stay out?
  2. **The rule rows:** which build? v4_asked is proposed. The v4 builds carry about 2,5xx Alpaca instructions
     (CC BY-NC 4.0) with Nick's annotations.
  3. **The query logs** (179M CC0): in, or left out as here?
  4. **Who wrote** the "10k years of human history" source behind the three samples files, arkona's lines and
     train_augmented? That is Nick's word.
  5. **The model-written sets** at 1 pass (Personas, HelpSteer3): or 2, or out?
  6. **cheez_records_0076:** what is it for in a base?

### Addendum: the rulings, the eleven screens and the shards (Code C, 2026-12-31)

**The rulings this rests on** (Cowork in the inbox, 02:49 and 03:14):
- **The questions above:**
  1. WorldReasoner stays out (Nick asked).
  2. The rule rows: `v4_asked`, train only, one build.
  3. The query logs: out.
  4. arkona, the three samples files, `train_augmented` and the two events files: out until Nick says who wrote
     them.
  5. The model-written sets: 1 pass each. HelpSteer3: only the answer the annotators preferred. The Personas: the
     one shard on disk.
  6. `cheez_records_0076`: out.
- **Further:**
  - Mitchell's book is out of the text mix.
  - The Times: headline and abstract, each line with its date.
  - EM-DAT: built here, never uploaded until Nick answers.
  - chatbot_arena's turns go through screen 5's patterns too.
- **On the screens' questions:**
  - Screen 3's 3,206 rule rows stay out: dev is read as unseen text.
  - Screen 6's text about 1i's held units goes out too.
  - Screen 7: the 9,076 records no book in the mix holds go in whole. The 40,150 that repeat a book go in without
    `source_text`.
  - Screen 8's 6,700 counted records stay in.
  - Dolly is in, with its 320 screened rows out. Nick's word of 2026-12-31 is later than 0077's line.
- **The shards:** on E:, in `shards_0191`, stopped under 5 GB free, each with a manifest. No shard for
  WorldReasoner, the query logs, arkona, the samples, `train_augmented`, the events files, `cheez_records` or
  Mitchell.

**The screens** (`c542b1a6`; [`validation/logs/screens_0191_2026-12-31.json`](../../validation/logs/screens_0191_2026-12-31.json),
counts and the SHA-256 of each drop list only). Their code is `validation/screens_0191_a.py` to `_d.py`; rows out
of rows in:

| | screen | out of |
|---|---|---|
| 1 | Dolly against 0077's held prompts | 320 of 15,011 |
| 2 | GSM8K against its test and 0078's dev | 339 of 7,473 (TinyGSM's cut: 0 of 6,350,518) |
| 3 | v4_asked train against its held splits | 3,206 of 12,198, all dev's wordings |
| 3 | long_rows_0074 against its held splits | 0 (both manifest hashes match) |
| 4 | HelpSteer3 against the benches, 0105's slice and never-lists | 1,807 of 52,199 |
| 4 | chatbot_arena against the benches | 52 of 33,000 |
| 5 | a person's details: conversations_svc | 9 of 44,130 user turns |
| 5 | a person's details: chatbot_arena | 184 of 33,000 |
| 6 | 0134's held reads: the Times | 112 in a scored shock's window; 3,383 and 10 name a held unit; 0 dated 2026 |
| 6 | 0134's held reads: the history file | 20 dated 2026, 161 in a window; 2,345 and 56 name a held unit |
| 7 | the history file against the mix's books | 40,150 of 49,226 repeat the book they name |
| 8 | EM-DAT against 1m's scored shocks | 1,406 of 28,123 |
| 9 | the canary | 0 of 317 files (3.1 GB) |
| 10 | MELD against dev, test and the scripts | 35 utterances and 12 dialogues |
| 11 | the personas against the hdc world's humans | 308 of 83,334 |

**The shards** (commit in the inbox note; `validation/builders/shard_0191.py`, `shard_0191_docs.py`,
`shard_0191_docs_b.py`; tests in `tests/builders/test_shard_0191.py`, 7).
- **Where:** 15 `.u32` files and their `_meta.json` in `$CUBBY_DATASETS/shards_0191`, 1,225,364,436 bytes; E: had
  8.57 GB free after. They were built 03:24:56 to 03:33:08.
- **The checks:** every drop list a screen hashed matches the screens log (screens 1, 2, 3, 4, 5's chatbot_arena,
  10 and 11), and every count a screen only counted matches too (5's conversations_svc, 6's 2026 and window, 8).
  A mismatch would have left no `.u32`.
- **Each manifest** gives rows in, rows out by reason, tokens (training, and the held-out tail: SHA-256 of
  `0191:<shard>:<key>` starting `00`, written after the training documents as in 0109), the file's SHA-256, the
  passes, the condition and, for EM-DAT, `not_for_upload`.
- **The recount** ([`validation/logs/shards_0191_2026-12-31.json`](../../validation/logs/shards_0191_2026-12-31.json),
  the training tokens at the ruled passes): 305,231,233 new tokens, share 0.0318. The 13 together take 0.61418,
  0.95078 of option b's.

| shard | rows in | out | training tokens | the format, where it is a choice |
|---|---|---|---|---|
| dolly15k | 15,011 | 320 | 2,513,597 | "User: instruction / context / Assistant: response" |
| gsm8k | 7,473 | 339 | 1,061,956 | question, then answer |
| rule_rows_v4 | 12,198 | 3,206 | 412,574 | the instruction **and its plan** as JSON (the inventory counted the instruction alone) |
| long_rows_0074 | 8,000 | 0 | 5,341,990 | the instruction, then each reply with the VM's verdict ("Kept to the instruction: yes/no") |
| view_programs_0067 | 2,000 | 0 | 1,409,640 | the program's body, then each reply with its verdict |
| cubelang_0067 | 4,568 | 0 | 1,406,034 | the program |
| unimorph_fra | 367,732 lines | 1 | 6,925,174 | one lemma a document |
| personas_fr | 83,334 | 308 | 97,032,844 | "field: value" lines, without the uuid and the `_list` copies |
| meld | 9,989 utterances | 184 | 147,604 | one dialogue, "Speaker: utterance" |
| helpsteer3 | 52,199 | 4,387 | 34,884,759 | "User: … / Assistant: …"; 1,807 by screen 4, 2,158 ties, **422 answers naming another model or its maker (0109's rule)** |
| chatbot_arena_users | 33,000 | 236 | 1,826,734 | the people's turns, "User: …" |
| conversations_svc | 44,130 sentence rows | 9 | 1,351,385 | one conversation's user messages (813 conversations) |
| emdat | 28,123 | 1,406 | 8,953,258 | "field: value", **without Admin Units, Entry Date and Last Update** |
| history_events | 49,226 | 2,525 | 21,499,789 | title, date, entities, category; `source_text` only where its book is not in the mix (38,635 without); **no book name** |
| nyt_headlines | 2,049,631 | 3,529 | 120,463,895 | one day a document, "date: headline. abstract" (8,800 days in the 294 months held) |

- **A reply's `held`** in 0067's and 0074's rows is the VM's verdict on it, not a held-out mark: no reply is out.
- **Not verified here:** what the base makes of each format. The 8-word hashes are Python's own (salted per run),
  so a rebuild is checked by its drop lists' SHA-256, not by the hashes.
