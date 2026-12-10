# 0113 — A fast "They seem:" read: 0112's readout in place of the trunk's generated emotion read
status: review (Cowork, 2026-12-10, on Nick's "ok lets open the other tasks too": question 1 run, the refit with neutral capped; on 1,000 other comments it reads 0.567 of petals against talk_curve_H's 0.597, 3.0 points under where the first fit was 10.6 under; built on `cowork/0113`, not pushed; the flag stays off)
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
Cowork, 2026-12-09 (built as 0111 and 0112 were, on Nick's word).
- **Commits:** on `cowork/0113` (from master `4ff6a7f`), not pushed: the commit carrying this report.
- **Files:**
  - `cubbyllm/affect/tone_read.py` (new, 182 lines, WIRED behind `CB_TONE_READ=1`): `Codes` (0112's `wie`: the word
    codes with their IDF weight averaged over the words, the ear's codes averaged over the sentences, each unit-normed,
    side by side over sqrt 2; the ear's part summed by weight group, the ear's own code to float rounding and about
    twice as fast: 0.615 against 1.429 ms a text); `FastAppraiser(ModelAppraiser)`: `read` and `last` as the trunk's
    appraiser has them, `signals` inherited unchanged, French turns to the appraiser behind it, `care_reader` (the
    trunk's); `save`; `install`. A reader fit on other codes (the word table's hash, the dimensions) refuses to load.
  - `cubbyllm/ops/grilly_readout.py`: `Readout.from_weights` and `weights()` (the scores on the card); WIRED now.
  - `cubbyllm/speech/care.py`: `turn_level` hands `level` the appraiser's `care_reader` when it has one; a plain
    appraiser reaches it as before.
  - `cubby_serve/cli.py`: `CB_TONE_READ=1` puts the fast reader in front of the chat's appraiser (the trunk's under
    `--model-appraisal`, else none: French turns then go unread, as today without it), on the card under
    `--cubby450m`, numpy otherwise, on the served word table. Unset, no new line runs.
  - `validation/exp_0113_they_seem.py` (`fit`, `read`); logs `validation/logs/exp_0113_fit_2026-12-09.json` and
    `exp_0113_read_2026-12-09.json` (numbers, labels and the 1,000 comments' ids; no text). The reader itself:
    `$CUBBY_MODELS/tone_0113/` (`reader.npz`, `meta.json`), off the repo.
- **Tests:** `tests/affect/test_tone_read_0113.py` (11) and `tests/ops/test_tone_read_card_0113.py` (1, grilly2): 12
  pass. With `tests/affect`, `ops`, `speech`, `snn`, `serve` and the guards: 760 run, 759 pass, 1 skipped (0099's decode
  options), under `python3` (grilly2).
- **The reader:** GoEmotions' train split, its 36,308 single-label comments as they come (neutral 12,823 of them,
  35.3%), the 28 labels; 0112's grid chose lr 4.0 and 1,000 steps on a held fifth (accuracy there 0.4988); 51.7 s on
  the card.
- **Measured** on 1,000 comments of GoEmotions' test split (seed 113; the gold first label's petal: calm 317, trust
  222, joy 115, anticipation 85, anger 84, surprise 59, disgust 52, sadness 50, fear 16):

  | read | petal | label | ms a turn, mean | p95 |
  |---|---:|---:|---:|---:|
  | fast, numpy | 0.537 | 0.527 | 2.087 | 3.926 |
  | fast, on the card | 0.537 | 0.527 | 2.345 | 4.145 |
  | trunk, talk_v3a (served today; `CB_TALK_FORMAT=1`) | 0.0 | 0.0 | 668.396 | 833.51 |
  | trunk, talk_curve_H (0079's arm with the emotion read's rows; `=2`) | 0.644 | 0.598 | 167.61 | 178.537 |
  | no reader (`neutral`, calm) | 0.352 | 0.352 | | |

  - **Time, at most 5 ms a turn: met** (2.087 ms numpy, 2.345 on the card; the longest turns 6.87 and 10.622).
  - **Petal, against the served seat (talk_v3a): met, and empty.** talk_v3a names no petal `parse_emotion` reads on
    any of the 1,000, as 0079 found on `emotions.jsonl`. So a server with `--model-appraisal` on talk_v3a spends about
    0.67 s a turn for a `They seem:` line that always says `neutral` and a petal that never lifts a drive.
  - **Petal, against talk_curve_H: not met, 10.7 points under** (0.537 against 0.644). H is the only trunk here that
    reads; by the order's rule, where H is the seat the flag stays off.
  - **By the gold petal** (fast / H): joy 0.6174 / 0.7826, trust 0.491 / 0.8604, fear 0.125 / 0.75, surprise
    0.0169 / 0.5085, sadness 0.22 / 0.64, disgust 0.0385 / 0.5385, anger 0.0952 / 0.5952, anticipation 0.2941 / 0.6471,
    calm 0.9716 / 0.4921.
  - **The two reads agree** on the petal on 0.412 of the comments, on the label on 0.400. numpy and the card give the
    same label on all 1,000.
