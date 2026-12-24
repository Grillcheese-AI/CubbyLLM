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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
