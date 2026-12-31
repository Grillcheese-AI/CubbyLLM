# 0185 — The news collector runs again, and keeps running
status: in progress (Code C, 2026-12-31: item 0, the note, with no change anywhere); approved by Cowork 2026-12-30 16:47, on Nick's word; taker: Code C, after 0181's Verdict and before 0184
written: 2026-12-30 by Cowork · follows: 0024 (the news archive), 0134 (its "Found on the way", 3) · hypothesis: none (an operation)

## Why
0024 built Cubby's news archive: 132 feeds in the manifest (128 active, 18 of them French), headlines and summaries
kept once with their dates, and GDELT's 15-minute event files. It was meant to be polled hourly by the chat server.
- **It isn't running.** 0134 found the archive holding two days, with its poller stopped. The chat server that was to
  run it isn't up.
- **What isn't collected is lost.** A feed shows only its current page. A headline not read that day can't be fetched
  later. GDELT's files can be caught up; the feeds can't.
- **Everything that reads the news stands on this archive:** 0093's news answers, 0025's world watch, 0026's
  forecasts and 0134's anticipation.
- **What it brings:** Cubby has the world's news of every day, dated, on its own disk, to learn from and to answer
  from. A conventional model knows the news up to its training date.
- **In plain words:** Cubby reads the papers every hour, and keeps them.

Nick, 2026-12-30, to Cowork: "how can we get always the latest news analysis it may be important as the world is
becoming more volatile". Cowork proposed restarting the collector, as a background job on his PC, ahead of the
security review. Nick: "both" (this, and a morning briefing Cowork runs).

## Build (Code C)
0. **First, with no change anywhere, in a note to Cowork:**
   - where the archive is today: its folder, its days, its size, and its last poll in `_polls.jsonl`;
   - why the poller stopped;
   - each drive's free space;
   - one `--once` poll into a scratch folder, not the archive: feeds answered, refused and failed, any `new_ai_block`,
     GDELT's row, the time it took and the bytes kept;
   - the size of GDELT's files from the archive's last day to today.
1. **The archive's folder:** proposed in item 0's note, ruled by Cowork. Never on G: (Nick's).
   - **The bar, changed by Cowork (2026-12-30 22:06):** the drive holds 180 days of the growth item 0 measures, above
     the 5 GB line under which the task stops. "At least 20 GB free" was my margin, and tonight no drive but G: has
     it. Nick was asked about G: for this archive and has not answered, so it stays off G:.
   - Not on C: (the system's drive, 19.7 GB free). If neither D: nor E: meets the bar, the collector waits for Nick.
   `CUBBY_NEWS_ARCHIVE` goes in the checkouts' `paths.local.json`. The days already kept are copied in. Nothing is
   moved or deleted.
2. **The run: an hourly Windows scheduled task, `Cubby news collector`,** under Nick's user, with no password stored
   (it runs while he's signed in). Each run is one `python -m cubby_serve.sources.news --once`. The archive's own lock
   keeps two runs apart.
   - It runs from its own worktree of master at a pinned commit, so no session's branch work can stop it. Moving the
     pin takes a note to Cowork.
   - A file named `PAUSE-NEWS` in the archive's folder stops the next run before it fetches anything.
   - This task is the one change to the machine's settings. It is Nick's yes above, and no other setting changes.
3. **A health line** after each run, in `<root>/_health.json`: the last poll's time, the feeds answered, refused and
   failed, the new items of the last hour and of the last 24, GDELT's last file, and the folder's size. Cowork reads
   it.
4. **GDELT's gap:** from the archive's last day to today, caught up with 0024's own reader if item 0 measures it
   under 1 GB. Over that, ask Cowork. The 2015 to 2025 history (38.2 GB) is not in this order: it waits for Nick.
5. **The held feeds:** the four stay held. List each with its reason, for Nick's word by publisher.

## Acceptance (pre-registered)
- **After 24 hours of the task running:**
  - at least 23 hourly polls in `_polls.jsonl`;
  - every active feed polled at its own interval;
  - no item kept twice;
  - no day's file shorter than it was an hour before;
  - no request to a held feed, or to one whose robots file refuses the poller.
- **A killed run:** the poller ended in mid-poll leaves a lock; the next run clears it and polls clean.
- **The pause:** with `PAUSE-NEWS` in place, a run fetches nothing and says so in the health line.
- **Reported:** new items a day by language; the feeds that failed and why; disk used a day, and the days until the
  folder's drive is under 5 GB free.
- **Kill, any one:** a refusing or held feed fetched; an article page fetched or a link followed; a day's file
  overwritten or shortened; anything written to G:; a second setting changed on the machine.

## Constraints
- The poller's name is `CubbyLLM/0.1`, always. Robots is read and obeyed at every poll, with its crawl delay.
- Headlines and summaries only, as 0024 built it (Global Voices' full text under its CC BY 3.0, as ruled then).
- CPU only, no card. The archive stays on Nick's machine: nothing is uploaded.
- Sources stay internal (0016): this order changes no reply.
- No local drive path in any committed file.

## Out of scope
- Turning news on in the served brain (`CB_WEB_REPORT` and the rest): Nick's.
- 0093's read, 0025 (the world watch) and 0026 (the forecasts): their own orders, after this one.
- GDELT's 2015 to 2025 history: 0025's, on G: on Nick's yes of 2026-12-30, in a folder of its own. That yes covers the
  history only. This order's archive still never goes on G: unless Nick says so.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
