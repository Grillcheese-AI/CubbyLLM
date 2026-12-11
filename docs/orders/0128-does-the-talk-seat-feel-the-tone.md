# 0128 — Does the talk seat already feel the user's tone? A probe of its state on GoEmotions
status: approved (Nick: "Both", 2026-12-10, after "we forgot the model internal state for emotions / mood"); taker: Cowork, on `cowork/0128`, the card in short runs, after 0126
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: H-S16 (new, `docs/hypotheses/09c_S_senses.md`); after H-S15 (0113)

## Why
0113 fitted a readout over the served word table's codes to read the user's tone ("They seem:"). On 1,000 comments
it never saw (draw 2), the readout agreed on the petal 0.567 of the time, at 2.6 ms a turn. talk_curve_H, the talk
adapter that writes the read, agreed 0.597 of the time at 190.7 ms. The floor with no reader is 0.338. 0123 then
showed that the 450M's state carries a question's form, readable by a linear probe. The same may hold for tone.
- **What it brings:** Cubby reads how the user seems from the state its talk seat already computes, with no
  generated read and no second model.
- **Over a conventional model:** an emotion classifier is usually a separate model. Here it is a probe on the model's
  own state, and what it reads moves Cubby's hormones (H-S15's path).
- **In plain words:** we check whether Cubby already "senses" how you feel just from reading your message, without
  having to write it out.

## Build
1. **The states:** the talk seat (the base export and `talk_v3a`, as 0097's `_trunk`) on grilly2, its `hidden` over
   the comment (0097's rule: the last 256 tokens), with mean and last-token pooling. They are taken on the rows 0113's
   capped refit trained on (neutral capped at a ninth, 26,421) and on 0113's draw 2 (1,000; seed 1132). Short runs;
   the states stay off the repo.
2. **The probe:** a multinomial logistic regression over GoEmotions' 28 labels, on standardised states. The pooling
   and C are chosen on 0113's held fifth of train, by its petal agreement.
3. **The score:** 0113's own `score` (petal and label agreement, as its read scores them).
4. `validation/exp_0128_tone_probe.py` (STANDALONE), `--states` then `--read`. Its log holds numbers only.

## Acceptance (pre-registered)
- **Line:** on draw 2, petal agreement of at least 0.597 (talk_curve_H's).
- **Kill:** under 0.597. Then the word-code readout (0.567, 2.6 ms) stays the cheap read.
- **Reported:**
  - label agreement;
  - how many comments it reads as "neutral";
  - the time a comment, the state and the probe together, beside H's 190.7 ms and the readout's 2.6 ms;
  - the card time in all.

## Constraints
- Rules in `CLAUDE.md` hold. GoEmotions' comments stay off the repo, and logs hold numbers only. The card is shared:
  short runs, noted in both inboxes. Turning a tone read on where Cubby is served is Nick's call.

## Out of scope
- Training the talk seat, the programs seat's state (a second arm, if this one is close), and wiring the read into
  `CB_TONE_READ`.

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
