# 0136 — Three silent faults: a failed label batch, a self-statement spoken, and the hedge on it
status: done (Cowork's review, 2026-12-14: 0 wrong added on 3,200; Constantine keeps 73 of 74 with a planted failure; a missing cold folder stops a run; the hedge's cause found and fixed)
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

### Report (Code A, 2026-12-12)
- **In one line:** all three guards work behind `CB_STORE_GUARDS=1`.
  - Off, 0101's two served arms give the same records as in 0101, clock fields aside: the regression arm on its 1,200
    ids and today's arm on 2,000.
  - On, those arms do not change by a byte. The trained arm changes on one id: webq:1746 is refused.
  - 0 wrong added.
  - **One of the order's premises was wrong:** the hedge on the Beers of Europe was not a fault (step 4).
- **Built** (`CB_STORE_GUARDS=1`, off by default, for items 1, 3 and 4; item 2 always on):
  - `cubbyllm/reasoning/store_guards.py` (new, 118 lines); every guard does nothing with the flag off.
    - **Labels** (`read_labels`, `failed`, `mark`, `note`):
      - a `labels` answer that is an error is asked again in halves, down to single ids;
      - an id that still fails is kept on the world (`label_failures`, `label_failed_n`);
      - `AskLoop.ask` names this turn's in the record (`store_faults: [{world, id, op}]`), and `run_c.py` copies them
        into its rows.
    - **Self-statements** (`self_statement`, `self_value`): a fact whose value is its subject is not a candidate, so
      the walk finds nothing. "Its subject" means the same item in the store's rows, or the same label once
      normalised in the walk (lookup and search).
    - **The hedge** (`copied`, `holder`): see step 4.
  - Wired in:
    - `WdStoreWorld._labels` and `_entity_rows`;
    - `pipeline._walk` (lookup and search);
    - `AskLoop.ask`;
    - `learn.py`'s rule for duplicates;
    - `ask_memory`'s three time checks (`_dates`, `_snapshot`, `_undated`);
    - `ask_source_first`.
  - **The cold tier** (`cubby_serve/wd_world.cold_check`, always on):
    - The folder `cold_dir.txt` names must exist, and the cold item Q53932892 must read with a label.
    - `build()` stops with the message (`SystemExit`) on every validation run that mounts the store: `run_c.py`, the
      audit, the roots builder.
    - The boot (`cli.py`, `strict=False`) logs a WARNING and goes on.
    - The messages name no path.
  - Over 300 lines already, so the commit message gives the reason: `pipeline.py` grows by 1 (the import),
    `learn.py` by 2 (the import, the mark).
- **Step 4, why the hedge fired** (replays with today's code, `_0136_hedge` in the log):
  - **webq:1746** (0101's WebQ sample, asked in run_c's order up to it, online through the cache):
    - Before the question, "Burundi is the country of Burundi" was in the store alone.
    - During it, the live source restated it (status `duplicate`).
    - `learn.py`'s rule of 2026-10-24 copies such a fact into the first world, so the walk sees it beside its
      siblings. It leaves the fact's provenance as the store's.
    - So `Stores.held_by` answered "the first world's own", and the first world has no date. `_undated` found no
      `as_of` for a relation that changes (P17, `time_rule.CHANGES`), and said "at one point". The store's
      "as of 2025" was lost.
    - **The fix:** with the flag on, `learn.py` marks the copy. `store_guards.holder` then answers for it with the
      first world behind that holds it, so the three time checks read that world's date.
    - With the fix alone (the self-statement guard held back in the replay), the answer is "As of 2025, Burundi.".
      With the whole flag it is refused. The hedge's own rule is unchanged.
  - **nq:1496, the Beers of Europe** (2026-11-10's flags, 0066's off-run order of 3,610 NQ questions, up to it):
    - **The hedge was not at fault, so there is nothing to fix in it.** "The Beers of Europe is the part of of
      Germany" was in no world. It was learned new from the live source, undated, for a relation that changes
      ("part of"). That is what the hedge is for.
    - **The fault is the item.** "germany" was read as Q138527606, a section titled "Germany" of "The Beers of
      Europe". That is a chapter (Q138527540) of Vizetelly's "The Wines of the World", whose parts are named for
      countries. Its "part of" is the chapter: true of that item, not of the country.
    - With 2026-11-10's flags it is still said with the guards on: it is neither a self-statement nor a copy.
    - With today's flags it is refused, guards on or off: `class_mismatch`, from 0066 ("what culture region" asks
      for a region, and the answer is a written work).
    - So "neither is said with the fix" holds with today's flags. With the flags of 2026-11-10 it holds for
      webq:1746 only.
    - Choosing a namesake from the live source is not this order's to fix.
