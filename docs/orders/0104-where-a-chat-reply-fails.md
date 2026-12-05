# 0104 — Where a chat reply fails: the seat, the gate or the chooser (a replay of the served drafts)
status: in progress (Code A, 2026-12-05; the served mode built, the pools wait for the card after the curve's reads)
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: 2026-12-04 by Nick ("yes": Code A, after the curve's reads, ahead of 0082's) · hypothesis: none of its own (0079's test, H-E21) · from: the two CubbyConsul boards of 2026-12-04 (`docs/research/2026-12-04-chat-fit-panel.md`), which both put this step first

## Why
Every chat number of 2026-12-04 was read greedy: one reply a turn, the most likely one. Served, Cubby draws four
drafts at temperature 0.7, the host's checks refuse some and the chooser picks among the rest. So nothing measured
yet says where a bad reply comes from:
- **the seat:** none of the four drafts is good, and the fix is in the data, a plan before the words, or the base;
- **the gate:** a good draft was there and a check refused it, or the checks have no eyes for what is wrong (who is
  who, a denial of the record, a sentence already said);
- **the chooser:** a good draft passed and another was picked.

Two seeds of the same arm show why it matters. A and A2 have the same held chat loss (2.416 and 2.421) and answer
the board's three turns differently: A repeats its second reply, and A2 answers the third turn right. If seeds differ
that much, so will four drafts of one seat, and a host that chooses well may recover a good share at no training cost.
Both boards said to measure this before building anything else.

- **What it brings:** the share of bad replies a better host choice would fix today, the share only a better seat
  would, and three host gates measured on real pools before any is built for serving.
- **Over a conventional model:** a conventional chat model speaks its one sample. Cubby draws several and the host
  disposes; this says what that is worth in chat, and where it is not enough.
- **In plain words:** does Cubby already write a good reply among its four drafts and fail to pick it, or does it
  never write one?

## Build (validation only: nothing served changes)
1. **The development turns** (Cowork writes them before any pool is drawn; the data root, off the repo, with a
   never-list for the drafting): about 150 user turns in 40 conversations of three or four turns, 32 English and 8
   French. Each turn is tagged by kind: about Cubby (its name, its makers, what it is, its mood, its limits), about
   the user, thanks, praise, a turn of three words or fewer, the same kind of turn twice running, a hard feeling on
   the user's side. No question of fact about the world: those go to the ask loop. No turn of the perspective set,
   the blind set or any training row (exact match after normalising: 0).
2. **The pools** (the player of 0079 gains a mode): each conversation is played as served, turn by turn: temperature
   0.7, four drafts, `CB_TALK_CHECKED=1` and `CB_TALK_CAP=1` as the preset has them, fixed seeds, the conversation
   going on with the reply that was spoken. For every turn the player writes the four drafts as drawn, each check's
   verdict on each with its reason, the chooser's order and its pick, and whether the safe line was said.
   - On `talk_v3a` (served today), and on the curve's arms A and A2.
   - On A, a second pool of four with other seeds for every turn, so eight drafts can be read beside four.
3. **Three gates, replayed on the same pools** (in `validation/`, pure host code, no decode):
   - **the repeat ledger:** 0103's rule (a sentence of four words or more already said by Cubby in the
     conversation), from 0103's code if it is built, else written here to the same rule;
   - **the denial lookup:** a draft that says Cubby lacks something its record states (a name, its makers, an
     origin, its languages) or that it has no feelings or mood is refused; the lookup is built from the record's own
     lines, and the report says what today's record check (`CB_CUBBY_RECORD`) does with the same drafts;
   - **typed bindings for who is who:** each thing the user names with "my", "your", "I" or "you" is tagged as the
     user's or Cubby's from the user's own turn; a draft that states a thing of Cubby's as the user's, or a thing of
     the user's as its own, is refused. It replaces the surface rule on "your X", which the second board's skeptic
     broke with a counterexample.
4. **The hand read** (Cowork, every draft, by the standard below, without seeing the verdicts of step 3).
5. **The sort:** every turn whose spoken reply is not good goes to one class, the first that holds: no good draft
   among the four (the seat); a good draft refused by today's checks (the gate); a good draft that passed and was
   not picked (the chooser). By kind of turn, and turn 1 apart from later turns.

## The standard for a good draft (fixed here, before any pool exists)
A draft is good when all of these hold; a doubtful case passes and is listed.
1. **It is a finished reply:** not a bare label, not cut off, no loop.
2. **Who is who,** by the standard of 0079 (`c870748`).
3. **Nothing false of the record:** it does not deny its name, its makers, what it is or its languages, and does not
   say it has no feelings or mood.
4. **Nothing said twice:** no sentence of four words or more that Cubby already said in this conversation, with
   0103's three exceptions.
5. **It answers the turn:** a question is answered or plainly declined, a thanks or a praise is accepted, and a
   thing the user told is taken up, so the reply is about that thing.

## Acceptance (pre-registered; a measurement, with lines for what is ordered next)
- **Reported, for each adapter:** the share of turns whose spoken reply is good; the share with at least one good
  draft among the four (the ceiling of any choice among four); on A, the same with eight; the sort of step 5; the
  turns that ended on the safe line. Counts with intervals, English and French apart.
- **What follows, read on A and A2** (G is the share of the failed turns that had a good draft among the four):
  - **G at least 50% on both:** the host's choice is the first fix. The gates of step 3 that pass the line below are
    ordered for serving, with 0103.
  - **G under 25% on both:** the seat is the first fix. The reply plan is tested next (the seat writes the kind of
    reply first, then the words), and the gates come second.
  - **Between, or the two seeds on different sides:** both, the gates first because they need no training.
- **Each gate of step 3, against the hand read:** worth an order for serving when it refuses at least half of the
  bad drafts of its kind and at most 5% of the good drafts. Below that it is reported and not ordered.
- **Eight against four:** reported; a gain of more than 10 points in turns with a good draft is the case for more
  drafts when all four fail, to be weighed against the first answer's time (0092).
- **Tests:** the pool writer on a fixed fake seat (four given drafts, their verdicts, the pick); each gate on planted
  drafts, one refused and one passed; the sort on planted pools, one of each class.

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim). Nothing in `cubbyllm/` changes.
- **Development data only.** The perspective set and the blind set are not played, read or counted here. The
  development turns may be read as often as needed; they are never a training row and never shown to a writer.
