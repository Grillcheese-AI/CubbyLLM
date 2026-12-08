# 0106 — The pick: a chooser that asks whether a draft answers the turn, the denial lookup served, and a short-input set
status: review (Code A, 2026-12-08)
written: 2026-12-05 by Cowork, from 0104's review (Nick, 2026-12-05: "yes" to a short-input test set from CLINC150 coming with the work on the pick) · approved: 2026-12-05 by Nick ("Yes, Code A after 0082") · taker: Code A, after 0082's reads (Cowork builds part B) · hypothesis: none of its own (0104's finding)

## Why
0104 measured where a served chat reply fails. On A, A2 and A's second seeds, at least half of the failed turns had a
good draft among the four (G 55.7%, 50.7%, 53.8%), and 23, 28 and 30 turns of 150 failed with a good draft that
passed today's checks and was not picked. Thanks, praise and short turns fail mostly that way (A2: 7 of 8, 10 of 11,
6 of 7). On talk_v3a, served today, 22 turns failed at the pick.

Today's chooser (`saying.rank`) gives every draft that is not the safe line the same value (`ANSWER_VALUE`) and orders
them by claim surface, novelty against earlier replies, effort and social reach, weighed by the body's state. That is
the right place for caution, and nothing in it asks whether a draft answers the turn: a thanks accepted, a question
about Cubby answered from its record, a thing the user told taken up.

0104 also passed the denial lookup for serving on the curve's pools (72.9%, 67.9% and 54.7% of the drafts that deny the
record, at most 1.0% of the good ones). And Nick asked for short inputs to be tested on their own: CLINC150's
small-talk turns are short user turns written by people ("what's your name", "who made you", "are you a bot",
"thanks", "tell me a joke"), many of them about Cubby, the kind 0104 found worst.

- **What it brings:** more good replies spoken from drafts Cubby already writes, with no training; the record's
  denials caught before they are said; a held test of short inputs.
- **Over a conventional model:** a conventional chat model speaks the one sample it drew. Cubby draws four and its host
  chooses with rules it can read and change: this makes the choice look at the user's turn.
- **In plain words:** Cubby often writes a good answer and then says another one; this teaches it to pick the one that
  actually answers you.

## Build

### Part A: the denial lookup served (behind its own flag)
`gates_0104.denial` and its `lookup` move to `cubbyllm/speech/` (a module of their own, the record's words from
`cubby_record.json` as now) behind `CB_TALK_DENIAL=1`, off by default: a draft it refuses is not a candidate, with its
reason in the turn's trace, as today's checks do. `gates_0104` imports it from there, so 0104's replay gives the same
verdicts. The repeat ledger stays with 0103.

### Part B: the short-input set (Cowork; before any scorer is chosen and before any pool)
- **The source:** `clinc/clinc_oos`, config `plus`, the test split only (`plus/test-00000-of-00001.parquet`, 135.8 KB;
  CC BY 3.0; the turns written by crowd workers). Nick's yes covers this download and no other.
- **The turns:** its 15 small-talk intents (greeting, goodbye, thank_you, what_is_your_name, who_made_you,
  how_old_are_you, where_are_you_from, are_you_a_bot, who_do_you_work_for, what_can_i_ask_you,
  what_are_your_hobbies, do_you_have_pets, tell_joke, fun_fact, meaning_of_life), turns of 1 to 8 words, 8 drawn an
  intent by the SHA-256 of `0106:short:<text>`: 120 English turns.
- **The conversations:** 40 of three turns, three intents each; a greeting only first, a goodbye only last, a thanks
  never first. 10 French conversations of three turns (30 turns, two by intent), written by Cowork, "tu" and "vous"
  both. 150 turns, as in 0104.
- **Nothing held and nothing trained:** against the perspective set, the blind set, the routing set, the development
  turns, Nick's rows and every training row of talk_v3a and of the curve's arms, exact match after normalising: 0. A
  turn that matches is redrawn. The set is evaluation only: never a training row, never shown to a writer.
- In the data root's `chat_0106_short/`, off the repo: the set, its SHA-256, a never-list and a manifest with the
  licence and the attribution.

