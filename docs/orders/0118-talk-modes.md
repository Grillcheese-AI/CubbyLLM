# 0118 — Talk modes: direct (only the answer asked for) and chatty (the answer in Cubby's words)
status: in progress (Code A, 2026-12-10; Nick: "yes"); taker: Code A, after 0115, unless Nick names Code B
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

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