- **Acceptance:**
  - **Off** (`store_guards_0136_2026-12-12.json`, `off_vs_0101`):
    - the regression arm (2026-11-10's flags: SimpleQA, NQ, WebQ, 1,200 ids) and today's arm (those three and Mintaka
      en and fr, 2,000 ids): 0 verdicts or replies differ;
    - 0 whole records differ, leaving out the clock (`wall_s`, `vm_s`, the certificate's `at`).
  - **Labels:**
    - With the store mocked so one id fails, `read_labels` returns every other label in at most 13 calls and names
      the bad id (`tests/test_store_guards_0136.py`).
    - On the real store, Constantine the Great (Q8413), with a failure planted on Q53932892, one of his values
      (`_0136_constantine` in the log):
      - the whole store: 74 facts;
      - planted, off: 4;
      - planted, on: 73, and Q53932892 named.
    - The order's 78 is the number of his statements the store keeps. Four of them never give a fact, on the whole
      store too: three Latin names and a praenomen with no value.
  - **The cold tier** (`_0136_cold`): the store was hardlinked into a scratch folder whose `cold_dir.txt` names a
    missing folder (the real file was not touched; the other sessions use it).
    - `run_c.py` stops with exit code 1: "CB_WD_STORE=1: the store's cold tier is missing: the folder its
      cold_dir.txt names does not exist (fix it before a run: its numbers would come from a thinner store)".
    - The boot logs a WARNING and goes on.
    - The real store mounts with no warning.
  - **Self-statements spoken**, before → after:
    - the served arms: 0 → 0 on every set;
    - the trained arm on WebQ: 1 → 0 (webq:1746, now refused; it no longer says "Burundi … of burundi").
  - **The hedge's count**, before → after:
    - the served arms on WebQ: 1 → 1 (webq:667, below); 0 → 0 on the other sets;
    - the trained arm on WebQ: 2 → 1 (webq:1746 left).
    - webq:667 stays: "Dublin was a capital of republic of ireland at one point.", read right. It was learned new
      from the live source under the question's name for the country, so no world behind holds that sentence. It is
      no copy, and the hedge stays by its rule.
  - **On** (`on_vs_off`, 3,200 records):
    - 0 verdicts, replies or records change on either served arm;
    - the trained arm on WebQ: 1 changes (webq:1746, unmatched → refused, cause `self`);
    - **0 wrong added**;
    - `store_faults` in 0 records (the whole store reads).
  - **Kill:** not met.
- **Tests** (no network):
  - `tests/test_store_guards_0136.py`: 11. They cover the halving, off as today, the world keeping the failures, the
    turn's record, both self guards only with the flag, the walk (lookup and search), the copied fact's date only
    with the flag, the cold check's messages (no path), and the mount (strict stops, the boot warns, a whole store
    is quiet).
  - `tests/validation/test_guards_read_0136.py`: 3.
  - The whole suite passes.
- **Not verified:** a real missing chunk. Its failure was planted, as the order asks; the store's actual error text
  on a missing chunk is not read.
- **Files:** the 11 above; `validation/system_eval/guards_read_0136.py` (the read); the log
  `validation/logs/store_guards_0136_2026-12-12.json`.
