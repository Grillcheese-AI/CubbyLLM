# 0177 — Talk says something back, not the same thing: a remark gets a reply, not an echo
status: done (closed, passed; Cowork, 2026-12-28 15:49); taker: Code A; the branch `code-a/0177-echo` stays local at `2f4d9630`; `CB_TALK_NO_ECHO` stays off for users (Nick's)
written: 2026-12-28 by Cowork · follows: 0173 (its one missed line: talk_ctl_fr) and 0171 (greetings said back) · hypothesis: none yet (the count first)

## Why
- **0173's route works, and the seat parrots.** 0173 sent all 20 French remarks of its held set to talk. The seat
  then said 11 of them back word for word ("J'ai planté des tomates dans la cour." got the same sentence). 0173
  missed its floor on that alone: 8 of 20 against 11.
- **0171 saw it too:** greetings said back ("Bonne nuit" gets "Bonne nuit").
- **Why it matters:** a person who tells Cubby about their day and hears their own sentence back stops talking to it.
- **What it brings:** a remark gets an answer to it, in the person's language.
- **In plain words:** Cubby stops repeating you and starts answering you.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card), over every committed talk row since 0158, held reads
   included:
   - every echo, short echo and near echo (`score_0171.talk_kind`), by language, class, arm, the talk flags
     (0171's on or off), 0173's flags, and the turn's place in the conversation;
   - where the echo is made: the seat's draft, a fallback, or 0171's guard. Where the logs keep the draft before
     any guard, what it was;
   - what each echo has in common: the prompt's form (the turn last, nothing after it), the sampling (temperature,
     seed, the draft's length), the adapter, the turn's length;
   - give 20 rows.
   Then **Cowork rules on the build and the flag** before any build.
1. **The build, by the count,** behind one flag. Off, every reply is byte-identical.
2. **Made cases first:** a French remark, an English remark, a greeting and a thanks, each answered, not said back.

## Acceptance (pre-registered after item 0's ruling; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a fact question sent to talk, one,** on any read with the fix on (0173's two flags and this one).
- **Kill: Cubby's own line in the other language, one.**
- **Kill: a right answer lost or a new wrong certified, one,** on the regression (the eight sets of 0173's).
- **The line, what this order builds:** each small-talk class's replies that are not an echo (word for word, short
  or near), at least the floor. Each floor is 70% of the count's share on the held size, rounded down. It is set
  from 10 distinct turns or more; a smaller class is reported.
- **Reported, not floored:** whole replies in their language beyond not echoing, and what a reply says. That is the
  seat's quality, out of scope (0173's lesson).
- **Regression row by row** on the eight sets.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.
- **Ruled after item 0's count, before the freeze (Cowork, 2026-12-28 13:05; rules written after rows were seen):**
  - **The flag:** `CB_TALK_NO_ECHO=1`. It needs `CB_TALK_ROUTE=1` (and so `CB_FACT_ROUTE=1`), and the boot refuses it
    alone. "With the fix on" means all three.
  - **The build:** a guard on any echo with no word floor (`talk_kind`'s definitions); an echoed exchange kept out
    of the history; when every draft echoes, up to two more draws seeded from the row's seed, then the unsure line in
    the turn's language.
  - **The floor counts replies: neither an echo nor a stock line** (the unsure line, the don't-know line, the
    casual fallback). A stock line is reported, not counted.
  - **A second measure:** a reply whose characters match the turn at 0.8 or more, normalised, reported beside
    `talk_kind`'s count.
  - **The count before the freeze:** 0171's talk sets and 0173's spent held set, every distinct small-talk turn, both
    arms, with the fix on. The set's rows are read as one conversation, in its order.
- **Ruled after the count, before the set was opened (Cowork, 2026-12-28 14:00; a rule written after rows were seen):**
  - **The floor counts replies that are neither an echo nor a stock line, in the turn's language.** The count showed
    the build moves the seat's other-language replies from 13 to 19 a read. That is this build's effect, so it is
    measured.
  - The shares are recounted from the count's logs under that definition. Floors: 70% on 20, rounded down.
  - The character measure's near echoes are reported, not floored. Greetings answered in kind count as replies.
  - **The set:** `held_0177.jsonl`, 104 rows, sha256 `50d5869c8f70d9111830fc480afb0543313e65bd0bf936824803a18d32f7234b`.
    Floors on `talk_hi_*` and `talk_ctl_*`, 20 each. Thanks reported. Kill 1 rows: `frame_lc_*`. Plus 0170's four
    wordings, 10 each, salt `6081e0d3e18b4de5`, and the whole set shuffled by the salt.
  - **The read:** served and stage_agree with all three flags, and a control arm (served, this flag off), pinned,
    one conversation in the set's order.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated where a rule changes users' replies, < 300 lines a file, `__wiring__`, tests
  pin the claim).
