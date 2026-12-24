# 0118 — Talk modes: direct (only the answer asked for) and chatty (the answer in Cubby's words)
status: review (Code A, 2026-12-11: sets A and B run on the card on Nick's go; no kill on either; the speed line missed by 0.3 ms against the mean paraphrase time and met against the seat's decode time, see Report; amended by Cowork after Code A's stop: chatty says the kept paraphrase, unset is today, a new fact set; see Amended); taker: Code A, after 0119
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

### Built, after the amendment (Code A, 2026-12-10 to 11)
- **Commits:** `ce3bf39` (in progress), `22571b2` (the code, the tests, the read's scripts, before any measured turn),
  then this Report with its logs.
- **Files:**
  - `cubbyllm/speech/talk_mode.py` (new): `CB_TALK_MODE=direct|chatty` names a new conversation's mode; unset, nothing
    here acts. The switch phrases are matched by the host, in English and French; the later phrase wins, and "no need to
    explain" is direct's. A turn that is only the phrase gets one line ("Okay, just the answer from now on." / "D'accord,
    juste la réponse désormais."). The turn's mode rides in a context variable.
  - `cubby_serve/talk_turn.py` (new): every `/turn` goes through it. It sets `chat.talk_mode` from a phrase, runs the
    turn in its mode, and in chatty puts a kept paraphrase in `rec.reply`, which the board speaks before `answer`.
  - `cubby_serve/post.py`:
    - `/turn`'s three paths go through `talk_turn.run`;
    - `_board_turn` is split, so a confirmation is kept in the board's chat like any turn;
    - clearing the board's chat starts in the default mode.
  - `cubby_serve/api_sessions.py`: `talk_mode` joins `CONVERSATION`, so an API session keeps its own mode.
  - `cubbyllm/reasoning/ask_profile.py`: `paraphrase` returns None first in direct. Profile and dated asks (dated
    calls the same method) never call the talk seat there.
  - `cubbyllm/reasoning/ask_self.py`: in direct, the record's own line, with no seat call (`CB_ASK_SELF`, off in the
    preset).
  - `cubbyllm/speech/chat_draws.py`: in direct, the drafts are decoded at 32 tokens and each is cut to its first
    sentence. A draft that hit the cap without ending one is dropped; there is no larger draw.
  - Read's scripts: `validation/talk_modes_0118.py` (draw, prepare, run), `read_talk_modes_0118.py`,
    `talk_modes_chat_0118.py`.
- **Tests:** 30 new (`tests/speech/test_talk_mode_0118.py`, `tests/serve/test_talk_turn_0118.py`).
  - Unset changes nothing: the turn's own record comes back, every phrase is ignored, the paraphrase is computed, and
    the drafts are as before.
  - Direct never calls the talk seat on a profile or dated turn, and certifies the same as unset and chatty.
  - A direct answer holds every certified value and no other name or number (`grounded_prose`).
  - Direct's drafts are decoded at 32 tokens and cut to one sentence.
  - Every switch phrase, and "explain" / "explique" setting chatty and raising the cap: one phrase, both.
  - Chatty says the kept paraphrase, and the answer when the guard refused it. A walk has none: as today.
  - Each API session keeps its own mode. Clearing the board's chat resets it.
  - Full suite: 2747 passed, 57 skipped.
- **Measured: 0104's development turns** (40 conversations, 150 turns, talk_v3a as served, seed 0, on the card;
  `validation/logs/talk_modes_0118_chat_2026-12-11.json`):
  - **Unset against the code before 0118** (a checkout of `ce3bf39`): **150 of 150 replies byte-identical.**
  - **Direct:** 150 of 150 replies one sentence, 6.71 words a reply against 18.76.
  - **The safe line:** said 3 times today, 3 times unset, 1 time in direct.
  - **Time a turn:** 3.25 s today, 3.26 s unset, 2.23 s direct. These are chunk wall times over 110 of the turns.
  - **How the facts were given:** conversations 1-12 ran with no host. A turn in conversation 13 needs the host's
    facts, so 13-40 ran on a copy of 0104's ask cache (24 records). This was the same in all three arms.
- **Not measured: sets A and B (the line and the kill).** They need about 70 minutes of the card through the served
  brain, and Nick said "chat turns only for now" (2026-12-10). Everything before the run is ready
  (`validation/logs/talk_modes_0118_sets_2026-12-10.json`):
  - set A: 200 questions drawn by seed 118, 50 from each of simpleqa, nq, webq and aa;
  - set B: 150 profile asks drawn from the served store, 50 each of who, where and what;
  - set B's 50 dated asks are drawn too, and the Wikidata cache is warmed for them, with no card.
  - When Nick says go: `validation/talk_modes_0118.py run --set b --chunk 25` and `--set a`, each resumable, then
    `read_talk_modes_0118.py`.
