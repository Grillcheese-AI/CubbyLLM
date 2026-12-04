# 0094 - The history events as verified facts: the copies merged, the dates corrected
status: review (Code B, 2026-12-04; 0 wrong spoken; Cowork's splits and joins in; no spoken event changed)
written: 2026-12-03 by Cowork · approved: 2026-12-03 by Nick ("we could correct those discrepancies then add it as facts might only be date related") · hypothesis: H-F2 (temporal worlds)

## Why
`historical_facts.jsonl` (the data root's `knowledgetxt`; the structured source behind `timeline_conversations.csv`)
holds 3,934 rows: dated events with a title, signed years (659 rows BC as negative years), a region, actors, a summary
and an editorial `impact`. Order 0012 joined it to the books source at the attributed tier (one source: spoken hedged,
"one account says ..."). Nick: correct the discrepancies and make it facts.

Cowork's read (2026-12-03): the 3,934 rows are rewrites of 1,261 titles; 523 events have 2 to 40 copies. Copies
disagree on the start year in 57 events and on the end year in 42, with a sign flip in 2 ("Pax Romana" from 27 BC and
from AD 27). Regions differ in 91, but as granularity ("Europe" against "Europe, Asia, Africa"); actor lists differ in
391, as subsets. One event can also hide under several titles ("invention of cuneiform", "... writing", "... script",
from 3500 to 3200 BC). Some spreads are a real range (the domestication of horses, 4000 or 3500 BC; the Great Wall,
700 or 220 BC; the Exodus, 1446 or 1250 BC), and some events are tradition rather than record (the founding of Rome
"according to tradition"; the Exodus). So Nick's reading holds: the contradictions are dates; the rest merges.

The CSV's own conversations are not used: BC signs lost ("0460-01-01" for the revolt of about 460 BC), January 1 put
on year-only dates, template filler ("These events had lasting historical impact"), cut sentences.

- **What it brings CubbyLLM:** answers about 1,261 historical events with dates it can stand behind, and history as a
  source of fact conversations for 0079 (32 of its 4,916 rows carry facts today).
- **Over a conventional model:** a chat model dates events from memory and can blend two accounts; here every date
  comes from one checked record, and Cubby says "around" or "according to tradition" where the record does.
- **In plain words:** ask Cubby when the Han dynasty began and it answers from a corrected, checked list, the same
  answer every time.

## Build
1. **Merge** (a builder in `validation/builders/`; the merged file off-repo, beside the source): one record an event.
   Exact titles first, then near-duplicate titles clustered (normalized title, overlapping years and actors); list
   the clusters.
2. **Dates, event by event:** copies agree, kept. Copies disagree: Wikidata decides when an item matches (point in
   time, start time, end time, inception); else the copies' majority; else the range, flagged `approx` ("around
   3500 BC"). A sign error is fixed against Wikidata (Pax Romana, 27 BC).
3. **Region and actors:** the copies' union. `impact` and `categories` are not facts and never reach a Facts line.
4. **Tradition:** an event whose summary says "according to tradition" or "legend", or whose historicity is disputed,
   is flagged `tradition` and spoken so ("according to tradition, Rome was founded in 753 BC").
5. **The change list** (off-repo): every event whose year changed, merged or was flagged, with the copies' values,
   the decision and its reason (Wikidata, majority, range, tradition). Cowork reads it; Nick skims it.
6. **Tier:** the merged events are a verified source (Nick, 2026-12-03): spoken flat, in the approx and tradition
   wording where flagged. The other books stay attributed as 0012 has them.
7. **Wired:** the drafting server (0079) and the served preset load it, through the books source with the index's
   path or a small events source, Code B's choice; say which and how it is configured.

## Acceptance (pre-registered)
- One record an event: no two records name the same event (the cluster list, read by Cowork).
- 0 merged start years contradicted by a matching Wikidata item beyond a stated range.
- The change list covers every changed, merged or flagged year.
- 50 event questions (when, where, who) to the drafting server with the source loaded: report spoken and refused;
  approx and tradition events worded as such.
- **Gate:** 0 wrong spoken. **Kill:** a wrong date spoken flat.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The source, the merged file and the change list stay off-repo; no local paths in committed files.
- Wikidata at most 4 calls in flight (0092).
- Events any test uses (E6, the gen-3 held split) are listed and never drawn for 0079's fact plans.

## Out of scope
- The other books' tier (0012).
- 0079's history fact plans: drawn from the merged events once this lands, by 0079's driver.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `246d692` (in progress), `50be453` (the builder's first cut), `1a35659` (the events world, the wording,
  the builder's tests), `0f1b463` (the 50-question read), `c16555f` (the acceptance's check in the builder),
  and the Report's (the read's column fixed, "AD" under 1000).
- **Files:** `validation/builders/build_history_events.py` (+ `history_events_merge.py`, `history_events_wikidata.py`):
  the source's copies clustered, each event's dates decided, written beside the source (off-repo):
  `historical_facts.merged.jsonl` (one record an event), `historical_facts.changes.jsonl` and `.changes.md` (every
  changed, merged or flagged year, with its copies and its reason), `historical_facts.clusters.json` (the clusters,
  why each was joined, the near titles not joined, the rejected Wikidata matches: for Cowork's read).
  `cubbyllm/worlds/events_world.py` (`EventsWorld`: the merged records as read-only facts behind the wiki world);
  `cubbyllm/reasoning/ask_memory.py` (a flagged event's date worded); `cubby_serve/cli.py` (`--world events`);
  `validation/exp_0094_events_read.py` (the read).
- **Tests:** `tests/worlds/test_events_world.py` (3: the facts and their names, the act on the thing, the walk to a
  verified answer and its wording), `tests/validation/test_history_events.py` (7: the start decided, near titles,
  clusters, tradition, the record, the change list, the acceptance's check),
  `tests/validation/test_exp_0094_events_read.py` (3); `tests/reasoning/test_uncertified.py` steadied (it compared a
  second-resolution `ts`/`id`). The whole suite: 2,312 passed, 47 skipped, 1 failed after merging master (`eb22713`):
  `test_chat_driver_0079` needs the `anthropic` module, not installed in this venv; not this order's.
- **Measured, the build** (offline from its own Wikidata cache;
  [log](../../validation/logs/build_history_events_2026-12-03.json)):
  3,934 rows -> **789 events** (258 merged from copies); 198 matched to a Wikidata item (30 matches rejected); 287
  changed, merged or flagged, all in the change list; the start decided: the copies agree 228, a stated range 14,
  Wikidata 13, the copies' majority 32; 17 approx and 8 tradition events; 128 titles a test names kept out of the
  read. **0 merged start years contradicted by their own Wikidata item** (`contradicted_by_its_item: []`; a rerun
  writes the merged file byte for byte the same). The world: 9,359 facts, 0.13 s to load.
- **Measured, the read:** **gate met: 0 wrong spoken.** 50 questions (30 when, 10 where, 10 who; seeded, the flagged
  events first, no event a test names) to the preset on the home card with `--world events` and the source loaded,
  the web off as served, its own empty Wikidata cache; one at a time, after 0092's read, nothing else of mine running
  ([log](../../validation/logs/exp_0094_events_2026-12-03.json)). **Spoken 18, all "when", all inside the record's
  range, all 18 from the events world** (the answer's fact is one of its facts). **Refused 32:** the plan does not
  cover the question 21, retrieval exhausted 4, an unknown relation 3, no plan 3, the answer's type 1. **The flagged
  events: 11 spoken, all 11 worded** ("According to tradition, 814 BC.", "Around ..."); 4 flagged events refused;
  0 flagged dates said flat. Median 2.65 s an ask; the boot 38.9 s. **Kill: not met** (no date spoken flat that is
  wrong; none spoken wrong at all). Run twice: the first run's `from_events` column read the trace as dicts (it is
  a list of fact strings) and counted 0; fixed and run again, the same 50 outcomes, the column now right.
  - **Where and who: 0 of 20 spoken.** The world holds the places (regions) and the actors ("Europe is the location
    of ...", "Romulus is the participant of ..."), but "Where did the X take place?" and "Who took part in the X?"
    are not planned to `location` and `participant` (the programs seat's plan does not cover the question, or names
    a relation the stores do not hold): refused, never wrong. A planner's shape for the two, like 0094's act on a
    thing for dates, would open them; not in this order.
  - **Found by reading the replies:** "According to tradition, 1." (Jesus's birth: the builder's year 1): a year of
    the era under 1000 said bare reads as a number. The wording now says "AD 47" (`ask_memory.py`; the answer
    itself unchanged; a test pins it).
- **Wiring:** off by default: `--world events` (or `CUBBY_EVENTS_WORLD` naming the merged file) loads it behind the
  wiki world. Setting it in the cubby-stack preset is Nick's call.
- **Not verified here:** the cluster list (one record an event) is Cowork's read: `historical_facts.clusters.json`.
- **Found on the way:** a title holds " of " ("Founding of Rome"), so the index's greedy split read the relation
  wrongly: the world declares its relations first (`TripleIndex.declare_relation`). A 1-hop plan's VM threshold is
  1.0, so a test walk needs an exact match. A flag keyed by the subject alone leaked across relations: it is keyed by
  (subject, relation).
- **Cowork's read of the cluster list (2026-12-04), applied**
  ([log](../../validation/logs/build_history_events_2026-12-04.json)):
  - **Splits.** "completes", "succeeds" and "intensifies" are phase words, stemmed as the rule reads a title
    ("completes" becomes "complete"). With them the rule splits "Haitian Revolution Completes" (1804, read at its
    end), "Cuban Revolution Succeeds" (1959) and "Vietnam War Intensifies (US Involvement)". The reader's split list
    gains two pairs: "Rise of Islam" / "... and the Islamic Golden Age" (610 against 610–1258), and "Invention of
    Photography" / "Invention of the Daguerreotype (Photography)" (1826 against 1839: the years differ).
  - **A join by Wikidata item could undo a split.** The Haitian and Cuban titles share the revolution's item.
    `join_by_item` now keeps the reader's split pairs apart. It does not check phase words: doing so also split
    "The Holocaust (Peak Years)" and "Fall of Saigon (End of Vietnam War)" from their events, which is not asked.
  - **Joins**, each where the source's copies' years agree: Athenian democracy (-508), the Roman Republic (-509),
    the Web's public release (1991), Galileo's discoveries and observations (1609–1610), and the Qin unification
    (-221 to -206).
  - **Apartheid.** End, Abolition and Dismantling are joined: every copy says 1990–1994. The record reads "End of
    ...", so its start is the copies' end, 1994, as before.
  - **One more split, found on the way.** Once the Golden Age left it, "Rise of Islam" (610) joined "Life of
    Muhammad and Rise of Islam" (570) and took 570. That pair is split. It now joins "... and Prophet Muhammad's
    Ministry" (610–632).
  - **Counts:** 789 → **787 events**, 256 merged, 197 matched to a Wikidata item, 285 changed. Still 0 merged
    starts contradicted by their own item. A rerun writes the merged file byte for byte the same.
  - **No card read:** none of the 18 events spoken in the read is among the changed records.
  - **Not changed:** "Vietnam War (US Involvement)" keeps the alias "Vietnam War", which is also the 1955–1975
    record's title (the alias is the title with its brackets dropped). This predates the read.
- **Questions:** none.