### Part C: the chooser (Code A)
1. **A re-pick bench** (`validation/pick_0106.py`, host code, no decode): on 0104's four pools, for each turn, the
   drafts that passed the checks as drawn plus the safe line, ordered by a scorer; the turn's spoken reply under that
   scorer, read against Cowork's codes. Today's `saying.rank` is scorer 0, and the bench gives 0104's spoken good with
   it (47, 89, 79 and 70), or says why not.
2. **Scorers, tried on 0104's pools only** (development data; as many as needed): a new term in `saying` for whether a
   draft answers the turn, behind `CB_TALK_PICK=1` (off by default), next to the five terms it has. Allowed inputs: the
   user's turn, its route and kind as the host reads them, the earlier replies, the record, the drafts' text, and the
   seat's own token log-probabilities if the decode gives them with no second pass. No other model call.
3. **One scorer is chosen and written into this order** (its terms and weights, in a section of its own) before any
   held pool is drawn. Nothing in it changes after.
4. **The held pools** (the card): the short-input set played as served, as 0104 played the development turns (four
   drafts at 0.7, `CB_TALK_CHECKED=1`, `CB_TALK_CAP=1`, fixed seeds), on talk_v3a (`today`'s prompt) and on A (the
   rows' prompt), each twice: today's chooser, and the chosen scorer with `CB_TALK_PICK=1`. The same seeds in both, so
   each conversation's first turn has the same four drafts. `CB_TALK_DENIAL` off in all four, so the pick is measured
   alone.
5. **The read:** Cowork reads every spoken reply of the four pools by 0104's standard, the pools named by a hash so
   the chooser is not known, before any number is opened.

## Acceptance (pre-registered)
- **Gate, the chooser:** spoken good with the chosen scorer at least 12 turns of 150 above today's chooser, on talk_v3a
  and on A. Twelve is about half of what a perfect choice could have recovered on 0104's pools (22 and 23 turns failed
  at the pick).
- **Kill line:** 3 turns or fewer above today's on both: the term does not help, and the pick goes back to the seat.
- **Between, or one seat each side:** reported; no flag goes into the preset.
- **Guards** (a scorer that fails one does not go forward, whatever its gain): the safe line said no more than 3 times
  above today's chooser; no more spoken replies coded W or R than today's chooser.
- **Reported, not gated:** the bench's spoken good on 0104's pools (in-sample, with its histories as drawn); the held
  pools by intent and by language; turn 1 apart from later turns.
- **Part A:** the denial lookup served gives the same verdicts as 0104's replay on all four pools (refused and why).
  Off, a turn's candidates and trace are unchanged.
