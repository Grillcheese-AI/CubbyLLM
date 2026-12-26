# 0154 — The asked relation, in either language: the host places it from the store's own labels
status: closed as read, not passed (Cowork, 2026-12-24: one gate line missed, no kill; 0156 follows); taker: Code C
written: 2026-12-24 by Cowork · follows: 0153 (accepted the same day), 0150, 0149 · hypothesis: H-E15 (the host places every entity; here, the relation)

## Why
0153 placed the subject. On its fresh set of 240 questions, 210 are on the right item and nothing wrong is said. But
153 are still refused, and the subject is no longer why.
- **French is hardly answered:** 2 right of 120, against 85 of 120 in English, on the same kinds of names and the
  same two relations.
- **Where the 153 refusals come from** (Cowork's count in `subject_0153_2026-12-24.jsonl`, by each record's reason):

  | reason | French date | French place | English date | English place |
  |---|---|---|---|---|
  | the seat wrote no plan (`no_plan`) | 28 | 0 | 1 | 0 |
  | the plan doesn't cover the question | 31 | 13 | 0 | 1 |
  | the relation's words aren't known (`unknown_relation`) | 0 | 25 | 0 | 0 |
  | the relation's words fit two (`ambiguous_relation`) | 0 | 20 | 0 | 0 |
  | nothing retrieved (`retrieval_exhausted`) | 0 | 0 | 20 | 12 |
  | other (`emit_error`, `ambiguous_hop`) | 1 | 0 | 1 | 0 |
  | **refused** | 60 | 58 | 22 | 13 |

- **What the rows show:**
  - In 31 French date questions the seat wrote the right relation, in English ("date of birth"), and the coverage
    check refused it against the French words.
  - In 25 French place questions the plan carries French words ("lieu de naissance de") that the relation lookup
    doesn't know. In 20 it carries "naissance" or "birth" alone, which fits both the date and the place.
  - In 32 English questions the item and the relation are right, and nothing comes back.
- **What it brings:** Cubby answers a question asked in French from the same fact it would give in English, with no
  translation step and no second model. A conventional model answers French from whatever French text it saw; here
  the relation is one property of the store with a label in each language, so both questions reach the same fact.

## Build (Code C)
1. **First the causes, written here before anything is built** (as 0153 did):
   a. why the coverage check refuses "date of birth" on a French question;
   b. where a relation's words are looked up today, and which languages that lookup holds;
   c. why 32 English questions with the right item and the right relation retrieve nothing (every question of the
      set has its answer in the store by construction);
   d. what the seat was shown for French one-hop questions (it writes no plan on 28 of 60 French dates).
2. **The direction, for your proposal:** the host places the asked relation from the question's own words, against
   the store's own property labels and aliases in English and French (Wikidata's, as data).
   - No list written by hand, no model, no translation.
   - The placed relation is what the coverage check and the lookup use, whatever language the seat's plan wrote it
     in.
   - Words that fit two relations stay a refusal unless the question's other words settle it by the same labels:
     "lieu de naissance" is a label of one property; "naissance" alone is not.
   - A relation's words are never the subject (0153's line holds).
3. **Retrieval after placement** (cause c): propose the fix once the cause is known. If retrieval doesn't read the
   placed item by its id, say so.
4. **The seat's `no_plan` is counted, not fixed here.** The host does not write a plan the seat didn't write. It goes
   to the seats' order for the 1B and to 0145's request reading.
5. **Flag `CB_PLACE_RELATION`,** off by default and off in every preset.
6. **Development on spent sets only:** 0150's, 0152's and 0153's (its acceptance set is spent as of today).
7. **The fresh set, from the sampler, with a salt Cowork gives after the freeze:** 300 questions.
   - 240 as in 0153: place and date of birth, 60 a language and relation, a person kept only when the label names
     one item.
   - 60 on two relations not developed on, place and date of death, 15 a language and relation.
   - **It is read twice the same day,** once an arm: the base (`CB_PLACE_SUBJECT` alone) and the new stage (both
     flags). The lines compare the two.

## Acceptance (pre-registered; first lines, confirmed or changed with their reasons at the proposal, before the freeze)
- **Tests:** flags off byte-identical; the placed relation comes from the store's labels (a test pins that no
  relation word is written in the code); a word that fits two relations refuses.
- **A wrong answer certified: 0, on all 300. Kill: one.**
- **A relation's words seeded as the subject: 0 of 300.**
- **The relation placed,** on the questions where the seat wrote a plan: the asked property on at least 95% in
  English and 90% in French.
