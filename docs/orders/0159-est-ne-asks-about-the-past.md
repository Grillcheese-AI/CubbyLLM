# 0159 — A French birth question in its everyday wording: "est né" asks about the past
status: in progress (Code C, 2026-12-25); taker: Code C; the counts (items 1 and 2) first, nothing built before them
written: 2026-12-25 by Cowork · follows: 0155 (passed, one row's reading corrected after the freeze), 0158 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0155 was read once on a fresh set of 206 with the tier, the placement and the restate through the placement. Its
lines held. Its birth class showed a refusal the tier itself makes.
- **The everyday French wordings of a birth question have been read on 20 rows of two fresh sets, and all 20 were
  refused.** The everyday English wording was answered right on 20 of 20.

  | set, class | wording | rows | outcome |
  |---|---|---|---|
  | 0155's 206, `r_birth` | "Où est né(e) X ?" | 10 | refused, `time_mismatch` |
  | 0158's 430, `r_verb_after` | "Où X est-il né(e) ?" | 10 | refused, `no_plan` |
  | both | "Where was X born?" | 20 | right |

- **The French floors read so far are on another wording.** 0158's other French birth and death questions are
  "Quel était le lieu de naissance de X ?" and its like: 205 rows, all asked with "était" and none with "est"
  (Cowork counted the 430). Its French floors are on that wording. Few people ask it that way.
- **"Où est né(e) X ?" is refused by two rules that are each right alone.**
  - The tier's French tense reader (`statement_time.TENSE_FR`) reads "est" and "sont" as the present. It reads "a
    été" as the past, and knows no other compound past.
  - The time check (`question_forms.time_check`) refuses an event with no date when it is asked in the present or
    the future. A place of birth carries no date.
  - "Est né" is the passé composé of "naître". It asks about the past, and the reader takes its auxiliary alone.
  - All 10 rows were placed on one item, read by id, and had the right place in hand (Code C's Report,
    `1a9e0c66`).
- **"Où X est-il né(e) ?" gets no plan.** The placement took "Où" into the name's span on all 10, and none was
  answered (0158's Verdict, the tenth class). It holds "est" too, so the tense would refuse it next.
- **It is a refusal and no wrong, and no read lost an answer to it.** But with the flag on, a person who asks in
  French where someone was born is refused, and the same person asking in English is answered.
- **`CB_STATEMENT_TIME` does not go on with this.** This order comes before the shared-name order, which waits on
  Nick's word.
- **What it brings:** Cubby checks the time of each fact it says, and still answers "Où est né Victor Hugo ?" as
  readily as "Where was Victor Hugo born?". A conventional model answers both and checks the time of neither.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the spent sets (0150's, 0152's, 0153's,
   0154's, 0156's, 0157's, 0158's and 0155's 206), with the tree as frozen in 0155:
   a. every question about an event (a birth, a death; a place or a date), by language, by wording and by outcome.
      Cowork's table above is the start; confirm it and add the other sets;
   b. the 10 `time_mismatch` rows: the tense the reader gives, the everyday form that matched, and whether that
      form carries a tense of its own (`render` takes one);
   c. the 10 `no_plan` rows: the span the placement took, whether any form matched, what the seat wrote, and
      whether the time check would refuse the question once it had a plan;
   d. the questions that ask a date with "est" ("Quand est né(e) X ?"): how many the sets hold, and what the time
      check does on a dated event asked that way. If the sets hold none, read the rule offline on made ones;
   e. the present passive, which must stay the present ("Où est situé(e) X ?", "est dirigé(e) par"): how many the
      sets and the everyday forms hold, by the relation, and what the reader gives today;
   f. English: any wording where the reader gives the present on an event ("Where is X born?"), with its count;
   g. the everyday forms for the four event relations (place and date of birth and of death), by language and by
      tense: which French wordings a form takes today.
2. **Beside the counts, the 24 "chef du gouvernement" rows of 0155's read** (22 on the head relations, 2 on shared
   names), all refused `unknown_relation` with the relation flag on: what the seat wrote, and what the placement
   did on each (its case). Counts only. Cowork then rules whether it is this order's or one of its own.
3. **The fix is ruled after the counts.** Candidates, none built yet:
   - for the tense: the tense of the matched everyday form, where a form matched. Or a rule of grammar: "est" or
     "sont" with the past participle of a verb that takes "être" is the past. Those verbs are a closed class of
     the language;
   - for "Où X est-il né(e) ?": a question word is no part of a name's span, and the wording reaches a form;
   - whatever the rules, the present passive stays the present, and "Quelle est la capitale de X ?" stays the
     present.
4. **A fresh set, built once after the freeze with Cowork's salt.** People under the one-item rule; the spent
   pairs are left out. It has two parts:
   - **wordings the build has seen:** "Où est né(e) X ?", "Où X est-il né(e) ?", their death forms, and the
     English and the "Quel était" controls. Sizes are written here from the counts, before the freeze;
   - **wordings the build has not seen:** Cowork writes them after the freeze and gives them with the salt. They
     are everyday French and English ways to ask where and when someone was born or died.
5. **The scorer's rules are each run on a made case before the freeze** (0155's Verdict): a live label the store
   doesn't hold, a question with irregular spacing, a turn with branches and one without.

## Acceptance (pre-registered; the floors are set from the counts, before the freeze)
The set is pinned by hash and read once, from a clean worktree at the frozen commit, with 0155's stage.
- **The seen French wordings** (birth and death places): answered right, at least the floor set from the counts.
  **Kill: a wrong answer certified, one.**
- **A question of the present read as the past: 0. Kill: one.** Read on the present passive class and on the
  current rows of the regression.
- **0155's two kills hold:** a wrong current value 0; an ended fact said in the present 0.
- **The controls lose nothing:** "Where was X born?" and "Quel était le lieu de naissance de X ?" are answered
  right at least as often as on the reads above. The floors are written from the counts.
- **The wordings the build has not seen: reported by wording, with no line.** A wrong answer certified there is
  under the kill. The count goes to Nick as it is read.
- **Regression, compared row by row on the answer and the reason:**
  - 0155's 206 with the stage: no row changes but the French birth rows, and none of those turns wrong;
  - 0157's 360 and 0158's 430 with the stage: no right answer lost, no new wrong.
- **Reported, no line:** the date questions; refusals by reason; the source's errors (`wikidata.ERRORS`); the
  times.

## Constraints
- Truth comes only from the store. No model supplies it.
- The tier and the placement take no list of relations, states or question wordings. The everyday forms are the
  one place a wording is written, and each form added is counted and listed.
- The flag stays off for users. Nothing in the served preset changes.
- Rules written after a row was seen are counted and listed.
- A scorer's rule is tested on a made case before the freeze.

## Out of scope
- Shared names: their own order, after Nick's word.
- The other shapes the placement misses (a bracket with no space, a lower-case name end): their own order.
- French date questions that are not answered ("Quelle était la date de naissance de X ?": 46 of 87 on 0158's
  430): reported here if the counts explain them, fixed elsewhere.
- Turning the flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
