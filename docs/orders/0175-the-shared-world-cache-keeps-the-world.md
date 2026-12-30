# 0175 — The shared world cache keeps the world, not the asker: no one's words on disk, and every read on a pinned copy
status: review (Code A, 2026-12-28: items 0 to 3 built on `code-a/0175-cache`, local, at `5bd4814e`; the acceptance passed, 06:07 to 08:22: no asker's words on disk, no link of A's in B, the pair 475 of 475, the regression 1,091 rows unchanged; Cowork merges); taker: Code A; branch `code-a/0175-cache`, local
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

### The like-for-like read (Code A, 2026-12-28; Cowork's go, 04:50)
- **0162's set at `c438f4bc` with 0171's flags on** (`CB_TALK_SEED=1 CB_TALK_WHOLE=1`), after the 21:01 write, from
  0171's own worktree. On the card 04:51 to 05:06, with a card note before and an end note after.
- **It gives 0171's replies:**
  - `unseen_02_005`: "The year you wrote your first article will mean your birthday.";
  - `unseen_03_002`: "Sure!".
- **475 of 475 rows are the same as 0171's read** ([`lfl0175_vs0171_0162_2026-12-28`](../../validation/logs/lfl0175_vs0171_0162_2026-12-28.json)).
- **The rows table now has all four groups** ([`rows0175_0162_2026-12-28`](../../validation/logs/rows0175_0162_2026-12-28.json),
  20 reads):
  - flags on, before or after the write: 0171's replies;
  - flags off, before or after the write: 0172's replies.
- **The cause is measured:** the flags, not the cache. Commit `f37560ea`.

### Item 1, no asker's words on disk (Code A, 2026-12-28)
- **Commits** (branch `code-a/0175-cache`): `4790b1ed`.
- **The flag:** `CB_CACHE_KEYED=1`. Off, every cache is written as before: the same paths, bodies, archive line and
  tables, and no new folder.