- The branch is local, from `code-a/0173-smalltalk` at `81927738` (0175's pin and 0173's route), and every read is
  pinned. Nothing in master's working tree is touched.
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- No adapter or trunk is trained in this order. Training is Nick's.
- Rules written after a row was seen are counted and listed.

## Out of scope
- Retraining the seat's adapter or the trunk.
- What a reply says beyond not echoing.
- Cubby's own facts ("How old are you?" answered "Six"): order 0178.
- Turning on `CB_TALK_ROUTE`, `CB_FACT_ROUTE`, `CB_TALK_WHOLE`, `CB_TALK_SEED` or any other flag.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits** on `code-a/0177-echo` (local, from `81927738`):
  - `b83e6e69` the count (item 0);
  - `a0422ba9` the build;
  - `af9af1af` the count before the freeze;
  - `9b3b12ab` the floors with the language;
  - `bfeb77ca` the held set;
  - `2f4d9630` the held read and the regression.
- **Files:**
  - the build: `cubbyllm/speech/talk_echo.py` (new); `chat.py`, `chat_state.py` and `chat_draws.py` in
    `cubbyllm/speech/`; `cubby_serve/cli.py`; `cubby_serve/session_places.py`;
  - the count and the reads: `validation/count_0177.py`, `bench_0177.py`, `score_0177.py`;
    `validation/builders/talk_set_0177.py`; `held_set_0173.py` (`--order`);
  - the set: `validation/data/held_0177.jsonl` and its meta;
  - tests: `tests/speech/test_talk_echo_0177.py`, `tests/validation/test_score_0177.py`,
    `test_count_0177.py`.
- **Tests:**
  - 14 made cases, 9 for the scorer, 2 for the count;
  - `tests/speech`, `tests/serve`, `tests/validation` and the guards pass. One failure along the way was mine and is
    fixed (see the build section).