- **Found on the way:**
  - **No dates at boot.** The served store's `times` map is empty when the server starts: the wiki world holds no date.
    A dated ask is answered only after something has fetched dated statements. So set B's dated asks were drawn after
    its 150 profile asks had fetched theirs: 110 dated facts over 55 years, every one of them answerable (1 to 12
    facts). Each run first asks those 150 again, from the cache, so the store is as it was when the 50 were drawn.
  - **The speed line sits at its own boundary.** On a profile or dated turn, the paraphrase is the only work direct
    skips. So chatty minus direct is about the mean paraphrase time, give or take noise, and "at least the mean
    paraphrase time" passes or fails on that noise. The read reports the mean and median gap and each seat decode's
    time, so the line can be read against the original wording ("the talk seat's mean decode time") or with an interval.
- **Choices for review:**
  - A phrase alone gets the confirmation. Inside a question, the phrase switches the mode and the question is answered
    in it. "explain" alone is a switch, not "explain the last answer".
  - In direct, a turn with no facts drops a draft that reached 32 tokens without ending a sentence, and does not draw
    again. The chat's own fallback then speaks: here, the safe line once in 150.
  - The care line, and the math, help and learn lines, are never cut.
  - Still on the talk seat in direct: `/ask` (the panel's raw loop, not a conversation) and the web report and user-link
    answers. Both of those are off in the preset.
  - The confirmation lines are mine: Cubby's character lines are Nick's call.
- **Not verified here:** the board page itself was not opened. It already speaks `reply || answer`, and the tests
  check what the host puts in `reply`.

### Sets A and B on the card (Code A, 2026-12-11; Nick's go through Cowork: "Yes, both")
The kill is not reached on either set. The speed line misses by 0.3 ms against the mean paraphrase time, the
boundary this Report named before the run, and is met against the talk seat's mean decode time.
(`validation/logs/talk_modes_0118_2026-12-11.json`)

- **Commits:** the `[0118] sets A and B` commit (this block and its log).
- **The run:** the served brain (cubby-stack's `cubby` preset, `--web off`), one process per chunk of 25 questions.
  Each question ran a warm turn (not kept), then the three modes. Set B ran 19:06 to 19:20, set A 19:20 to 20:13,
  with the card free of anything else (the other sessions were told in their inboxes).
- **Set A, the walks** (200 of 0054's questions, 50 per bench, seed 118):
  - **The kill: not reached.** The certified part is the same across the three modes in 200 of 200 turns, and the
    verdict in 200 of 200: 1 right and 199 refused in each mode, 0 unmatched.
  - 195 turns were fact turns, and direct called the talk seat on none of them. 5 were chat turns.
  - **Time a turn** (mean / p95):

    | | mean | p95 |
    |---|---|---|
    | unset | 3.310 s | 10.24 s |
    | direct | 3.287 s | 10.12 s |
    | chatty | 3.292 s | 10.19 s |
    | the warm turn | 3.679 s | 10.29 s |
- **Set B, the paraphrased turns** (150 profile asks and 50 dated asks):
  - **The kill: not reached.**
    - The certified part is the same across the three modes in 200 of 200 turns.
    - 199 of them were fact turns, and direct called the talk seat on none.
    - Chatty said the paraphrase exactly where the guard kept it, and the answer elsewhere, in 199 of 199. Unset said
      the answer in 199 of 199.
  - **The guard refused 9.5% of chatty's paraphrases.** Chatty tried the seat on 169 answered fact turns, and the
    guard refused 16 of those paraphrases.
  - **Time a turn:** mean / p95 0.761 / 2.63 s unset, 0.023 / 0.023 s direct, 0.762 / 2.70 s chatty.
  - **The line, on the 169 answered fact turns:** chatty minus direct is 0.8662 s on the mean and 0.688 s on the
    median.
    - **Against the talk seat's mean paraphrase time (0.8665 s, the amended wording): missed by 0.3 ms.**
    - **Against the seat's mean decode time (0.755 s, the original wording): met.**
    - On these turns the paraphrase is the only work direct skips. So the gap measures the paraphrase itself, and the
      amended line holds only if noise falls on its side. Direct's turns take 16 ms.
- **Not verified here:** the board page itself. The speech of a real browser session in each mode is not tested.
- **Found on the way:**
  - **Code changed mid-run.** While set A ran, I edited files its chunks import, for order 0130: the off paths of
    `talk_mode`, `talk_turn`, `ask_budget`, `ask_recall`, `chat_state`, `brain`, `post` and `harness`, with 0130's
    flags unset.
    - Each module was checked to import before the next chunk started, and no chunk failed.
    - Off, the chemistry and 0104's development turns hash the same as before 0130's edits (0130's Report).
    - Each chunk is a new process, so the later chunks ran the edited files, all on their off path.
  - **Set A is almost all refusals.** 199 of 200 of 0054's questions are refused in every mode, as in 0054's arm C. So
    set A pins that the modes don't change the walks, but says little about answered walks. Set B covers the
    answered turns.
- **Questions:** for Cowork, which wording of the speed line to read (the amended one is missed by 0.3 ms, the
  original met); and Nick's call on the default mode, which stays unset.
- **2026-12-23 (order 0151): which Cubby these numbers describe.** Sets A and B (2026-12-11) booted 0118's copy: `base450m_cont`, `v12e` and `talk_v3a` with seven flags, the seat and flags the stack served that day.
