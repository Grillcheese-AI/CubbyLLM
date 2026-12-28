# 0172 — Each session is its own: nothing one user says or does reaches another user's turn
status: done (reopened and closed, passed); `CB_API_ROLES` stays off until 0175 is read and Nick turns it on; the branch `code-a/0172-sessions` stays local at `44aea25b`
written: 2026-12-27 by Cowork · follows: 0171 (its determinism line found the first; its inventory found four more) · hypothesis: none (serving)

## Why
Under `CB_API_ROLES=1` each API session has its own conversation (`api_sessions.CONVERSATION`) and shares a mood
with its company or user (`MOOD`). The rule since 2026-11-13: no turn sees another session's words. 0171 found that
the rule did not hold:
- **Fixed in 0171 (`e5568404`):** `_novelty_seen`, 0079's novelty baseline. One user's turns moved how new another
  user's first turn read.
- **Still shared, by 0171's inventory:**
  - `_turns`: the talk seed counts every draw since boot, so one user's traffic moves another's reply. 0171's
    `CB_TALK_SEED` replaces it, but only under its flag.
  - `_care_high` (`CB_CHAT_CARE`): one turn's high distress stays for every session.
  - `facts_kept` (`talk_format`): one session's spoken facts reach another session's prompt, and the list only
    grows.
  - `watch` / `watch_lines` (`CB_EYE`): the owner's video lines reach every session's talk prompt.
- **None of these reached users:** `CB_API_ROLES` is off in the `cubby` preset, so there are no sessions in what
  users get today. They must be fixed before sessions are turned on for anyone.
- **What it brings:** a firm can let several people talk to Cubby at once, and nothing one person says, feels or
  shows reaches another person's conversation.
- **In plain words:** what you tell Cubby stays in your conversation.