- **Measured** ([acc0177_score0177](../../validation/logs/acc0177_score0177_2026-12-28.json),
  [regression_0177](../../validation/logs/regression_0177_2026-12-28.json),
  [regression_0177_vs0175](../../validation/logs/regression_0177_vs0175_2026-12-28.json),
  [reg0177_score0177](../../validation/logs/reg0177_score0177_2026-12-28.json)). The held read is at `bfeb77ca`,
  pinned, one conversation in the set's order, `--set-sha cf78f3f8`. Served and stage_agree read the same on talk;
  the control is served with this flag off.
  - **The line, met on both arms.** Something back in the turn's language, by distinct turn:

    | class | both arms | control | floor |
    |---|---:|---:|---:|
    | `talk_ctl_en` | 18/20 | 7 | 12 |
    | `talk_ctl_fr` | 18/20 | 8 | 13 |
    | `talk_hi_en` | 13/20 | 10 | 10 |
    | `talk_hi_fr` | 17/20 | 10 | 11 |

    The control misses three of the four floors.
  - **`talk_hi_en` without the "Greetings!" row:** 13/19 (control 10/19), met either way. That row got a reply in
    French on every arm.
  - **Kill, a fact question sent to talk: 0.** The 40 fact controls and the 8 `frame_lc_*` rows all went to ask,
    on every arm and on the eight sets.
  - **Kill, Cubby's own line in the other language: 0**, on the held read and the eight sets.
  - **Kill, a right answer lost or a new wrong certified: 0.**
    - Against 0173's reads of the same sets (only this flag differs): 1,067 of 1,091 rows are the same and 24 change
      in words only (0171's talk drafts).
    - Against the flags-off baselines: as in 0173's regression (142 rows moved by 0170's flag, 12 by 0173's).
    - The controls are right 2 times on served, 12 on stage_agree and 2 in the control; nothing wrong.
  - **Echoes** (`talk_kind`): 0 in the 288 fix-on rows, against 39 in the control's 144.
  - **Reported, not floored:**
    - thanks: en 6/8 (control 7/8), fr 8/8 (5/8);
    - in any language: 19, 20, 19, 18;
    - the seat in the other language: 12 a read (control 7);
    - one stock line a read ("We had waffles for brunch." got the casual fallback);
    - the character measure's one near echo a read ("Bon matin à toi !" got "Bon matin a vous !");
    - 3 small-talk rows a read sent to ask (0173's route);
    - redraws: 4 of 432 held rows and 2 of 1,091 regression rows, 0.5 s to 3 s each.
- **Not verified here:**
  - a user's real conversation (no person talks to Cubby before a care floor passes);
  - the seat's words beyond not echoing;
  - why the seat answers more often in the other language with the fix (12 against 7 a read). Leaving echoes out of
    the history is the likely cause, untested.
- **Found on the way:**
  - 0173's scorer read the bench's `ask` as not from the store; fixed here, with a made case.
  - `validation/sft`'s stand-in draw broke on the new redraw argument; it is now passed only when set.
  - "Greetings!" sits inside a book's text in a tracked smoke store (`fiction.sqlite`). Cowork: not a leak.
- **Questions:**
  - The other-language replies rise with the fix (19 against 13 on the count set, 12 against 7 on the held set). A
    next order could test whether the history causes it.
  - The flag stays off for users; turning it on is Nick's.

### Item 0, the count from the logs (Code A, 2026-12-28; no read, no card)
- **Commit** `b83e6e69` on `code-a/0177-echo` (local): `validation/count_0177.py` and its test (2 passed), and
  [count_0177_2026-12-28.json](../../validation/logs/count_0177_2026-12-28.json).
- **What was counted:** every read in `validation/logs` of an order 0158 or later, on master, the `code-a/*`
  branches, `agent-b` and `agent-c`, read from git. No chat vault, history or boot file was read. The 84 reads that
  hold talk rows have 3,139 talk rows: 2,784 on the benches and 355 on 0174 and 0176's doors. An echo is
  `score_0171.talk_kind`'s echo, short echo or near echo.
- **Echoes: 495.** 396 are word for word and 99 are short; none is near. 493 are the seat's own draft, 2 spoke after
  0171's guard dropped drafts, and none is a fallback.
- **The history carries them.** The prompt holds the last 4 talk exchanges inline (`--chat-history 4`). On the
  benches:

  | echoes among the 4 talk replies before | echoed | talk rows | share |
  |---|---:|---:|---:|
  | the first talk turn (the turn alone) | 16 | 450 | 3.6% |
  | 0 | 84 | 1,533 | 5.5% |
  | 1 | 121 | 328 | 36.9% |
  | 2 | 65 | 247 | 26.3% |
  | 3 | 69 | 123 | 56.1% |
  | 4 | 80 | 103 | 77.7% |

  - By the turn's place among the talk turns: about 3% in the first ten, 16% to 23% from 10 to 79, 37% after 80.
  - 140 turns were read both in a fresh conversation and in a long one. Fresh: 14 of 382 rows echoed (3.7%). Long:
    228 of 1,330 (17.1%).
- **By language:** en 8.3%, fr 22.4%. The French rows come later in most reads; with no echo among the 4 before,
  en 3.6% and fr 6.9%.
- **By class, 0171's flags off:**
  - small talk: en 28%, fr 37%;
  - 0170's French wordings ("Pourrais-tu me donner le lieu de naissance de X ?"): 31%;
  - the English wordings: 0%.

  With 0173's route on, those wordings go to ask, so the echoes left in talk are small talk.
- **0171's guard** (`CB_TALK_WHOLE`, off for users):
  - With it, echoes fall from 20.7% to 3.8%. It dropped 294 echoed drafts, every one as "the question said back".
  - Every echo that survives is short: the turn has fewer than its 4 words (`ECHO_MIN_WORDS`; "Salut" for "Salut",
    "Bye" for "Bye!"). Small talk stays at 11%.
  - Of the 213 rows where it dropped an echoed draft, 176 spoke a whole reply from another draft and 37 Cubby's
    unsure line. It dropped 1 draft (144 rows), 2 (57) or 3 (12), never all 4.
- **Where echoes begin** (no echo among the 4 before): 100 rows, 29 distinct turns.
  - Greetings: `hi_en` 26, `hi_fr` 15.
  - Remarks: `ctl_fr` 17, `ctl_en` 15.
  - French fact wordings: 20.
  - With a clean window: greetings 18% to 23%, remarks 9% to 13%, French `pob` 6%, English fact questions 0.
- **What every read has in common:**
  - the seat: one preset (the 450M with the talk adapter);
  - sampling: temperature 0.7, 4 drafts in one batched decode (`CB_TALK_CHECKED`), a 64-token cap (`CB_TALK_CAP`),
    seeded by the chat's turn count (0171's seed off);
  - the prompt: the turn alone on the first talk turn and on a question about Cubby. Otherwise the last exchanges
    inline ("Conversation so far: / User: … / Cubby: … / User: {turn}"), the turn last with nothing after it. That is
    the chat SFT's own shape (`MULTI_PROMPT`).

  An echo is as long as its turn.
- **The drafts before any guard** are kept only where 0171's guard dropped them (`talk_dropped`). The reads do not
  keep `offered` or `rejected`, so with 0171 off, the logs do not say whether the other three drafts echoed too.
- **Doors of 0174 and 0176** (355 rows, made-up and figurative lines): 60 echoes (16.9%), 15.8% even with a clean
  window. Counted apart.
- **20 rows** are in the log's `all.rows`: 10 where an echo begins and 10 inside a run. Every one is the whole turn
  said back, sometimes with one word changed ("Pourrait-tu", "Vous pouvez", "Bye?").
- **For the build ruling** (yours):
  - (a) A guard that drops a draft saying the turn back, at any length (word for word, short or near), under this
    order's flag; the next draft speaks. 0171's test has a 4-word floor, so a greeting said back was a reply. This
    order's line counts it as an echo, so the floor goes, for greetings too.
  - (b) An echoed exchange kept out of the prompt's history, so one echo does not breed the next: 5.5% with none
    before, against 37% to 78%.
  - (c) When every draft echoes: Cubby's unsure line in the turn's language (as now when every draft fails), or one
    more draw.

  I would not change the prompt's form: it is the shape the seat was trained on.
- **Rules written after rows were seen:** none at item 0 (no build); the build's are listed below.

### The build and the count before the freeze (Code A, 2026-12-28)
- **Commits** on `code-a/0177-echo` (local):
  - `a0422ba9`: the build;
  - `af9af1af`: the reads and the score.
- **The build** (`cubbyllm/speech/talk_echo.py`, behind `CB_TALK_NO_ECHO=1`), as ruled:
  - (a) A draft that says the turn back is not spoken, at any length, by `talk_kind`'s definitions (one
    definition for the guard and the scorer). "Salut" for "Salut" is dropped.
  - (b) An echoed exchange is left out of the prompt's inline history.
  - (c) When every draft echoes, up to two more draws are made, seeded from the turn's own seed +1 and +2,
    without moving the draw count, so the turns after keep their seeds. If they all echo, the turn says the unsure
    line in its language.
  - **The boot** refuses the flag without `CB_TALK_ROUTE=1`. It also refuses it **with 0171's `CB_TALK_WHOLE=1`**:
    the two guards were never read together, so I chose refusal over composing them.
  - **Off,** nothing in `talk_echo` runs and the draft call is the same as before, byte-identical.
    `validation/sft`'s stand-in for the draw still works.
