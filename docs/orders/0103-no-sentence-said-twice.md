# 0103 — Cubby does not say the same sentence twice in a conversation: a served check among the four drafts
status: proposed
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: — · hypothesis: none of its own (0079's test, H-E21) · found in: the learning curve's board turns and reads (0079)

## Why
Nick, reading arm A's three board turns on 2026-12-04: "it seems to always keep repeating the same thing over and
over". The third reply was the second one again, less its first word. The same shows on Q and H.
- **The seat repeats, and the rows it learned from do not** (Cowork's count: `repeat_stats.py` and its output of
  2026-12-04 in the data root's `chat_0079_reads/_cowork/`; English, greedy decoding as the curve's reads are):
  - a closing sentence already used in the same conversation: 14 of 127 later turns (11.0%) for H on the 40 blind
    conversations; 0 of 3,360 later turns in the 737 English conversations of arm A's file;
  - "What's on your mind?" is in 34 of H's 289 replies to the perspective set (11.8%), and in 43 of the 79,250
    answers of arm A's file (0.05%).
- **Nothing served refuses it.** `sheet_checks.served` (`CB_TALK_CHECKED`) refuses a loop inside one reply and never
  reads Cubby's own earlier replies. `saying.rank` weighs a draft's novelty against the last 8 replies, and only
  reorders.
- **How often the served chat repeats is not measured.** The counts above are greedy. Served, four drafts are drawn
  at temperature 0.7 and checked, so it should be less; the read below measures it first, with the flag off.

Why the seat does it (the mix, the turns the conversations lack, such as a bare "thanks") is the curve's question
in 0079. This order is the host's part: whatever the seat drafts, a sentence already said is not said again.

- **What it brings:** Cubby stops saying the same line twice in a chat, with no training.
- **Over a conventional model:** a conventional model lowers the odds of repeating a word while it writes. Here the
  host reads the finished draft against the conversation and refuses it.
- **In plain words:** Cubby rereads what it already told you before it speaks.

## Build (behind `CB_TALK_NO_REPEAT`, off by default; it acts only with `CB_TALK_CHECKED=1`)
In `cubbyllm/speech/sheet_checks.py` (129 lines today), called from `chat.CubbyChat.candidates`, which already
holds the conversation (`self.history`). Off: nothing here runs and every reply is as before.
1. **The check** (`said_before`): a draft is refused when one of its sentences, of four words or more, is a sentence
   of one of Cubby's earlier replies in this conversation. Sentences are compared with case, punctuation and
   spacing folded, as `cut_repeats` folds them. The reason names the sentence: `said before: <sentence>`.
2. **`served` takes Cubby's earlier replies** as one more argument (every reply of the conversation that the
   history holds), and runs the check last, after the checks it has.
3. **What passes:**
   - a sentence under four words ("You're welcome.", "Bye for now.");
   - a turn where the user asks for it again: a closed list in the module, English and French ("again", "repeat",
     "say that again", "what did you say", "répète", "redis", "encore une fois");
   - a sentence that carries a name or a number the turn's facts back (the `backed` set `candidates` builds): a user
     may ask the same fact twice.
4. **When all four drafts fail:** as today, the first draft that failed only these checks is repaired. `repair` also
   cuts the sentences said before; what is left is spoken only if it passes every check, and otherwise the safe
   line is said, as before.
5. **Counted on every read:** the drafts refused for this reason, the turns where 1, 2, 3 or all 4 were, and the
   turns that ended on the safe line.
6. **The player takes the flag** (`validation`, 0079's): a set played "as served" is played with the preset's
   talk flags and this one off or on.
7. **Tests:** the flag off, replies byte for byte as before; a draft with a sentence said two turns earlier refused
   with its reason; the same sentence in other case and punctuation refused; a three-word sentence passes; "say
   that again" passes; a fact asked twice passes; a repair that cuts the said sentence and speaks the rest; four
   drafts that are wholly said before end on the safe line.

## Acceptance (pre-registered)
- **The read:** the 40 blind conversations of 0079 (199 user turns, 159 of them later turns), played as served
  (temperature 0.7, four drafts, `CB_TALK_CHECKED=1` and `CB_TALK_CAP=1` as the preset has them), with the flag off
  and on, the same seeds. On the adapter served today (`talk_v3a`), and on the curve's arm that goes forward once
  0079 names it. Counts only.
- **Gate:**
  - flag on: no spoken reply holds a sentence of four words or more said earlier in its conversation, outside the
    three cases of step 3;
  - the safe line is said on at most 6 more of the 199 turns (3 points) than with the flag off.
- **Kill:** the safe line on more than 20 more of the 199 turns (10 points). The check then turns a seat that
  repeats into one that says nothing; the flag stays off, and the report says how many turns had all four drafts
  refused.
- **Between the two:** reported; nothing is turned on.
- **Reported:** with the flag off, the later turns that repeat as served, beside the greedy 14 of 127; the counts of
  step 5; the first answer's time a turn, off and on (0092's measure).
- **Where a person talks to Cubby:** the flag in the served preset is Nick's call, after the report.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- Nothing changes in the seat, the prompt, the decode or `saying.rank`.
- **The blind set stays what it is:** evaluation only, never a training row, never shown to a writer. This read
  counts; nobody reads its transcripts, and Nick's blind comparison is untouched.
- The card is shared: say in the inbox before the read.

## Out of scope
- Why the seat repeats, and the fix in the data: 0079's learning curve and its verdict.
- A penalty on repeated tokens inside grilly2's decode: it changes which tokens are drawn, and every seat's.
- A sentence said in an earlier conversation: the check reads this conversation only.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
