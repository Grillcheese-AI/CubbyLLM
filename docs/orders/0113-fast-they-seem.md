# 0113 — A fast "They seem:" read: 0112's readout in place of the trunk's generated emotion read
status: approved (Nick: "yes" to the tone line's step; the build starts on Nick's word; Cowork builds unless Nick names a Code session)
written: 2026-12-09 by Cowork · approved: 2026-12-09 by Nick ("yes" after 0112's read: a tone line for the talk seat) · taker: Cowork (as 0111 and 0112) · hypothesis: H-S15 (its use)

## Why
0112 asked for a `Tone:` line. Reading the talk code first changed the plan: **the line already exists.** Under
`CB_TALK_FORMAT=2` and `CB_TALK_MOOD=1` the talk context carries `They seem: <GoEmotions labels>` (0079), the rows the
talk seat was trained on carry it, and the server fills it with `perception.ModelAppraiser`: the trunk is asked "What
emotion does this message express?" and generates up to 24 tokens a turn. The same read's petal lifts the hormones'
drives (`ModelAppraiser.signals`), so it also moves Cubby's mood. A new `Tone:` line would be one the seat never saw
in training; a faster, measured read for `They seem:` is a line it already knows.

So this order puts 0112's readout behind the appraiser's interface: the same labels, the same petals, in milliseconds
instead of a generation, and measured against the trunk's own read on the same held comments.

- **What it brings:** Cubby hears how a message sounds in about 5 ms instead of a generation of up to 24 tokens on the
  trunk, with an accuracy measured on held examples, and its mood and the `They seem:` line follow that read.
- **Over a conventional model:** a chat model's read of the user's emotion is hidden in its weights and changes with
  every prompt. Here it is a small, separate reader with a known accuracy, its output a plain label on the record,
  and the reply model is told it as a reading ("they seem"), never as a fact.
- **In plain words:** Cubby notices whether you sound annoyed or happy almost instantly, and you can check how often
  it gets that right.

## Build
1. **The reader:** 0112's logistic regression over the word codes and the ear's codes side by side, trained on
   GoEmotions' train split with its 28 fine labels (the ones `affect.mood.LABEL_PETAL` keys), saved with its codes'
   versions (the word table's hash, the ear's dimension) under `$CUBBY_MODELS/tone_0113/`. Up to two labels a turn:
   the first, and the second only if its probability is at least half the first's; `neutral` alone when it leads.
2. **`affect/tone_read.py`:** `FastAppraiser` with `ModelAppraiser`'s interface (`read(text, lang) -> {label, petal}`,
   `signals(text, seen, lang)`, `last`), the petal from `LABEL_PETAL`, the drives as `ModelAppraiser.signals` lifts them.
   The scores on the card through `ops/grilly_readout.py` when the server runs grilly2, numpy otherwise (the same
   weights; a test pins them equal).
3. **The switch:** `CB_TONE_READ=1` makes the server's appraiser the fast one for English turns; French turns keep the
   trunk's read (no human-labelled French emotion set is local). Off: the server as today, bit for bit.
4. **The care path keeps its own read:** `speech/care.py` reads the appraiser's petal for high distress (0080, Nick's
   call). The fast read does not replace it there unless 0080's hand-built set is run with it and holds every line;
   until then care asks the trunk as today.

## The read (pre-registered)
- **On GoEmotions' test split** (its gold is multi-label), 1,000 comments drawn once (seeded), English:
  - the trunk's read (`ModelAppraiser` on the served base and talk adapter, on the card), the fast read, and the
    lexical appraisal alone;
  - **petal agreement:** the read's petal is the petal of one of the comment's gold labels;
  - **label agreement:** the read's first label is one of the gold labels;
  - **time a turn**, each on the card.
- **Lines:** the fast read's petal agreement at least the trunk's less 2 points, and at most 5 ms a turn. Both met: the
  flag may go on (Nick's call). The fast read under the trunk by more than 2 points: the flag stays off and the Report
  says by how much.
- **Reported:** label agreement, by petal; how often the two reads agree with each other; the trunk's time a turn.
- **Then, Nick's read:** five conversations from 0079's held personas, each run twice (trunk read, fast read), order
  hidden: whether Cubby's replies change and which reads better.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines, `__wiring__`, tests pin the claims). No download.
- GoEmotions' test split is read, never fit; the 1,000 comments' ids are kept with the log (no text in it).
- The `They seem:` line stays a reading of the user ("they seem"), as 0079's rows have it; the no-mirroring rule
  (`afferent.drives`) is unchanged.

## Out of scope
- French reads (a French labelled set, its licence said, Nick's yes), the care path (above), retraining the talk seat.

## Report
<!-- filled in by the taker, then status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