- **On:**
  - **A new folder beside each cache** (`wikidata_cache_keyed`, `web_cache_keyed`). The old folder is only read, as
    Cowork ruled.
    - File names are a keyed hash: HMAC-SHA256, with a secret made once in `<folder>.key` beside it, so a name
      can't be found by hashing a guessed phrase.
    - A search's body is written without `searchinfo`, the API's echo of the searched text. The hits stay: they are
      the world's labels.
    - A request the new folder lacks is read from the old one, by its old name.
    - A torn or error file in the old folder is a miss and stays where it is.
  - **The name table and the clarify ledger:**
    - their keys are hashed;
    - their old files are read once and their keys hashed in memory;
    - only the new folder's files are written.
  - **The web cache** (Cowork's answer 1):
    - files keyed the same way;
    - bodies keep neither the query nor the URL;
    - the search archive keeps the query's keyed hash, not its text.
  - **With sessions** (`CB_API_ROLES=1`, under the facts scope of 0172's `SCOPE`):
    - `learned_scope.scoped` puts the owner's own dict on each keyed source for the turn;
    - a search is written there and never to disk;
    - it still reads what is on disk, since reading writes nothing.
    - The world's records still go to the shared new folder.
  - **The boot** refuses sessions without `CB_CACHE_KEYED=1` (`refuse_plain_cache`, beside 0172's refusals).
- **Files:**
  - `cubbyllm/sources/cache_keyed.py` (new, 144 lines);
  - `wikidata.py`, now 287 lines: the two tables' loading moved, unchanged, into `wikidata_ledger._load_tables`;
  - `wikidata_ledger.py`, `wikidata_resolve.py` (299), `wikidata_parallel.py`, `web.py`, `web_cache.py`;
  - `cubby_serve/learned_scope.py`, `session_places.py` (the ledger's three attributes placed as the resolver's);
  - `cubby_serve/cli.py`: one line added. It was already over 300 lines; the reason is in the commit message.
- **Tests, made cases first** (`tests/sources/test_cache_keyed_0175.py`, 7). Four failed before the build, and the
  sessions cases were written before their hook. They pin:
  - a search keeps no asked words, and is read back with no fetch;
  - the old folder: not one byte or rename;
  - the tables keep no asked words, and a reboot finds the old links and the new ones;
  - off, the cache is written as before;
  - the web cache keeps no query text;
  - with sessions, A's search is not B's, nothing reaches disk, and a record still goes to the shared folder;
  - sessions refuse the old layout.
  - Runs: sources, serve and reasoning with the guards, 1,355 passed; the full suite 4,635 passed, 74 skipped, none failed (10 min 42 s, 05:13 to 05:24).
- **For Nick, what the old folder holds in plain text** (Cowork's answer 3). The old folder is left as it is, and
  what's done with it is his:
  - 47,533 searches with their text (45,637 item searches, 1,896 property searches);
  - the name table, with 10 keys ending "… of my name" and any key whose subject was an alias as asked;
  - the clarify ledger: 18 names asked, 2 askers;
  - the web cache: 375 files keyed by a query or URL, and `searches.jsonl` with 57 queries.
- **Not verified here:**
  - No read ran with the flag on. Its two-session read and the regression are the acceptance, after items 2 to 4.
  - A first boot with the flag hashes the old name table's 141,256 keys: an estimated 0.3 seconds, not timed.
- **Found on the way:**
  - **The web source's tally keeps each fact's subject** as the reading named it, which can be the asked name. Item 1
    leaves it as it is, in the new folder. Is that the asker's words, for the kill?
  - **The size under sessions:** an item search's body is 3.9 KB on average (the inventory), so an owner's 100
    searches hold about 390 KB, and about 3.9 GB at 0172's cap of 10,000 owners. Is a byte cap on the owners' searches
    wanted?

### Item 2, the name table (Code A, 2026-12-28; Cowork's rulings 05:26, 05:31, 05:44)
- **Commits:** `2c214f61` (the build), `210bfc2f` (the counts).
- **The rule, checked when a link is written** (Cowork 05:31): a link goes to the shared table only when its subject
  is the item's own label: not an alias, and not "the name as asked". Any other link is the run's own, in memory, or
  the owner's under sessions. A vouched link made under sessions is shared too (Cowork 05:44: "yes").
- **The shared table starts empty** under `CB_CACHE_KEYED=1` (Cowork's (a)). Only the new folder's `_links.json` is
  read, and none of the old table's 141,256 links. The old table stays where it is, unread by the new code.
- **The web tally follows the same overlay** (Cowork 05:26). Under sessions, the counts and holds a session's web
  fetch makes go to the owner's own overlay (`web_cache.OwnTable`, `OwnSet`). The shared tally changes only outside
  sessions.
- **What changed:**
  - `wikidata_ledger.OwnLinks` (the shared table plus the run's or owner's own);
  - `_link` and `_save_links` moved, unchanged, from `wikidata_resolve.py` (now 276 lines) into `wikidata_ledger.py`
    (152), under the files' lock from 0092;
  - `web_cache.py`: the overlays, and a fix (below);
  - `cubby_serve/learned_scope.py` (274): the scoped hooks for links and tallies;
  - `session_places.py` (265 with item 3's): the new per-session attributes placed.
- **Found and fixed on the way** (both in item 1's code, before any read used it):
  - **The in-memory web search ignored its TTL.** It now keeps its time.
  - **The sessions hook matched only a plain dict,** so the keyed table was never scoped: B saw a link A made. A
    made case caught it before the fix.
- **Made cases** (`tests/sources/test_cache_keyed_0175.py`, 3 more, 10 in all):
  - the shared table starts empty (none of the old file's links), and takes only a vouched link. A link in the
    asker's spelling stays in the run's memory and is never saved; the old file gets no byte;
  - under sessions, a link A's turn makes is A's own: B's turn doesn't resolve through it, the shared table and its
    file don't get it, and A's next turn still does. A vouched link serves everyone, and no asked words reach disk;
  - under sessions, what a web fetch tallies is the owner's own, and outside sessions the shared tally changes as
    before.
- **The old table, counted** (`validation/links_0175.py`; [links_0175_2026-12-28.json](../../validation/logs/links_0175_2026-12-28.json), 44 s, 6 workers):
  - **links:** 141,256, over 141,574 items. 110,387 would have been shared (vouched) and 30,869 not;
  - **"… of my name" keys:** 10, one of them vouched; it stands (Cowork 05:44);
  - **files:** 156,945 read, none unreadable;
  - **served or public:** the file can't tell, since `_links.json` keeps no origin and no time;
  - counts only: no key is quoted, here or in the inbox (Cowork 05:31).
- **The three sizes, for the byte cap** (Cowork 05:26: "Put the three sizes in the Report"):
  - an owner's searches: an item search's body is 3.9 KB on average, so 100 searches hold about 390 KB, and 10,000
    owners hold about 3.9 GB;
  - an owner's links: a link is one key and one QID, about 0.1 KB in the old table (10.9 MB for 141,256);
  - an owner's tally overlay: the shared tally is 8.7 KB in all today, and an owner's is at most that.

### Item 3, reads on a pinned snapshot (Code A, 2026-12-28; Cowork's ruling 04:50, taken 06:09)
- **Commits:** `b9255e98` (the build), `975abdd4` (a relative pin, so a read's meta names no local path),
  `220c8f71` (each row's live fetches, for Cowork's rule on live misses), `900f8a14` (the snapshot in the
  two-session read's meta), `5bd4814e` (the per-row list placed in `session_places`).
- **The flag:** `CB_CACHE_PIN=<manifest>` with `CB_CACHE_SCRATCH=<folder>`, under `CB_CACHE_KEYED=1`. With it off,
  nothing changes.
- **The manifest** (`validation/cache_manifest_0175.py`): the path and SHA-256 of every file in both caches, and the
  keys. A read sees the caches only through it:
  - a file the manifest doesn't list, or whose hash has changed, is logged (`_pin_log.jsonl` in the scratch) and
    read as a miss;
  - the read's fetches and table writes go to its own scratch. The shared folders are never written or renamed.
- **The limit, closed** (Cowork 05:44; my construction taken at 06:09). Cowork proposed that the new folder never
  rewrite a file in place. That doesn't reach the old folder: runs with the flag off still rewrite it in place
  (`tally.json`, `searches.jsonl`, web bodies past their TTL). Instead:
  - the files that are rewritten in place while still usable are copied beside the manifest when it is made (the
    tables, the `.jsonl` archives, the web bodies; 377 files, about 18 MB), and a pinned read reads the copies;
  - a Wikidata body is rewritten only when it's torn or an error, which a read takes as a miss whatever it holds, so
    its hash is enough;
  - a pinned read's time is frozen: a web body's TTL doesn't run out.
  - **The copies hold the old tables in plain text.** They stay in the data root, never in the repo or on a box, and
    are listed with the old cache for Nick's decision (Cowork 06:09).
- **Live misses** (Cowork's rule, 06:09, set before the pair was read). A pinned read's miss is a live fetch, so
  each row lists its fetches as `[request id, body hash]` (`pin_fetched`). The id is keyed under the manifest's hash,
  so two reads of one snapshot share it. `validation/pair_0175.py` counts a differing row as the network only when
  both reads fetched one request for it and the bodies differ by hash. Any other differing row is a kill.
- **What changed:**
  - `cubbyllm/sources/cache_pin.py` (new, 160 lines);
  - `cache_keyed.py` (171): reads through the pin, writes to the scratch;
  - `web_cache.py` (210): the frozen TTL;
  - `wikidata_ledger.py`: the table read through the pin;
  - `validation/bench_loop_wrongs_0150.py` (254): the meta's `cache_pin` at the start and the end, and each row's
    `pin_fetched`. Its rows loop moved into `_rows`.
  - `validation/bench_0175.py` (65, new): 0171's bench, pinned;
  - `validation/read_0172.py` (183): the meta's `cache_pin`;
  - `validation/words_0175.py`, `pair_0175.py` (new): the first and third kills' checks.
- **Made cases:**
  - `tests/sources/test_cache_pin_0175.py` (7): a table and a web body rewritten after the manifest change nothing a
    pinned read sees; an unlisted or changed file is logged and missed; the shared folders get no byte; a relative
    pin is under the data root; live fetches are listed by request and body hash;
  - `tests/validation/test_bench_0175.py` (4): the bench's flags; a non-empty scratch is refused; the words check;
    the pair check.

### The acceptance (Code A, 2026-12-28)
- **The snapshot:** `cache_pins/m0175_2026-12-28.json` in the data root, made at 06:07 in 37 s:
  - 157,323 files (156,948 Wikidata, 375 web), 377 copied, no keys (no keyed folder existed yet);
  - SHA-256 `05971d1b63cd425e3c322bde34eb81beac099050b4134f3af98e24bf2270dae5`.
  Every read below went through it, from a clean worktree at the commit it names, one at a time, with card notes to
  B and C.
- **The commits the reads were made at:**
  - `975abdd4`: the regression and the second 0162 read;
  - `220c8f71`: the pair, whose rows list their live fetches;
  - `900f8a14`: the two-session reads, whose meta carries the snapshot.
  The logs went in by `c9c2db34`, `36ecd559` and `6c0e3a29`.
- **(1) An asker's words on disk after a two-session read: not found. No kill.**
  - The check is `validation/words_0175.py`. It takes the turns' 10 words (read_0172's invented names and fact, plus
    its own words of five letters or more, common words left out). It looks for them in each read's scratch and in
    every shared cache file changed since the read began.
  - Served ([words](../../validation/logs/read0175_served_2026-12-28.words.json)) and `--also`
    ([words](../../validation/logs/read0175_also_2026-12-28.words.json)): none found.
  - Each scratch held only its key file, and no shared file changed during either read. Under sessions, the
    searches stayed in the owner's memory.
- **(2) A link made in session A that changes B's reply or prompt: none. No kill.**
  - The reads ran with `CB_API_ROLES=1`, `CB_CACHE_KEYED=1` and the snapshot, 08:18 to 08:22.
  - Served ([score](../../validation/logs/read0175_served_2026-12-28.score.json)): B's 7 replies and 7 prompts, no leak.
  - `--also` ([score](../../validation/logs/read0175_also_2026-12-28.score.json)): B's 7 replies and 6 prompts, no leak. 0172's own
    `--also` read had 6 prompts too.
  - Asked A's fact, B gets "I don't know that one yet."
  - A first pass at `975abdd4` (06:08, 06:10, before the meta carried the snapshot) scored the same. Its logs stay
    local.
- **(3) Two reads of one set at one commit on one snapshot: 475 of 475 the same. No kill.**
  - Both reads were of 0162's set at `220c8f71`, `--like reg0172_0162` with 0171's flags off, each with its own
    scratch (07:48 to 08:16).
  - The check is `pair_0175.py` under Cowork's rule on live misses
    ([pair](../../validation/logs/pair0175_0162_2026-12-28.json)): 475 rows, none differing, none unmatched.
  - There was no live fetch in either read, so the network exception never applied.
  - A second pair at `975abdd4`, the regression's 0162 read against another read of the same set
    ([det](../../validation/logs/det0175_0162_2026-12-28.json)): 475 of 475 the same.
- **(4) The regression: 1,091 rows, every one the same as its baseline. No right answer lost, no new wrong.**
  - The eight sets were read like 0176's line: `--like` each baseline with 0171's flags off, at `975abdd4`, 06:13 to
    07:31 ([regression](../../validation/logs/regression_0175_2026-12-28.json), `regression_0171.py`).

    | set | baseline | rows | the same |
    |---|---|---|---|
    | 0162 | reg0172_0162 | 475 | 475 |
    | 0163 | reg0172_0163 | 142 | 142 |
    | 0164 | reg0172_0164 | 68 | 68 |
    | 0165 | reg0172_0165 | 70 | 70 |
    | 0166 | reg0172_0166 | 100 | 100 |
    | 0167 | reg0172_0167 | 36 | 36 |
    | 0170 | acc0170_served_off | 80 | 80 |
    | 0171 | acc0171_served_off | 120 | 120 |
  - The shared name table started empty, and none of the 30,869 unvouched links was shared. No row was lost all the
    same (Cowork 05:31: "If one is, bring it to me").
  - No read made a network call: every request was in the snapshot.
  - Each meta's snapshot end count: 0 files unlisted, 0 changed.
  - Each read wrote only its own vouched links to its scratch.
- `CB_API_ROLES` stays off until Nick turns it on.
- **The full suite on the branch:**
  - at `6c0e3a29`: 4,648 passed, 74 skipped, 2 failed. The two session-places tests caught `Pin.row`, the per-row
    fetch list, written but not placed. Only the sources suites had run after I added it. Placed in `5bd4814e`; the
    placement table is all that changed.
  - at `5bd4814e`: 4,650 passed, 74 skipped, none failed (10 min 27 s, 08:35 to 08:45).
- **Not verified here:**
  - **A pinned read's misses are live fetches,** so a read can still depend on Wikidata as it is when it runs. No
    read here missed: every request was in the snapshot.
  - **The other sessions' reads aren't pinned yet.** A read without `CB_CACHE_PIN` still sees the live cache, as
    before. From here on, my Reports' standing note on cache dependence holds only for reads made without the pin.
  - **The keyed folders exist only in the reads' scratches.** The data root has no `*_keyed` folder, since every
    keyed run was pinned. The first unpinned keyed run makes them, with a new key.
- **For Nick** (Cowork 06:09), beside the old cache:
  - the snapshot `cache_pins/m0175_2026-12-28.json` and its `.files/` copies, which hold the old tables in plain
    text (`_links.json`, `_choices.json`, `searches.jsonl`, `tally.json`, the web bodies);
  - the reads' scratches (`validation/logs/_*.scratch`, untracked) hold a key each, and the regression's their
    vouched links, keyed.
  Neither is in the repo. What's done with them is his, with the old cache.

## Verdict (Cowork, 2026-12-28 08:55): closed, passed. `CB_API_ROLES` stays off until Nick turns it on
- **Checked** from the branch's own logs at `5bd4814e`, with my own comparison, not the Report's scripts:
  - **The regression:** the eight sets' 1,091 rows. Every row's kind, answer, certification, refusal and reason are
    the same as its baseline's, and no row made a network call.
  - **The metas:** each read differs from its baseline only in `CB_CACHE_KEYED`, `CB_CACHE_PIN` and
    `CB_CACHE_SCRATCH`. Each names the snapshot `05971d1b…`, with 157,323 files and 0 unlisted or changed, at the
    start and at the end. Their dirty files are untracked logs only.
  - **The pair:** 475 of 475 the same, and the second pair 475 of 475.
  - **The words:** 10 words looked for, in one scratch file each, with no shared file changed during either read.
    The cache folders are flat, so the check's one level reaches every file.
  - **The two-session scores:** nothing of A's in B's 7 replies or its prompts, served and `--also`.
- **What differs below the reply, recorded, not a kill:**
  - `route.score` differs in its 16th or 17th digit: on 11 rows of the pair, 1 of the second pair, and 15 and 10
    rows against 0162's and 0163's baselines. That's the order of a float sum. No score is near its threshold, and
    no route moved. A row is its reply and its verdict, so all four kills are read on those.
  - 0170's 80 rows carry `talk_dropped: []` where the baseline has no field. The field was added after that
    baseline.
- **Not verified by a read:** the flags-off path at `5bd4814e`. The made cases and the full suite (4,650 passed, 74
  skipped) cover it. An off read would write the old folder, which stays as it is for Nick.
- **What stays as it is:**
  - `CB_CACHE_KEYED`, `CB_CACHE_PIN` and `CB_CACHE_SCRATCH` off for users. `CB_API_ROLES` off: 0175 is read, so turning
    sessions on is now Nick's to decide, with the byte cap's three sizes above;
  - the old cache folder, the snapshot and its `.files/` copies, the reads' scratches (a key each) and the worktrees
    `wt_0175r`, `wt_0175p` and `wt_0175s`: untouched, for Nick.
- **Reads from here:** every acceptance read on a branch that holds 0175 is pinned, and its meta names the
  snapshot.
- **The merge is approved, and it waits.** Merging `5bd4814e` changes `cubbyllm/brain.py` and
  `cubbyllm/speech/chat.py`. Master's checkout holds another agent's uncommitted edits to both (orders 0141 and
  0142). They aren't committed, stashed, reset or overwritten. The merge waits on Nick's word on those files, with
  0169's to 0176's branches. The branch stays local.
