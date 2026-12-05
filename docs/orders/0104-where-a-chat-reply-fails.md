# 0104 — Where a chat reply fails: the seat, the gate or the chooser (a replay of the served drafts)
status: done (Cowork, 2026-12-05: the host's choice first, as registered; the repeat ledger (with 0103) and the denial lookup go to serving, typed bindings do not; the chooser and a short-input set in 0106, proposed)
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
- **Commits:** `45a8c58` (the player's served mode), `959f813` (the three gates), and this one (the sort, the report).
- **Files:** `validation/sft/served_0104.py` (the pools), `validation/gates_0104.py` (the repeat ledger, the denial
  lookup, typed bindings), `validation/sort_0104.py` (the sort, the ceilings, each gate against the read); the log
  `validation/logs/sort_0104_2026-12-05.json` (counts only). Off the repo, in the data root's `chat_0104_pools/`: the
  four pools, `gate_verdicts_0104.json`, Cowork's read in `_cowork/`.
- **Tests:** `tests/validation/test_served_0104.py` (the pool writer on a fixed fake seat: four given drafts, their
  verdicts, the pick, the seeds), `test_gates_0104.py` (each gate on planted drafts, refused and passed; the replay),
  `test_sort_0104.py` (the sort on planted pools, one turn of each class; eight against four; a gate scored on its
  kind and on the good drafts). All pass.
- **Measured** (150 turns a pool, 40 conversations, 120 English and 30 French; Wilson 95% intervals; the counts agree
  with Cowork's own `sort_0104.py` on every pool):

  | Pool | Spoken good | A good draft among four | Failed turns: seat / gate / chooser | **G** | Safe line |
  |---|---|---|---|---|---|
  | talk_v3a (today's prompt) | 47 (31.3%) [24.5, 39.1] | 87 | 63 / 18 / 22 | 40/103 = **38.8%** [30.0, 48.5] | 3 |
  | A | 89 (59.3%) [51.3, 66.9] | 123 | 27 / 11 / 23 | 34/61 = **55.7%** [43.3, 67.5] | 0 |
  | A2 | 79 (52.7%) [44.7, 60.5] | 115 | 35 / 8 / 28 | 36/71 = **50.7%** [39.3, 62.0] | 1 |
  | A, second seeds | 70 (46.7%) [38.9, 54.6] | 113 | 37 / 13 / 30 | 43/80 = **53.8%** [42.9, 64.3] | 4 |

  - **The line on G: at least 50% on A and on A2** (and on A's second seeds), so as registered **the host's choice is
    the first fix**. All three intervals reach below 50% (lowest 39.3%), so "between" is not ruled out: read with care.
    talk_v3a, served today, has G 38.8%, between the lines.
  - **English and French apart** (G): A 56.8% / 52.9%, A2 52.9% / 45.0%, A s1 57.9% / 43.5%, talk_v3a 40.0% / 34.8%.
    French turns are spoken good less often on every pool (A 13 of 30, A2 10, A s1 7, talk_v3a 7).
  - **Turn 1 against later turns** (G): A 41.2% / 61.4%, A2 35.3% / 55.6%, A s1 50.0% / 55.2%: the first turn fails
    more often for want of any good draft.
  - **By kind of turn** (the log has every kind): on every curve pool **about Cubby** is the worst kind (spoken good
    16, 12, 14 of 49) and mostly the seat (19, 29, 25 of its 33, 37, 35 failed turns). **Thanks, praise and short
    turns** fail mostly with a good draft there (A2: thanks 7 of 8, praise 10 of 11, short 6 of 7): the chooser.
  - **Eight against four, on A:** a good draft on 127 turns with eight, 123 with four: **+2.7 points**, under the
    10-point line, so no case for more drafts.
  - **Each gate against the read** (refused share of the bad drafts of its kind; of the G drafts):

    | Gate | talk_v3a | A | A2 | A s1 | Line (≥50%, ≤5%) |
    |---|---|---|---|---|---|
    | repeat ledger (S) | 28/28; 0/189 | 13/13; 0/351 | 10/10; 0/313 | 18/18; 0/291 | **passed** on all four |
    | denial lookup (R) | 5/24; 0/189 | 35/48 (72.9%); 3/351 | 36/53 (67.9%); 1/313 | 29/53 (54.7%); 3/291 | **passed** on the curve's arms, not on talk_v3a |
    | typed bindings (W) | 30/73; 1/189 | 16/61; 1/351 | 13/55; 2/313 | 10/63; 3/291 | **not passed** (16-41%) |

    Today's record check (`CB_CUBBY_RECORD=1`) on the same R drafts refuses 8 of 24 (talk_v3a), 1 of 48 (A), 4 of 53
    (A2), 2 of 53 (A s1): the denial lookup catches what it misses.
- **Not verified here:**
  - The repeat ledger and the read's S apply the same written rule, so its 100% measures that the rule is applied
    the same way, not that the rule is right; S drafts are few (10-28 a pool).
  - Eight drafts are the s0 and s1 pools on the same turn id; after turn 1 the two conversations go on from different
    spoken replies, so turns 2-4 are not eight draws on one history.
  - The sort's "gate" class takes today's checks' verdicts as drawn; a turn with a G draft refused is "gate" even
    when another G draft passed (the order's "first class that holds").
  - Typed bindings miss most W drafts. The gate reads only "my"/"your"/"I'm a" bound to the user's own words; I have
    not read which W drafts it misses or why (the drafts are in the pools, the codes in Cowork's read).
  - No new behaviour is served; nothing here was run on the brain's route.
- **Found on the way:** 0103 is not built; its rule is written in `gates_0104.repeat` to 0103's text and can move to
  `sheet_checks` with 0103. The blind sets were also played as served for 0079 (Cowork's read: A three kills, H four).
- **Questions:** Which gates to order for serving: by the line, the repeat ledger (with 0103) and the denial lookup
  (for the curve's arms; on talk_v3a the denials are few, 24 R drafts, and the lookup catches 5). And for the chooser,
  which is the first fix by the line: what the chooser should score, an order of its own.

## Review (Cowork, 2026-12-05)
**Checked at the source.** The sort's counts are the same as my own `sort_0104.py` on all four pools. I recomputed each
gate's cells from `gate_verdicts_0104.json` against my read, and every cell of the table above is the same.

**The verdict, as registered:** G is at least 50% on A (55.7%), on A2 (50.7%) and on A's second seeds (53.8%), so
the host's choice is the first fix. Every interval reaches below 50%, so it reads as "the choice first, the seat close
behind", as the report says. On talk_v3a, served today, G is 38.8%, between the lines: there it is both, the gates
first.

**What goes forward:**
- **The repeat ledger: to serving, with 0103.** It passes on every pool, with the report's caution: it is the read's
  own rule, so its 100% says the rule is applied the same way, not that the rule is right.
- **The denial lookup: to serving, behind a flag of its own** (0106, part A). It refuses 72.9%, 67.9% and 54.7% of
  the R drafts on the curve's pools and at most 1.0% of the good ones. On talk_v3a it refuses 5 of 24 and does not pass
  the line, so turning it on for the seat served today is Nick's call, and the line says it would do little there.
- **Typed bindings: not ordered** (16% to 41% of the W drafts). Who is who stays the seat's to fix; why the gate misses
  is not read yet, and it stays a note.
- **The chooser: an order of its own** (0106, proposed with this review). Today's `saying.rank` gives every draft that
  is not the safe line the same value and orders them by claim surface, novelty, effort and social reach: nothing in it
  asks whether a draft answers the turn. Thanks, praise and short turns fail mostly there (A2: 7 of 8, 10 of 11, 6 of
  7). Nick (2026-12-05): a short-input test set from CLINC150's small-talk turns comes with it.
- **More drafts: no** (+2.7 points with eight). **Fewer: no either.** From my read, a good draft among two (the mean
  over the six pairs of the four) on 108.7 turns of A against 123 with four, 99.8 against 115 on A2, 67.0 against 87
  on talk_v3a, 96.8 against 113 on A's second seeds: two drafts lose 9.5 to 13.3 points of the ceiling. Nick's call on
  2 drafts (0099) waited on this: my advice is to keep four, with `CB_FAST_DECODE` for the time.

**For the seat, not the host:** "about Cubby" is the worst kind on every curve pool and mostly the seat (19, 29 and 25
of its 33, 37 and 35 failed turns), and French turns are spoken good less often on every pool (A: 13 of 30). Both go
to the talk seat's next rows; 0105 measures the seat's range first.