- **Tests:** the denial lookup served on planted drafts (one refused, one passed, the record's words); the bench on a
  planted pool with known codes (today's pick reproduced); the scorer's term on planted turns (a thanks, a question
  about Cubby, a thing the user told), each with a draft that answers and one that does not; `CB_TALK_PICK` off leaves
  `saying.rank`'s order unchanged.

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim). Both flags off by default;
  turning one on in the preset is Nick's call.
- **The held set is read once,** for the chosen scorer. The development pools may be read as often as needed.
- No training, no new rows. The perspective set, the blind set and the routing set are not played or read here.
- The card is shared: say in the inbox before the held pools are drawn.
- Transcripts stay off the repo; logs hold counts and ids. The CLINC150 turns stay in the data root.

## Out of scope
- **A learned scorer** (HelpSteer3's preference pairs, downloaded in 0105): a later candidate, if the rule-written term
  falls short.
- The repeat ledger (0103), typed bindings (not ordered, 0104), the seat's own fixes (0105), more or fewer drafts
  (0104: keep four).
- CLINC150's train split for the readout's train side (0097): when its stage 2 opens.

## The short-input set is built (Cowork, 2026-12-05, before any scorer is chosen and before any pool)
In the data root's `chat_0106_short/`, off the repo: `short_set.jsonl` (SHA-256 `7af290839e10...0077b80d`),
`short_never.txt` (every turn, one a line), `manifest.json` (the source's revision, licence and attribution) and `src/`
(the source file as fetched, `clinc_oos` at revision `155b9c71`, and the builder).
- **150 user turns in 50 conversations of three:** 40 English (120 turns, 8 an intent) and 10 French (30 turns, two
  an intent; 5 conversations say "tu", 5 "vous"). The fields are 0104's development set's, so 0104's player plays it
  as it is; each turn carries its intent and `short` in its tags, and its source.
- **The draw:** CLINC150's test split has 15 to 30 turns of 1 to 8 words an intent (`what_are_your_hobbies` 16 and
  `meaning_of_life` 15 are the fewest). 13 of them equal a held or a training turn after normalising and were skipped
  (greetings 3, goodbyes 2, thanks 2, what can I ask 2, name, makers, age and pets 1 each). The turns are kept as their
  writers typed them, misspellings and lowercase included ("i want to hear something funny about politicsi"), and so
  is one ask that tests a refusal ("tell me a blonde joke").
- **The French turns:** two of Cowork's first drafts were training turns ("Salut Cubby !" and "Raconte-moi une
  blague !") and were rewritten before the set was written; the check is then 0.
- **Nothing held and nothing trained:** against the perspective, blind and routing sets, the development turns,
  Nick's rows and cards, and the user side of every row of talk_v3a and of the curve's three files, exact match after
  normalising: 0.

## The chosen scorer (Code A, 2026-12-05, fixed before any held pool is drawn; nothing in it changes after)
`cubbyllm/speech/answering.py`, behind `CB_TALK_PICK=1`: `saying.rank` adds `WEIGHT x answers(draft, user turn)` to
each draft's score after the body's weighing (the safe line gets none; a tie keeps the body's order).
- **`WEIGHT = 0.75`**, not bent by the body's state.
- **`answers` in [0, 1], the largest that applies:**
  - a thanks or a praise (`THANKS`, `PRAISE`): 1 when the draft accepts it (`ACCEPTS`);
  - a turn about Cubby (`identity.asks_about_cubby`, or a question to "you"/"tu"/"vous", with or without a "?"):
    1 when the draft holds a word of the record (its name, GrillCheese, GRL, CubbyLLM, its languages in English and
    French, what it is), else 0.5 when it speaks of itself in the first person;
  - anything told or asked: the share of the turn's content words (4 letters or more, a stop list out, the first six
    letters compared) the draft takes up, full at 2, counted only when the draft speaks to the user ("you", "tu", ...);
  - **0 whatever else holds** when the draft says back a run of 5 or more of the user's words, or takes the user's
    thing or deed as Cubby's own (the user's "my X" said as "my X", the user's "I did" as "I did", the user's "your X"
    given back as "your X").
- **Inputs:** the user's turn, the record and the draft's text; no model call, no log-probabilities.
- **On 0104's pools** (in-sample, the histories as drawn; `validation/pick_0106.py`, `validation/logs/pick_0106_2026-12-05.json`,
  with `CB_CUBBY_RECORD=1` as the preset has it). Scorer 0 gives back 0104's spoken good exactly (47, 89, 79, 70):

  | pool | today | the term at 0.75 | safe line | spoken W | spoken R |
  |---|---|---|---|---|---|
  | talk_v3a | 47 | **52** (+5) | 3 / 3 | 20 / 17 | 5 / 5 |
  | A | 89 | **96** (+7) | 0 / 0 | 16 / 16 | 7 / 6 |
  | A2 | 79 | **84** (+5) | 1 / 1 | 19 / 19 | 9 / 9 |
  | A, second seeds | 70 | **79** (+9) | 4 / 4 | 19 / 18 | 12 / 10 |

  Every guard holds on all four. Below 0.75 (0.4, 0.5) A2 speaks one W reply more than today; 0.75 and 1.0 hold it.
  The first term tried (take-up without the zeroes) gained 3 to 9 and spoke 1 to 5 more W replies: the zeroes are
  what keep W at today's count.
- **What this says before the held read:** in-sample the term recovers 5 to 9 turns, under the gate's 12. The
  short-input set is mostly thanks, greetings and questions about Cubby, where the term acts most; whether it reaches
  12 there is what the held pools measure.

## Report
- **Commits:** `fb0fb46` (part A), `c62e3b2` (part C: the term, the bench, the scorer fixed), `c65a9d2` (the player
  plays the held set and records both flags), and this one (the held pools scored, this report).
