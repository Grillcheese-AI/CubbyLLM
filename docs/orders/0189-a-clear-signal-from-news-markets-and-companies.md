# 0189 — A clear signal: news, markets and companies' actions, read together
status: approved (Cowork, 2026-12-30 22:06, on Nick's direction that day; two assumptions below are his to confirm); taker: Code C, after 0025's step B; next: item 0, the inventory, with nothing fetched in bulk
written: 2026-12-30 by Cowork · follows: 0025 (the world watch, step B), 0024 (the archive), 0020 (the change-point toolkit) · hypothesis: H-K12 (proposed: the world's state from event streams)

## Why
Nick (2026-12-30): "we also need to find patterns in news / markets / top companies actions, to have a clear
signal". And, the same evening: with no place set, Cubby shows the world by risk level.
- **One purpose: risk rising in a place.** A country or a region, read daily.
- **Three streams, one form.** 0025's step B gives the first: tension in the news between countries, against each
  pair's own normal. This order adds markets and companies' actions, in the same form: a daily number for a place or
  a theme, against its own rolling baseline, with the evidence kept.
- **The danger of this work is the false pattern.** With many series and many lags, something always seems to come
  before something. So every candidate is written down before the history is read, and each is scored on years held
  back.
- **What it brings:** "risk is rising here" as a measured change, with what moved, since when, and how often the
  same change was followed by an event on past years, and how often by nothing.
- **Advantage over conventional models:** a chat model gives an impression of the news. Here the reading has its
  evidence, its hit rate and its false alarms beside it, and it is silent where it has no record.
- **In plain words:** Cubby notices when the news, the markets and the companies that move first all start to say
  the same thing about a place.

## Build (Code C)
0. **The inventory first, with nothing fetched in bulk.** Put to Cowork:
   - for markets and for companies' actions, the open sources that answer today, each one's history back to 2015,
     its format, and its terms of use, read and recorded. A source whose terms forbid this use is left out and listed
     for Nick;
   - what 0024's archive and GDELT already hold about companies and their actions;
   - which history we may keep carries headlines back to 2015, for the words that look ahead: the New York Times
     data Nick already has, GDELT's own files, others. Each one's size, its terms, and how many outlets it covers;
     - **Known since 2026-12-31 about the New York Times' data** (press reports read by Cowork, not the Times' own
       page): its terms are reported to forbid using its content, metadata included, to develop software or
       train an AI system without its permission, and its developer APIs close to existing keys from
       2027-01-04. So nothing of this order may count on that key after that date. Nick's word of that night
       puts the files he has into the 1B's mix (0144); it is not a word about this order's use of them. Item
       0 says what this order would use them for, and that waits for Nick.
   - the candidate signals, as a list: what is measured, for which place or theme, and why it could move before an
     event. No history is read to write this list;
   - the size of each download. Up to 10 GB with a note; more is Cowork's go; anything paid is Nick's;
   - for Brave's APIs: which endpoints the plan gives, each one's rate limit, and what the plan's terms say about
     keeping results and about showing them to people. What only Nick's dashboard shows is asked of Nick.
1. **Markets, daily:** broad indices, energy and metals, currencies and a measure of volatility, each mapped to the
   places it concerns. A number a day, against its own baseline.
2. **Companies' actions, in the sectors that move first:** airlines, shipping, insurers, energy and defence. What
   counts is an action with a date and a place: a route or an operation suspended, staff withdrawn, a force majeure
   declared, cover repriced or refused, a filing that says so. Each kept with its source and its date. A report
   about a company is a reported claim, as in 0025.
   - **Words that look ahead** (Nick, 2026-12-30 22:23: "we need to check for words like: possibility of, in prevention
     of, whats next for... so we can be preventive"). In the headlines and descriptions about a place, the share
     that speak of what may come, by class, each day, against the place's own normal:
     - possibility: "possibility of", "risk of", "threat of", "fears of", "could", "on the brink of", "looms";
       « possibilité de », « risque de », « menace de », « craintes de », « pourrait », « au bord de »;
     - precaution: "as a precaution", "precautionary", "in prevention of", "to prevent", "contingency plan";
       « par précaution », « à titre préventif », « en prévention de », « pour prévenir », « plan d'urgence »;
     - preparation: "braces for", "prepares for", "on high alert", "on standby", "evacuation";
       « se prépare à », « en état d'alerte », « en alerte maximale », « évacuation »;
     - warning: "warns", "warning of", "threatens to", "ultimatum", "deadline";
       « met en garde », « avertit », « menace de », « ultimatum », « date butoir »;
     - what next: "what's next for", "what comes next", "what happens next", "what to expect";
       « quelle suite pour », « et maintenant », « que va-t-il se passer », « à quoi s'attendre ».
     - The lists are closed. Code C may propose more in item 0; none is added after the candidates are frozen.
     - Each class is its own candidate, with its own record. These words are common on any day, so only a rise
       against the place's baseline counts; and "what next" may well follow an event more than it comes before
       one. The test says which.
     - From a Brave result only the count by class is taken. The words themselves are not kept.
   - **Brave's search APIs, for two uses.** A live reading by place and by language (the news search's country,
     language and last-day filters; the web search where the news index is thin). And dated lookups to find a
     company's action and date it. Nothing Brave returns is kept. What was seen goes into the ledger below as our own
     minimal record, and counts only once it is found again in a source we may keep.
   - **It is never the held-back history.** A search of a past range returns what the index holds today, not what
     was known then. The tests on 2015 to 2025 run on GDELT and on the archive, never on a search made now.
   - `page_age` is the page's own date and can be a later change: it is checked against the text before it dates
     anything. A result that carries `robots_decision`, or comes back blank, is left out and counted. A query
     gives 500 results at most.
   - **The event ledger: one minimal record an event, the same for the three streams.** Our own fields only:
     - `event_id` (ours), `seen_at`, and `event_date` (when it happened, as read);
     - `event_type`, from a closed list written in item 0 (a route suspended, staff withdrawn, a force majeure, cover
       refused, a tension shift, a market shift, and 0026's kinds of event);
     - `place` (a country or region code), and `actor_id` where there is one (a company's or a body's Wikidata id);
     - `precursor_ids`: the ledger's earlier events this one follows, by a rule frozen with the candidates (the same
       place or actor, inside the candidate's window). A link is a hypothesis to count, never evidence by itself;
     - `via` (the archive, GDELT, a filing, a market series, or `brave-live`), `n_seen` (how many items said it) and
       their languages as counts;
     - `confirmed_by`: empty until the event is found in a source we may keep, then that source and its date.
   - **The flow, in Nick's words (22:21): Brave for the quick live search, then the cross-reference with GDELT.** Brave
     says fast that something happened. The match in GDELT or in the archive is what we keep: GDELT's coded event
     and its link to the publisher's page, and the archive's headline where a feed carried it. The article's text
     stays at the publisher: no page is fetched (0024's rule).
     - The match is by a rule frozen with the candidates: the same place, the same actor or type, inside a window.
     - Reported: how many Brave sightings were confirmed, how many never were, and the time from `seen_at` to the
       confirmation. That time is what Brave's speed is worth.
   - **A record seen only through Brave has `confirmed_by` empty.** It is kept, it can be looked at, and it enters
     no test and no reading until it is confirmed. The ledger is the event log 0026's tree forks from.
3. **Change points** with 0020's toolkit, as in 0025: a shift is reported only when the change, its size and its
   persistence all pass.
4. **The patterns, tested:** for each candidate, on 2015 to 2025, how often a shift was followed by an event of the
   kind it names within the window it names, and how often by nothing. Events are those of 0026's questions
   (organized violence over UCDP's threshold, a red or orange disaster alert, a tension shift), not chosen after.
5. **One reading, only if it earns it:** a combined signal by place is kept only if, on the years held back, it
   beats each stream alone. If it doesn't, the streams are shown apart and the order says so.

## From Gemini's outline (Nick, 2026-12-30 22:26: "it suggested an llm but we will use cubby instead")
Nick pasted an outline: GDELT to spot what is unusual, Brave for context, a language model to reason from
precursors to consequences, forecasts scored afterwards. No figure of it enters this order. Each point taken is
checked against its source in item 0 before it enters the code (GDELT's codebook for the event codes).
- **Taken:**
  - **Counts by distinct publisher, never by raw mentions.** One wire story carried by 200 sites is one report.
    This also corrects 0025's step B, which weighted by mentions.
  - **`kind` on every ledger record: an action or a statement.** A deployment, a closure or a filing is an action;
    a threat or a rumour is a statement. The share of each is a candidate of its own.
  - **A pattern has layers.** Its precursors are structural, accelerant or trigger; what follows is first, second
    or third order. These are fields of a candidate pattern.
  - **The precursor completion ratio:** for a frozen pattern, the precursors seen over the precursors it needs. The
    missing ones are its tripwires: each becomes a watch on GDELT and the archive, and a live Brave search.
  - **What argues against** is listed with every reading: the signals of easing seen in the same window.
  - **A forecast is a dated yes-or-no claim, scored by its Brier score once the date passes.** That is 0026's.
- **Not taken:**
  - **A language model as the reasoner.** Here no model writes a pattern. (Whether Cubby's own model may read a
    snippet into a checked fact for the ledger is 0190's question, not a pattern.) Patterns are counted on the build years,
    kept if they hold on the choosing years, frozen, and tested once on the held years. So an event with no counted
    pattern behind it gets no reading: it is listed as "no analogue", for a person to look at.
  - **Brave for the past.** No backtest runs on a search made now, and no Brave address is evidence (above).
  - **BigQuery.** It is billed by use, which is Nick's. The 15-minute files and the history on disk do the same work.
  - **Brave's Goggles to push some sources up and others down.** Ranking sources is Nick's (0043).
  - **A risk level from probability times severity times urgency.** No level of Cubby's own before it has a record.
- **What Cubby gains by not using a language model here:** a model trained on the web already knows how past crises
  ended, so its test on the past proves little. A count has no memory of the outcome. Its record on the held years
  is a real one.

## Acceptance (pre-registered)
- **The split is fixed now:** 2015 to 2021 to build on, 2022 to 2023 to choose on, 2024 to 2025 held back and read
  once. The candidates and their windows are frozen, with a hash, before any history is read.
- **Kill: a candidate added, dropped or re-windowed after the held years are read.** Counted and listed if it
  happens on the choosing years.
- **Each candidate is reported with** its hits, its misses and its false alarms on the held years, and the base
  rate of the event it names. A candidate no better than the base rate is listed as such.
- **The combined reading** is kept only if it beats each stream alone on the held years, by a margin written
  before they are read.
- **Nothing is spoken** from this order: no reply, no level, no message. What is shown to people is 0188's and
  0026's, and only with the record beside it.
- Off = unchanged; the suites pass.

## Constraints
- The rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- **Open data, plus Brave's search APIs under Nick's own plan** (Nick, 2026-12-30: he has had its highest plan since
  2025, it allows AI use, and "all of brave apis are allowed"). No new spending: anything else paid is Nick's. Each
  source within its terms.
- **Brave's search results are allowed; an answer written by Brave's own model is not used.** This order takes no
  external model's text into a signal or a reply (the rule above, and Nick's standing one). If Nick wants those
  endpoints used, he says so.
- **Brave is used live. Its results are never kept; our own minimal record of what was seen is** (Nick, 2026-12-30:
  "no need if we do not store", then at 22:21: "we should keep minimal info tho so we can use them eventually like:
  date, event type, precursors_ids if any"). His plan gives the right to use results in an AI app; its card shows
  the right to store data with a cross. So no title, address, publisher, picture or text a Brave call returns is
  written to disk. What is kept is the ledger's record below, which holds none of them. If the terms Code C reads
  in item 0 forbid even that, it stops and tells Cowork.
- **Brave costs money by the request:** 5.00 USD per 1,000, postpaid, on Nick's plan (his dashboard, 2026-12-30).
- **Brave's key is Nick's.** He puts it where the reader finds it at run time, in an environment variable. It is
  never printed, logged, committed or written in a note, and a request's log keeps no header.
- **A hard cap on Brave requests a day, in the code. The number is Nick's.** Until he gives one it is 100 a day,
  0.50 USD a day at most. At the cap the reader stops and says so.
- **The sectors above** are Cowork's assumption too, for Nick to confirm.
- No external model. A signal is a measure of reporting and of prices, not of the world.
- **This is a reading of risk to people in a place. It is not advice to buy or sell anything,** and nothing built
  here says so.
- ACLED is not used (0025). A company is named in the audit view with the source of the claim, never in a reply.

## Out of scope
- Forecasts as probabilities, and the branching tree: 0026.
- Anything shown to people: 0188.
- A reading of economic shocks for businesses: its own order, if Nick asks for it.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