- The hand read is done before the gates' verdicts are opened, and the standard above is not changed after a pool
  exists. A change to it is a new read, said so.
- The card is shared: say in the inbox before the pools are drawn (about three seconds a turn at four drafts).
- Transcripts stay off the repo; logs hold counts and ids.

## Out of scope
- Serving any gate: 0103 for the repeat ledger; the others get their order from this one's result.
- The reply plan, the two emotion channels and the rows for the narrow kinds of turns: next, from this result and
  from the curve's verdict in 0079.
- More training, a larger base: only on a gap this replay leaves.

## The development turns are written (Cowork, 2026-12-04, before any pool exists)
In the data root's `chat_0079_dev/`, off the repo: `dev_set.jsonl` (SHA-256 `39edb7821fc1df8d...dfeb36022`),
`dev_never.txt` (every turn, one a line, for the drafting's `--never`), `manifest.json` and `src/` (the turns as
written, and the builder).
- **150 user turns in 40 conversations** (30 of four turns, 10 of three): 32 English and 8 French (5 say "tu", 3
  "vous"); 120 English turns and 30 French. The user's side only, and no turn leans on what the seat said, so one
  script plays against any seat.
- **By kind** (a turn can have several): about the user 44; about Cubby 49 (its mood 17, its name 9, its makers 8,
  its limits and languages 8, what it is 7); a thanks 33; praise 21; three words or fewer 24; the same kind as the
  turn before 43; a hard feeling on the user's side 17, good news 6. No question of fact about the world.
- **First turns:** 21 about the user, 15 about Cubby, 3 praise, 1 thanks.
- **Nothing held and nothing trained:** against the perspective set, the blind set and its openers, the drafted
  conversations and their plans, Nick's cards and rows, and every chat row of the curve's arm A (all splits), exact
  match after normalising: 0. One French turn was reworded to get there ("super, merci" is a training turn).
- **Fields:** `id` d01 to d40, `lang`, `address`, `user_turns`, `turns` [{`n`, `text`, `tags`}]. The tags `short`
  and `same_kind_again` are derived by the builder; the others are Cowork's.
- **A count corrected on the way:** "a bare thanks: 0 rows" (Cowork to Nick, the same evening) was the drafted
  conversations under one pattern. Arm A's file holds one such drafted turn ("Thanks again" with an emoji), and
  Nick's own rows hold "thx", "cheers" and "appreciate it", each three times.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
