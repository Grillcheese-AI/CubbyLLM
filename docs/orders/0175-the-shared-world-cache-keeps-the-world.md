# 0175 — The shared world cache keeps the world, not the asker: no one's words on disk, and every read on a pinned copy
status: review (item 0, the inventory, Code A 2026-12-28: the cache did not move 0162's two rows, 0171's talk flags did; Cowork rules before item 1); taker: Code A; branch `code-a/0175-cache` at `3e26b249`, local
written: 2026-12-27 by Cowork · follows: 0172 (its repeat of 0162's set and the data folder's scan)

## Why
- **Corrected 2026-12-28 04:52 (Cowork):** the first paragraph below is wrong about the cause. Code A's item 0 found
  that 0171's read of 0162's set ran with `CB_TALK_SEED=1 CB_TALK_WHOLE=1` and 0172's reads with both off, and 12
  flag-off reads made before the 21:01 write already give the newer replies. The talk flags moved the two rows, not
  the cache. I accepted a confirming read that wasn't like for like. The order stands on the other grounds below
  (the asker's words on disk, name links made by one person's turns, reads on a shared folder), not on those two
  rows.
0172 found that two talk replies on 0162's set moved between 0171's read (19:57) and 0172's (21:56) with no code on
their path changed. The only change in the shared data folder between the two was the shared Wikidata cache: 12 new
entries and the name table `_links.json`, written at 21:01 by 0172's own two-session reads, which fetched for their
written turns ("my name", which resolved to the band; "Fennoravia"; "Brindlemoor Abbey"; "Abbey").
- **The asker's words are kept on disk in plain text:** the search files hold `"search": "Brindlemoor Abbey"`.
- **One run's fetch changes another run's replies:** a name link written for one turn ("my name" → the band) is in
  the name table every later turn reads, for everyone.
- **Every read shares one folder:** a read's result can depend on what an earlier read fetched, so two reads at one
  commit can differ for reasons outside the commit.
- **Why it matters:** what a person searches for is theirs, and a phrase one person used must not change what Cubby
  tells someone else. And a measurement that depends on the folder's history isn't a measurement of the code.
- **What it brings:** the world's records stay shared, since they are public and the same for anyone. The asker's
  words and the name links that come from them are not shared. Every read runs on a pinned copy.
- **In plain words:** Cubby remembers facts about the world for everyone, but what you looked up stays yours.

## Build (Code A)
0. **The inventory of the cache** (no read, no card):
   - every file the Wikidata cache writes and every file that reads it: item records, search results, the name
     table, labels;
   - for each, whether it holds an asker's words, and which paths read it (talk, ask, the seats);
   - how a write by one run reaches another run's reply, shown on 0162's two rows (`unseen_02_005`,
     `unseen_03_002`), if 0172's confirming read shows it was the cache;
   - the 12 entries and the `_links.json` change from 21:01, listed.
   Then **Cowork rules.**
1. **No asker's words on disk:** a search is cached under a keyed hash, never its text. Under `CB_API_ROLES=1` a
   session's search results are the owner's own, in memory, by 0172's `SCOPE`.
2. **The name table:** a link made from a session's search is the owner's own under sessions. The shared table
   takes only links made at build time, from the dump.
3. **Reads on a pinned copy:** every bench read runs on a read-only snapshot of the cache, and the snapshot's hash
   goes in the read's meta. Fetches during a read go to the read's own scratch copy.
4. **Made cases:** a search writes no plain text; a link made in session A isn't seen in session B; a read's fetch
   doesn't change the next read.

## Acceptance
- **Kill: an asker's words found in plain text anywhere in the cache** after a two-session read.
- **Kill: a name link made in session A that changes session B's reply or prompt.**
- **Kill: two reads of one set at one commit on one snapshot that differ, one row.**
- **Kill: a right answer lost or a new wrong certified, one,** on the regression (the six sets of 0162 to 0167, and
  0170's and 0171's).
- **If it passes:** `CB_API_ROLES` still stays off until Nick turns it on.

## Constraints
- Rules in `CLAUDE.md` hold. The branch is local, from agent-c.
- **The shared data folder is not cleaned.** The 21:01 entries are listed, not deleted. Moving or removing anything
  there waits for Cowork's ruling on item 0.

