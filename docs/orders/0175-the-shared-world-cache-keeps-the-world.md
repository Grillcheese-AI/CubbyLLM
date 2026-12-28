# 0175 — The shared world cache keeps the world, not the asker: no one's words on disk, and every read on a pinned copy
status: in progress (Code A, 2026-12-28 04:35; Cowork 03:32: "Next for you: 0175, item 0, after 0176's Report"); taker: Code A; next: item 0, the inventory of the cache (no read, no card), then Cowork rules
written: 2026-12-27 by Cowork · follows: 0172 (its repeat of 0162's set and the data folder's scan)

## Why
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
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
