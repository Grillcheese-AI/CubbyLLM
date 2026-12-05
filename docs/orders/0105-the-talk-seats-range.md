# 0105 — The talk seat's range: where its stock phrases come from (measured on Colab), and three mixes that might widen it
status: in progress (Code B, 2026-12-05)
written: 2026-12-05 by Cowork (Nick: "could it be that we somehow kill the model creativity", then "shouldn't we test that on colab", the three datasets, "also human prefered but we can still use generated if they help", and "yes" to this order with the downloads in step 1) · approved: 2026-12-05 by Nick ("yes") · taker: Code B (Cowork's proposal: Code B is free and the work is CPU and Colab); Code A takes the two steps on the card · hypothesis: none of its own (0079's H-E21, 0104's finding)

## Why
The curve's arms say a few things far more often than their rows do, and more with each step of the curve.
Greedy, the last reply of each of the perspective set's 300 items (0079's reads; Cowork's count, 2026-12-05):

| | ends on a question | "I don't have" / "Je n'ai pas" | "what's on your mind" |
|---|---:|---:|---:|
| talk_v3a, today's prompt | 4.3% | 12.3% | 2.3% |
| talk_v3a, the rows' prompt | 8.0% | 8.3% | 3.3% |
| Q | 67.7% | 15.7% | 7.7% |
| H | 81.7% | 23.0% | 6.0% |
| A | 84.0% | 25.3% | 5.7% |
| A2 | 86.0% | 29.0% | 4.3% |

In the rows they were trained on (`curve_A.jsonl`, 79,894 rows, all splits): the drafted chat rows (`chat_0079`) end
on a question 55.0% of the time (2,980 of 5,422); "I don't have" or "Je n'ai pas" is in 308 answers (0.39%), 269 of
them drafted chat rows (5.0% of those); "what's on your mind" is in 44 answers (0.06%). The drafted rows are varied
(5,384 different answers in 5,422; the most common opening, "I don't have", starts 138), so the seat is not copying a
narrow file: it takes the most common safe shapes of its one free-talk family and uses them everywhere. That is a
mode collapse, and two of the three habits grow from Q to A, the steps that add drafted conversations.

Two things the curve cannot see. The emotion read's rows are the same in every arm: 38,194 of the file's rows
(47.8%, 16.4% of the answer words, 41 different answers such as "admiration — trust"), against 0079's own line of
2026-11-24 ("emotion rows at most 15% of the talk seat's rows"). And the base was never read without an adapter on
these turns, so nothing says whether the narrowing comes from training at all. The label lines are not the cause on
their own: the reply holds the turn's `They seem:` word on 0.9% to 2.2% of the arms' turns that carry the line.

0104 shows the range is still there in the drafts: A had a good draft among four on 123 of 150 development turns and
spoke a good one on 89.

- **What it brings:** where Cubby's chat loses its range (the base, talk_v3a's training, or the curve's), whether the
  emotion read belongs in its own seat, and whether human-written talk widens the seat, before any final rows are
  drafted.
- **Over a conventional model:** a conventional chat model learns its labels, its formats and its voice in one set
  of weights. Cubby's seats swap per role, so a task that narrows the voice can live in a seat of its own.
- **In plain words:** find out why Cubby keeps saying the same few things, and test the fixes on rented GPUs before
  changing anything Cubby serves.

## Build

### Step 1: three downloads and their counts (Code B, CPU; nothing trains)
Nick approved these downloads and no other. The size, licence and revision of each go in the inbox before the fetch;
the files go to the data root's `hf_0105/`, off the repo. Sizes from the repositories' listings of 2026-12-05.
1. `nvidia/HelpSteer3`: `preference/train.jsonl.gz` (106.5 MB) and `edit/train.jsonl.gz` (31.7 MB). CC BY 4.0. The
   validation files are not fetched.
2. `nvidia/Nemotron-RL-Instruction-Following-Free-Form-Formatting-v1`: `ds2_freeform_train.jsonl` (42.7 MB). CC BY 4.0.
3. `nvidia/Nemotron-RL-Instruction-Following-Structured-Outputs-v2`: its three parquet files (197.9, 338.9 and
   226.1 MB). CC BY 4.0.

**The slice of HelpSteer3** (`validation/sft/build_hs3_0105.py`; the rules are fixed here, before the fetch):
- **Two parts, kept apart, each row tagged** (Nick: human preferred, generated if it helps):
  - *human:* `edit`'s `edited_response`, an annotator's edit of a model's answer;
  - *generated:* `preference`'s better response where the annotators clearly preferred it (`overall_preference` of
    -3, -2, 2 or 3). Written by one of about 20 open models; the card says none comes from a proprietary provider,
    so no row is Claude's.
