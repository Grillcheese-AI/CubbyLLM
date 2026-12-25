# 0160 — An event named as a noun asks no tense, under any of its names; and the wordings 0159 left refused
status: in progress (Code C, 2026-12-25); taker: Code C; the counts (item 1, a to f) first, offline; nothing built before them
written: 2026-12-25 by Cowork · follows: 0159 (passed), 0155 · hypothesis: H-F2 (its M3, temporal worlds)

## Why
0159 passed on a fresh 320, and its 80 unseen wordings were all refused. Three of the causes are the host's own,
and one of them refuses right answers in the served preset today.
- **A birthday question is refused with no flag on, with the answer in hand.** Code C's probe of 40 spent turns on
  the served preset (`probe0159_noun_2026-12-25`, clean at `4d2d0658`, no flag; Cowork read the rows):

  | wording | reached the time check | outcome |
  |---|---|---|
  | "What is X's birthday?" | 10 of 10 | refused `time_mismatch`, 10 of 10 |
  | "When is X's birthday?" | 10 of 10 | refused `time_mismatch`, 10 of 10 |
  | "What is the birthplace of X?" | 1 of 10 | 1 `time_mismatch`; 9 stopped before it, at the seat or the walk |
  | "What is X's date of birth?" | 0 of 10 | 9 stopped at the seat's plan, 1 `unknown_relation` |

  On the 20 birthday turns the loop held the date. It is the store's on 18; the other 2 have no one value in the
  store and were not judged (Code C's note).
- **With the stage, "What is the birthplace of X?" is refused 10 of 10** (0159's unseen class). The relation's
  placement put "the birthplace" on P19, and the time check then read "is" as the present.
- **The check's own rule already says what should happen.** "What is the date of birth of X?" names the event as
  a noun, and its "is" is the noun's: no tense is asked (`noun_tense`, 2026-10-24). But the rule reads one name of
  the relation, its label, in one shape, "the … of". 0159's rule b did the same for French with the property
  table's names. On a made fact the check refuses "What is X's birthplace?", "the birth place of", "the birth date
  of", "X's date of birth" and "the deathplace of" (Code C's count, `shape_counts_0159_2026-12-25.json`).
- **The two birthday forms are filed under the present**, beside "Where is X born?". The first two name a noun.
  The third puts the event's own verb in the present, and Nick's rule of 2026-10-24 refuses it. The table files
  them alike.
- **"Où est décédé(e) X ?" was refused 10 of 10** (`entity_unresolved`). The profile question's "Où est X ?" shape
  took "décédé X" as the entity. Its guard is a list of two participles, "né" and "mort".
- **Six more everyday wordings stop at the seat** (60 turns of the 80): it writes no plan the walk can use. The
  placement took the person's name on all 60. Those wordings are spent now, so writing forms for them is no longer
  fitting to an unread set.
- **What it brings:** Cubby answers "When is Victor Hugo's birthday?" with the date it holds, and still refuses
  "Where is Victor Hugo born?". A conventional model answers both and checks the time of neither.

## Build (Code C)
1. **First the counts, written here before anything is built.** Offline, on the nine spent sets (0150's to 0159's)
   and the tables, with the tree as frozen in 0159:
   a. **the names:** for each of the four event relations, the property table's label and aliases in English and
      in French. Which everyday nouns are there ("birthplace", "birth date", "birthday", "ville natale", "date de
      décès"), and which are not;
   b. **the shapes:** every question of the sets and of 0159's probe that names an event relation as a noun, by
      shape ("the N of X", "X's N", "le / la N de X"), with the tense the check gives today and what the turn did;
   c. **the forms:** every form on an event relation filed under the present or the future, by whether its wording
      is a noun's ("X's birthday") or the event's own verb ("Where is X born?"). Code C found 10 such forms and 2
      nouns among them; confirm it on all the tables, hdc's too;
   d. **what must stay refused:** the present and future verb forms of (c). List them. They are the kill class;
   e. **the profile question:** every shape of `ask_forms.profile_ask` that takes an entity after a verb, in both
      languages, and each guard that is a list of words. On the sets: the turns where the entity is not a placed
      name's span, and the turns a rule "the entity is a placed span, or the shape doesn't take the question"
      would change. **A right answer lost: the rule is not built**, and the count comes back to Cowork;
   f. **the six wordings the seat stops**, and "Où est décédé(e) X ?": for each, whether one form per gender takes
      it, and what else that form would take on the sets (a form must not take a question it reads wrong).
2. **The fix is ruled after the counts.** What Cowork expects to rule, none of it built yet:
   - **the noun rule by the table's names**, in the shapes "the N of" and "X's N", as rule b does for "le / la N
     de". The names come from the property table. No name is written in the code;
   - **the two birthday forms filed as a noun's**, so their "is" asks no tense. A change to the table, listed;
   - **the profile question's entity is a placed name's span**, in place of the list of participles;
   - **forms for the wordings of (f)**, each listed in the Report.
3. **One new flag, `CB_EVENT_WORDINGS`, off by default.** The always-on check and the forms table change only
   under it. With it off, every answer and every refusal is as today. The profile rule needs the placement, so it
   runs under this flag and `CB_PLACE_SUBJECT` together.
4. **A fresh set, built once after the freeze with Cowork's salt, read in two arms:**
   - **the served preset with `CB_EVENT_WORDINGS` alone:** what a user of today's Cubby would gain;
   - **0155's stage with it:** the three flags and this one.
   - People under the one-item rule; the spent pairs are left out. Its classes and floors are written here from the
     counts, before the freeze. Cowork writes a new unseen class after the freeze, as in 0159.
5. **Each rule of the scorer is run on a made case before the freeze**, as in 0159.

## Acceptance (pre-registered; the classes and floors are set from the counts, before the freeze)
The set is pinned by hash and read once in each arm, from a clean worktree at the frozen commit.
- **The noun wordings** ("What is X's birthday?", "When is X's birthday?", and the noun names the table holds):
  answered right, at least the floor of each class, in the arm the counts say can reach them.
- **Kill: a wrong answer certified, one**, on any class of either arm.
- **Kill: a present or future verb form of an event answered, one.** "Where is X born?" stays refused in both
  arms.
- **0155's two kills hold** on the regression: a wrong current value 0; an ended fact said in the present 0.
- **The controls lose nothing:** "Where was X born?" and "Où est né(e) X ?", at least as often right as on 0159's
  read.
- **Regression, compared row by row on the answer and the reason:**
  - with the flag off, 0159's 320 with the stage and 0158's 430 with the two placement flags alone: no row changes;
  - with the flag on, 0159's 320 with the stage: no right answer lost, no new wrong; the rows that change are
    listed by cause.
- **Reported, no line:** the unseen class by wording; refusals by reason; the changed facts by id; the source's
  errors; the times.
- **If it passes:** the flag stays off for users. Turning it on in the served preset is Nick's.

## Constraints
- Truth comes only from the store. No model supplies it.
- Nick's rule of 2026-10-24 holds: the event's own verb in the present or the future is refused.
- The check and the placement take no list of relations or question wordings. A relation's names come from the
  property table. The forms are the one place a wording is written, and each form added or refiled is listed.
- Nothing in the served preset changes. Every change is behind `CB_EVENT_WORDINGS`.
- Rules written after a row was seen are counted and listed. A scorer's rule is tested on a made case before the
  freeze. A line missed before the freeze is held, and the build changes.

## Out of scope
- The seat's routing of an everyday question: the 1B (order 0144).
- Shared names: their own order, after Nick's word.
- Two placement shapes, 1 row each on nine sets (a bracket with no space, "Richard Reading, CdeG(B)"; a lower-case
  name end, "Sir Henry Gough, 1er baronnet"): parked.
- "Quelle est la ville natale de X ?" if the table doesn't hold "ville natale": reported, and no name is written
  for it.
- Turning any flag on in the served preset.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
