# 0112 — Tone, read by a trained readout: emotional tone and register from Cubby's own codes, on the card
status: approved (Cowork builds, as 0111's follow-up; the build starts on Nick's word)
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
<!-- filled in by the taker, then status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