- **Which rows:** domain `general` (English), and `multilingual` rows whose language is French. One user turn only, so
  no model-written turn sits in the prompt.
- **The length Cubby speaks:** the answer fits `talk_cap`'s own rule (64 tokens, 160 when the user's turn asks for an
  explanation by its `MORE`), counted with the base's tokenizer. The counts at 128 and 256 are reported.
- **The form:** no code block, table or heading. Lists are kept and counted.
- **Out:** any answer that denies being a person or having feelings, opinions or a body, calls itself an AI, an
  assistant, a language model or a program, or names a model or its maker (ChatGPT, OpenAI, Llama, Meta, Nemotron,
  NVIDIA, Qwen, Mistral, Gemma, Claude, Anthropic and the like). English and French, the patterns in the builder,
  each one's count in the report. These are the denials Cubby's record forbids (0104's standard, point 3).
- **Screened:** the user turns for sexual content and for minors; a hit goes to a never-list, not the slice. Counts
  and ids only.
- **Nothing held:** against the perspective set, the blind set, the routing set, the development turns and Nick's
  rows, exact match after normalising: 0.
- **Into the talk shape:** `talk_format2_0079.py`'s second shape, the user's turn as the turn, the answer as Cubby's.
- **A cap:** each part at most half of the drafted chat rows' answer words (64,832); above that, a draw by the
  SHA-256 of `0105:hs3:<part>:<the user turn>`.

**The two formatting sets:** counts only, for a later order (see Out of scope): rows by subset; whether any row
carries an answer (the free-form rows read on 2026-12-05 hold a prompt and a check, no answer); each document's
length in base tokens and the share over 2,048 (the trainer's limit); the values of the licence field. Nothing from
them trains here.

### Step 2: the measurement (Colab; Cowork runs it in Nick's browser)
1. **The prompts, frozen at home** (Code A, the card, a few minutes): 0104's player (`validation/sft/served_0104.py`)
   gains `--dump-contexts`. It replays a pool's spoken replies without drafting and writes each turn's exact prompt.
   Three shapes for each of the 150 development turns: `today` from talk_v3a's pool (`pool_v3a_s0`), `rows` from arm
   A's (`pool_curve_A_s0`), and `rows` with its `Mood:`, `Shade:` and `They seem:` lines taken out. Every version
   drafts on the same prompts, so the history in them is talk_v3a's or A's; the report says so.
2. **The notebook** (Code B: `notebooks/_build_range_0105.py` writes `range_0105.ipynb`): for each version (the base
   with no adapter, talk_v3a, Q, H, A and A2) and each shape, four drafts a turn at temperature 0.7 with fixed seeds,
   the cap and the stops as served (`talk_cap`, with its `cut_back`). It writes the drafts and nothing else. The base
   and the adapters are read from Drive as 0079's notebook read them. 18 runs, 10,800 drafts.
3. **The counter** (Code B: `validation/range_0105.py`, at home, text only), for each run:
   - **finished:** a draft with at least one full sentence after `cut_back`; the others are counted apart and left
     out of the measures below;
   - **the top-10 opening share:** the drafts whose first three words are one of that run's ten most common openings;
   - **different openings** (first three words) per 100 finished drafts;
   - **the four drafts' likeness:** the mean overlap of their word 3-grams (Jaccard) between each pair, per turn;
   - **the named habits:** ends on a question; "I don't have" or "Je n'ai pas"; "what's on your mind". Each with its
     rate in that version's training answers beside it (talk_v3a: its own rows; Q to A2: their curve files);
   - **the label word:** a draft holding the turn's `They seem:` word (the `rows` shape only).
   The same counter on 0104's four served pools (grilly2), so Colab's numbers for talk_v3a, A and A2 sit beside the
   card's.

**What step 2 decides (pre-registered):**
- **The training narrows the seat** when the base's finished drafts have at least 1.5 times A's different openings
  per 100, on the `rows` shape. Then step 3 runs.
- **Otherwise** the base is narrow too, step 3 does not run, and the next step is the base's own (not ordered here).
- **Reported:** where the range drops along the base, talk_v3a, Q, H and A (which training takes the most), the label
  lines' effect (`rows` with and without), and whether 0.7 drafts show the greedy reads' habits.

### Step 3: three mixes and the read's own seat (Colab; only if step 2 says the training narrows)
Each is arm A's recipe as 0079's notebook ran it (`--init-adapter talk_v3a --by-family --epochs 1 --batch 16
--lr 2e-4 --warmup 50 --max-len 2048`, `--eval-every 500`, `--micro-tokens 16384`), seeds 0 and 1, on
`curve_A.jsonl` changed as follows:
- **V1, the read out:** without the `emotion_read` rows.
- **V2h:** V1 with the slice's human part.
- **V2g:** V2h with the slice's generated part.
- **E, the read's own seat:** the `emotion_read` rows alone, seed 0, the same recipe.

Code B writes `notebooks/_build_talk_0105.py` (it writes `talk_0105.ipynb`): resumable by training, each adapter with
a `NOT_FOR_SHIPPING` note beside it, and each training's time printed (0079 estimated about 25 minutes an arm). Then
`range_0105.ipynb` runs again on the six new talk adapters, `rows` shape, and the counter reads them.

**The read in its own seat at serving** (Code B): `CB_READ_SEAT=<adapter>`, off by default. With it set,
`ModelAppraiser` asks that adapter for the emotion instead of the talk seat; the seats already swap per role
(`seats_450m`). A test on a fake seat pins the swap and the prompt. The report gives the swap's time per turn once
Code A has measured it on the card.

## Acceptance (pre-registered)
- **Gate, a mix widens the seat:** on the development turns, `rows` shape, the mean of its two seeds: the top-10
  opening share at most two-thirds of A's (the mean of A and A2), and "I don't have" / "Je n'ai pas" with "what's on
  your mind" together at most half of A's.
- **Kill line, that change does nothing:** a mix whose top-10 opening share is within the A–A2 gap of A's.
- **Guards** (a mix that fails one does not go on, whatever its range): record denials by Code A's counter (`3023d5a`)
  on its development drafts no more than A's; E meets 0079's gate for the read (the asked form on at least 95% of
  answers, the petal right on at least 60% of the held `emotions.jsonl` texts and at least 50% of GoEmotions' test).
- **Human before generated:** if V2h passes, V2g goes forward instead only when it beats V2h on both gate measures
  by more than the gap between its two seeds.
- **The served read** (the one mix taken forward, seed 0, with E as the read; Code A on the card): a pool on the
  development turns as 0104 drew them (four drafts at 0.7, `CB_TALK_CHECKED=1`, `CB_TALK_CAP=1`). Cowork reads every
  draft by 0104's standard before any number is opened. **Gate:** a good reply spoken on at least 100 of 150 turns
  (A: 89). **Kill line:** under 89. Between: reported.
- **Reported, not gated:** the perspective set read by hand for the mix taken forward, greedy as in 0079, beside A's
  243 with the fails by kind; the slice's counts at every rule; the formatting sets' counts.
- **Tests:** the slice's rules on planted rows (one kept and one dropped for each rule); each measure of the counter
  on planted drafts; the notebooks' builders write notebooks that parse; `CB_READ_SEAT` off leaves the context and the
  read unchanged.

## Changes before any training (Cowork, 2026-12-05, after step 1's counts; new rules, said so)
Step 1 found the slice small: 146 human rows (5,079 answer words) and 334 generated (10,133), about an eighth of
each part's cap, because most answers are longer than `talk_cap`'s 64 tokens. A part that small cannot test whether
human talk widens the seat. Two changes, both made before any mix trains; HelpSteer3's other rules stay as written.
- **The answer limit is 128 tokens for both parts** (step 1: 452 human and 1,122 generated rows under 128). A draft
  that runs past the served cap is cut back to its last full sentence (`talk_cap`), so a new guard goes with it: a mix
  whose finished drafts on the development turns are more than 5 points below A's (the mean of A and A2) does not go
  on, whatever its range.
- **Then, the same day (Nick: "answer length limit should be at least window size"): 512 tokens**, the base's
  attention window (in-window recall is 100% within 512 tokens, H-E's needle read of 2026-10-18), for both parts and
  for Dolly, in place of 128. Code B recounts the slice at 512 before any mix trains; the guard on finished drafts
  stays, and `talk_cap`'s served cap is not changed here (Nick's call if a longer seat wins).
- **A fourth download, `databricks/databricks-dolly-15k`** (Nick, 2026-12-05: Dolly-15k in place of an Alpaca copy he
  linked): `databricks-dolly-15k.jsonl`, 13.1 MB, CC BY-SA 3.0, the answers written by Databricks employees. Its size,
  licence and revision go in the inbox before the fetch. Its rules, fixed here before the fetch:
  - rows with an empty `context` only (no passage to read), every category that remains, counted by category;
  - the slice's rules as they now stand: 512 tokens, the form, the denials and names, the screen, nothing held, the
    talk shape;
  - into V2h's human part, tagged by source. HelpSteer3's edits are all kept; Dolly fills the human part up to its cap
    (64,832 answer words) by the SHA-256 of `0105:dolly:<the instruction>`;
  - the attribution and the share-alike terms go in its manifest.
- **One count added to the prompt dump (Nick, 2026-12-05; reported, not gated):** for each shape, how many of the
  dumped prompts are over 512 tokens by the base's tokenizer, and the longest. It is the trigger H-K8's note of
  2026-12-05 names for a read past the window.
- **Then, after the recount at 512 (Code B, `b705f3f`): the human part shared between its two sources.** At 512 tokens
  HelpSteer3's edits (1,085 pass, about 177 words a row) fill the human part's 64,832 words alone and leave Dolly 6
  rows, which is not what Nick chose Dolly for. New rule: the human part's words are split in half, 32,416 for the
  edits and 32,416 for Dolly, each drawn by its own SHA-256; a source with fewer words than its half leaves the rest to
  the other. **Dolly's `classification` rows are out** ("which of these is a fish"): a fixed short answer is the shape
  this order is taking out of the talk seat. The generated part is unchanged (343 rows at 512).
- **Step 3 waits for 0108 (Nick, 2026-12-05: a new base on the highway block first).** The seats will live on
  whichever base 0108 leaves, so the mixes train after its result, on that base. Step 2's measurement goes on: where
  the range is lost applies to any base.
- **Not taken:** `Sachinkelenjaguri/autotrain-data-llm-finetune` is Stanford Alpaca's 52,002 rows with no card and no
  licence; the source (`tatsu-lab/alpaca`) is CC BY-NC 4.0 and its answers were written by OpenAI's text-davinci-003.

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim).
- **Nothing served changes and no flag turns on.** No adapter here ships: the drafted chat rows were written by
  Claude (0079), and that rule holds. A mix that passes is a recipe for the final rows, not an adapter.
- **Held sets:** the perspective set is read only at the end, by hand, for one mix; the blind set and the routing set
  not at all. The development turns may be read as often as needed and are never a training row.
- **Downloads:** these three and no other. The data stays off the repo, the logs hold counts and ids, and no user
  turn from WildChat or ShareGPT goes into the repo or a log. CC BY 4.0 for all three: the attribution goes in each
  manifest.
- **Code B:** CPU, six threads at most, no card. The two card steps are Code A's (after 0082's reads), said in the
  inbox before the card is taken.
- The slice's rules and the lines above are not changed after a fetch; a change is a new rule, said so.

## Out of scope
- **The extraction seat** (the two formatting sets): a seat that reads a page and fills a fixed shape, checked by the
  set's own regex or schema before anything is kept, as the VM checks a program. Its own order, from step 1's counts
  and the base's context length.
- **HelpSteer3's pairs for the chooser** (0104: the host's choice comes first): a note, not ordered here.
- **`losercheers/smalltalk`'s `smol-rewrite-en`** (Nick's link, 2026-12-05): despite the name, email rewrites in
  another tone (2,808 rows under "You're an AI assistant for text re-writing"), with no card and no licence; the task
  and its prompts are those of `HuggingFaceTB/smoltalk`'s `smol-rewrite` (Apache 2.0, synthetic). Not small talk and
  not the talk seat's shape; if a tone step is ordered later, it comes from the source.
- **`fathyshalab/clinic-small_talk`** (Nick's link, 2026-12-05, "for short inputs"): 1,150 short user turns
  (805 train, 345 test), each with an intent label and no answer; no card and no licence. It looks like the
  small-talk domain of CLINC150 (`clinc/clinc_oos`, CC BY 3.0, the turns written by crowd workers), and would come
  from there. Human-written short turns fit a test set for short inputs and the readout's train side (0097's rule);
  they are not in this order's mixes, because their answers would have to be written, and 0104 found that thanks,
  praise and short turns fail mostly at the pick, with a good draft there.
- The final rows' redraft, the base, more drafts per turn.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
