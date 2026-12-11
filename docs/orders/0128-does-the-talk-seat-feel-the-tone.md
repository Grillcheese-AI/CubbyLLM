# 0128 — Does the talk seat already feel the user's tone? A probe of its state on GoEmotions
status: review (Cowork, 2026-12-10: killed, 0.503 of petals against the 0.597 line; merging waits for Nick); taker: Cowork, on `cowork/0128`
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
- **Commits:** `6a63b57` (the script and its test, before any state was read) and this one, on `cowork/0128` (local,
  not pushed).
- **Files:**
  - `validation/exp_0128_tone_probe.py` (STANDALONE) and `tests/test_exp_0128_tone_probe.py`;
  - the logs `validation/logs/exp_0128_states_2026-12-10.json` and `exp_0128_read_2026-12-10.json` (numbers only);
  - the states, off the repo: `<data>/probe_0128/`, 66 chunks.
- **Tests:** 1 new. It pins the rows as 0113's: 26,421 to fit, 8,682 held, 1,000 in draw 2, draw 2 first.
- **Measured** (the card for the states, the CPU at 6 threads for the read):
  - **The rows:** 32,612 comments in all (draw 2, the held fifth, the choice's fit of 21,082 and the refit's 26,421).
  - **Chosen on the held fifth:** mean pooling, C 0.01, with petal 0.5346 and label 0.4727 on the held fifth.
    - The last token did worse: 0.4944 at the same C.
    - Larger C did worse at either pooling: 0.4886 and 0.4557 for the mean.
  - **Draw 2: petal 0.503, label 0.439.** It names a petal on every comment, and says "neutral" on 196 of the 1,000.
  - **Line (0.597): not met. Kill: hit.** H-S16 is falsified.

    | Reader | Petal | Label | Time a comment |
    |---|---|---|---|
    | the talk seat's state, probed | 0.503 | 0.439 | about 52 ms (the state on the card) plus 0.0073 ms (the probe) |
    | the word-code readout, capped (0113) | 0.567 | 0.53 | 2.629 ms |
    | talk_curve_H (0113) | 0.597 | 0.543 | 190.704 ms |
    | no reader (the floor) | 0.338 | | |

  - **By gold petal:**
    - trust 0.7545, fear 0.75 (20 comments) and joy 0.6381;
    - calm 0.3601 (311 comments) and surprise 0.2676 (71).
  - **Time:** the state's median a comment was 50.96 to 52.76 ms across the logged runs.
- **Not verified here:**
  - C below 0.01 (the grid's edge, where it chose);
  - the programs seat's state;
  - a probe with a hidden layer.
- **Found on the way:**
  - **What the talk seat holds about tone, a straight line doesn't read better than the word codes do.** The probe is
    6.4 points under the word-code readout and 9.4 under H. H is the same base writing the read with an adapter
    trained for it, so the tone may be in the model, but not as a direction a linear probe finds.
  - **It chose at the grid's edge** (the smallest C), so a stronger regularisation was not tried. On the held fifth,
    agreement fell as C grew, so a smaller C might do a little better; it was not tried, and nothing is claimed.
  - **It says "neutral" too rarely:** 196 times, against the 311 comments whose gold is calm, where it is right
    0.3601 of the time.
  - **One run of the loop stopped without writing its log line,** here as in 0123, after about 25 minutes each time
    (the processes ended; the cause wasn't found). The missing chunks were taken by hand, and the read checks that
    every comment's id is in order.
- **Questions:** merge `cowork/0128` and record H-S16 as falsified? Tone stays with the word-code readout (or H).