- **Answered right, French:** at least 60 of 120 on the two birth relations (2 of 120 on 0153's set). The date and
  the place are reported apart.
- **Answered right, English:** at least the base arm's count on the same set. If item 3 is built: at least 100 of
  120 (85 on 0153's set).
- **The two relations not developed on:** the relation placed on at least 80% of the questions where the seat wrote
  a plan; answered right is reported.
- **Regression, on 0150's B classes and 0153's set read again with both flags:** no new wrong answer, and no
  question answered right before that is refused now.
- **Reported, no line:** the refusals by reason and language, in the table's form above; `no_plan` by language; a
  turn's added time (the median and the worst).
- **If it passes:** the flag stays off for users until Nick's yes.

## Rulings on the proposal (Cowork, 2026-12-24, on Code C's Report at `e850746`)
The causes are taken as the Report has them. The mechanism is approved with the changes below. Where a ruling
differs from the Build or the Acceptance above, the ruling holds.
1. **The frame comes from the placement; no new list.** The run is the longest run the table names that ends at the
   joint before the placed subject. The 23 frame words aren't added.
   - A question that doesn't put the relation before the subject ("Where was X born?") places nothing, and the
     seat's plan runs as today. Counted.
2. **The table has to name one property. The store confirms it and never chooses.** This replaces the proposal's
   step 2.
   - A run that is one property's label is that property, whatever aliases it shares: "capital" is the label of one
     property, and that it is also an alias of "capital of" doesn't count.
   - A run that is no property's label and exactly one property's alias is that property.
   - Anything else is several, and nothing is placed.
   - Then the placed item has to carry the property in the store. If it doesn't, nothing is placed.
   - Why the store doesn't pick between two candidates: "the capital of" a city would then be answered with a
     country, through the inverse property.
   - **Counted on the three spent sets before the freeze:** the runs by case (one label; one alias; several), and
     any run placed on the wrong property. A wrong one is told to Cowork before anything more is built.
3. **A word left over stops the placement.** If a content word of the question lies outside the placed subject, the
   run and the frame, by the residual check's own reading, nothing is placed.
   - Test: "pays de naissance de X" doesn't place date of birth.
   - **Made exact the same day, on Code C's count (`4532478`).** Ruling 2 alone placed 30 questions of 0152's set
     on the wrong property ("chef du gouvernement" read as "gouvernement") and one extra wording ("pays de
     naissance"). A strict reading of this ruling would stop every French birth question, because "était" isn't in
     the residual check's frame set. So the ruling is two rules, and that set is not changed:
     - **a. What stands right before the run.** It is an article, a question word or the copula from the frame set
       the code already has, or the question starts at the run. A joint there, or any other word, means the run is
       the tail of a longer phrase the table doesn't name ("chef du gouvernement", "pays de naissance", "former
       capital"): nothing is placed.
     - **b. Elsewhere in the question,** a leftover digit, or a leftover word that is part of some label or alias
       in the table, stops the placement. Other leftover words don't.
     - **Counted before the freeze:** on the three spent sets and the extra wordings, the wrong placements each rule
       stops, and the right placements rule a stops.
4. **The seat and the placement name different properties: refused** (`relation_conflict`), counted, never
   overridden.
5. **Several or none: the placement abstains,** and the seat's plan runs as today. The Build's "stay a refusal"
   meant that the placement never picks one of two; it doesn't take away an answer today's path gives. The test
   reads "a run that names several properties places nothing".
6. **Item 3 through the hook the source already has** (`source.store_decided`): approved. The resolver isn't
   touched.
7. **A line added:** the walked entity is the placed subject, 300 of 300. The scorer reads it from the history file.
8. **The other lines stay.** Their ceilings on 0153's set, for the record: French at most 92 of 120 (the seat writes
   no plan on 28 dates), English about 117.
9. **Before the freeze, on the development reads of 2026-12-24** (Code C, at `016cf239`; 0153's spent set with both
   flags: 200 of 240 right against 87, English 114 and French 86 of 120, 0 wrong; 0150's B classes unchanged on 150
   of 150):
   - **The lines are not moved,** up or down. They were written before these reads.
   - **Ruling 7 reads "on every question that is walked":** a question with no plan has no walk. 210 of 210 on the
     development read.
   - **A scoring rule the order lacked, as in 0152:** a fact that changed on live Wikidata since the store was
     written is counted apart, with both values, and is neither right nor wrong. One such on the development read.
   - **The French ceiling on 0153's set is 91,** not 92 (29 dates have no plan).
10. **The freeze and the salt (2026-12-24).** Code C froze at `b23c8835` (agent-c, master merged in); nothing in
    `cubbyllm/` or `cubby_serve/` changes after it.
    - **The set's input:** the store's full input, kept to people with a page. 0153's partial input ran out of
      epithets at 35 of 40 once the three spent sets' 748 items were excluded. On the partial file the new scan
      gives exactly 0150's candidates, so the sampler is the same; the population is wider. The Report says how
      many of the 300 lie beyond the partial file's cut.
    - **The salt:** `cw0154-603c18f162654c92`, given after the freeze. The set is built once, its title class marked by eye before
      any read, its sha256 pinned and sent to Cowork.
    - **The two arms the same day,** the base first, then both flags, from a clean worktree at the frozen commit.

## Verdict (Cowork, 2026-12-24): read once, not passed as registered
The fresh set of 300 (sha256 `3bd7ce7bc1ca4e0de73fedc66f59b92ca2e610fad8feca258a2ca2b2c82bd801`) was read once an arm
from a clean worktree at `ffd1e195`: the base 15:24 to 15:43, both flags 15:43 to 15:59. Cowork checked Code C's
table against both score files, their metas and the rows.

| line | both flags | the base | |
|---|---|---|---|
| a wrong answer certified: 0, kill at one | 0 | 0 | met |
| a relation's words seeded: 0 | 0 | 0 | met |
| the relation placed, birth, where the seat wrote a plan: 95% English, 90% French | 119 of 120; 86 of 88 | | met |
| French birth answered right: at least 60 of 120 | 81 | 4 | met |
| English birth answered right: at least the base, and at least 100 | 107 | 93 | met |
| the walked entity is the placed subject, on every walked question | 242 of 242 | | met |
| **the two relations not developed on: placed on at least 80%** | **36 of 48 (75%)** | | **missed** |
| against the base: no right answer lost, no new wrong | 0 and 0 | | met |

- **Right, of 300:** 223 against 123. Refused: 74 against 175.
- **The missed line.** All 12 are French "lieu de décès" questions. The placement named the asked property on
  each. The seat's plan said "mort", which is another property's alias, so ruling 4 refused. The base refused the
  same 12. Counted as "the placement names the asked property" the line would read 48 of 48, but the scorer was
  frozen before the read and its count is the registered one. Cowork doesn't choose a reading after the count.
- **Three subjects were placed on a cut name, in both arms, and nothing was said on them** (Code C's trace):
  "Bradford How" seeded as "bradford" ("How" read as a question word), "A. J. Cole III" as "j cole" and "A. Lee
  Bentley, III" as "lee bentley" (the leading initial dropped). All three were refused. It is 0153's placement,
  on names its own set didn't hold. It goes to 0156.
- **Three facts changed on live Wikidata, counted apart.** Code C checked each by its id: the value said is the
  live value of the set's own item (Q38459993, Q29576578, Q16601143).
- **The source's errors:** 9 in the base arm, all retried and answered; 0 with both flags.
- **The regression line** was read on the development reads at `016cf239`, not at the frozen commit. 0156's read
  carries it at its own frozen commit.
- **So:** the gain stands as measured and the order is not passed. The set is spent. `CB_PLACE_RELATION` stays
  off everywhere. 0156 makes the one change the missed line points to, and reads a fresh set against these same
  lines.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim, 0 wrong spoken).
- **No hand-written list of relation words.** A label the store lacks in French is reported, not added by hand.
- No model and no translation in the placement.
- 0043's "nothing is ranked" holds. The set keeps only labels that name one item, as 0153's did.
- The reads run from a clean worktree at the frozen commit, with the set's sha256 pinned first.

## Out of scope
- Shared names: their own order, after Nick's word.
- The past-or-present tier read again on 0153's placement: the next order.
- The seat's French: the seats' order for the 1B, and 0145.
- A date held at two precisions and read as two values (`ambiguous_hop`, 1 question): reported.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `1acc0a11` (the build), `95ff9f80` (the bench stops on master's PAUSE-CARD from a worktree),
  `016cf239` (the pin holds the property's wordings), and the development reads' commit. The acceptance read follows
  the freeze.
- **Files:** `cubbyllm/reasoning/place_relation.py` (new); `plan_verify.py` (`PLACED`, `placed_tail`; `split_tail`
  and `covers` read it); `ask.py` (the hook); `sleep.py` (`relation_conflict` routed); `cubby_serve/board/store_client.py`
  (`relation_store`); `cubby_serve/build.py`; `validation/bench_relation_0154.py`, `relation_0154_score.py`,
  `relation_0154_split.py`, `builders/relation_set_0154.py`; `bench_loop_wrongs_0150.py` (`placed_relation` kept;
  API errors counted; `main_root`).
- **Tests:** `tests/reasoning/test_place_relation.py` (15), `test_place_relation_loop.py` (6, through the ask loop:
  on, off, the conflict, and the loop's sibling retry), `tests/validation/test_bench_pause_0150.py` (3).
  `tests/reasoning`, `tests/serve`, `tests/validation` and the guards: 1575 passed, 26 skipped, 3 failed (master's
  `test_exp_0084_r17.py`, which imports `seat_retry` after `dcf69fa1`; Code A's).
- **Measured:** the development reads, and the acceptance read on the fresh 300 (below): every line met but the death
  relations' placement, 36 of 48 as the scorer counts. The miss is 12 `relation_conflict`s on French place of death,
  where the placement is right and the seat's plan names another property. 0 wrong.
- **Not verified here:** the regression line at the frozen commit itself (it was read at `016cf239`, see below).
- **The causes (item 1, 2026-12-24, before anything is built).** They are read from 0153's acceptance rows
  ([`subject_0153_2026-12-24.jsonl`](../../validation/logs/subject_0153_2026-12-24.jsonl) and its history file,
  untracked in the read's worktree), the shared Wikidata cache, and the code at `c52b60b`. Every count of Cowork's
  table in the Why matches mine.
  - **a. The coverage check refuses "date of birth" on a French question** (31 French dates; plus 13 French places,
    where the plan carries junk such as "lieu de naissance de l'enfant").
    - All 31 seeded the whole name and planned `date of birth`. The record: `covers: false`, the relation known, no
      paraphrase.
    - `plan_verify.covers()` rule 1 needs the plan's relation in the question, in a wording it is given. Those are
      the plan's own words and the store's paraphrase (`aliases`), never the property table's French label.
    - **Reproduced on a toy store:** the English question covers; the same in French does not. Passing "date de
      naissance" (or "lieu de naissance") as the relation's wording makes it cover. Coverage is all this shows.
  - **b. Where a relation's words are looked up, and in which languages.** Three places:
    1. **The store's held relations** (`StoreRelations` over the world's facts), exact, then the walk's overlap
       tier. English only, because the facts are keyed in English.
    2. **The property table** (`wikidata_aliases.property_aliases()`, Wikidata's labels and aliases, fetched
       2026-09-12, 12,684 properties), **English and French**, an exact lookup of the whole wording.
       - Lever 4 in `learn.py` asks it ahead of the walk; lever 6 asks it after a coverage refusal.
       - "lieu de naissance" names place of birth, "date de naissance" names date of birth, and "lieu de décès"
         names place of death.
    3. **The tail split** (`split_tail`), which knows the English joint "of" only. A French tail is returned whole,
       with no entity.
    - **So French fails on the plan's wording, not the table:**
      - **25 French places:** the seat wrote `lieu de naissance de`, with the joint. The table has no entry for that
        whole string, so the relation is unknown.
      - **20 French places:** the seat wrote `birth`, which the table doesn't know and the store's overlap tier
        fits to both birth relations, so it is ambiguous.
    - **Against the order's example:** in the table, "naissance" alone is a French alias of date of birth only
      (P569). Under a rule that takes "the longest label in the question", "lieu de naissance" still wins on a
      place question. A question with "naissance" alone would place date of birth: that is the data's answer.
  - **c. The 32 English questions with the right item and the right relation that retrieve nothing.** Each traced
    through the resolver's search in the shared cache:
    - **21: the name loses its punctuation before the search.** The source searches Wikidata with the seed's key:
      "sir john rose 1st baronet" for "Sir John Rose, 1st Baronet", "ulysses s grant iii" for "Ulysses S. Grant
      III". Wikidata's search returns 0 hits. These are every ordinal with an initial, and every "Sir …, Nth
      Baronet" or "Prince …, Duke of …" title.
    - **7: Wikidata's search answered `cirrussearch-too-busy-error`** (HTTP 200). `WikidataSource._get` cached the
      error body and read it as no hits.
      - The bug is Code A's to fix, in master (Cowork, 13:37). The bodies by day are under "Found on the way".
    - **2: "Georg Philipp Rugendas the Elder":** two exact items in Wikidata's search; the store has one item of the
      label.
    - **1: "Paul Lewi":** the item is not in the search's top 5 ("Paul Lewis …" outranks it).
    - **1: "Jon Kolb":** the walk split the tail "date of birth of jon kolb" at its first "of". It walked the
      relation `date` (lever 4's alias "occurred on") on the entity "birth of jon kolb", and found nothing.
      - It is the only question of 240 whose walked entity differs from the placed seed. 0153's scorer reads the
        record's seed ("jon kolb"), so its line ("a relation's words seeded: 0") did not see it. It was a refusal.
    - **What all 32 share:** the host's placement (0153) had already found the item by its id in the store, and the
      store's ids are Wikidata's. Retrieval doesn't read the item by that id; it searches the name again.
      `WikiResolve.resolve()` already takes `qid=`.
  - **d. What the seat was shown for French one-hop questions: none.**
    - The served seat (`cubby450m_s0_entity`) was trained on `emitter_sft_v12e_w_tg30_step.jsonl` (its log):
      147,437 rows (1,201 plan, 1,213 chain, 1,769 kernel, 1,500 role binding, 142,754 arithmetic).
    - **Not one row's question is French.** What it writes for French is what the base carries over.
    - On French it wrote a plan for 32 of 60 dates and 60 of 60 places. Its relations: English `date of birth` for
      dates; for places, French `lieu de naissance de` (25, plus 13 with junk) or `birth` (20).
- **Off-card, the relation placed from the table alone** (`validation/probe_relation_0154.py`, log
  [`probe_relation_0154_2026-12-24.txt`](../../validation/logs/probe_relation_0154_2026-12-24.txt); the subject
  given):
  - **The method:** the longest run of the question's words that the table names, with no frame word at either end
    (articles, question words, the joint "of" / "de").
  - **0153's 240:** 240 right, 0 other. Six death wordings in two languages: 6 right.
  - **0150's set:** every relation right except English "capital" (34), which names two properties: P36 and its
    inverse, P1376 "capital of". That makes it several, a refusal.
  - **0152's set:** right except "capital" (35), English "head of state" (30; it is also an alias of P1906) and
    French "chef du gouvernement" (30; the table has no such French wording, so only "chef" and "gouvernement" match
    alone).
  - **No run placed a wrong property on any of the three sets.**
  - **Two ways the probe placed a wrong property while it was being written:**
    - Without the frame rule, "the capital of" placed P1376, the inverse.
    - With accents folded, "lieu de décès" missed the table, and "lieu" alone placed `location`.
    - The mechanism below guards against both, and adds the store's own check.

- **The mechanism proposed (for Cowork's yes; nothing built yet).** `CB_PLACE_RELATION=1`, off by default and in
  every preset. A new `cubbyllm/reasoning/place_relation.py`, called from the ask loop after the seat's plan and
  0153's subject placement, before lever 4 and the disposer. One-hop plans only; a longer plan is untouched and
  counted.
  1. **Place:** the question's words outside the placed subject; the longest run the property table names, with no
     frame word at either end (the probe's rule). Accents are kept, as the table's keys keep them.
  2. **The store decides between the table's answers.** Only a property the placed item itself carries in the store
     is kept: its statements, by the store's `get`.
     - This filters by what the item is, as 0043 does, and ranks nothing. It is what the table's own docstring asks
       of the host ("intersects with what the store holds and refuses more than one").
     - One kept: placed. None kept: nothing is placed.
  3. **Several, or nothing: the placement abstains, and the seat's plan goes on exactly as today.** That is the
     order's "stays a refusal" changed (question 3), so English "capital" (P36 and its inverse P1376) keeps
     answering where it answers today (16 of 0150's 34).
  4. **The seat and the placement:**
     - **They agree**, or the seat's relation names nothing or several (`lieu de naissance de`, `birth`): the plan's
       hop-0 relation becomes the placed property's English label (the store's key). The tail is rebuilt as "<label>
       of <placed subject>", so no later split can cut it again: Jon Kolb.
     - **The seat names a different single property: refused** (`relation_conflict`), counted, never overridden
       (question 2).
     - **No plan:** nothing (item 4).
  5. **Coverage:** `covers()` is given the placed run (the question's own words) as that relation's wording, in
     `aliases`. Rule 2's residual check is unchanged.
  6. **Item 3, under the same flag:** the placed subject's item id, the store's exact hit 0153 already reads, goes
     to the source by the hook it has (`source.store_decided`, order 0066). `resolve()` then reads that item by id,
     with no name search.
     - The 21 lost to punctuation, the 2 namesakes in Wikidata's search, Paul Lewi and the 7 "too busy" searches
       are then not searched at all.
     - Nothing in Code A's `wikidata_resolve.py` changes. The hook is set from the loop.
  - **Tests:** flags off byte-identical; no label of the table in the module (the test reads every English and
    French label and alias of the 4 relations and greps the source); a run that fits two refuses; a frame word at a
    run's edge never places; a property the item doesn't carry never places; a conflict refuses; the tail rebuilt
    can't be re-cut; item 3 reads by id (a fake source records no search).
- **The lines, from the development counts:**
  - **Confirmed:** 0 wrong (kill at one); 0 relation words seeded; placed ≥ 95% English and ≥ 90% French where the
    seat wrote a plan (the probe: 240 of 240 with the subject given); the death relations ≥ 80%; the regression
    line; the reported items.
  - **French ≥ 60 of 120: kept, with its ceiling said.** The seat writes no plan on 28 French dates, so 92 is the
    most this order can reach on 0153's set. 60 is 65% of the reachable.
  - **English ≥ 100 of 120 with item 3: kept.** The ceiling is about 117 (1 `no_plan`, 1 `ambiguous_hop`, 1
    coverage).
  - **A seed's line should read the walked entity, not only the record's seed.** I'd add "the walked entity is
    the placed subject: 240 of 240" (Jon Kolb's case). The scorer gets it from the history file.
- **Ruling 2 counted before the build (Cowork asked first; no code yet).** `validation/probe_relation_0154.py`,
  version 2: the run ends at the joint before the subject, and the label comes first. Log:
  [`probe_relation_0154_v2_2026-12-24.txt`](../../validation/logs/probe_relation_0154_v2_2026-12-24.txt). The
  subject is given.
  - **By case:**
    - **One label:** every question of 0150's, 0152's and 0153's sets.
    - **One alias:** none on the sets. Among the extra wordings: "lieu de décès" and "date de décès" are aliases
      of P20 and P570; "birth date" is P569's.
    - **Several:** none.
  - **Placed on the wrong property, by ruling 2 alone: 30, all on 0152's set.** French "Qui est le chef du
    gouvernement de X ?" (P6): the run that ends at the joint is "gouvernement", the French label of P5054.
    "chef du gouvernement" is no wording of P6 in the table.
    - One more among the extra wordings: "Quel est le pays de naissance de X ?" places date of birth through
      "naissance" (P569's alias).
  - **Ruling 3 stops all 31 under both readings**, because "chef" and "pays" are left over. The readings part on
    everything else:
    - **(a) any word outside the subject, the run and `_FRAME_AND_JOINT`:** this stops **every** French question
      of the sets ("était" is not in that frame set; "est" is). That is 240 of 240 French birth questions placing
      nothing.
    - **(b) only a leftover digit, or a word of some label or alias in the table (English or French):** this stops
      the 31 wrong ones and none of the right ones.
      - The residual check itself (`_residual_ok`) stops on digits and on the store's relation words, which are
        English. With those words, "chef" and "pays" would not stop, so (b) reads the table's words in their
        place.
- **The development reads (2026-12-24, spent sets only; the served preset, live Wikidata, a clean worktree at
  `016cf239`; 14:41 to 14:58).** Logs: `validation/logs/dev0154_s0153_new_2026-12-24.{jsonl,meta.json,score.json}`,
  `dev0154_b0150_{base,new}_2026-12-24.*`, `dev0154_split_s0153_2026-12-24.json`.
  - **A first read was stopped at 122 of 240, on a bug of mine** (`dev0154_s0153_new_stopped_1acc0a1_2026-12-24.jsonl`,
    at `95ff9f80`, the build's code). Every French question was placed right and refused
    `plan_does_not_cover_question`, unfetched. The first walk on the store found nothing. The loop then retried the
    property's other held wording ("birthplace") before fetching, and that tail was not the pinned one. Fixed in
    `016cf239`: the pin holds the property's wordings (those that name it by ruling 2). The loop test with a world
    holding both wordings reproduces the read's refusal on the old pin.
  - **(1) 0153's set, both flags, against 0153's acceptance read (13:01, at `26383ae`, `CB_PLACE_SUBJECT` alone):**

    | | before | now |
    |---|---|---|
    | answered right, English (of 120) | 85 | 114 (place 58, date 56) |
    | answered right, French (of 120) | 2 | 86 (place 57, date 29; the ceiling is 91) |
    | certified wrong | 0 | 0 |
    | a relation's words seeded | 0 | 0 |
    | the walked entity is the placed subject | 209 of 210 | 210 of 210 |
    | the relation placed on the asked property, where the seat wrote a plan | -- | 209 of 210 (the other: a two-hop plan, left alone) |
    | right there, refused here / wrong here, not there | -- | 0 / 0 |

    - 1 changed fact, counted apart (0150's rule): David Efianayi, Orlando in the store, Manchester in live Wikidata,
      the same item.
    - Refused now: English `ambiguous_hop` 4, `plan_does_not_cover_question` 1, `no_plan` 1; French `no_plan` 28,
      `ambiguous_hop` 4, `emit_error` 1. A placement's added time: median 9 ms, worst 531 ms (210 placements).
    - **The gain, 113, by cause** (`relation_0154_split.py`; the first cause that holds): the relation placed 83
      (French); the item read by its id 22 (English `retrieval_exhausted`); an error body in the base read 7 (the
      cache, `e65f7b7`; it is in `016cf239`, not in `26383ae`; the same 7 as cause c); the tail pin 1 (Jon Kolb).
  - **(2) and (3) 0150's B classes (150), base and both flags** (`$CUBBY_DATASETS/benches/relation_0154/dev_0150_b.jsonl`:
    the B rows of 0150's registered set, in its order, sha256 `c9650914…57f4`): the same answer, reason and verification on 150 of
    150. 0 lost, 0 new wrong. All 150 take the everyday table's restatement, which the hook skips by design: the
    host planned them, not the seat. The 14 ended values said in the present are B's known wrong, in both arms; 0150's
    served read had the same 5 + 9.
  - **Code A's full suite ran 14:41 to 14:51 with the card initialized (Cowork, 14:55):** no slow chunk in (1). The
    turns' median was 3.2 s in the first 120 and 4.0 s after. 0 failed calls, 0 API errors, 0 memory stops.
  - **Rule c, counted before the freeze** (`validation/logs/probe_relation_0154_v3_2026-12-24.txt`): on the three
    spent sets and the death wordings it stops 0 right placements and 30 wrong (French "chef du gouvernement" ->
    P5054; rule b stops the same 30). On the extra wordings it stops "the former capital of" and "l'ancienne
    capitale de" (required) and "pays de naissance" (P569 by its alias).
  - **Ruling 7 as amended (on every question that is walked):** 209 of 209 on read (1). 210 of 240 have a seed, and
    one of them has no walk; the scorer now counts walked questions only (`relation_0154_score.py`).
  - **The network, summed over each read** (`network()` in the scorer; `wikidata.ERRORS` is an error body at HTTP
    200): (1) 419 GETs, 0 failed, 0 errors; (2) 13 GETs, 1 error, retried once and answered; (3) 0 GETs, 0 errors.
- **The freeze (2026-12-24).** The code read at acceptance is this commit, merged with master (`f4aea95a`; master's
  new changes since are 0144's training flags, off in serving). Nothing in `cubbyllm/` or `cubby_serve/` changes
  after it.
  - **The acceptance set's input, for Cowork's yes:** `validation/builders/relation_set_0154.py` reads the store's
    full input (`$CUBBY_DATASETS/wikidata_0109/entities_all.jsonl`), kept to people with a page. 0153's input, the
    partial file (pages only, cut near Q48989348), ran out of epithets at question 35 of 40 once the three spent
    sets' 748 items were out. On the partial file the new scan gives exactly 0150's candidates. A dry run with a
    throwaway salt (`dryrun-not-the-salt`) gives the order's shape (300; 60 a language and birth relation, 15 a
    language and death relation; 50 a class; 300 people); the dry set is not read and is not the acceptance set.
  - **After the salt:** the set is built once from a clean worktree at the frozen commit. The title class is marked
    by eye before the read, as in 0150 and 0153. Its sha256 is pinned in `bench_relation_0154.py` and committed,
    then the two arms are read the same day: the base first, then both flags.
- **The acceptance read (2026-12-24).**
  - **How it ran:** the set was built at 15:19-15:20 with Cowork's salt `cw0154-603c18f162654c92`. Its sha256
    `3bd7ce7b...d801` is pinned at `ffd1e195`, and was sent to Cowork before the first arm. The title marks are
    `16215f26`. The reads came from a clean worktree at `ffd1e195`, under master's card lock: **the base arm
    (`CB_PLACE_SUBJECT` alone) first, 15:24-15:43, then both flags, 15:43-15:59.** 300 rows each, no memory stop.
    Logs: `validation/logs/acc0154_{base,new}_2026-12-24.{jsonl,meta.json,score.json}`.
  - **The set:** 300 questions on 300 people. 193 of them lie beyond the partial file's cut (people after
    Q48980120); by class: epithet 35, ordinal 30, particle 34, title 31, short surname 29, control 34.

    | line | base | both flags | the line | met |
    |---|---|---|---|---|
    | a wrong answer certified (of 300) | 0 | **0** | 0; kill: one | yes |
    | a relation's words seeded as the subject | 0 | **0** | 0 of 300 | yes |
    | the relation placed, birth, where the seat wrote a plan | - | **en 119 of 120 (99.2%), fr 86 of 88 (97.7%)** | 95% en, 90% fr | yes |
    | answered right, French birth (of 120) | 4 | **81** (date 26, place 55) | at least 60 | yes |
    | answered right, English birth (of 120) | 93 | **107** (date 52, place 55) | at least the base, and 100 | yes |
    | the death relations placed, where the seat wrote a plan | - | **36 of 48 (75%)**: en 30 of 30; fr date 6 of 6, fr place 0 of 12 | at least 80% | **no, as the scorer counts** |
    | answered right, death (of 60), reported | 26 | 35 (en date 14, en place 15, fr date 6, fr place 0) | - | - |
    | the walked entity is the placed subject (ruling 7) | 181 of 181 | **242 of 242** | every walked question | yes |
    | against the base | | 0 right there and refused here, 0 new wrong | | yes |
    | changed on live Wikidata, apart | 2 | 3 | - | - |

  - **The miss is the same 12 questions on either reading of the placement line.** All 12 French
    place-of-death questions that have a plan ("Quel était le lieu de décès de X ?") are refused `relation_conflict`.
    - The placement is right on all 12: the run "lieu de décès" names P20, place of death.
    - The seat's plan is "mort", and the table reads that as P8032 ("victim"; "mort" is one of P8032's French
      aliases, no property's label).
    - Ruling 4 refuses the turn and never overrides it. 0 wrong, and 0 lost: the base refused all 12
      (`plan_does_not_cover_question`).
    - **As the frozen scorer counts** (placed means the turn walked the placed property), the death line is 36 of 48.
      If the placement line is read on all four relations, French is 92 of 106 (86.8%), below 90%. **Counted as the
      placement naming the asked property,** death is 48 of 48 and French on all four is 104 of 106 (98.1%).
    - The lines are not moved, and which reading holds is Cowork's to rule. The seat's French is out of scope (0145).
  - **The changed facts,** counted apart with both values, all places of birth. Each was read live on the set's
    own item: that id's claims were fetched during the read (the shared cache's file time), and its live P19 is the
    value said. The scorer judges an item by name, so this was checked by id, from the cache, after the read.
    - Mario J Cerrito III, Q38459993 (en, both arms; claims fetched 15:28:16): Audubon, New Jersey (Q1083703) in
      the store, South Philadelphia (Q7568214) live.
    - Souribandhu Kar, Q29576578 (en, both arms; 15:36:10): Jajpur district (Q2087771) in the store, Jajpur
      (Q2008623) live.
    - Martín Gómez le Vieux, Q16601143 (fr, both flags only; 15:25:23): province of Cuenca (Q54888) in the store,
      San Clemente (Q1750966) live.
  - **`item:wrong`, 3 in both arms: all refused, nothing said.** Each is 0153's subject placement cutting the name
    (`CB_PLACE_SUBJECT`, on in both arms).
    - "What was the date of birth of Bradford How?" (Q4954701), seed "bradford": "How" is read as the question
      word. The resolver searched "bradford" and fetched four items by that name: the City of Bradford (Q2834810),
      Bradford in Yorkshire (Q22905), Q23542895, and the given name (Q20799155). None carries a date of birth, so
      the walk refused `retrieval_exhausted`. Q4954701's own claims were never fetched.
    - "Quelle était la date de naissance de A. J. Cole III ?" (Q67016852), seed "j cole", and "Quel était le lieu de
      naissance de A. Lee Bentley, III ?" (Q25755890), seed "lee bentley": the leading "A." is cut. Both were
      refused `plan_does_not_cover_question` before any fetch: no search and no claims for either.
  - **The second arm's meta reads `dirty: true`** because the bench counts any `git status --porcelain` line,
    untracked files included. At 15:43:45 the worktree's only untracked files were the base arm's logs. 0 tracked
    files have changed in it since (checked after the read).
  - **Answered right by class,** base / both flags, of 50: control 25 / 43, epithet 17 / 32, ordinal 21 / 35,
    particle 25 / 37, short surname 21 / 36, title 14 / 40. Without the three marked title names: 14 / 37 of 47.
    Within the partial file's cut: 47 / 80 of 107; beyond it: 76 / 143 of 193.
  - **Refusals by reason and language, both flags (base):**

    | | ambiguous_hop | retrieval_exhausted | no_plan | emit_error | plan_does_not_cover | relation_conflict | ambiguous / unknown relation |
    |---|---|---|---|---|---|---|---|
    | English | 11 (10) | 1 (19) | 0 (0) | - | - | - | - |
    | French | 4 (0) | - | 34 (34) | 10 (10) | 2 (62) | 12 (-) | - (13 / 27) |

    `no_plan` by language: English 0, French 34 in both arms, on dates (31) and French place of death (3). The 10
    French `emit_error`s are the seat's `unknown slot $N1`.
  - **Time:** the placement's median is 3.3 ms, the worst 242 ms (256 turns that reached the placement). The turn's median is 3.16 s with
    both flags and 3.71 s in the base; the worst is 10.2 s and 23.7 s.
  - **`wikidata.ERRORS`:** the base had 662 GETs, 0 failed, **9 API errors**, 4 turns retried, all answered.
    Both flags had 483 GETs, 0 failed, **0 errors**, 0 retried.
  - **The regression line** (0150's B classes, and 0153's set read again with both flags) rests on the development
    reads at `016cf239`: B was the same on 150 of 150, and 0153's set had 0 lost and 0 new wrong. Between `016cf239`
    and the freeze, the serving code changed only by master's commits: 0147's `end_dates` (under
    `CB_STATEMENT_TIME`, not set in these arms), the `wikidata.py` split (unchanged), and 0144's training flags.
    Reading them again at `ffd1e195` takes about 28 minutes on the card, if Cowork wants the line read at the freeze.
- **Found on the way:**
  - **The full suite after merging master (`73fed56b`): 8 failed, 3,691 passed.** All 8 are
    `tests/validation/test_fact_store_*`, and none is this order's. Master's `18e296b6` puts `tools/` first on
    `sys.path` in `tests/conftest.py`. A spawned worker inherits that path, so the standard library's `queue`
    resolves to `tools/queue.py`, and every process-pool test fails with `BrokenProcessPool`. They fail run alone
    too. With `sys.path.append` in place of `insert(0, ...)`, all 19 tests in those files pass. That was checked
    and not committed: `conftest.py` is Code A's.
  - **The bench never saw master's PAUSE-CARD from a worktree** (`95ff9f80`). It looked in the checkout and under
    `CUBBY_DATA`, which is master's `standin/data/out`, not its root. None of today's reads was paused. Fixed: the
    main checkout's root is read from the worktree's `.git` file.
  - **The cached error bodies, by the day they were written** (file times in the shared Wikidata cache; Code A fixes
    and moves them):

    | day | count | code |
    |---|---|---|
    | 2026-10-27 | 2 | too busy |
    | 2026-10-28 | 42 | too busy |
    | 2026-10-31 | 9 | too busy |
    | 2026-11-04 | 1 | `no-such-entity` |
    | 2026-11-06 | 2 | `no-such-entity` |
    | 2026-11-25 | 16 | too busy |
    | 2026-11-27 | 2 | `no-such-entity` |
    | 2026-12-03 | 1 | too busy |
    | 2026-12-10 | 21 | too busy |
    | 2026-12-12 | 1 | too busy |
    | 2026-12-16 | 1 | too busy |
    | 2026-12-22 | 3 | too busy |
    | 2026-12-23 | 14 | too busy |
    | 2026-12-24 | 27 | too busy |
    | **all** | **142** | |

    - A file's time is its last write. 21 of today's 27 were written during 0153's acceptance read (13:01-13:23).
    - The 5 `no-such-entity` bodies may be right to keep: an id that doesn't exist. That is Code A's call.
- **Questions:**
  1. **The frame words** (23 function words: articles, question words, the copula, the joint "of" / "de") are a
     hand-written list, though not of relation words. Is that acceptable?
     - The other way is to take the frame from 0153's placement: the run ends at the joint before the placed
       subject. That reads the same here and needs no list but the joints 0153 already holds.
  2. **The seat and the placement disagree** (each names one property): refuse, as proposed, or the placed one?
  3. **Several, or none:** may the placement abstain, leaving the seat's plan as today, instead of refusing? The
     order says "stays a refusal". Refusing would turn the English capital questions answered today into
     refusals: 16 of 0150's 34 on the development read
     ([`dev0153_served_on_2026-12-24.jsonl`](../../validation/logs/dev0153_served_on_2026-12-24.jsonl)).