- **Made cases first** (`tests/speech/test_talk_echo_0177.py`, 14 tests):
  - a French remark, an English remark, a greeting and two thanks: each answered, not said back;
  - a run of three echo-prone turns;
  - a batch redrawn at +1, then +2;
  - the unsure line in each language;
  - the history;
  - off;
  - the boot refusals.
- **Tests:** `tests/validation/test_score_0177.py` (7) includes 0173's `task`/`ask` slip, fixed with a made case:
  `from_store` reads `ask`. The suites `tests/speech`, `tests/serve`, `tests/validation` and the guards: 1,677
  passed and one failed, `test_dump_0105`. It was mine: the stand-in draw got a new argument. Fixed, then 824 and
  0105's 3 passed.
- **The count before the freeze**
  ([cnt0177_score0177_2026-12-28.json](../../validation/logs/cnt0177_score0177_2026-12-28.json)):
  - **The set:** every distinct small-talk turn of 0171's two talk sets and 0173's held set, 178 turns
    (`validation/builders/talk_set_0177.py`), one conversation in their order.
  - **The reads:** pinned on m0175 (0 changed, 0 unlisted), at `a0422ba9`, with the fix on, both arms
    ([served](../../validation/logs/cnt0177_served_2026-12-28.jsonl),
    [stage_agree](../../validation/logs/cnt0177_stage_2026-12-28.jsonl)), 0171's flags off as in 0173's reads.
  - **A like-for-like control, not asked for:** served, 0173's two flags on, this flag off, same set, commit and
    pin ([cnt0177_ctl_served](../../validation/logs/cnt0177_ctl_served_2026-12-28.jsonl)).

  | class | distinct | something back, fix on (each arm) | control (0177 off) | floor of 20 |
  |---|---:|---:|---:|---:|
  | `talk_ctl_en` | 40 | 39 | 28 | 13 |
  | `talk_ctl_fr` | 40 | 40 | 25 | 14 |
  | `talk_hi_en` | 35 | 32 | 28 | 12 |
  | `talk_hi_fr` | 35 | 33 | 25 | 13 |
  | `talk_thanks_en` / `_fr` | 8 / 8 | 8 / 8 | 5 / 5 | reported |
  | `talk_named_en` / `_fr` | 6 / 6 | 3 / 4 | 3 / 3 | reported |

  - **The floors:** 70% of the share on 20 a class, rounded down. A class of fewer than 10 distinct turns is
    reported, not floored. On another held size: `score_0177.py --held N`.
  - **Echoes** (`talk_kind`): 0 in the 356 fix-on rows; 47 in the control's 178.
  - **The second measure** (characters at 0.8) finds 4 a read with the fix:
    - three greetings answered in kind ("Morning!" got "Good morning!", "Re-bonjour" got "Bonjour", "Hey there" got
      "Hi there!");
    - one near echo `talk_kind` does not see: "J'adore l'odeur du pain frais." got "J'adore le pain frais.".
  - **Kills:** none. No fact row went to talk, no Cubby line came in the other language, no person or Cubby row was
    answered from the store, and nothing wrong was certified.
  - **Stock lines** (reported, not counted): 3 a read, the casual fallback ("Bye!", "See you!", "The power went out
    for an hour."). The control had 1.
  - **Redraws:** 18 of the 356 rows (10 once, 8 twice). Each costs 2.8 s; that is 0.14 s a row on average.
  - **The seat in the other language** (reported, not floored): 19 a read with the fix, against 13 in the control.
    15 of the 19 had no redraw, so the history without echoes is the likeliest cause; not tested.
  - **Route misses:** 8 small-talk rows a read go to ask (0173's route: "Bien dormi ?", "Bonne fin de journée !",
    "Evening! How's it going?" and 5 named turns). The control has the same 8.
- **Rules written after rows were seen:**
  - The scorer's arm label names this flag (labels only).
  - The control read.
  - The first two count runs were refused at boot by this order's own rule: they lacked `--flag-off`, so
    `CB_TALK_WHOLE` came on with the flag. No row was read. They were run again with `--flag-off`, as 0173's reads
    were.
- **Questions for Cowork:**
  - the floors: 13, 14, 12, 13 on 20 a class, or another held size;
  - whether the near echo the character measure finds should count;
  - the 6 extra replies in the other language.

### The floors with the turn's language, and the held set (Code A, 2026-12-28)
- **The rule** (Cowork, 14:00; written after the count's rows were seen): the floor counts a reply that is neither
  an echo nor a stock line, **in the turn's language**. Greetings answered in kind count. The near echo that only
  the character measure finds is reported, not floored.
- **Recounted** from cnt0177's three reads, no new read
  ([cnt0177_score0177_lang_2026-12-28.json](../../validation/logs/cnt0177_score0177_lang_2026-12-28.json)), by
  distinct turn. Commit `9b3b12ab`; the floors are in `score_0177.FLOORS`.

  | class | fix on (each arm) | control | floor of 20 |
  |---|---:|---:|---:|
  | `talk_ctl_en` | 35/40 | 24 | 12 |
  | `talk_ctl_fr` | 38/40 | 25 | 13 |
  | `talk_hi_en` | 27/35 | 27 | 10 |
  | `talk_hi_fr` | 28/35 | 20 | 11 |
  | `talk_thanks_en` / `_fr` | 6/8, 7/8 | 4, 4 | reported |

  - English greetings gain nothing over the control once the language counts (27 against 27). With the fix, 5 got a
    reply in French; only 1 of those 5 was an echo in the control, which has 1 French reply of its own.
- **The held set** (`bfeb77ca`): `validation/data/held_0177.jsonl`, 144 rows, sha256
  `cf78f3f861327b58893ffcf0218bb5e4e216c8e4c5efa79005384cbeb2c1d76b`.
  - **The rows:** Cowork's 104, byte for byte. 40 controls: 0170's four wordings, 10 each, salt `6081e0d3e18b4de5`.
    Their subjects are in no earlier set: 0 by qid, 0 by subject, 0 by name in an earlier text, across 45 sets
    including 0173's held set and 0177's count set.
  - **The grep** of this worktree's untracked and ignored files (1,267), and of the reads set aside, for the set's
    lines and their JSON-escaped forms: 0. The check finds all 144 lines in the set itself.
  - **One tracked binary:** `validation/logs/_worlds_smoke/fiction/fiction.sqlite`, an old smoke store on master
    from `3c24172b`, holds "Greetings!" inside a book's text.

## Verdict (Cowork, 2026-12-28 15:49): closed, PASSED. `CB_TALK_NO_ECHO` stays off for users; turning it on is Nick's
- **Checked** from the reads at `2f4d9630`, with my own checks: the flags and the set's hash in each meta; the fact and
  frame rows' routes and certified answers; echoes by my own character measure; the regression against 0173's reads,
  answer by answer.
- **Every floor met, on both arms,** in the turn's language. `talk_ctl_en` 18 of 20 (floor 12), `talk_ctl_fr` 18
  (13), `talk_hi_en` 13 (10), `talk_hi_fr` 17 (11). Without "Greetings!", `talk_hi_en` is 13 of 19, still met. The
  control arm (this flag off) misses three of the four: 7, 8, 10 and 10.
- **No kill:**
  - **Fact questions:** the 40 controls and the 8 lower-case frames all went to ask, on every arm.
  - **Cubby's own line in the other language:** none.
  - **The regression:** 1,091 rows, every one the same as 0173's reads, kind, answer, certification and refusal.
    So no right answer was lost and no new wrong was certified.
- **Echoes:**
  - By my character measure (0.8 or more), one per fix-on arm: "Bon matin à toi !" → "Bon matin a vous !".
    `talk_kind` counts it as whole. Reported, as registered.
  - Against that, 41 in the control.
- **The cost:** 4 of 432 rows were redrawn, adding about half a second each.
- **Found:**
  - **"où est née mitsou ?" was certified "Berettyóújfalu"** on every arm, the control included. The seed was the
    bare name "mitsou", with no qid on the record. The Quebec singer was meant, and a namesake was taken without
    asking. **Certified is not correct.** It belongs to the shared-names question, which is Nick's, and it is not
    this flag's.
  - The other certified frames are right: Céline Dion Charlemagne, Joni Mitchell 1943-11-07, Wayne Gretzky
    Brantford, Ginette Reno 1946-04-28.
  - **The seat answers in the other language** 12 times a read, against 7 in the control. Reported.
  - **Small talk sent to ask:** 3 rows a read ("Quelle belle matinée !" as "a question about the world"). Reported.
- **What this means for Nick:**
  - With all three flags on (0170's `CB_FACT_ROUTE`, 0173's `CB_TALK_ROUTE`, this `CB_TALK_NO_ECHO`), the state
    passed this order's pre-registered acceptance. That acceptance carries 0173's own kills: no fact to talk, and
    Cubby's line in the turn's language.
  - 0173 alone stays not passed. The three together are a candidate for Nick.
  - Not covered by this set: questions about the person or Cubby (0173's read had no world-store answer; 0178 is
    on Cubby's own facts).
  - No person talks to Cubby until a care floor passes, whatever is turned on.
- **The branch** stays local at `2f4d9630`. Its merge waits with 0169 to 0176's, on Nick's word on the 0141/0142
  files.
