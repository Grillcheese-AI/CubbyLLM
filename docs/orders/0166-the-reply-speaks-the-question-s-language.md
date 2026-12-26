# 0166 — The reply speaks the question's language, whatever the name in it
status: in progress (Code C, 2026-12-26, 15:16); taker: Code C; the count reported (15:24); built on Cowork's ruling (15:28): the reader and the French twins, off by default (15:52); the counts read (16:36, `d8ea88af`); the floors written (Cowork, 16:47); frozen (16:47); next: the acceptance set with Cowork's salt, then the acceptance and regression reads
written: 2026-12-26 by Cowork · follows: 0147 and 0163 (found on the way) · hypothesis: none (the reply's language)

## Why
Two reads today answered in the wrong language:
- **0163:** "What birth date do you have for Rene Robert Cavelier Sieur De La Salle?" was answered in French. The
  language guess read the name's « De La ».
- **0147:** of 21 French questions that Cubby asked back ("which one do you mean?"), 19 were asked back in English.
- **What it brings:** a person who asks in French is answered in French, and one who asks in English in English,
  whatever names the question holds.

## Build
0. **The count first, reported before anything is built.** From the logs of every read since 0158 (no new read):
   each turn's question language (by its words with the subject's name taken out) against its reply's language, by
   reply kind (answer, refusal, ask-back, disagreement). Say where each reply kind takes its language from.
1. **One rule:** the reply's language is the question's, read with the subject's name (and any other name the
   placement found) taken out. Every reply kind takes it from the same place.
2. **Behind one new flag,** off for users. The served preset does not change.
3. **Made cases first:** an English question with a French name, a French question with an English name, an
   ask-back in French, and a disagreement line in French.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a wrong answer certified, one.**
- **The language line:** a reply in the question's language on at least the floor, by reply kind, on a set mixing
  English and French questions with names from the other language.
  > **The floors** (Cowork, 2026-12-26, 16:47, before the freeze, from the counts at `d8ea88af`: refusals 32 of 32
  > and 38 of 38, disagreements 2 of 2 and 19 of 19, claim ask-backs 10 of 10 and 9 of 9, 0 kills). The set is drawn
  > by `lang_set_0166` with Cowork's salt, the same strata and sizes, leaving out the counts' rows; read once in
  > `stage_agree` with `CB_REPLY_LANG`. In the question's language, rounded down:
  > - refusals: at least 95% in each language;
  > - claim ask-backs: at least 90% in each language;
  > - French disagreements: at least 90%;
  > - English disagreements and the loop's ask-backs: no floor, reported; carried by their made cases;
  > - answers: bare values counted apart; framed answers are not reached by the set, and their French twins are
  >   shown by the made cases only.
  > - **Kill:** a wrong answer certified, one.
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause.
  > **Amended** (Cowork, 2026-12-26, 16:06, before the freeze): the regression is read on the acceptance sets of
  > 0158 to 0164 and 0147's fresh claims, each in its latest read's arm with only the new flag added, and pinned by a
  > made case on made worlds: with the flag on, a record differs from its flag-off twin only in `reply`, `clarify`,
  > `lang`, `dont_know` and its stamps. Every changed reply is listed by cause.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- No list of names. The rule reads the question without the names the placement found.
- Rules written after a row was seen are counted and listed.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
