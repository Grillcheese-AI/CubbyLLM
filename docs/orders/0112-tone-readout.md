# 0112 — Tone, read by a trained readout: emotional tone and register from Cubby's own codes, on the card
status: review (Cowork, 2026-12-09: emotion's line met, registers' and the compact line missed; the code pushed on `cowork/0112` and merged, `36bf7cd`; the next step is order 0113)
written: 2026-12-09 by Cowork · approved: 2026-12-09 by Nick ("yes" to a small order for tone as a labelled readout, after 0111's read) · taker: Cowork (Nick asked Cowork to code 0111 while Code A and Code B are busy; this extends its code) · hypothesis: H-S15 (added with this order)

## Why
0111 (`a6e7c3d`, merged `816ad46`) showed two things:
- **The registers are in Cubby's codes:** a nearest-class-mean readout over the raw word codes with their IDF weight
  reads 9 registers at 0.8089, and the same bank not learning keeps 97% of that in 1,024 numbers.
- **Unsupervised assemblies lose them, and tone needs labels:** the learning bank fell 15.6 to 22.0 points under not
  learning and forgot its first registers; tone over 7 emotion groups reached 0.4886 at best with no trained readout.
So tone is read the way the `ear` already learns valence: a readout trained on labelled examples, over the codes
Cubby already has, on the card.

- **What it brings:** Cubby reads the emotional tone of a message (anger, joy, sadness, fear, surprise, disgust,
  neutral; and a conversation's own sentiment labels) and the register of a text, from its own codes, in about a
  millisecond, ready to become a line the talk seat sees.
- **Over a conventional model:** a chat model infers tone silently inside its weights. Here the reading is a small,
  separate readout over inspectable codes, with its accuracy measured on held examples, and what it says can be shown
  ("Tone: frustrated, 0.7") and checked.
- **In plain words:** Cubby learns to tell how someone sounds, from labelled examples, the way a person learns to hear
  irritation or joy, and it can tell you what it heard.

## Build (Cowork, on the card: grilly2, written as torch, as 0111's `ops/grilly_register.py`)
1. **Inputs:** Wi (the served word codes with their IDF weight, averaged over the text), E (the `ear`'s codes: words,
   ordered pairs with negation, trigrams), Wi+E side by side, and 0111's bank not learning over Wi (1,024 numbers).
2. **Readouts, one per input and task:**
   - **the ear's rule:** one direction a class, taught by the delta rule ("teaching is addition", a step the size of
     the surprise) and averaged over the pass, as `affect/ear.py` learns valence; no epochs;
   - **logistic regression** (multinomial, full batch on the card, a fixed number of steps set on the fit split): the
     standard reference;
   - **nearest class mean** (0111's).
3. **Tasks and data** (all local, people's text, licences as 0097 recorded them):
   - **Emotion:** GoEmotions (Apache-2.0), single-label comments in Ekman's 7 groups: the train split to fit, its own
     test split to test, balanced by capping each group.
   - **Conversational sentiment:** Topical-Chat's user lines (CDLA-Sharing-1.0) with their writers' own labels (8:
     happy, neutral, curious to dive deeper, surprised, sad, disgusted, fearful, angry), the `rows` pool's train
     split only, split by conversation; 0079's held pool is not read.
   - **Registers:** 0111's nine, the same documents and splits.
4. `validation/exp_0112_tone.py` (numbers only in `validation/logs/exp_0112_tone_<date>.json`) and tests.

## Acceptance (pre-registered)
- **Emotion:** the best readout at least 0.55 on the balanced Ekman test (0111's nearest mean: 0.4886).
- **Registers:** the best readout at least 0.90 (0111's nearest mean: 0.8089).
- **Compact:** over the bank not learning, within 3 points of the same readout over the raw codes, on both.
- **Cost:** the readout at most 2 ms a text on the card (the codes' own cost reported apart).
- **Reported, no line yet:** conversational sentiment (balanced and as it comes), each readout on each input, the
  ear's rule against logistic regression, per-class accuracy, and the confusions.
- **Kill:** every readout under 0.50 on emotion. Then tone stays a reported number and does not reach the talk seat.
- **Then, on Nick's word (not built here):** a `Tone:` line in the talk context behind a flag, beside the mood line,
  stated as a reading with its confidence, never as a fact about the person.

## Constraints
- Rules in `CLAUDE.md` hold. Nothing reaches the serving path. No download: every text is already local. Held test
  examples are never fit on. No text in a committed log.
- The card code is torch 1:1 (it runs on torch as on grilly2, a test pins it).

## Out of scope
- French labels: no human-labelled French emotion set is local (GoEmotions' French is machine-translated, not taken, as
  in 0097). The ear's features cover French; a French read needs a set, its licence said and Nick's yes.
- Sarcasm and formality (each needs a labelled set and a download), and the talk line (its own step).

## Report
<!-- Cowork, 2026-12-09 -->
**In one line:** a trained readout reads emotion at 0.5789 on GoEmotions' own test split (7 groups, chance 0.1429; the
line was 0.55), in 0.19 ms a text on the card; registers reach 0.8622 (the line was 0.90) and the bank not learning
falls short of the raw codes, so two lines are missed and none is killed.

- **Commits:** `4291ac5` on `cowork/0112` (from master `dcafa5b`), pushed and merged into master (`36bf7cd`) on Nick's yes.
- **Files:** `cubbyllm/ops/grilly_readout.py` (the three readouts, torch 1:1, on grilly2 by default);
  `validation/exp_0112_tone.py`, `validation/tone_data_0112.py`; `tests/ops/test_grilly_readout_0112.py`; the log
  `validation/logs/exp_0112_tone_2026-12-09.json` (numbers only).
- **Tests:** 32 pass with `python3` (grilly2 and torch): the readouts read separable classes, the mean readout is
  numpy's, logistic regression keeps its checkpoints, and the same file on torch gives grilly2's scores; with 0111's
  and 0097's tests and the guards.
- **Measured** (accuracy on held texts; logistic regression's rate and length chosen on a fifth of the fit rows):

  | task (test texts, floor) | input | mean | ear's rule | logreg |
  |---|---|---|---|---|
  | emotion: Ekman's 7, balanced (532; 0.1429) | wi | 0.5376 | 0.5376 | 0.5620 |
  | | e | 0.3910 | 0.4060 | 0.4887 |
  | | wie | 0.5451 | 0.5526 | **0.5789** |
  | | bank | 0.4286 | 0.4286 | 0.4492 |
  | Topical-Chat, 4 frequent labels, balanced (1,200; 0.25) | wi | 0.4167 | 0.4142 | 0.4333 |
  | | e | 0.4075 | 0.4150 | **0.4542** |
  | | wie | 0.4033 | 0.4167 | 0.4483 |
  | | bank | 0.3992 | 0.4083 | 0.4200 |
  | Topical-Chat, 8 labels as they come (5,000; majority 0.5896) | wie | 0.4030 | 0.6056 | 0.6210 |
  | registers, 0111's nine (450; 0.1111) | wi | 0.8200 | 0.7400 | **0.8622** |
  | | e | 0.7467 | 0.7311 | 0.8267 |
  | | wie | 0.8111 | 0.7733 | 0.6178 |
  | | bank | 0.7956 | 0.7044 | 0.8311 |

  - **Emotion:** met (0.5789 >= 0.55). By group (wie, logreg): anger 0.4737, disgust 0.6579, fear 0.8289, joy 0.5921,
    sadness 0.4737, surprise 0.5263, neutral 0.5000.
  - **Registers:** missed (0.8622 < 0.90).
  - **Compact:** missed: the bank not learning is 11.3 points under the raw codes on emotion (0.4492 against 0.5620,
    each with its best readout on wi) and 3.1 on registers (0.8311 against 0.8622).
  - **Cost:** met: the readout at most 0.19 ms a text; the codes themselves 0.87 ms (wi), 3.90 ms (e) and 1.76 ms
    (the bank) a text.
  - **Kill:** no.
- **Found on the way:**
  - **Conversational sentiment is not readable from these codes:** with all 8 labels as they come, every readout sits
    near the majority (0.6210 against 0.5896) with a macro recall of 0.1704 (chance 0.125): it reads 0.961 of the
    "curious" lines right and few of the others (neutral 0.1176, happy 0.2040, surprised 0.0809, the four rare labels 0). The writers' labels are about their own turn's mood,
    often not in its words; balanced on the four frequent labels it reads 0.4542 (chance 0.25).
  - **The ear's rule (one pass, no epochs) matches or slightly beats the nearest mean on emotion** and trails logistic
    regression by 2.1 to 12.7 points; on registers it is 1.6 to 9.1 points under the mean.
  - **One selection did not carry to the full fit:** for wie on registers the rate chosen on the fifth (64; 0.8815
    there) read 0.6178 after the refit on all the rows; the line is read on the other inputs' best regardless.
  - **Words carry more of the emotion than the ear's features:** the word codes alone (0.5620) beat the ear's codes
    (0.4887); together they add 1.7 points.
  - A run of 0111's exploratory read shared the card during this one; the times above are an upper bound.
- **Questions:** whether a `Tone:` line goes to the talk seat (the order's next step, on Nick's word) on emotion's
  0.5789 in English only, stated as a reading with its confidence; and whether to push `cowork/0112`.
