# 0095 - A B2 grammar and vocabulary test for the base and the talk seat, scored with no generation
status: in progress (Code B, 2026-12-03; the parser while the card is busy; the read waits for the card)
written: 2026-12-03 by Cowork · approved: 2026-12-03 by Nick ("yes") · hypothesis: H-E5 (the 450M base), H-E6 (the talk seat)

## Why
Nick asked what a textbook in the raw texts' language folder could give: *Destination B2: Grammar & Vocabulary with
Answer Key* (Mann and Taylore-Knowles, Macmillan). Cowork's read (2026-12-03): 28 units (14 grammar, 14 vocabulary),
14 reviews, 2 progress tests; 336 exercises with about 2,345 numbered items, every one keyed at the back. About 490
are four-option multiple choice, about 360 are "circle the correct word" (two or three options), about 100 are
gap-fills from a word box. The sections and the key parse line by line (a feasibility parse joined the items it
tried; the multiple-choice keys sit on one line an exercise, "1. B, 2. C, ...").

Today the seats' English is judged by reading samples. This gives a number per grammar area.

- **What it brings CubbyLLM:** a map of what the 450M knows of English, area by area (tenses, articles, conditionals,
  modals, the passive, reported speech, relative clauses; phrasal verbs, collocations, word patterns, word formation),
  and one score to read again after every adapter and every trunk change.
- **Over a conventional model:** fluency is usually judged by a reader or by another model; here it is scored against
  an answer key, with no model judging and nothing generated.
- **In plain words:** Cubby sits a B2 English exam, and we see which chapters it fails.

## Build
1. **The parser** (`validation/builders/`, the parsed test off-repo beside the source): section, exercise letter,
   task line, item number, the carrier sentence with its gap, the options, the key. Ligatures and spacing
   normalized. An item whose gap marker the conversion lost ("Ian a shower at the moment", Unit 1 E 1) is dropped,
   never guessed; report how many. Three scoreable kinds:
   - four options (A to D);
   - "circle the correct word" (the options written in the sentence, split at the slash);
   - a gap-fill whose exercise gives a word box (the box is the option set).
   Everything else (rewrites, matching, open gaps) is listed as not scored.
2. **The scorer** (`validation/`, reading the 450M through grilly2): for each option, the log-probability of the whole
   sentence with the option in the gap; the item is right when the keyed option scores highest. Primary: the summed
   log-probability of the full sentence. Secondary, reported beside it: the same per token. Say how the
   log-probability is read (grilly2's forward pass, or the logits hook under forced decoding).
3. **Arms:** `base450m_cont` alone; the base with the served talk adapter; and, if one local open model can be scored
   the same way (the LFM 2.6B), that as a reference row.
4. **The public twin:** BLiMP (CC BY 4.0, a small download: say its size before fetching), scored the same way, so a
   number can be published without the book's items.
5. **Was it trained on?** Before the read: look for the file (name and hash) in the manifests of the base's
   pretraining mixes and say what they show. The book prints its sentences with gaps and the answers apart, so a
   filled sentence is never in it; say so, and report the book's items and BLiMP side by side either way.
6. **Kept a test:** the exercises and the key are added to the corpus builders' exclusions, so no later trunk or
   adapter trains on them.

## Acceptance (pre-registered)
- The parser's counts: sections, exercises, items; scoreable items by kind; items dropped for a lost gap; a sample of
  30 parsed items checked by hand against the source (Cowork reads them).
- **The read, once:** accuracy by unit and by kind, with n and chance (25%, 50% or 33%, one in the box's size), and a
  bootstrap interval on the overall score, for each arm.
- **Flags (a measurement, not a pass):** an area is called weak below 60% on four-option items or below 75% on
  two-option items. The weak areas are listed for the next trunk or data order.
- **The regression line**, set from this read: an adapter's overall score may not fall below the base's by more than
  the interval's half-width.
- **Kill:** none; a parse that cannot be checked (the hand sample under 28 of 30 right) stops the order before the
  read.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where it touches served code: it does not; < 300 lines a file; `__wiring__`;
  tests pin the claim).
- The book is on the rights tracker as to buy: its items, the parsed test and the per-item results stay off-repo and
  out of every corpus; the repo gets counts and scores only. No local paths in committed files.
- Evaluation only: no item is ever a training row or a prompt example.
- The GPU is shared with the brain and the drafting server: run the read when neither is drafting.

## Out of scope
- The book's usage tables (word patterns, collocations, phrasal verbs, word families, irregular verbs, US and UK
  forms) as a check on Cubby's replies: a possibility noted by Cowork, to be re-derived from open sources if wanted.
- The explanations and the glossary as training text.
- French: a twin from an open French source, if this map proves useful.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