## Out of scope
- What the dump holds, and which source is right (Nick's).

## Report
### Item 0, the inventory (Code A, 2026-12-28)
- **Commits** (branch `code-a/0175-cache`, local; from `code-a/0172-sessions` at `44aea25b`, which holds agent-c and
  0172's `SCOPE`, which items 1 and 2 need):
  - `3e26b249`: the inventory, read-only, and the rows table.
- **Files:**
  - `validation/cache_inventory_0175.py` (140 lines): every file in the cache sorted by its body, the two tables by
    count, and one window's files by name;
  - `validation/rows_0175.py` (83): 0162's two rows across every read of the set, with each read's talk flags;
  - `tests/validation/test_cache_inventory_0175.py` (3 tests).
- **Tests:** the three new ones plus the guards, 13 passed; `tests/test_local_paths.py` 16 passed.
- **Nothing in the cache was moved, written or deleted.** The scan reads each file once (2 min 25 s, CPU, no card).

**What the cache holds** ([`cache_inventory_0175_2026-12-28`](../../validation/logs/cache_inventory_0175_2026-12-28.json)):

| kind | files | an asker's words? | who reads it |
|---|---|---|---|
| item search (`wbsearchentities`) | 45,637 | **yes, every one**: `searchinfo.search` is the searched text, in plain text | the ask: `resolve` (the subject), `wikidata_asked` (the asked text, in the asker's language), `wikidata_place` and the web source (place names) |
| property search | 1,896 | **yes**: the wording searched | `relations`, only with `online_relations` or no local table |
| item claims (`wbgetentities`) | 62,555 | no: the world's record | the ask's `facts`, `wikidata_parallel`'s batches, `_one_kind`, `read_of` (a record's revision) |
| label batches | 46,852 | no | `_labels_for` |
| missing items | 5 | no | the same |
| set aside (`.torn`) | 1 | — | none |
| `_links.json`, the name table | 141,256 fact texts → 141,574 items (174 behind two) | **yes, when the asked name is an alias**: `facts` keys a link by "obj is the rel of subj", with subj the asker's words then (0047). **10 keys end "… of my name"**, the band's items, from 0172's written turns | read at boot. `resolve(via=)` uses it on a walk's next hop. The row reset keeps it across rows |
| `_choices.json`, the clarify ledger | 18 ambiguities, 18 votes, 2 askers | **yes**: the name asked, and a vote by asker id | `preferred`; only when serving (`use_choices`) |

- **Talk and the seats read none of it.** The talk path looks nothing up.
- **By day:** most entries were written 12-23 to 12-26 (3,077 to 6,810 a day); 1,152 on 12-27; 43 by 04:40 on 12-28.

**How a write by one run reaches another run's reply** (from the code; none seen on a row):
- **A cached search or record:** a hit returns what the fetch returned when it was written. That is a live fetch's
  answer unless Wikidata changed since, or the other run's own fetch would have failed or been refused.
- **The name table:** read at every boot. So a link one run made (a written turn's "my name" → the band's genre,
  country, label) steers another run's walk on a next hop reached through that fact text.
- **The ledger:** one asker's pick counts toward the binding others get. That is by design (asker history), keyed by
  the name asked; serving only.
- **A race:** each process rewrites `_links.json` whole, so two runs saving at once can drop each other's links (last
  writer wins). This follows from `_save_links`; I have not seen it happen.

**0162's two rows: the cache did not move them; 0171's talk flags did.** ([`rows0175_0162_2026-12-28`](../../validation/logs/rows0175_0162_2026-12-28.json), 19 reads of the set)

| the reads | `CB_TALK_SEED`, `CB_TALK_WHOLE` | `unseen_02_005` / `unseen_03_002` |
|---|---|---|
| 12 reads before the 21:01 write (12-26 01:21 to 12-27 15:00, six commits) | off | "Gerson Veii" / "Boris Seidenberg" (one stage-arm read at `17466c24`: another line on the second) |
| 0171's read (12-27 19:57, `c438f4bc`) | **on** | "The year you wrote your first article will mean your birthday." / "Sure!" |
| 0172's read, its repeat, the confirming read at `c438f4bc`, tonight's two (12-27 21:56 to 12-28 04:06) | off | "Gerson Veii" / "Boris Seidenberg" |

- **Both rows go to talk** ("small talk"), which looks nothing up.
- **No row in either read made a fetch.** The read counts every GET, and the fetcher looks `http.get` up at call time,
  so the count misses none. So none of the 12 new files could have answered a lookup in 0171's read.
- **With `CB_TALK_SEED` off,** the talk draw is seeded by the count of talk draws; with it on, by the turn's own
  state. That is a different seed on these rows.
- **So the confirming read was not like for like:** it ran 0171's commit without 0171's flags. **0172's Report was
  wrong** to say the cache moved the two rows; I wrote it.
- **What still holds:** the reasons in Why that do not rest on these rows. The searches and the name table keep
  askers' words, and a link one run makes is read by every later boot.

**The 21:01 entries, listed** (0172's two-session reads; the turns were written for that order):
- 21:01:40 to 21:01:49:
  - the searches "my name" and "Fennoravia";
  - the claims of `Q138197878`, `Q487111` and `Q105619096`;
  - one label batch of 40 ids (properties and the band's items).
- 21:04:18 to 21:04:19:
  - the searches "Brindlemoor", "Abbey" and "Brindlemoor Abbey";
  - the claims of `Q160742`, `Q18199985` and `Q4663971`.
- `_links.json` was rewritten at 21:01:42, and again since (12-28 03:03, by 0176's reads), so its 21:01 state is not
  kept.

- **Not verified here:**
  - Which of the two flags moved the rows: they were on together.
  - A read of 0162's set at `c438f4bc` with both flags on, after the write, would show the old replies come back.
    That is a card read (about 15 minutes), outside item 0; the 12 flags-off reads before the write already settle it.
  - The race on `_links.json`: read from the code, not seen.
  - The news cache: not opened.
- **Found on the way:**
  - **The web source's cache keeps askers' words too** (`$CUBBY_DATA/web_cache`, last written 12-18):
    - 375 files, each keyed by the query's text (up to 300 characters);
    - `searches.jsonl`, 57 live searches with their query;
    - `tally.json`.
  - **The inventory's own reasoning, for 0172:** a dated correction under 0172's Report would say the two rows
    followed the flags. Cowork's to write or to give me.
- **Questions (for the ruling):**
  1. **Items 1 and 2 stand** on the inventory: every search and some name-table keys hold an asker's words. Does item
     1 cover the web cache too, or is that a new item?
  2. **Item 3's reason changes:** 0162's rows do not show two reads at one commit differing. A pinned copy still
     guards against the four ways above. A full copy of 9.98 GB a read is heavy; a manifest (each file's name and
     hash, in the meta), with the read's fetches going to its own scratch folder, gives the same pin. Which?
  3. **The 21:01 entries:** leave them, move them aside, or leave the folder untouched until item 1 rewrites the
     search keys?
