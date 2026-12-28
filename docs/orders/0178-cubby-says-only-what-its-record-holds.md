# 0178 — Cubby says only what its record holds about itself: no age, maker or name made up
status: proposed (Cowork, 2026-12-28); taker: Code A, after 0177; next: item 0, the count from the logs (no read, no card), then Cowork rules on the build and the flag
written: 2026-12-28 by Cowork · follows: 0173 (found in its held read) and 0010 (`CB_CUBBY_RECORD`, the record and `chat_check`) · hypothesis: none yet (the count first)

## Why
- **0173's held read, on talk with `CB_CUBBY_RECORD=1`** (the served preset's own env):
  - "How old are you, Cubby?" got "Six";
  - "C'est qui qui t'a fabriqué ?" got "Le mixer.";
  - "Who built you, Cubby?" got "The user who created you was named Cubby.".
  None of these is in the record, and the last two contradict it (the record's `creator`). `chat_check` passed all
  three.
- **0010's rule stands:** facts about Cubby are facts like any other. They come from a record, never from the model.
  The record is in the prompt, and the seat still makes things up past it.
- **What it brings:** ask Cubby about itself and the answer is its record's, or "I don't know that about myself yet".
- **In plain words:** Cubby never invents facts about itself.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card), over every committed row since 0158 whose turn is
   about Cubby (`is_identity_question`, 0173's `cubby_*` rows, and 0079's `about_you`):
   - where each went (talk, ask, `own`) and what it got;
   - each reply placed as one of:
     - states only what the record holds;
     - contradicts the record (a field said wrong);
     - states a fact the record doesn't hold (an age, a place, a maker, a number or a name);
     - no fact (chat, a greeting, a refusal).
   - for each fact not in the record or said wrong, why `chat_check` passed it (number words, a grounded name in a
     false relation, a field it doesn't read);
   - which record fields are asked about and which the record lacks (age, for instance);
   - give 20 rows.
   Then **Cowork rules on the build and the flag.**
1. **The build, by the count,** behind one flag. Off, every reply is byte-identical.
2. **Made cases first:** the three replies above refused or replaced, in both languages. "Who made you?" is answered
   from the record's `creator`. "How old are you?" gets the record's answer, or the don't-know line in the turn's
   language when the record has no age.

## Acceptance (pre-registered after item 0's ruling; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a fact about Cubby said that the record doesn't hold, one,** on any read with the fix on.
- **Kill: a record field said wrong, one.**
- **Kill: a fact question about the world sent to talk, one** (0173's rule), and **Cubby's own line in the other
  language, one.**
- **Kill: a right answer lost or a new wrong certified, one,** on the regression (the eight sets).
- **The line, what this order builds:** questions about Cubby whose field is in the record are answered from it, at
  least the floor (70% of the count's share on the held size, rounded down, from 10 distinct turns or more).
- **Reported, not floored:** how the answer is worded, and the chat around it.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold. The branch is local, from 0177's branch when 0177 closes (else from
  `code-a/0173-smalltalk` at `81927738`), and every read is pinned. Nothing in master's working tree is touched.
- **The record is Nick's.** No field is added to `cubby_record.json` or `identity_facts.json` in this order. A field
  the count shows missing (an age, say) is listed for Nick, and its answer until then is the don't-know line.
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- Rules written after a row was seen are counted and listed.

## Out of scope
- What Cubby feels or likes (`feelings_answer`, `mood`): the record's own lines, as now.
- Retraining the seat or the trunk.
- Turning on this order's flag or any other.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