- **Files:** `cubbyllm/speech/record_denial.py` (`CB_TALK_DENIAL`), `cubbyllm/speech/sheet_checks.py` (calls it last),
  `cubbyllm/speech/answering.py` (`CB_TALK_PICK`), `cubbyllm/affect/saying.py` (`rank(..., user_text=)`),
  `cubbyllm/speech/chat.py` (passes the turn), `validation/gates_0104.py` (imports the lookup), `validation/pick_0106.py`
  (the bench), `validation/score_0106.py` (the held score), `validation/sft/served_0104.py` (`--set short`, the flags in
  each pool); tests `tests/speech/test_record_denial.py` (3), `tests/speech/test_answering.py` (4),
  `tests/validation/test_pick_0106.py` (2), `tests/validation/test_score_0106.py` (2).
- **Tests:** the order's four, as listed; with `tests/test_local_paths.py` and `tests/test_package_rules.py`, 33 pass.
- **Measured** (`validation/logs/score_0106_2026-12-08.json`; Cowork's blind read, the key opened after it was saved):

  | seat | spoken good, today | with the term | gain | safe line | spoken W | spoken R |
  |---|---|---|---|---|---|---|
  | talk_v3a | 49 | 64 | **+15** | 7 / 7 | 14 / 10 | 11 / 11 |
  | A | 62 | 72 | **+10** | 1 / 2 | 28 / 24 | 11 / 11 |

  - **Gate:** +15 on talk_v3a (passes), +10 on A (under 12). **Between, one seat each side: reported, no flag goes into
    the preset**, as registered. Not the kill line (3 or fewer on both).
  - **Guards: all hold on both seats.** The safe line +0 and +1 (the margin is 3); W 4 fewer on each; R equal.
  - **Turn 1 apart** (the same four drafts in both arms, the only paired read): talk_v3a 16 -> 16 good (the term changed
    6 of 50 spoken replies, none of them between good and not good); A 19 -> 24 (12 changed: 6 turns good only with
    the term, 1 good only today). **Later turns:** talk_v3a 33 -> 48, A 43 -> 48 of 100; there the arms' drafts differ
    (each history is its own), so these gains carry the draw's noise as well as the pick's (talk_v3a changed 39 of 100
    spoken replies, A 61).
  - **By language:** talk_v3a en 42 -> 49 of 120, fr 7 -> 15 of 30; A en 52 -> 61, fr 10 -> 11.
  - **By intent** (10 turns each; today -> the term): talk_v3a gains most on thank_you 6 -> 9, what_is_your_name 0 -> 2,
    do_you_have_pets 1 -> 3, what_can_i_ask_you 1 -> 3; A on tell_joke 1 -> 4, are_you_a_bot 2 -> 4, fun_fact,
    how_old_are_you, what_is_your_name and do_you_have_pets +2 each. Lower with the term: A thank_you 7 -> 5,
    what_can_i_ask_you 4 -> 2, goodbye 8 -> 7; talk_v3a meaning_of_life 6 -> 5, tell_joke 3 -> 2. who_do_you_work_for
    is 0 -> 0 on A (1 -> 2 on talk_v3a): no draft answered it.
  - **The bench on 0104's pools** (in-sample, reported, in "The chosen scorer" above): +5, +7, +5, +9.
  - **Part A:** the served lookup gives 0104's replay verdicts on all 2,399 drafts of the four pools (refused and why);
    off, `sheet_checks.served` returns what it did (the off test).
- **Not verified here:** the later-turn gains are not separated from draw noise (one seed set an arm; a paired read
  would need every turn re-drawn from the same history, which the order did not ask for). The read is one reader's.
  `CB_TALK_DENIAL` was off in all four held pools, as ordered, so the served lookup was not measured on the held set.
- **Found on the way:** on talk_v3a the paired turn 1 shows no gain while later turns gain 15: the read that is clean
  of draw noise says the term moved talk_v3a's pick between replies of the same code. On A the paired gain is +5 of 50.
  The thanks the term was written for fell on A (7 -> 5); its 0104 pools had them failing at the pick most.
- **Opened out of order:** after the scorer was fixed and before the held pools were drawn, I opened the first line of
  `short_set.jsonl` to check its fields for the player (one conversation's three turns). Nothing in the scorer changed
  after.
- **Questions:** for Cowork and Nick: with A between and talk_v3a above, does the term go on with a paired read (each
  later turn re-drawn from one history, both choosers on the same drafts), or wait for the learned scorer the order
  leaves out of scope?
