# 0109 — More tokens: the 450M and the grown model on a fresh slice of the pinned cache, at equal hours
status: review (Code A, 2026-12-09)
written: 2026-12-08 by Cowork (Nick: "wouldnt just training the current model more with more tokens pay more ?", "or we can add tokens to the grow model", "we have 40B tokens in here to train with", and the grown model's checkpoints on Drive; then "can we add the era the entities live in (world id) ?") · approved: 2026-12-08 by Nick ("yes") · taker: Code A (the slice and the notebook, at home); Cowork runs the arms on Colab · hypotheses: H-E20 (unparked if approved), and the 450M's own data question

## Why
0108's arm 3 (the conv and the SiLU gate inside today's norms) tracks today's base within about 0.015 of held-out mix
at step 7,250, at 15.6% fewer tokens a second: as good, not better. Run 2 showed what more tokens buy the 450M: 4.80B
more took the held-out mix from 2.3615 to 2.2265. The pinned cache (`D:` on Nick's machine, 17.74B tokens of uint32, the
13 sources) has only been read through two 20% slices (`token_cache_base`, then `token_cache_cont` from the gaps), so
about 60% of it (about 10.6B tokens, computed from the slice fractions) has never been trained on.

The grown model (H-E20: depth x2 + FFN x2 with a memory read on every 4th of 64 layers, 1.36B) is on Drive with its
optimizer state (`runs/grow_mem_grown/grow_mem_grown_stable_end.pt`, and the final). Its one round saw 0.42B tokens at
6.2k tokens a second (micro 2, no recompute) and ended 0.089 above the continuation (2.315 against 2.227). H-E20 was
parked on 2026-11-24 because that round never paid back the growth's transient; fresh data and the throughput fixes
(recompute, a larger micro) are the reasons to ask again, against the 450M at equal hours, as H-E20's gate 1 asks.

