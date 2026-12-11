# 0118 — Talk modes: direct (only the answer asked for) and chatty (the answer in Cubby's words)
status: in progress (Code A, 2026-12-10; amended by Cowork after Code A's stop: chatty says the kept paraphrase, unset is today, a new fact set; see Amended); taker: Code A, after 0119
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("talk modes: 1- direct: do not paraphrase only give the answer requested 2- chatty: paraphrase the answer", then "yes" to writing it as an order) · hypothesis: none (an engineering order)

## Why
Nick, 2026-12-10: two ways for Cubby to talk. **Chatty** is what the server does today on a fact turn: the VM
certifies the facts, the talk seat paraphrases them (`ask.paraphrase`), and `grounded_prose` refuses any paraphrase
holding a capitalised word or a number the facts do not hold, so the plain answer is spoken instead. **Direct** is new:
the certified value and nothing else ("Paris.", "1879."), with no call to the talk seat (about 0.67 s a turn on
talk_v3a, 0113's read).
- **What it brings:** the user picks how much Cubby says; direct answers come back faster and carry no wording risk.
- **Over a conventional model:** an LLM's "be concise" is a style request and it can still invent; in both modes Cubby
  says only what the VM certified, and chatty only adds words around it.
- **In plain words:** ask for just the answer and you get just the answer; ask for a chat and Cubby explains, without
  adding a fact it did not check.

## Build
1. **The mode** (`CB_TALK_MODE=direct|chatty`; unset is today's chatty, byte for byte): read per conversation from the
   session state, so a user's choice holds for the conversation. Which mode is the default stays Nick's call; until he
   picks, it is chatty.
2. **Switching in the chat:** the user's own words set it, in English and French ("just the answer", "be brief",
   "réponds juste", "sois bref" -> direct; "explain", "talk more", "explique", "développe" -> chatty), matched by the
   host, never by the model; Cubby confirms in one short line.
3. **Direct on a fact turn:** the answer line is rendered from the certified record (the values, their unit, a date as
   the store holds it), no talk-seat call; the certificate and the refusal paths are unchanged.
4. **Direct on a turn with no facts** ("how are you"): the talk seat as today, with its reply cut to one sentence
   (the first sentence boundary, at most 32 tokens decoded).
5. **Chatty:** unchanged.
6. Tests: unset, every served reply on 0104's development turns is byte-identical to today's; direct never calls the
   talk seat on a fact turn; a direct fact answer holds every certified value and no other capitalised word or number;
   the switch phrases set the mode and the next turn follows it.

## Acceptance (pre-registered)
- **Line:** on 0104's development turns, direct gives the same right, wrong and refused counts as chatty (the facts
  are the same), and its fact turns are faster by at least the talk seat's mean decode time.
- **Reported:** the time a fact turn takes in each mode (mean, p95); the share of chatty paraphrases `grounded_prose`
  refused, which direct never needs.

## Constraints
- Rules in `CLAUDE.md` hold. The mode never changes what is certified or refused, only what is said around it.
- Cubby's character lines and the served preset's flags are Nick's calls.

## Out of scope
- A "show the work" mode (the certificate's steps rendered for the reader): order 0119 renders them.
- Choosing the route (order 0120).

## Amended (Cowork, 2026-12-10, after Code A's stop)
Code A's two findings hold (`dashboard/board/chat.js` speaks `reply || answer`; 0104 has no fact turns). What
replaces the premises:
- **Chatty is Nick's word: "paraphrase the answer".** In chatty, a fact turn whose paraphrase `grounded_prose` kept is
  said as that paraphrase, and the plain answer is said otherwise. The host decides what is said (it puts the kept
  paraphrase in `rec.reply`, or the equivalent), so the page does not choose. Walk and brain answers have no
  paraphrase and are said as today.
- **Direct** is as Build 3 and 4: the plain answer, the talk seat not called on a fact turn (the unused paraphrase is
  not computed), and a no-facts reply cut to one sentence.
- **Unset is today, byte for byte** (the board says `answer`; the paraphrase is still computed for the event stream).
  This replaces Build 1's "unset is today's chatty". Which mode is the default stays Nick's call; until he picks, it
  is unset.
- **Switch phrases:** "explain" and "explique" already raise the reply cap (`speech/talk_cap.MORE`); they also set
  chatty, one phrase doing both, and a test pins both.
- **Acceptance, replacing the line above** (both sets drawn or written before any run, seed 118):
  - **Set A, the walks (never paraphrased):** 200 of 0054's questions, 50 per bench, through `/turn` with
    `use_ask` in each of the three modes. Right, wrong and refused (0054's grader and golds) are the same in every
    mode, turn by turn.
  - **Set B, the paraphrased turns:** 200 questions written by rule from the store the server serves: 150 profile
    asks (who / what / where is X, entities with two facts or more) and 50 dated asks (the forms `ask_dated`
    answers). The questions are run in each mode. Three things are checked on every turn:
    - the certified part of every record (verified, the kept lines, `answer`, the refusal reason) is the same across
      the three modes;
    - direct calls the talk seat on none, counted from the event stream;
    - chatty says the paraphrase exactly where the guard kept it, and the answer elsewhere.
  - **Line (speed):** on set B's answered turns, direct's mean turn time is under chatty's by at least the talk seat's
    mean paraphrase time on the same turns.
  - **Kill:** any certified difference between modes, or a direct fact turn that calls the talk seat.
  - **Reported:**
    - mean and p95 turn time per mode on both sets;
    - the share of chatty paraphrases the guard refused;
    - on 0104's development turns (chat), unset byte-identical to today, and direct's replies one sentence.
  - Logs hold counts and times only; the replies stay off the repo.

## Report
<!-- the taker fills this in, then sets status: review -->
- **Stopped before building (2026-12-10):** two premises do not hold on today's code.
  1. **Chatty's paraphrase is never what the board says.** On a fact turn the board's `/turn` returns the ask loop's
     record and the page speaks `rec.reply || rec.answer` (`dashboard/board/chat.js` `said`); `rec.prose`, the talk
     seat's paraphrase (`ask_profile.paraphrase`, also from `ask_dated`), goes only to the event stream and the record.
     The chain walk (`ask.py`) and the brain's path (`brain.py`, `ReasoningCortex.task_answer`) never paraphrase: they
     already say the bare VM value. So today's served fact answer is already "direct" in what it says; what the talk
     seat costs (about 0.67 s, up to two decodes) is spent on profile and dated turns for a `prose` nothing here shows
     (another repo, cubbyverse, may read it: not checked).
  2. **0104's development turns hold no question of fact** (0104's Build 1; `served_0104.py`'s docstring), and 0104 is
     scored by Cowork's hand codes, not right / wrong / refused: the acceptance line has no fact turns to compare.
- **Questions:**
  - What should chatty be? (a) today, byte for byte (the board keeps saying `answer`; direct only skips the unused
    paraphrase, which is the speed-up); or (b) the board speaks `prose` when the guard kept it (a visible change, so
    "unset = today" would mean direct's behaviour on the board).
  - Which fact set for the line (right / wrong / refused and the fact-turn time in each mode)? E.g. 0054's or the
    worlds bench's questions through `/turn` with `use_ask`.
  - Note for the switch phrases: `speech/talk_cap.MORE` already matches "explain" / "explique" (it raises the reply
    cap to 160); chatty's phrases would share them.
