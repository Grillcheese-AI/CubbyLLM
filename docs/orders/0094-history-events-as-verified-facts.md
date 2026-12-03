# 0094 - The history events as verified facts: the copies merged, the dates corrected
status: in progress (Code B, 2026-12-03; paused for 0092 on Cowork's note of 2026-12-03)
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
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