The grow pilot (`runs/grow_pilot`, 2026-09-26, one hour an arm; logs and metrics only, no checkpoints) settled the
shape and the start: width x2 was furthest behind on every source and is out; depth x2 + FFN x2 with zero exits kept
`copy` (1.455 against the control's 1.460, the plain copy 1.805) and is the only grown shape; and an hour from an
annealed checkpoint went into climbing out of the re-warm. So both arms here start from their pre-decay stable_end.

- **What it brings:** a better base by the cheapest route we have (more of our own data), and a fair answer on growth.
- **Over a conventional model:** none here; this is the plain scaling question, answered on our own trunk.
- **In plain words:** feed today's model more of the text it has never seen, and see whether the bigger grown model
  gets more out of the same hours.

**Entity lines (Nick, 2026-12-08: "could we just add entities from wikidata so it recognize them?", then the era as a
world id).** Not facts to memorize (they stay in the checked store, order 0055) but a two-language who's-who: one short
line an entity with what it is, its other names, the reality world it lives in and its years.
- **What it brings:** Cubby recognizes more names in questions and in its facts block, knows what kind of thing each
  is and when it lived, tells namesakes centuries apart, and its era labels match the store's world ids.
- **Over a conventional model:** big models pick up names and dates unevenly from web text and mix up eras; Cubby
  learns each entity's kind and place in time from the same Wikidata its store answers from, in the store's worlds.
- **In plain words:** Cubby studies a who's-who in English and French, with when each one lived, while the facts
  themselves stay in its encyclopedia.

## Build (Code A)
1. **The slice** (at home, numpy only): `validation/make_base_cache.py --src <pinned cache> --dst <drive>/cubbyllm/token_cache_c3
   --exclude-frac 0.2 --exclude-dir <token_cache_cont>`, so no block either earlier run read is taken; the held-out tails
   byte for byte the same as both earlier caches (every number stays comparable). `--frac` from the `--dry` epoch table:
   the 450M arm's hours (below, at 47k tokens a second) draw at most 1 epoch of every shard over 1M tokens. Report the
   slice's tokens and GB and the Drive space free before writing; over 25 GB waits for Nick's word.
2. **The notebook** (`notebooks/more_tokens_0109.ipynb`, from a builder): an arm picker as in `base_hw_arms`; each arm
   in its own Drive folder, resumable from its slots; `CB_INIT_FROM` the arm's stable_end weights; today's base recipe
   otherwise (lr 3e-4, warmup 100, the decay the last 20% of the arm's hours, β2 0.95, weight decay 0.1, clip 1.0),
   S = 1024, `CB_HOURS` = the arm's hours (the arms run at different speeds, so they are compared at their ends, not
   step by step). The grown arm with `CB_GRAD_CKPT=1` and the largest micro that fits (the memory reads stay in; S = 1024 keeps them cheap; they are
   not gated). A last cell reads both arms against the lines below.
3. **The entity lines** (at home, from 0055's hot store, the 2025-12-29 dump; Wikidata is CC0):
   - **Which entities:** those with an English or French Wikipedia page (a sitelink); the count is reported.
   - **The line,** per language where the entity has a label: `label — description · aka alias, alias · reality:<Era> ·
     <years>`. Era by `cubbyllm.worlds.books.era_of_year`, so the labels are the store's (Prehistory, AncientClassical,
     MiddleAges, EarlyModern, Modern). Years from the entity's own truthy dates: people birth and death (P569, P570);
     organizations, places and works inception and end (P571, P576) or publication (P577); events point in time
     (P585) or start and end (P580, P582); BC written as BC. A span that ends in a later era carries both world ids,
     the earlier first. No date: no era and no years, never a guess. Aliases at most five, the store's order.
   - **The shard:** the lines shuffled by entity and tokenized with the base's tokenizer as `entities` in the slice,
     at 3% of the mix in the stable phase and the decay, both arms alike (at most 2 epochs in arm A's hours; if it would
     be more, report and lower the share). Its held-out tail is whole entities that never appear in training (both
     languages), so the held-out read is on unseen names.
   - **The 13 sources' held-out mix keeps today's weights**, read without `entities`, so every number stays comparable
     to 2.2265; `entities` is read apart.
4. **Tests:** both stable_end checkpoints load and give their logged held-out mix on a small batch; the slice's blocks
   overlap neither earlier subset (`_subset.json`); the notebook builds; a tiny two-arm smoke with `CB_HOURS` tiny.

## The runs (Cowork, Colab A100, one arm at a time)
- **Arm A, the 450M:** `base450m_cont_stable_end.pt`, 20 A100-hours.
- **Arm B, the grown model:** `grow_mem_grown_stable_end.pt`, 20 A100-hours. Its speed in the first 30 minutes is
  reported in the inbox before the rest of its hours run.
- Equal hours, not equal tokens: the pilot measured the same grown shape at 16,922 tokens a second against the 450M's
  48,318 on an RTX PRO 6000 (2.9x slower), so in 20 hours it sees about a third of arm A's tokens; that is the question.

## Acceptance (pre-registered)
- **Arm A against today's served base:** final held-out mix at least 0.03 below 2.2265 = better; within 0.03 = as good.
  `copy` at most 1.255, the needle in the window at 100%. A better arm A is a candidate base; serving it is Nick's call,
  and the seats are retrained or re-checked in orders of their own.
- **Growth (H-E20 gate 1):** arm B's final held-out mix at most arm A's + 0.02 = growth pays at these hours; more than
  0.05 above = growth stays killed (H-E20's kill line); between = report, no decision.
- **Entity lines (reported, not gated):** the `entities` held-out loss at each arm's start and end; and an era probe on
  1,000 held-out entities with a date: given the line up to `reality:`, the era the model scores highest, against
  the true era, beside the share of the most common era (the floor to beat).
- **Reported, not gated:** the 13 sources, the loss curves side by side, tokens a second, the needle at 1,024 and 2,048
  for arm B (its reads, at S = 1024 training).

## Constraints
- Rules in `CLAUDE.md` hold. Nothing served changes in this order.
- The raw `unified/` folder is not tokenized here; the slice is the pinned cache's 13 shards only (its `unified` shard's
  signature lists 11 files, without the two NSFW story sets the raw folder also holds).
- Colab: one A100 at a time. 0108's run 1 on arm 3 keeps the card until the slice is on Drive; then Nick decides
  whether it stops (Cowork's recommendation: stop it, unless Code B's CPU decode read shows a clear gain).

## Out of scope
- 0045's rented card (this order uses its tools on Colab instead), tokenizing more of the raw folders, the memory
  read's own gate (H-E20 gate 2), the seats on a new base.
- A facts-block shard (Wikidata statements as the host's facts block with questions): Nick chose the entity lines.
- **Order of the runs:** arm A first; arm B starts after arm A's readout.

## Changed by Nick (2026-12-08, in Code A's session)

- **Chinchilla, arm A only.** The 450M goes to 20 tokens a parameter: 576.2M x 20 = 11.52B, 6.60B seen (run 1 2.77B,
  the continuation to its stable_end 3.83B), so 4.92B here, `CB_STEPS=25025` of 196,608 (not 20 hours). Arm B dropped
  (1.33B parameters would need ~19.5B more), so H-E20's gate is not read in this order.
- **More Wikidata, not more passes.** The 13 sources stay at one pass at most (62% of the draw); `entities` takes 30%:
  every entity with an EN/FR label and description (with a Wikipedia page, or without one unless a bulk kind:
  scholarly articles, genes, proteins, compounds, stars and galaxies, taxa, Wikimedia pages), and each line also says
  its facts (occupation, citizenship, places, country, author, ...), named by label, after the era (the probe's prefix
  is unchanged). `wdstore sitelinked <dir> <out> all`; `validation/builders/entity_facts_0109.py`. The share is set
  once the shard's size is known (at most ~1.5 passes).
- **Built (2026-12-09):** the store pass stopped at chunk ~671 of 843 (Nick: stop and build; `--from-chunk` resumes it):
  26.95M entities, 9.03M dated, 26.06M English lines and 11.05M French, 1.230B tokens, 4.83M held out (105,689
  entities), `validation/logs/entities_meta_0109_2026-12-09.json`. At 30% of 4.92B the run reads it 1.2 times; the
  share stays. The era probe's 1,000 held-out entities are 91.8% Modern (58 EarlyModern, 16 MiddleAges, 8
  AncientClassical), so the majority floor is 91.8%: the probe as pre-registered can barely show anything. A probe
  drawn evenly across the eras is Cowork's call.

## Report
- **Commits:** `3c781fc` (the slice, `CB_SHARE_JSON`, `CB_EVAL_START`, the math/chat/convs shards, the entity-line
  builder, the era probe, the notebook); `4fe6c1e` (Nick's changes: Chinchilla on arm A, arm B dropped, wider
  Wikidata with facts); `966c952` (the entities shard); `e9058ac` (the probes load a train_base checkpoint; the
  `_clone` fix). cubelang-cowork, branch `cowork/wd-store` (pushed): `d07ebd2`, `7e3ee63`, `244b731`, `426db4a`
  (`wdstore sitelinked`: `all`, facts, `--from-chunk`, a wider resume window).
- **Files:** `validation/make_base_cache.py` (`--dry`, `--exclude-dir`), `validation/mix_shares.py`,
  `validation/train_base.py` (`CB_SHARE_JSON`, `CB_EVAL_START`, both off by default), `validation/add_shards_0109.py`,
  `validation/builders/{shard_0109,entity_lines_0109,entity_facts_0109}.py`, `validation/era_probe_0109.py`,
  `validation/probe_model.py`, `validation/exp_needle_recall.py` (loader, `_clone`),
  `notebooks/{_build_more_tokens_0109.py,more_tokens_0109.ipynb}`; logs `make_base_cache_c3_2026-12-08.log`,
  `slice_c3_overlap_2026-12-08.txt`, `add_shards_0109_2026-12-08.txt`, `add_shards_0109_entities_2026-12-09.txt`,
  `entities_meta_0109_2026-12-09.json`.
- **Tests:** 7 files (`tests/builders/test_{entity_lines,shard}_0109.py`, `tests/validation/test_{add_shards_0109,
  era_probe_0109,mix_shares,notebook_0109,probe_model_0109}.py`), 39 passed with the path and package rules. Off,
  `train_base` is unchanged (the share and eval-at-start flags read nothing when unset).
- **Measured (Cowork's run, Colab A100, from the inbox; numbers for Cowork to record with their logs):**
  - The data: `token_cache_c3` is 6.68B tokens of the 13 sources at `--frac 0.37`, 0 blocks overlapping either earlier
    cache, 13/13 held-out tails identical; `entities` 1.230B tokens (26.95M entities, 9.03M dated; 4.83M held out).
  - The run: shortened to Nick's Colab units, `CB_STEPS=9201` (stable to 7,360, `more_A_stable_end.pt` kept), stopped
    by `CB_WALL_H=3.8` at step 9,071 (130 short, lr at most 1.1e-5): no `more_A_final.pt`; `more_A_slotb.pt` is the
    result, 1.78B tokens of the planned 4.92B.
  - **Arm A against 2.2265:** mix **2.2489** at step 9,000 (+0.0224): **as good, not better**. copy 0.981 (line 1.255:
    met). Start check loads right (largest difference 0.0150). 12 of the 13 sources sit 0.021-0.065 above today's
    final; `unified` 1.0189 against 1.0409.
  - **Entity lines:** held-out loss 3.9749 at step 0 -> 1.1997. Shards: math 1.6922 -> 1.3956, chat 3.2922 -> 2.1162,
    convs 3.5237 -> 2.7393. **Era probe** (step 9,071): 977 of 1,000 against a floor of 918; earlier eras 63 of 82
    (AncientClassical 8/8, EarlyModern 43/58, MiddleAges 12/16), Modern 914 of 918; today's base: 0 of 82.
  - Growth (arm B): not run (Nick dropped it, 2026-12-08). Needle: not run (no final).
- **Not verified here:** every GPU number above (Cowork's); the needle on the result; the run past step 9,071 (the
  remaining 15,954 steps resume from `more_A_stable_end.pt` with `CB_DECAY_START=20020`, `CB_STEPS=25025`).
- **Found on the way:**
  - **Wikidata statement ids in `unified`** (Cowork): 7,536 `Q...$hex` ids in 4M sampled tokens, the shape of openbmb's
    `factnet_factsense_enfr` lines; no other shard has them. Worth a cleaning step before the next tokenization; the
    earlier caches' `unified` likely carries them (not checked).
    **Cleaned in `token_cache_c3` (Nick: "clean the ids", 2026-12-09):** `validation/strip_statement_ids.py` took
    2,031,952 ids out of `unified`'s training part at the token level (54,595,031 tokens, 2.3%; 2,379,121,792 ->
    2,324,526,761), the blank line after each kept; the held-out tail is byte-identical and held no id, so held-out
    numbers stay comparable. 10 malformed ids are left (truncated in the source). The old file is in the Drive's
    `cubbyllm/_discard/`; log `strip_statement_ids_c3_unified_2026-12-09.json`. The source jsonl and the earlier
    caches are unchanged.
  - The era probe as drawn is 91.8% Modern, so its floor is high; an era-balanced probe would say more (Cowork's call).
  - A few chemical kinds pass the BULK filter ("type of chemical entity"); small, left in.
  - `cubbyllm/worlds/wd_store_values.say_time`: year `-0099` is 100 BC in Wikidata, said as 99 BC (off by one on
    every BC year); not changed here (nothing served changes in this order).
  - The probes built the flat model and could not load a train_base checkpoint, and `_clone` shared `ctx_n`
    between branches (fixed in `e9058ac`).
  - The Wikidata store pass stopped at chunk ~671 of 843 (Nick: stop and build); `--from-chunk 671` finishes it.
- **Questions:** whether to resume the remaining 15,954 steps when units allow, and whether the `unified` ids get a
  cleaning order first (they are in the data the resume would read).
