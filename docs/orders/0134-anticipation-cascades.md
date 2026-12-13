# 0134 — Anticipation: the router sees an event that may cascade, and Cubby gets ready before it does
status: in progress (Code C, 2026-12-12: Nick's yes to both downloads, "Yes, both." (GDELT 2.0 export 2015-02-18 to 2025-12-31, streamed, about 1-3 GB kept; UCDP GED 26.1 with the 2026 candidates); the seed rules' format yes (Cowork), not 0015's registry); taker: Code C (a third Claude Code session, on Nick's "maybe we need one more agent"), step 1 first; step 2 waits for 0130's step 2 (the stress axes and the danger map it reacts through)
written: 2026-12-11 by Cowork · hypothesis: H-P9 (new) · follows: 0024 (the news archive), 0025 (world watch), 0026 (forecasts and the tree), 0093 (the web, told as reported), 0130 (the stress axes and the danger map), MoWM (one world per era, topic or domain)

## Why
Nick, 2026-12-11:
- "router as it is self aware it could react to a rule per example it sees an event linked to another one who may
  cascade either for good or bad";
- "it learns from its inputs it can be the web so it can understand the world around him";
- "thats one of the most important part for anticipation we need to plan it";
- "we need to store geolocation and time data of the events too".

His choices, the same day:
- **The first events:** the web and news.
- **The reactions:** all four: the body, more checks, a what-if branch, looking ahead.
- **The links:** both his seed rules and links Cubby learns; a learned link acts only once its record passes a gate.
- **Who hears:** users too, as a scenario ("if this, then that", with its record), never as a fact.

What exists today:
- **Dated events:** 0024's archive (in progress) keeps news by day; 0093 (in review) reads web pages and keeps only
  what two sites state.
- **Prediction with a record:** 0026 (open) scores forecasts against outcomes on held-out months, and keeps
  branches as scenarios (H-E17's possibility worlds; H-P1 to H-P5's forkable state).
- **The body:** 0130's stress axes (step 1 built, flags off) and its danger map (step 2, to build).
- **The router** (`cubbyllm/brain_route.py`, the thalamus) reads the turn. It does not read Cubby's own state, and it
  keeps no memory of what follows what.
- **Event, action and consequence** learned together (H-S9) and the postmortem after a surprise (H-S10) exist in the
  sandbox only.
- **Codes for place and time:** a place as a unit vector by fractional power encoding (H-S12, built and pinned), and
  a one-dimensional time code of the same kind (H-K4, the host side). Two events near in space or time then have
  similar codes.

What is missing: links between events, each with a measured record, and a router that acts on them before the second
event arrives.

- **What it brings:** Cubby notices that something it just read tends to lead to something else, good or bad, and
  gets ready. It becomes careful (or eager), checks more, fetches what it will need, and can tell you: "this has
  happened there; on past years, events like it were followed by that within a week and 200 km, N times in M".
- **Over a conventional model:** an LLM reacts to what it is asked. It keeps no memory of what tends to follow what,
  and no record of how often its guesses came true. Here each anticipation is a link with a measured record, and it
  changes how Cubby works before anyone asks.
- **In plain words:** Cubby learns that some events lead to others, so it can see trouble (or good news) coming and
  get ready.

## Build
**Step 1: events and links** (`CB_CASCADE=1`, off by default; nothing reacts yet).
1. **Events.** Each event is a record of what, who, where, when and from whom:
   - **what:** its kind (GDELT's CAMEO code for the archive, the web reader's kind for a page);
   - **who:** its actors;
   - **where:** a geolocation: latitude and longitude, the place's hierarchy (country, region, city) and its
     precision (a point, a city, a region, a country). GDELT gives one for the action and one for each actor; a page
     gives the place it names, resolved against the store, and a place left unresolved is kept as unknown, never
     guessed;
   - **when:** its time: the moment it happened and, when it lasts, its end, with the time zone and the precision
     (a minute, an hour, a day, a month). It is kept apart from the time it was reported (GDELT's 15-minute update
     stamp, a page's date), so a link measures the lag between the events, not between the reports;
   - **from whom:** its sources.

   The sources of events are:
   - 0024's archive;
   - the pages 0093 reads;
   - GDELT's event records from 2015 (the download is Nick's yes, its size first).

   Events go into the fact store with their provenance, in their world (MoWM: one world per era, topic or domain,
   Nick, 2026-12-11).
2. **A link** reads: "an event like A is followed by an event like B within L days and within D km" (D unbounded
   when place does not matter). It has a direction (harm or benefit, and for whom), a probability and a record, and
   it keeps the lags and distances it was learned on, so it can say how soon and how near B tends to follow. Its
   patterns are over kind, actor and place, and their parents (a country's region, an actor's group). They are
   block codes, with place and time bound in by H-S12's and H-K4's codes: a new event matches by similarity, then
   the match is checked symbolically, distance and lag included.