- **Why the gap, read in the labels:** the fast reader says `neutral` on 766 of the 1,000 (H on 211): its calm is
    0.9716 and every other petal is under H's. It was fit on the comments as they come; H's emotion rows had neutral
    capped at one petal's share (Code A's choice in 0079, `build_emotion_read_0079`). Its learning rate and length are
    also at the grid's end (1,000 steps).
- **Not verified here:** Nick's read (five held conversations, each played with both reads); the server end to end
  with the flag on; French (the trunk's, unchanged).
- **Found on the way:** the ear's code by weight group is the same code at about twice the speed; it could go into
  `affect/ear.py` itself (a Code session's file, not changed here).
### Question 1, run (Cowork, 2026-12-10, on Nick's "ok lets open the other tasks too")
- **The refit** (`exp_0113_they_seem.py fit --capped`; log `exp_0113_fit_2026-12-10_capped.json`): neutral's rows cut to
  a share of the fit, the share chosen with the learning rate and length on a held fifth of train (8,682 comments, of
  one label and of several, scored as the read scores them), the fit on the rest:

  | neutral's share | best lr | best length | petal, held fifth | label |
  |---|---:|---:|---:|---:|
  | as they come (none) | 4.0 | 3,000 | 0.5493 | 0.531 |
  | a quarter | 4.0 | 3,000 | 0.5802 | 0.5574 |
  | **a ninth (H's rows in 0079)** | **16.0** | **3,000** | **0.597** | 0.5572 |

  Kept: a ninth, refit on every single-label comment with it (26,421), 114.2 s on the card, in
  `$CUBBY_MODELS/tone_0113_capped/`. The length is again the grid's end (3,000).
- **The read on 1,000 other comments** (`read --draw 2`: seed 1132, none of the first read's 1,000; logs
  `exp_0113_read_2026-12-10_draw2_capped.json` and `_draw2_first.json`; gold first petal: calm 311, trust 220, joy 105,
  anger 95, anticipation 75, surprise 71, sadness 58, disgust 45, fear 20):

  | read | petal | label | says `neutral` | ms a turn, mean |
  |---|---:|---:|---:|---:|
  | fast, the capped refit | 0.567 | 0.53 | 369 | 2.629 (card 3.075) |
  | fast, the first fit | 0.491 | 0.478 | 783 | 2.617 (card 3.059) |
  | trunk, talk_curve_H | 0.597 | 0.543 | 207 | 190.704 |
  | no reader | 0.338 | | | |

  - **Against H: not met, 3.0 points under** (the line is within 2). The first fit is 10.6 under on these comments, as
    it was 10.7 under on the first 1,000.
  - **By the gold petal** (capped / first / H): joy 0.7143 / 0.419 / 0.7429, trust 0.7773 / 0.5045 / 0.8545, fear
    0.65 / 0.1 / 0.85, calm 0.6367 / 0.9486 / 0.4469, anger 0.3474 / 0.1158 / 0.5053, anticipation 0.36 / 0.16 /
    0.5333, disgust 0.3556 / 0.0444 / 0.4667, sadness 0.3276 / 0.1724 / 0.6724, surprise 0.2113 / 0.0563 / 0.3803.
    The cap closes most of the gap on joy, trust and fear; sadness, anger and anticipation stay well under H.
  - The capped read and H agree on the petal of 0.612 of the comments; numpy and the card give the same label on all.
- **So:** where talk_curve_H is the seat, it still reads better, and the flag stays off by the order's rule. Where
  talk_v3a is served (it names no petal), the capped reader reads 0.567 against the floor's 0.338 at about 2.6 ms a turn;
  turning the flag on there is question 2, Nick's call. A longer fit is the obvious next try (both fits ended on the
  grid's last length), on the held fifth only.
- **Questions:** (1) a refit with neutral capped as H's rows were (the cap and the length chosen on the held fifth of
  train), read on 1,000 other comments of the test split, before any flag? (2) with talk_v3a served, the flag on as it
  stands (a read where there is none, and about 0.67 s a turn back under `--model-appraisal`)? Both are Nick's calls.
