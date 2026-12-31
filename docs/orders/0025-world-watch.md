# 0025 — World watch: official warnings, tension signals and their change points
status: in progress (Code C, 2026-12-31 03:47: item 0, with no change anywhere); approved (Nick, 2026-10-22: "yes"); taker: Code C, right after 0185 (Nick, 2026-12-30: the world watch right after the collector); next: item 0 of the 2026-12-30 amendment, with no change anywhere
written: 2026-10-22 by Cowork · approved: 2026-10-22 by Nick ("yes") · hypothesis: H-K12 (proposed: the world's state from event streams),
with H-F2 (temporal worlds) · **after 0024 (the archive) and 0020 (the change-point toolkit)**

## Why
Nick (2026-10-22): analyse tensions, disaster warnings and patterns in the news, to predict the state of the world
from current and past events, and to see what follows if one branch or one choice becomes reality. That is two
orders. This one builds what is measured: the warnings officials publish, and signals of tension with the dates
they change. Order 0026 builds forecasts and the branching tree on top of it.

Checked from Nick's machine the same day: GDACS (the UN / EU global disaster alerts) answers with 283 current
alerts; USGS's earthquake feeds answer (21 quakes of magnitude 4.5+ in the past day); Environment Canada's alert
datamart answers at `dd.weather.gc.ca/today/alerts/cap/` (its older paths are gone); WHO's news feed answers (109
items). GDELT's 15-minute event files (order 0024) carry, for every event, a CAMEO code, a quad class (verbal or
material, cooperation or conflict), a Goldstein score (-10 to +10, conflict to cooperation) and a tone.

- **What it brings:** Cubby relays the official warnings that concern a place, and says where tension between two
  countries is rising, since when and how sharply, against each pair's own normal.
- **Advantage over conventional models:** a chat model knows of a disaster only if it was in its training data or
  a search finds it. Here warnings come from the agencies that issue them, and "tension is rising" is a measured
  change against a baseline, with its date and its evidence in the audit view.
- **In plain words:** Cubby tells you about official warnings where you care, and notices when relations between
  countries start to sour, before it is a headline.

## Build
- **Warnings** (`standin/warnings_source.py`): GDACS (alerts with their green / orange / red level, the hazard, the
  area), USGS (quakes, GeoJSON), Environment Canada (CAP alerts by region; Lévis first), WHO (news; outbreak notices
  if a feed exists). Each kept as an official statement with its issuer, level, area, time and expiry. Cubby
  relays them dated and attributed in its own words ("an official alert for ... is in effect until ..."), never as
  its own prediction, and never in place of the agency's: the reply points to the official channel.
- **Signals** (`validation/world_signals.py`, then a world): from GDELT's events, per country and per country pair
  and day, the event count by quad class, the mention-weighted mean Goldstein score and the tone; each against its
  own rolling 90-day baseline (a z-score). Daily, stored with the evidence (event ids).
- **Change points:** order 0020's toolkit (CUSUM, BOCPD, PELT) on the signals. A **tension shift** is reported only
  when the change probability, the effect size and the persistence all pass, as in 0020, so one bad day is not a
  shift. It is said as "measured", dated, and the audit view shows the events.
- **Ground truth for later:** UCDP's georeferenced event data (organized violence, monthly candidate releases) through
  its API: a token is needed, requested by email by Nick (`x-ucdp-access-token`, 5,000 requests a day).

## Acceptance (pre-registered)
- **Warnings:** 7 days of polling: per source, alerts kept, 0 duplicates; 20 questions ("any warning for Lévis?",
  "what alerts are out for <country>?"): **0 wrong spoken**, every answer dated and attributed to its issuer, and an
  expired alert never said as current.
- **Signals:** one year of GDELT history (2025) built offline; the signals reproduce known shifts: on 10 dated events
  chosen beforehand by Cowork and Nick from 2025 (an outbreak of fighting, a ceasefire, a diplomatic break), a tension
  shift is detected within 7 days of the date on >= 7. On 10 quiet country pairs chosen the same way, false shifts
  are counted and reported.
- **Replies:** no tension shift said without its date, its measure and "measured from news reports"; 0 named outlets.
- Off = unchanged; full `pytest tests` and `pytest standin/tests`.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- No external model. A machine-coded event is a reported claim; a signal is a measure of reporting, not of the world.
- **ACLED is not used:** its terms forbid substitute or competing products, and need a corporate licence. ReliefWeb's
  API now refuses requests without an approved app name (HTTP 403): only if Nick asks for access.

## Out of scope
- Forecasts, scenarios, the branching tree: order 0026.
- Warnings issued by Cubby itself.

## Cowork's amendment (2026-12-30 22:02, on Nick's words that day)
Nick: the world watch goes right after the collector; the GDELT history may go on G:; and "the family watch should be
a free option for everyone powered by cubby". This order builds the engine for it. The public feature is 0188.
- **Item 0 first, with no change anywhere.** Put to Cowork:
  - which of the sources answer today (the checks above are from 2026-10-22), and each one's format;
  - each source's terms of use, read and recorded: may its alerts be relayed, with its name, in a free feature open
    to everyone? A source whose terms forbid it is left out and listed for Nick;
  - Brave's search APIs are allowed, on Nick's words of 2026-12-30 (his own plan). Their use is 0189's; nothing of
    step A depends on them;
  - where the code goes in today's layout (0024's is under `cubbyllm/sources/news/`); the `standin/` paths above are
    from October;
  - the mechanism for the watch list below.
- **Two steps, in this order.** Step A is the warnings. Step B is the signals and their change points. Each keeps
  its acceptance lines above. Step A is read and ruled before step B starts.
- **Added to the warnings: official travel advice.** The Government of Canada's travel advice and advisories first.
  Other governments' (the United States, the United Kingdom, France) only where item 0 finds terms that allow it.
  Each is kept as an official statement: the issuer, the level, the country or region, the date it was issued or
  changed.
- **The watch list, for 0188.** Given a list of places, the warnings and the travel advice that concern them, and
  what changed since a given time: issued, raised, lowered, ended. Fixed sentences filled from the alert's own
  fields, in English and in French, each with its issuer, its dates and the official channel. No model writes them.
  An alert past its expiry is never given as current.
  - Added to the acceptance of step A: on 7 days of polling, for 20 places chosen by Cowork before the polling
    starts, every change the sources published for those places is in the watch list's changes, none is there that
    a source didn't publish, and none is given after its expiry. Counted against the sources' own records.
- **GDELT's 2015 to 2025 history (38.2 GB): on G:, on Nick's yes (2026-12-30).** In a folder of its own; nothing
  else on G: is read, written or moved. Cowork's go for the download (open data, under 50 GB, G: has over three
  times the size free). It starts once the collector runs again (0185), with an inbox note, and never while a held
  read is on the card.
- **The sets are Cowork's,** as from 0180 on: the 20 questions and the 20 places are written from one brief and
  split by a salt. The 10 dated events and the 10 quiet pairs of step B are chosen by Cowork and Nick before the 2025
  signals are built.
- **Step B counts by distinct publisher,** not by mentions (corrected 2026-12-30 with 0189): one wire story carried
  by many sites is one report. The Goldstein mean is taken over distinct publishers; the mention-weighted one is
  reported beside it, with no line.
- **After step B: 0189,** which adds markets and companies' actions to the news signals and tests the three together
  as one reading of risk by region.
- **Nothing here is public.** Every flag stays off for users. What is shown to people, and when, is 0188's and
  Nick's.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