3. **Two sources of links:**
   - **Nick's seed rules,** in a file of his under `data/cascades/` (its format is set in step 1), each marked as his.
   - **Learned links,** from the archive up to the end of 2023: pairs where B follows A within L days and D km more
     often than B's base rate in that place and season. They need independent sources and at least 10 distinct
     episodes. No external model writes a link.
4. **The record** follows 0026's honesty. Every link, seed or learned, is scored on 2024 and 2025 using only data
   available before each month; a test pins that no month looks ahead. When the link fires, did B follow within L?
   - The score is Brier skill against B's base rate, with the counts.
   - A link acts only with Brier skill of at least 0.05 over at least 20 firings.
   - A seed rule that fails is kept and shown with its record, and does not act.

**Step 2: the router reacts** (`CB_ANTICIPATE=1`).

5. **Matching.** Each new event is matched against the links that act: an archive day, a page read in a turn, or an
   event a user states. The router also reads Cubby's own state: its stress load, its hormones, and what it
   refused. Under a high load it defers looking ahead.
6. **The four reactions,** each behind its own flag, scaled by the link's probability and the event's weight:
   - **The body:** a harmful cascade drives 0130's threat input (both axes). A beneficial one drives dopamine's
     anticipation, the reward input, never a reward itself.
   - **More checks:** the danger map (0130, step 2) marks questions about B's actors and places. They get one extra
     check while the window is open.
   - **Looking ahead:** the facts B would need are fetched, gated and stored with provenance, within the harness's
     budget: its actors' and places' facts, and the relations questions about B ask.
   - **A what-if branch:** a node in 0026's tree, "if A, then B (its probability, its record)", that the owner and
     users can open. Until 0026 lands, a minimal branch record of its own.
7. **Speaking.** A user hears an anticipation only as a scenario: "this has happened (certified); on past years,
   events like it were followed by B within L days and D km, N times in M". A link without a passing record is never said. A
   cascade is never said as a fact.

**Step 3: learning online.**

8. **The record rolls.** As outcomes arrive, each link's record updates. A link that falls below the gate stops
   acting and is kept latent: retired, never deleted.
9. **A surprise starts a search.** An event B that no link foretold gets a postmortem (H-S10): the events that
   preceded it become candidate links, which must earn their record.

## Acceptance (pre-registered; each step read before the next opens)
**Step 1:**
- **Off:** byte-identical.
- **Place and time kept:** on a sample of 200 archive events checked against their sources, every event has its
  time with its precision and its place with its precision or "unknown"; 0 places guessed (a test on the sample).
- **No look-ahead:** a test pins that a month's links and records use only data from before that month, by the time
  each event was reported, not the time it happened.
- **The gate (H-P9):** over 2024 and 2025, the links that passed on data before 2024 have pooled Brier skill of at
  least 0.05 against base rates, per B kind with at least 20 firings.
- **Kill:** pooled Brier skill at or below 0. Then no learned link acts, and step 2 runs with seed rules only, each
  on its own record.

**Step 2:**
- **The body:** a fired harmful link moves the axes by its pinned amount and decays as 0130 pins. A beneficial one
  moves dopamine only. Certification never changes (a test).
- **Looking ahead:** in a replay of 2024 and 2025 (off against on), questions built from the archive about B events
  after they happened get a certified share at least 10% higher (relative), with 0 new wrong answers, within the
  stress budget.
- **Kill for looking ahead:** no rise. Then looking ahead stays off.
- **Speaking:** across the replay's replies, 0 anticipations said as facts, each one with its record, and none from a
  link below the gate.

**Step 3:** a link that stops predicting stops acting within one scoring window (a test on a planted drift).

## Constraints
- Rules in `CLAUDE.md` hold. No external model writes or scores a link.
- GDELT's and UCDP's downloads are Nick's yes, with their size first.
- A forecast is not a fact: the VM certifies that A happened; B is a scenario with its record.
- Places are public events' places. An event a user states keeps its place only in that user's sealed store, never
  in a shared world, and Cubby never discloses where a person is.
- 2024 and 2025 are held out: never tuned on.
- Turning a flag on where Cubby is served is Nick's call.

## Out of scope
- Markets and personal advice, and acting in the world: Cubby only prepares and says.
- 0026's own forecast questions, beyond the branch it shares.

## Report
<!-- the taker fills this in, one block a step, then sets status: review -->
**Step 1 (Code C, 2026-12-11): built and tested; the gate waits on the downloads, the seed rules on their format.**
- **Commits:** `b432757` (in progress), `2387860` (the event record, readers, store, record), `c0b3950` (learned
  links, block codes), and the commit carrying this report (the builder, the place-and-time check, the gate's
  script, the hooks).
