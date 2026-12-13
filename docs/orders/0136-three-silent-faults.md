# 0136 — Three silent faults: a failed label batch, a self-statement spoken, and the hedge on it
status: open (Code A, next; 0100's long CPU runs may go on beside it)
written: 2026-12-12 by Cowork, on Code A's findings in 0101 · approved: 2026-12-12 by Nick ("Yes, one order") · hypothesis: none (fixes)

## Why
0101's read found three faults that say nothing when they happen (0101's Report, Found on the way, and step 8):
- **A failed `labels` batch reads as "no labels".** One unreadable id fails the whole batch, and
  `WdStoreWorld._labels` (`cubbyllm/worlds/wd_store_world.py:129-136`) keeps only the strings it gets back. While the
  cold tier was missing, Constantine the Great kept 4 of his 78 facts, so webq:1529 listed three other Constantines.
  The cold tier itself was missing because its `cold_dir.txt` named an old drive letter, and nothing said so.
- **A self-statement is spoken.** webq:1746, "where is burundi country?", was answered "Burundi was a country of
  burundi at one point." The walk read the store's "Burundi is the country of Burundi" and the gate let it through.
- **The hedge dressed it.** "At one point" (`cubbyllm/worlds/time_rule.py:55`, `ask_memory._undated`) is said on an
  undated value that changes, so that an old value is never given as current (0015, Addendum 2). Here it went on an
  answer that should not have been spoken, and 2026-11-10's "The Beers of Europe was a part of germany at one point."
  was read wrong the same way. The hedge stays; why it fired on these two is what this order finds.

- **What it brings:** facts are no longer lost without a word when part of the store fails, and two kinds of wrong
  answer stop.
- **Over a conventional model:** a model's missing knowledge is invisible. Here a failed read is named, and a run on a
  thinner store stops before it starts.
- **In plain words:** when part of Cubby's memory cannot be read, it now says so instead of quietly knowing less, and
  it stops saying things like "Burundi is a country of Burundi".

## Build
1. **Labels:** a failed batch is split in halves and asked again, down to single ids. An id that still fails is named
   in the turn's record and counted, never read as "no label".
2. **The cold tier answers before a run:** every validation run, and the boot, check that the folder `cold_dir.txt`
   names exists and that one known cold item reads. A validation run stops with a message; the boot says so in its
   log. No local path goes in a committed log.
3. **Self-statements:** an answer whose value is its own subject (the same id, or the same label once normalised) is
   not a fact the gate passes. It counts as found nothing.
4. **The hedge:** read webq:1746 and the 2026-11-10 answer, and state why the hedge fired on each. Fix that cause
   only. The hedge still goes on undated values that change.
5. **The flag:** `CB_STORE_GUARDS=1`, off by default, for 1, 3 and 4. Off, every turn is what it is today. Item 2's
   check before a validation run is always on: it changes no answer.
6. **Tests** (fixtures, no network).

## Acceptance (pre-registered)
- **Off:** 0101's regression 400 and its sets give the same verdicts, byte for byte.
- **Labels:** a batch with one planted unreadable id returns every other id's label and names the bad one. On the
  store, with one planted failing id among Constantine the Great's values, he keeps his 78 facts.
- **The cold tier:** with `cold_dir.txt` naming a missing folder, a validation run stops with its message, and the
  boot says so.
- **Self-statements:** with the flag on, webq:1746 does not say "Burundi … of burundi". On 0101's sets, the
  self-statements spoken are counted before and after: after, 0.
- **The hedge:** each of the two answers has its cause stated, and neither is said with the fix. On 0101's sets, the
  hedge's count is given before and after, with every change listed.
- **On:** 0 wrong added on 0101's sets and its regression 400. Every changed verdict is listed with its cause.
- **Kill:** any wrong answer added.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- Nothing served changes with the flag off. No held-out set is tuned on.

## Out of scope
- The entity base (Nick, 2026-12-12: no second recipe for now).
- Other gates' wording.

## Report
<!-- the taker fills this in, one block a step, then sets status: review -->