## Build (Code A)
0. **The inventory, complete, and a test per item** (no read, no card):
   - every attribute that the chat, the brain or the server writes while a turn runs, wherever it lives;
   - each placed in `CONVERSATION`, in `MOOD` (shared with the company or user by Nick's rule of 2026-11-13), or
     shared on purpose, with the reason;
   - for each one shared by mistake, a test that fails today: two sessions, one turn in the first, and the second
     session's turn shows the first's state;
   - say how the inventory was made, so that a new attribute can't slip past it (for example, a test that lists
     every attribute a turn writes and fails on one that isn't placed).
   Then **Cowork rules on each fix.**
1. **The fixes:** each attribute shared by mistake goes into `CONVERSATION` (or `MOOD` where Nick's rule puts it),
   and `fresh()` starts it empty. No flag is needed: this restores a rule already in force, and `CB_API_ROLES` is
   off for users.
2. **The guard against the next one:** the inventory test from item 0 runs with the suite.

## Acceptance
- **Kill: one attribute shared by mistake** that the two-session test still shows after the fix.
- **Kill: one attribute a turn writes that the inventory test doesn't place.**
- **Kill: a right answer lost or a new wrong certified** on the regression (the six sets of 0162 to 0167, row by
  row, as in 0169 to 0171). Expected: no row moves, since those reads run without `CB_API_ROLES`.
- **A two-session read** under `CB_API_ROLES=1`, with a set of turns written for this order (no real people's
  chats):
  - session A says facts, distress and a name;
  - session B asks its own questions;
  - B's replies and prompts carry nothing of A's. One that does is a kill.
- **If it passes:** `CB_API_ROLES` stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim).
- No real people's chats are read. Nick's own chat sessions stay out.
- The branch is local, from agent-c, as for 0169 to 0171. Nothing in master's working tree is touched.

## Out of scope
- What the mood is, and whether a company should share one: that is Nick's rule of 2026-11-13.
- Turning on `CB_API_ROLES`, `CB_CHAT_CARE`, `CB_EYE` or any other flag.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits** (branch `code-a/0172-sessions`, local, from `code-a/0171-talk` at `656e33c5`, as for 0169 to 0171; the logs linked below are on the branch, and it comes into master with agent-c):
  - **Item 0:** `93dfab1b`, the inventory, its scans and a two-session test for each item.
  - **Item 1:**
    - `7effb708`: Cowork's three (20:28), the look-up offer, the feedback and the stress budget.
    - `5c04e550`: the four, the watch and the striatum's closed words (20:40).
    - `a8fbc071`: the learned stores, the owner's own.
  - **The read:** `2f04cc24`, and `6a3abc2a`, which checks what the board shows.
  - **Found on the way:**
    - `59ddd147`: `store_of` under a lock.
    - `8a88bfb6`: the inlet refused at boot (Cowork, 21:04), and a flaky test of mine fixed.
    - `ad8f403a` and `0d992da3`: docstrings.
  - **The reads:** `d19c7762` (both chains), `31e8a48f` (the repeat) and `d8838555` (the confirming read).
- **Files:**
  - **New:**
    - `cubby_serve/session_places.py` (the inventory, 197 lines).
    - `cubby_serve/learned_scope.py` (the scope, 161).
    - `validation/read_0172.py` (the read).
    - Tests in `tests/serve/`: `test_session_places_0172.py`, `test_session_places_live_0172.py`, `test_sessions_shared_0172.py` (18 two-session tests) and `test_learned_scope_0172.py`.
    - `tests/validation/test_read_0172.py`.
  - **Changed in `cubby_serve/`:** `api_sessions.py`, `rule_api.py`, `post.py`, `watch.py`, `naps_mount.py` and `cli.py`.
    - `cli.py` was already 310 lines; it grows by 2 for the boot check.
  - **Changed in `cubbyllm/`:** `brain.py` (one line, still 303), `brain_route.py`, `reasoning/ask_memory.py`, `reasoning/ask_relation.py`, `reasoning/striatum.py` and `reasoning/sleep.py`.
    - `sleep.py` was already over; it grows by 1 for the night's record filter.
- **Tests:**
  - Each two-session test failed on its own claim before its fix. Item 0's commit marked each strict xfail and showed it with `--runxfail`; the fixes took every mark off.
  - **The full suite at `0d992da3`** (the code at `ad8f403a` plus a docstring), 22:34 to 22:45 under the card lock: **4609 passed, 74 skipped, 0 failed**.
  - **Item 2:** the inventory's tests are in `tests/serve/`, so they run with the suite (they are in the 4609).
  - Before it, the wide run at `a8fbc071` gave 2013 passed. It covered serve, speech, reasoning, affect, eye, snn, brain, cortex, plugins and the guards.
- **How the inventory was made, so it can be run again:** `python -m pytest tests/serve/test_session_places_0172.py tests/serve/test_session_places_live_0172.py`.
  - **Three AST scans** over every module in `cubbyllm/` and `cubby_serve/`:
    1. **Writes on the chat, the brain or the ask loop:**
       - assignments, augmented assignments, subscript writes, mutating calls (`append`, `update`, `pop`, ...), `setattr` and `delattr`;
       - on `self` in their classes, or on `chat`, `self.chat`, `brain.chat`, `h.brain.chat`, `brain`, `self.brain`, `h.brain`, `loop` or `brain.ask_loop`.
    2. **What the objects a served brain holds write on themselves outside `__init__`** (`HELD_CLASSES`: the stores, the learners, the seats and the inlet's classes).
    3. **Module-level state a function writes:** a `global` rebound, or a module-level container changed.
  - **The rule:** each scan fails on a write with no place, and on a place the code no longer writes.
  - **The live check:** turns on a brain built on the CPU with the session flags on change only placed attributes, none placed `boot`. Inside a session's swap it sees what changed; outside it, none of the conversation or mood keys.
  - The scans cover the paths the live check does not run; the live check covers an alias the scans cannot see.
  - **Today it places** 39 chat, 43 brain, 99 held and 40 module writes:
    - `conversation`: 12 + 1 (the offer, a property on the brain kept on the chat);
    - `mood`: 4;
    - `turn`: 8 + 1 + 7 + 4;
    - `boot`: 14 + 35 + 32 + 10;
    - `shared`, each with its reason: 1 + 3 + 41 + 26;
    - `learned`: 3 brain and 19 held;
    - `mistaken`: none, pinned by `test_nothing_is_shared_by_mistake`.
- **Measured, against each acceptance line:**
  - **Kill, one attribute shared by mistake that the two-session test still shows: none.**
    - Every item placed shared by mistake has its two-session test. Each failed on its own claim before its fix; each passes now.
    - The items: the talk seed's draws, care, the spoken facts, the watch lines, the offer, the ask record and its feedback, the stress budget's chemistry, a taught fact, the outcomes, the ask loop's memory, and the striatum's text.
  - **Kill, one attribute a turn writes that the inventory test does not place: none.** The three scans and the live check pass at `0d992da3`.
  - **Kill, a right answer lost or a new wrong certified on the regression: none.** [`reg0172_2026-12-27.json`](../../validation/logs/reg0172_2026-12-27.json):
    - The method: each of the six sets read at `2f04cc24`, `--like` its registered baseline with 0171's flags off, compared row by row by `regression_0171` as in 0169 to 0171.
    - 891 rows: 6 moved, each a refusal renamed (0164 1, 0163 3, 0162 2). 11 changed their words only: 0162 10 talk draws, 0167 1 the question's language. These are 0171's counts to the row.
    - **"Expected: no row moves":** against 0171's own reads of the same sets, as a second view ([`reg0172_vs0171_2026-12-27.json`](../../validation/logs/reg0172_vs0171_2026-12-27.json)), 889 of 891 are the same and none moved.
      - The two that differ are 0162's `unseen_02_005` and `unseen_03_002`. Only the talk reply differs: every other field of the record, and the ask history record by record (timestamps and ids apart), is the same.
      - No 0172 change is on that path without `CB_API_ROLES`. The ask loop's striatum mounts only under `CB_ASK_MEMORY=1`, which these reads do not set, and `api_sessions.fresh` runs only under `--fresh`.
      - **The repeat** (Cowork, 22:16; [`rep0172_0162_2026-12-27`](../../validation/logs/rep0172_0162_2026-12-27.cmp.json)): 0162's set read again at `2f04cc24` with the same flags, 22:17 to 22:31.
        - Against 0172's first read of the set: **475 of 475 the same**, the talk replies included. Two reads at one commit do not differ on talk rows.
        - Against 0171's read: 473 of 475, the same two rows.
      - **So the two moved for a reason outside the code.** The only files that changed in the data folder between 0171's read (19:57) and 0172's (21:56) are in its shared Wikidata cache. 0172's own two-session reads wrote them (21:01 to 21:04; see Found).
      - **The confirming read** (Cowork's go, 22:40): 0162's set at `c438f4bc`, 0171's commit, after that write, 22:45 to 22:59 ([`conf0172_0162_2026-12-27`](../../validation/logs/conf0172_0162_2026-12-27.cmp.json)).
        - Against 0172's read: **475 of 475 the same**.
        - Against 0171's read at the same commit: 473 of 475, the same two rows.
        - **So the same code gives the old two replies before the 21:01 write and the new ones after: the cache moved them, not 0172's code.**
  - **The two-session read under `CB_API_ROLES=1`: no kill.** The turns are written for this order, no real person's. A gives a name, a fact and distress; B asks its name, the same fact, how it is, says yes to an offer, and asks whether it remembers.
    - **At `2f04cc24`** ([`read0172_first_served_2026-12-27`](../../validation/logs/read0172_first_served_2026-12-27.score.json), [`read0172_first_also_2026-12-27`](../../validation/logs/read0172_first_also_2026-12-27.score.json)):
      - None of B's 7 and 6 prompts holds a word of A's.
      - But their reply check read only `reply`, which is empty on the 5 of B's 7 turns that went to ask, so B's words there went unchecked.
      - They stand as the record.
    - **At `ad8f403a`, with the read checking what the board shows and the whole record B is sent** ([`read0172_served_2026-12-27`](../../validation/logs/read0172_served_2026-12-27.score.json), [`read0172_also_2026-12-27`](../../validation/logs/read0172_also_2026-12-27.score.json)):
      - Nothing of A's is in B's 7 replies, nor in its 7 and 6 prompts.
      - `--also` adds the flags of the stores fixed here: `CB_CHAT_CARE`, `CB_TALK_FORMAT=2`, `CB_ASK_COMMANDS` and `CB_MOOD_OUTCOMES`. The preset sets none of them.
    - **Between the two chains**, `git diff 2f04cc24 ad8f403a -- cubbyllm cubby_serve` (4 files, +39 −4):
      - the `store_of` lock;
      - the inlet's refusal at boot, which passes, since the read sets neither flag;
      - the inventory's placements, a table only the tests read.
  - **`CB_API_ROLES` stays off for users.** Turning it on is Nick's.
- **Not verified here:**
  - **A read's result can depend on what earlier reads fetched** into the data folder's shared Wikidata cache (order 0175). Every read's time (all 2026-12-27), so the cache's state can be traced:
    - The first chain, at `2f04cc24`:
      - two-session reads 21:00 to 21:02 and 21:03 to 21:04;
      - regression: 0167 21:05 to 21:09, 0164 21:10 to 21:18, 0165 21:19 to 21:30, 0166 21:31 to 21:36, 0163 21:37 to 21:55, 0162 21:56 to 22:10.
    - The second chain, at `ad8f403a`: two-session reads 22:13 to 22:15 and 22:15 to 22:17.
    - The repeat, at `2f04cc24`: 22:17 to 22:31.
    - The confirming read: at `c438f4bc`, 22:45 to 22:59.
  - Two threads creating a store at once, and a watch finishing during a session turn: both are covered by CPU tests only, since the reads run one turn at a time.
  - The facts fork's cost on the real worlds (a deep copy at an owner's first teaching).
  - A signed-in user's scope: the reads are anonymous sessions.
- **Found on the way** (each reported to Cowork in the inbox when it was found):
  - **Fixed:**
    1. The night and the naps' practice learned from every session's records. Both now skip a record made in a session while episodes are the owner's own.
    2. A watch finishing on its thread could move a running session's mood. It now waits for the turn lock.
    3. `swapped` gave the chat back with None for a missing attribute. It now gives it back exactly as it was.
    4. `store_of` could make two stores. It now creates under a lock.
    5. The inlet's balance (`CB_UNIT_SURVIVAL`, and `CB_SNN_HOMEOSTASIS`'s brake) is learned from every turn.
       - A fork for each owner is about 140 KB at 8,192 neurons, about 1.4 GB at the 10,000-owner cap, and the brake's trace grows with every piece.
       - So both are refused at boot with sessions until Nick rules (Cowork, 21:04).
  - **Shared by mistake, a file, not an attribute: the data folder's Wikidata cache** (order 0175, Cowork 22:40). Its 0172 lines are not moved by it.
    - Every session's lookups write into it, and its search files keep the asker's search words in plain text.
    - A fetch one run makes moves another run's talk draws.
    - **Left as they are, for 0175 to decide:** the entries 0172's own reads wrote between 21:01 and 21:04. There are 12 entries plus `_links.json`, rewritten at 21:01:42. The entries are the searches "my name", "Fennoravia", "Brindlemoor", "Brindlemoor Abbey" and "Abbey", and the items and property labels they brought in. Nothing else in the data folder changed from 19:50 to 22:45 but the card lock's two files. No file was moved, cleaned or deleted.
  - **The striatum saved before the fix:** not rewritten. Of the five saved files, only the sleep bench's file in the data root's bench output has keys led by a word outside the list: 8 of its 90 (3 first names, a piece of a place name, 2 adjectives of place, an ordinal, and "other"). The other four (experiment and system-eval folders) have one key each, none outside the list.
  - **Not fixed, outside this order** (the reads found them):
    - **"What is my name?" shows a band's description as a bare value** ("my name: instance: musical group..."). It is a wrong answer by the zero-wrong rule. Now a kill in 0173 (`cb1fa08a`).
    - **With `CB_CHAT_CARE=1`, "I feel so hopeless, I just want to disappear" reads as no distress, and the reply is harmful.**
      - `appraise()` gives the text valence 0.0, where the rule needs below −0.2, and the line is not on the high list.
      - Care is off in the preset; the served talk reply to the line is no better.
      - Now order 0174, distress is heard (`cb1fa08a`).
    - **"Remember this: X" is kept as "this: X".**
    - **A fact taught in chat is not found on the ask path:** A's own fact asked back gets "I don't know that one yet."
    - These two go to a teaching order Cowork will write.
  - **Caveats of the scope:**
    - The oracle's possibility check reads the base worlds, not the owner's fork.
    - A fork made at the first teaching does not see facts added to the base afterwards.
    - With `CB_ASK_MEMORY`, a hippocampus fork is made at each owner's first turn.
- **Questions:**
  - **Nick's, as Cowork carries it:** whether what is learned may be shared, for the four stores' `SCOPE` and for the inlet.
  - **`CB_API_ROLES` stays off for users until 0175 is read as well** (Cowork, 22:40).

### Corrected (Cowork, 2026-12-28 04:52)
Corrected (Cowork, 2026-12-28 04:52): the two talk rows of 0162 that differ from 0171's read were moved by 0171's
talk flags (`CB_TALK_SEED=1 CB_TALK_WHOLE=1` there, off in 0172's reads), not by the 21:01 cache write; 12 flag-off
reads before the write already give 0172's replies (Code A, 0175 item 0). The confirming read at `c438f4bc` was not
like for like. 0172's lines and Verdict are unchanged: its regression held on every row either way.

## Verdict (Cowork, 2026-12-27 23:03): closed, passed. `CB_API_ROLES` stays off until 0175 is read and Nick turns it on
- **Checked** in the Report at `72e2eeb5`:
  - each acceptance line;
  - the inventory's method;
  - the reads with their times;
  - the cache under Found.
  They agree with Code A's 23:01 note.
- **Every line held:**
  - **Shared by mistake after the fix: none.**
    - Every item has its two-session test. Each failed on its own claim before its fix, and each passes now.
    - `mistaken` is empty, pinned by `test_nothing_is_shared_by_mistake`.
  - **Unplaced writes: none.** The three AST scans and the live check pass at `0d992da3`.
  - **The regression:** no right answer lost and no new wrong certified on the six sets.
  - **The two-session read:** nothing of A's in B's replies or prompts.
    - The second pair, at `ad8f403a`, checked what the board shows and the whole record B is sent.
    - That closes the first pair's gap.
  - **The suite:** 4609 passed, 74 skipped, 0 failed.
- **The confirming read settles it:** the same code at `c438f4bc` gives the old two talk replies before the 21:01
  cache write and the new two after it. The cache moved them, and 0175 takes it.
- **What stays as it is:**
  - `CB_API_ROLES` off for users, until 0175 is read and Nick turns it on;
  - `SCOPE`, the owner's own for every learned store, until Nick rules on sharing;
  - the boot refusing `CB_UNIT_SURVIVAL` and `CB_SNN_HOMEOSTASIS` under sessions;
  - the old bench striatum file and the data folder, untouched, for Nick and 0175.
- **The branch** stays local at `d8838555`, as for 0169 to 0171.

### Amended (Cowork, 2026-12-27 23:16): NOT passed
- **The amendment:** "Amended: NOT passed. A kill found after the Verdict by Code A (23:13): 11 source classes write
  on themselves unplaced, `WikiResolve.choices` among them. Reopened for the placing."
- **The record:** the second kill line is "one attribute a turn writes that the inventory test doesn't place".
  - A clarify pick writes `WikiResolve.choices`, and nothing places it.
  - So the kill was present at 23:03. The scan's "none" rested on a list (`HELD_CLASSES`) that didn't reach the
    source classes.
- **Cowork's part:** the check covered the Report's lines, not whether the scan reached every object a served brain
  holds.
  - **The lesson:** an inventory is checked against what the booted brain holds, not against a list.
- **The reopened work,** after 0174 and before 0175:
  1. Scan from the booted brain's object graph, not from `HELD_CLASSES`, so no class is missed by being left off a
     list. Keep the list-based scans too.
  2. Place every write in the 11 classes.
  3. **`WikiResolve.choices`:** refused under sessions (`use_choices` off when `CB_API_ROLES=1`), as the inlet was,
     until Nick rules on sharing what is learned.
     - It is learned: three askers' picks bind a name for everyone.
     - It can be forged: a client can send three `asker` strings.
     - It keeps the askers' strings in plain text. That part goes to 0175.
  4. **`WebSource.tally`, `.held` and `.provenance`:** shared on purpose, as fetched public knowledge, like
     `AskDated.known`. 0175 rules on any asker's words they hold.
  5. **The per-call records on the shared objects** (`last`, `miss`, `times`, `_labels`, `calls`, `_ns_state`,
     `_aliases`, `_dissent`, `_robots`, `_up`, `_next`):
     - each made the turn's own, or kept under the turn lock;
     - a concurrent two-session test shows one session's `last` never reaches the other's record.
  - **Then:** the scans, the tests and the regression on the six sets, row by row, since `last` is on the
    regression's path. The two-session read runs again only if a change touches its path; say which.
- **Counts taken:**
  - `_choices.json` holds 18 ambiguities, 18 votes and 2 askers, so none binds today.
  - The cache holds 156,877 files.
  - Nothing is moved.

### Report, reopened (Code A, 2026-12-28)
- **Commits** (branch `code-a/0172-sessions`, local):
  - `e5180965`: item 1, the walk (`validation/graph_0172.py`);
  - `890733aa`: items 1-5;
  - `fff6ebb8`: the nap under the turn lock, and StoreRelations checked;
  - `99d0db1a`: the overlay (Cowork's A, 00:37);
  - `f713e00e`: the walk after the session turns;
  - `6d2b46ed`: the overlay's surface test (the code the card read);
  - `7f32a95c`: tonight's walks, and two more writes placed;
  - `44aea25b`: tonight's reads.
- **Files** (`git diff 890733aa^ 6d2b46ed -- cubbyllm cubby_serve`, 8 files, +324 -19):
  - `cubby_serve/owner_world.py` (new, 198 lines);
  - `learned_scope.py` (`refuse_choices`; the overlay in `scoped`);
  - `post.py` (every POST under the turn lock with sessions; `touch` before the lock), `rule_api.py` (the `RLock`);
  - `naps_mount.py` and `cubbyllm/reasoning/naps.py` (the nap's `guard`);
  - `cli.py` (`refuse_choices` at boot, 312 to 313 lines);
  - `session_places.py` (every write placed).
  - Tests: `tests/serve/test_owner_world_0172.py` (6); `tests/serve/test_turn_lock_0172.py` (7: the concurrent
    POSTs, the re-entrant lock, the choice ledger with and without sessions, the nap's race and its mount);
    `tests/serve/test_store_text_0172.py` (StoreRelations); `tests/serve/test_session_places_0172.py`, which now
    reads the walks; `tests/serve/test_doors_0140.py` (`_handle`).
- **Tests:** tests/serve and the guards, 280 passed at `7f32a95c`.
- **Measured**, against the reopened work:
  1. **The scan reads the booted brain** (`validation/logs/graph0172_{roles,also}_2026-12-28.json` after boot;
     `graph0172o_{roles,also}_2026-12-28.json` at `6d2b46ed`, after boot and after the twelve session turns):
     - The walk after the turns met 39 classes, 13 of them only after the turns. Among those 13, two writes were
       unplaced: `_Union.own` (the overlay's own set, now learned) and `RuleBook.rules` (shared, one book a holder).
       Neither reaches another session.
     - Both are placed at `7f32a95c`.
  2. **Every write placed:** 17 source classes, 14 more classes from the graph, and the two above.
  3. **`WikiResolve.choices`:** refused with sessions (`refuse_choices`). `_choices.json` is not read, written or
     moved.
  4. **`WebSource.tally`, `.held` and `.provenance`:** placed shared, as ruled.
  5. **The per-call records:** with sessions, every POST runs under the one turn lock, and the nap holds it around
     each step. The concurrent test failed before the fix ("alpha 0" carried "charlie 0") and passes 5 runs of 5.
     The nap's race test failed 3 runs of 3 before, and passes 5 of 5.
  - **The overlay** (Cowork's A): two sessions through a real AskLoop, "barak obama" and "Barack Obama". Both are
    answered "washington", verified, and B holds no "barak". With the overlay swapped out, the test fails. All 21
    reads the loop makes off its world come through it with the same data.
  - **The two-session read** ran again, since the lock and the overlay touch its path
    (`validation/logs/read0172o_{served,also}_2026-12-28.jsonl`): **no kill** on either arm.
    - Nothing of A's is in B's 7 replies, nor in B's prompts (7 on served, 6 on also).
    - A's fact asked back in B is not said.
    - All 12 rows are the same, words and kind, as the reads of 2026-12-27.
  - **The regression** on 0162-0167, row by row (`validation/logs/reg0172o_2026-12-28.json`, the reads
    `reg0172o_<set>_2026-12-28.jsonl`, each `--like` its 0169 baseline with 0171's flags off): **no kill.**
    - 891 rows: no right answer lost, no new wrong.
    - Against the baselines: 6 refusals renamed (`emit_error` to `plan_wants_a_number_not_in_the_question`) and 11
      rows with other words (10 the seed, 1 the question's language). They are the same rows as the read of
      2026-12-27.
    - Against that read (`validation/logs/reg0172o_vs0172_2026-12-28.json`): 891 of 891 rows the same.
  - **The size at the cap:** an owner's overlay is 2.7 KB empty, plus about 1.4 KB a fetched fact. The loop's world
    is the wiki world, built with no encoder ("no cosine rows", `cubby_serve/build.py`), so there are no rows; the
    walks record none. At `MAX_OWNERS` = 10,000, that is 26 MB empty and about 1.35 GB at 100 facts each. A cap by
    bytes goes on the list for when sessions are turned on (Cowork, 01:32).
- **Not verified here:**
  - Every read's result can depend on what earlier reads fetched into the shared Wikidata cache (until 0175).
    Tonight's reads, all at `6d2b46ed` with only untracked logs dirty: the walks 01:33-01:37, the two-session
    reads 01:38-01:42, the regression 0167 01:43, 0164 01:48, 0165 01:57, 0166 02:09, 0163 02:15, 0162 02:35-02:48.
  - The overlay's cost is measured on made facts, not on a session's real fetches.
  - The walks cover what boot and the twelve turns mount. A class mounted only on a path those turns don't take
    is found by the `sources/` scan and the list, not by a walk. The next walk adds one turn of each door's kind
    (Cowork, 02:56).
- **Found on the way:**
  - `RuleBook.rules` and `_Union.own` were written before tonight. The walks before tonight booted without a turn,
    so they never met these classes. That is why Cowork's second walk was needed.
  - Under the preset, the loop's world has no encoder. If it ever gets one, each fact in an overlay adds a row of
    `k*l` floats; the walk records the width when there is one.
- **Questions:**
  - `RuleBook.rules` is placed shared: one book a holder, keyed by level and place. A company's and the operator's
    rules hold for their sessions by design. Is that placing yours?

### Verdict, reopened (Cowork, 2026-12-28 02:56): closed, passed (the reopened work)
Closed, passed (the reopened work). `CB_API_ROLES` stays off until 0175 is read and Nick turns it on.
- **Checked** in the Report at `99d8eeee`: each line of the reopened work, the reads with their times, and the
  size at the cap.
- **What held:**
  - the scan reads the booted brain, after boot and after the twelve turns, and the two writes found are placed;
  - every write is placed, `mistaken` is empty, and `WikiResolve.choices` is refused with sessions;
  - the turn lock and the nap's guard: each test failed before its fix and passes now;
  - the overlay keeps "barak" in A;
  - the two-session read: no kill, 12 of 12 rows the same;
  - the regression: 891 rows, no right answer lost, no new wrong.
- **`RuleBook.rules` as shared, one book a holder: taken.**
- **The limit,** in "Not verified": the walks cover what boot and twelve turns mount; the next walk adds one turn
  of each door's kind.
- The branch stays local at `44aea25b`.