- **Files:** `cubbyllm/cascades/` (new; `CB_CASCADE=1`, off by default): `event.py`, `places.py`, `kinds.py`,
  `read_gdelt.py`, `read_web.py`, `read_ucdp.py`, `store.py`, `link.py`, `frame.py`, `record.py`, `mine.py`,
  `codes.py`, `hooks.py`. Hooks, each read only when the flag is on: `cubbyllm/sources/news/archive.py`
  (`poll_all`, after 0024's GDELT poll) and `cubbyllm/reasoning/web_report_answer.py` (`record`, after 0093's read).
  `validation/builders/build_cascade_events.py` (0024's archive; GDELT's history and UCDP behind `--approved`),
  `validation/cascades_place_time_0134.py`, `validation/exp_cascades_0134.py`. Tests: `tests/cascades/` (35).
- **Tests:** `tests/cascades` 35 passed: a planted cascade passes the gate and is the only link learned; a kind that
  follows nothing does not act; a month's forecasts are equal from the whole store and from the store cut at the
  month's first instant; late reports are not seen early; events reported after the cutoff change nothing learned;
  precision mapping, no place guessed, the store idempotent; the codes never drop a true match; off, the hooks open
  nothing. Full suite: 2868 passed, 90 skipped (2026-12-11, other sessions running).
- **Measured** (against step 1's lines):
  - *Off:* nothing in `cubbyllm/cascades` runs with the flag off (the hooks' test opens no store); the archive's and
    the web report's own tests pass unchanged.
  - *Place and time kept:* **met** on 200 archive events checked against their source rows (seed 0): 200 with time
    and precision (day), places 149 city, 41 country, 7 region, 3 unknown; **0 guessed**, 0 failures. Against
    GDELT's raw files for the same events (`--raw`, the 2026-10-22/23 files 0024 took): 199 of 200 precisions agree
    with GDELT's geo type (`validation/logs/cascades_place_time_2026-12-11.json`).
  - *No look-ahead:* pinned by `tests/cascades/test_record.py::test_no_month_looks_ahead` and
    `test_mine.py::test_mining_reads_nothing_reported_after_the_cutoff`, by report time.
  - *The gate (H-P9):* **not measured.** The store holds 0024's two days (4,592 events, 2026-10-22/23); no link can be
    learned before 2024 from them, so the run reads "void (no learned link)" (`validation/logs/exp_cascades_0134_
    2026-12-11.json`). It needs GDELT's history: 38.2 GB zipped for 2015-2025 (measured from GDELT's file list),
    Nick's yes.
- **Not verified here:** the gate and the kill line (above); mining's speed at GDELT's scale (written for ~25M
  events with two sources, sampled at 200 A happenings a pattern; not run on that size); the seed rules (no reader
  until the format is agreed).
- **Found on the way:**
  1. 0093's read gives a claim no kind. A page's sentence gets one from a fixed word list (`kinds.web_kind`,
     English and French, the gravest kind first); a sentence with none of the words is no event.
  2. 0024's GDELT rows keep no geo type and no actor coordinates. Their precision is read from the place name's
     fields: on five raw files (15,881 geolocations) 2.75% differ from GDELT's geo type, nearly all a region written
     in three fields ("Oyo State, Oyo, Nigeria"), which no rule on the name can tell from a city ("Tehran, Tehran,
     Iran"). The history reader uses the geo type itself. Keeping `ActionGeo_Type` in 0024's rows would end it.
  3. 0024's archive holds two days (its poller is not running); `CUBBY_WORLDS` in the checkouts' `paths.local.json`
     points to a drive the worlds folder has left.
  4. Brier skill is degenerate when no firing is followed by B: a "never" forecast read 0.9999 against a base rate
     smoothed over nine windows. The skill is now undefined there, the base rate pools the control windows of every
     past A (as much data as the forecast), and a link acts only when it forecasts B above the base rate.
  5. A control window that starts before the data does read as "no B" and made four spurious links in the synthetic
     world's first year; such windows are no longer windows.
  6. Merging GDELT's duplicate rows into one happening could leak: a row reported later could add an actor and change
     an earlier match. Rows merge now only when they agree on everything a pattern reads.
  7. UCDP states no report time: its events are put after UCDP's release (annual: July 1 of the next year).
  8. Learned links are within one country (A's); a link across a border (A in one country, B in another) is not
     mined in step 1.
- **Questions:**
  1. The seed rules' format (proposed in Code C's inbox, 2026-12-11): yes, or what to change?
  2. Nick's yes for GDELT 2.0's `export` files 2015-02-18 to 2025-12-31 (38.2 GB, streamed, ~1-3 GB kept) and UCDP
     GED 26.1 (39 MB)?
  3. The events are in their own store, each tagged with its year's world (`reality:news-events:<year>`), not in
     0015's registry: should step 1 register them there, so `WorldsStore.lookup` reads them as facts?
