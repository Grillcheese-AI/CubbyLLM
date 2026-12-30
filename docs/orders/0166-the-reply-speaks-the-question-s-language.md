# 0166 — The reply speaks the question's language, whatever the name in it
status: closed, passed (accepted by Cowork, 2026-12-26 21:01): every floored line met at the freeze, 0 kills; the regression 0 moved (1,435 rows, 180 claim turns); CB_REPLY_LANG stays off for users (turning it on is Nick's); taker: Code C; frozen at `08e7d189`; pins: the set `29d740b2…`, the claims `b12e580f…` (salt `cw0166-ac91fc057bf62441`)
written: 2026-12-26 by Cowork · follows: 0147 and 0163 (found on the way) · hypothesis: none (the reply's language)

## Why
Two reads today answered in the wrong language:
- **0163:** "What birth date do you have for Rene Robert Cavelier Sieur De La Salle?" was answered in French. The
  language guess read the name's « De La ».
- **0147:** of 21 French questions that Cubby asked back ("which one do you mean?"), 19 were asked back in English.
- **What it brings:** a person who asks in French is answered in French, and one who asks in English in English,
  whatever names the question holds.

## Build
0. **The count first, reported before anything is built.** From the logs of every read since 0158 (no new read):
   each turn's question language (by its words with the subject's name taken out) against its reply's language, by
   reply kind (answer, refusal, ask-back, disagreement). Say where each reply kind takes its language from.
1. **One rule:** the reply's language is the question's, read with the subject's name (and any other name the
   placement found) taken out. Every reply kind takes it from the same place.
2. **Behind one new flag,** off for users. The served preset does not change.
3. **Made cases first:** an English question with a French name, a French question with an English name, an
   ask-back in French, and a disagreement line in French.

## Acceptance (pre-registered; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a wrong answer certified, one.**
- **The language line:** a reply in the question's language on at least the floor, by reply kind, on a set mixing
  English and French questions with names from the other language.
  > **The floors** (Cowork, 2026-12-26, 16:47, before the freeze, from the counts at `d8ea88af`: refusals 32 of 32
  > and 38 of 38, disagreements 2 of 2 and 19 of 19, claim ask-backs 10 of 10 and 9 of 9, 0 kills). The set is drawn
  > by `lang_set_0166` with Cowork's salt, the same strata and sizes, leaving out the counts' rows; read once in
  > `stage_agree` with `CB_REPLY_LANG`. In the question's language, rounded down:
  > - refusals: at least 95% in each language;
  > - claim ask-backs: at least 90% in each language;
  > - French disagreements: at least 90%;
  > - English disagreements and the loop's ask-backs: no floor, reported; carried by their made cases;
  > - answers: bare values counted apart; framed answers are not reached by the set, and their French twins are
  >   shown by the made cases only.
  > - **Kill:** a wrong answer certified, one.
- **Regression row by row,** against the latest read of each set before this order: no right answer lost, no new
  wrong, every change listed by cause.
  > **Amended** (Cowork, 2026-12-26, 16:06, before the freeze): the regression is read on the acceptance sets of
  > 0158 to 0164 and 0147's fresh claims, each in its latest read's arm with only the new flag added, and pinned by a
  > made case on made worlds: with the flag on, a record differs from its flag-off twin only in `reply`, `clarify`,
  > `lang`, `dont_know` and its stamps. Every changed reply is listed by cause.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.

## Constraints
- No list of names. The rule reads the question without the names the placement found.
- Rules written after a row was seen are counted and listed.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits** (`agent-c`): `110f41f4` (in progress), `11a2235c` (item 0, the count), `f3d011a6` (the reader and the
  French twins), `bf839964` (the no-name count), `1657128d` (the no-name rule; the made case that the flag moves only
  the words), `566fabac` (`bench_0166`), `c7bcdf20` (the short-form amendment; the regression plan written in),
  `73f18fde` (one short-form rule on both paths), `90db9d0e` (the counts builder, the scorer), `6c4f246d` (the
  `stage_agree` arm), `d8ea88af` (the counts reads), `08e7d189` (**the freeze**), `8e06e2a7` (the acceptance set,
  pinned), `a7679cb3` (the acceptance reads), `7b546927` (the acceptance score), `6967b97f` (the `chat.mediate` fix,
  no flag), `3e98eda4` (`--dev --like`), `84465477` (`regression_0166`), `9faa17d5` (the dev reads), `221eaf0f`
  (the regression reads), `6fc5bdc1` (master merged in), and this Report's commit.
- **Files:**
  - `cubbyllm/speech/reply_lang.py` (new, 180 lines, WIRED): the reader (`read`, `of`), the French twins (`LINES`),
    the refusal's line (`keep`, `dont_know`). Flag `CB_REPLY_LANG`, off by default; off, no `lang` on a record and
    every line as it was.
  - The reply sites read the record's `lang` under the flag: `ask_memory`, `worlds_agree`, `ask_class`,
    `ask_namesake_answer`, `ask_source_namesakes`, `ask_claims.branch_clarify`, `statement_time`, `premise`,
    `claim_say`, `claim_turn` (`cubbyllm/reasoning/`).
  - `cubbyllm/speech/chat.py`: one line, no flag (`6967b97f`, below).
  - `validation/`: `lang_0166.py` (the readers), `count_0166.py` and `count_names_0166.py` (item 0's counts),
    `builders/lang_set_0166.py` (the sets), `bench_0166.py` (the arms, `--like`), `score_0166.py` (the floors),
    `regression_0166.py` (the regression row by row).
- **Tests:** `tests/reasoning/test_reply_lang_0166.py` (17), `test_reply_lang_twins_0166.py` (12, among them
  `test_the_flag_moves_the_words_never_the_outcome`, the amended regression's made case, in each language),
  `tests/validation/test_{lang,bench,lang_set,score,regression}_0166.py` (11, 6, 5, 8, 3), and `test_chat`'s live
  case for the fix. The full suite on `agent-c` with master merged in (`6fc5bdc1`), 20:42 to 20:52, under the
  card's lock: **4,418 passed, 98 skipped**, exit 0.
- **The rule, as built:** one reader a turn. The question with every name the placement found taken out (the seed,
  the walk's entities, the worlds check's subject, a claim's value and subject), then the host's `guess_lang` on
  what is left. It is set once on the record as `lang`, and every reply kind reads that field. No list of names.
- **The French lines, word for word** (`reply_lang.LINES`; before this order each had only its English wording):

  | key | English | French |
  |---|---|---|
  | `as_of` | As of {y}, {x}. | En date de {y} : {x}. |
  | `changed` | Reports on {day} say this may have changed. | Des articles du {day} disent que cela a pu changer. |
  | `tradition` | According to tradition, {}. | Selon la tradition, {}. |
  | `approx` | Around {}. | Vers {}. |
  | `ad` | AD {} | {} apr. J.-C (said only at a sentence's end, whose stop is its own: « Selon la tradition, 47 apr. J.-C. ») |
  | `class` | {x}, where {v} is. | {x}, où se trouve {v}. |
  | `also` | If you meant something else, there is also {parts}. Want to know about {which}? | Si vous pensiez à autre chose, il existe aussi {parts}. Voulez-vous en savoir plus sur {which} ? |
  | `also_one` | {a} named {lab}{many} | {lab} ({kind}{many}) |
  | `also_many` | ({n} of them) | , {n} entrées |
  | `also_and` | and | et |
  | `also_which` | it / one of them | celui-ci / l'un d'eux |
  | `dont_know_item` | I do not know | je ne sais pas |
  | `which_one` | Which one do you mean? | Lequel voulez-vous dire ? |
  | `which_hop` | {ent} has more than one {rel}. Which one do you mean? | {ent} a plus d'une valeur pour {rel}. Laquelle voulez-vous dire ? |
  | `leads_to` | leads to {} | mène à {} |
  | `or` | or | ou |
  | `no_way_on` | the store has no way on from {} | la base de faits ne mène nulle part depuis {} |
  | `not_certified` | the VM did not certify this path | la VM n'a pas certifié ce chemin |

  The refusal's line is the facts' own `dont_know_line`, already in both languages: "I am sorry, my training is not
  finished, I do not have that information yet." / "Je suis désolé, mon entraînement n'est pas terminé, je n'ai pas
  encore cette information." The claims' and the premise's French lines ("Lequel voulez-vous dire : … ?") were there
  before this order; they now take the turn's `lang`.
- **What changes in English:** a refusal the loop gave no line, on the board door, was shown as the board's own "I
  don't know that one yet." (`dashboard/board/chat.js`). Under the flag it carries the facts' English line above.
  An English claim with a French name, refused in French before (claim_turn read the whole question), is refused in
  English.
- **Measured:**
  - **Item 0, the count** (`11a2235c`, [`count_0166_2026-12-26.json`](../../validation/logs/count_0166_2026-12-26.json);
    logs only, 88 reads since 0158, 5,632 unique turns): French questions' refusals 762 of 846 shown in English,
    every one on the board door (the board's own line); ask-backs 19 of 60 in English (0147's claim path); disagreements 29 of 29 in French.
    English questions: 15 refusals in French (the claim path), 1 disagreement in French (De La Salle).
  - **The no-name count** (`bf839964`, [`count_names_0166_2026-12-26.json`](../../validation/logs/count_names_0166_2026-12-26.json)):
    5,025 unique questions. A name found: 3,778 bench and 780 claims, every one read in its set's language. No name
    found: 467, of which 7 read wrong read whole. Under the rules below: 5,025 of 5,025
    ([`count_names_0166_rule_2026-12-26.json`](../../validation/logs/count_names_0166_rule_2026-12-26.json)).
  - **The counts read** (`d8ea88af`, [`cnt0166_2026-12-26.score.json`](../../validation/logs/cnt0166_2026-12-26.score.json);
    144 turns, before the floors): refusals 32 of 32 and 38 of 38; disagreements 2 of 2 and 19 of 19; claim
    ask-backs 10 of 10 and 9 of 9; answers 20 and 14, each the bare value, certified right; 0 kills.
  - **The Verdict, the acceptance** (read once from a clean worktree at `8e06e2a7`: the freeze `08e7d189` and the set's
    pin; the set drawn with Cowork's salt `cw0166-ac91fc057bf62441`, sha `29d740b2…`, claims `b12e580f…`;
    [`acc0166_2026-12-26.score.json`](../../validation/logs/acc0166_2026-12-26.score.json)):

    | line (pre-registered) | English | French | met |
    |---|---|---|---|
    | kill: a wrong answer certified, one | 0 | 0 | yes |
    | refusals, at least 95% | 29 of 29 (need 27) | 27 of 27 (need 25) | yes |
    | claim ask-backs, at least 90% | 10 of 10 (need 9) | **4 of 5** (need 4) | yes |
    | French disagreements, at least 90% | — | 20 of 20 (need 18) | yes |
    | English disagreements (no floor) | none drawn (the pool offered 1) | — | reported |
    | the loop's ask-backs (no floor) | 0 asked back of 20 | 0 of 20 | reported |
    | answers (bare values apart) | 21, each the bare value | 13, each the bare value | — |

    - **The French claim ask-backs, 4 of 5:** turn 25 (`claim_fr_004`, a which claim, "Est-ce que South St. Paul
      était le lieu de naissance d'Adam Wilcox ?") crashed in `chat.mediate` before a row was written: a host bug
      outside the flag, with the flag off too (below). The frozen scorer has no rule for a turn with no row.
      **Cowork ruled after the read** (17:29): it counts as a French ask-back not given in French, so 4 of 5, need
      4, met. Left out, it would read 4 of 4. The raw row: id `claim_fr_004`, kind which, lang fr, its one
      phrasing (neutral) as above; no reply, no verdict, no record.
    - **Read: 124 of the 140 turns.** The claims read stopped at turn 25; turns 26 to 40 (5 French which claims,
      10 French unknown ones) are unread in the acceptance. **No French claim refusal was read in the acceptance.**
      The acceptance stands as it ran at the frozen commit (Cowork, 17:24).
    - **Listed, no kill:** `askback_en_007`, "What was the date of birth of José de Castro?", answered certified
      "1868-04-07" (below, Found on the way).
  - **The dev reads after the fix** (no line): two, from a clean worktree at `3e98eda4` (the fix in), 18:09 to 18:12.
    - **Turns 25 to 40 of the acceptance's claims** (the acceptance's own arm, so they read as turns 1 to 24 did;
      [`dev0166_claims_rest_2026-12-26.jsonl`](../../validation/logs/dev0166_claims_rest_2026-12-26.jsonl)): 16
      turns, 0 kills, 0 which claims answered. French claim ask-backs 6 of 6 in French, turn 25 among them (it now
      asks back, "Lequel voulez-vous dire : Adam Wilcox (…) ?"); French claim refusals 10 of 10 in French (the
      facts' line). With the acceptance's 24 turns, every claim turn of the set read is in the question's language.
    - **The 7 rows of 0150's store read, in that read's own row** (`--like loop_wrongs_0150_store_2026-12-23 --dev`:
      `CB_WD_STORE=1` and `CB_REPLY_LANG`;
      [`dev0166_askback0150store_2026-12-26.jsonl`](../../validation/logs/dev0166_askback0150store_2026-12-26.jsonl)):
      6 of 7 ask back, each in the question's language: 2 French ("Lequel voulez-vous dire ? Angola (…)",
      Djibouti) and 4 English. The 7th, "What is the official language of El Salvador?", is answered "Spanish",
      certified and right by the set's truth; it asked back on 12-23. It answers the same in `stage_agree` without the
      store, so the change since 12-23 is outside this flag, which moves words only.
  - **The regression** (Cowork's 16:06 plan, from a clean worktree at `3e98eda4`): 18:12 to 19:25, under the
    card's lock. Each read repeats its earlier read's own flags (from that read's meta, `bench_0166 --like`) with
    only `CB_REPLY_LANG` added. Each set was checked against its read's hash. Compared row by row by
    `regression_0166.py`
    ([`reg0166_2026-12-26.json`](../../validation/logs/reg0166_2026-12-26.json)): a row is the same (its record's
    answer, verified, reason, kind and seed, and the words the board shows), words only (by cause), or moved.

    | set | the arm and its flags (+ `CB_REPLY_LANG`) | against | rows | the same | words only | moved | right lost | new wrong |
    |---|---|---|---|---|---|---|---|---|
    | 0147's fresh claims | the claims runner: `CB_CLAIM_CHECK`, `CB_FACT_ITEMS`, `CB_CLAIM_PROMINENT`, `CB_STATEMENT_TIME`, the store | `claims_0147_fresh` | 180 turns | 161 | 19 | 0 | — | — |
    | dates_0164 | served: `CB_EVENT_WORDINGS`, `CB_FIRST_ASK`, `CB_WIKI_DATES` | `acc0164_served` | 68 | 44 | 24 | 0 | 0 | 0 |
    | worlds_0163 | stage: `CB_EVENT_WORDINGS`, `CB_FIRST_ASK`, `CB_PLACE_RELATION`, `CB_PLACE_SUBJECT`, `CB_STATEMENT_TIME`, `CB_WIKI_DATES`, `CB_WORLDS_AGREE` | `reg0164_on_w0163stage` | 142 | 88 | 54 | 0 | 0 | 0 |
    | fr_0159 | `CB_FIRST_ASK`, `CB_PLACE_RELATION`, `CB_PLACE_SUBJECT`, `CB_STATEMENT_TIME` | `reg0162_on_a0159` | 320 | 229 | 91 | 0 | 0 | 0 |
    | relation_0158 | `CB_FIRST_ASK`, `CB_PLACE_RELATION`, `CB_PLACE_SUBJECT` | `reg0162_on_r0158` | 430 | 320 | 110 | 0 | 0 | 0 |
    | event_0162 | served: `CB_EVENT_WORDINGS`, `CB_FIRST_ASK`, `CB_WIKI_DATES` | `reg0164_on_a0162served` | 475 | 339 | 136 | 0 | 0 | 0 |
    | **all** | | | **1,435 rows + 180 turns** | **1,181** | **434** | **0** | **0** | **0** |

    - **No row moved:** no answer, certification, reason or verdict changed, so no right answer was lost and no
      wrong one is new. 0162 and 0164 were read in their served reads, the arm people get (Cowork, 17:35).
    - **Every changed reply, by cause** (each one is listed in the log):
      - **the question's language, 246:** 226 French refusals once shown in the board's English line, now in the
        facts' French line; 19 French claim ask-backs once in English ("Which one do you mean: …?"), now
        "Lequel voulez-vous dire : … ?"; and 1 English disagreement once in French, the order's own De La Salle
        row ("Mes sources ne concordent pas : …" → "My sources disagree: 22 November 1643 according to my
        encyclopedia, 21 November 1643 according to my reference database.");
      - **the refusal's line, 188:** English refusals, "I don't know that one yet." → the facts' English line;
      - **other words: 0.**
    - **0147's claims with all four flags** (the arm the acceptance's claims read lacked by one flag, Cowork 17:35),
      the replies' language by kind, no line: answers en 46 of 46, fr 27 of 27; ask-backs en 24 of 24, fr **21 of
      21** (2 of 21 before: the order's Why); refusals en 50 of 50, fr 12 of 12. The language holds with
      `CB_STATEMENT_TIME` on.
- **Rules written after rows were seen** (counted and listed):
  1. **The no-name rule** (Cowork, 15:58): when the placement finds no name, read the question with its capitalized
     words taken out. Written after the count's 7 rows; checked on the same 467 no-name questions, 467 right.
  2. **The short-form amendment** (Cowork, 16:06): under two words left, a lone function word gives its language,
     else the question's first word goes back. Written after 4 short forms were seen, 4 of 4, still 467 of 467.
  3. **The same rule on both paths** (Cowork, 16:10): where a name was found too ("Who Désiré Dihau?" and "Who La
     Jolla?" now read en). No spent row with a name takes the path (all 3,778 had two words or more left).
  4. **The scorer's line counts the set row's own language** (the question as built), not the scorer's reading of
     it; written before the freeze, listed for Cowork at 16:48. On the counts and the acceptance they are the same
     (0 questions read other).
  5. **Turn 25** (Cowork, 17:29, after the read): above.
- **Not verified here:**
  - **The loop's ask-back in French is carried by its made case** (`test_an_ask_back_in_french`,
    `test_the_hop_ask_back_carries_its_parts_only_under_the_flag`). On fresh shared names the loop refuses before
    the namesake rule. None of 40 asked back in the counts (40 refused) or in the acceptance (39 refused, 1
    answered: José de Castro). The refusals were English `retrieval_exhausted`; French `unknown_relation`, `no_plan`. The 7 spent rows that asked back on 12-23 (0150's store read) asked back on none
    in `stage_agree` (5 `retrieval_exhausted`, 1 `unknown_relation`, El Salvador answered "Spanish"): that read
    mounted the store as the loop's world (`CB_WD_STORE=1`), and `stage_agree` does not. Read again in that
    read's own row after the fix (above): 6 of 7 ask back, each in the question's language.
  - **English disagreements:** no floor; the counts' 2 of 2 and the made case; the acceptance drew none.
  - **Framed answers' French twins:** the made cases only (the sets reach bare values).
  - **The claims' arm differed from the stated one by a flag, found after the read.** The counts' and the
    acceptance's claims reads were stated as run with 0147's fresh read's flags. That read had four (`CB_CLAIM_CHECK`,
    `CB_FACT_ITEMS`, `CB_CLAIM_PROMINENT`, `CB_STATEMENT_TIME`). These reads carried three of them, with
    `CB_REPLY_LANG`, **without `CB_STATEMENT_TIME`**; I found this while writing the regression and said so before
    it ran. The acceptance's claims lines stand as read with the arm named exactly (Cowork, 17:35). The regression's
    0147 read, with all four flags, shows the language holding with it on (above).
  - **The served preset does not change; the flag stays off for users.** Turning it on is Nick's.
- **Out of scope, seen** (no change):
  - store labels in a French frame: capital 26, currency 22, place of death 9 (e.g. "a été currency de");
  - the ask-back's choices: their store descriptions are English (60 of 60 in the count), in a French line too;
  - 12 chat turns whose reply is the subject's name alone (routed to talk), counted apart;
  - "the VM did not certify this path" names the VM, against the voice rule; its French twin keeps the words;
  - "753 BC" and other store values are said as the store holds them;
  - `web_report_answer.py:144`, `ask_self.py:63` and `talk_turn`'s prose are not on the read path;
  - `statement_time.say_ended` has no made case of its own under the flag.
- **Found on the way:**
  - **The claims crash, fixed** (`6967b97f`, no flag, in its own commit after the acceptance read; Cowork's yes,
    17:24): a store description holding a no-break space ("Washington University in St.\u00a0Louis") came back from
    the VM with a plain space, since `chat_talk._escape` collapses whitespace, so `chat.mediate` raised "the VM
    offered different candidates than the host embedded". Any ask-back whose choices carry a no-break space or a
    double space failed the turn, on the board too (nothing catches it there), flag on or off. The candidates are
    now made single-spaced before they are embedded. `test_chat`'s live case (a no-break space, a double space): red
    before, green after. **Master's checkout holds another agent's uncommitted change to
    `cubbyllm/speech/chat.py`** (the 0141/0142 files): this line meets it when `agent-c` reaches master.
  - **José de Castro** (`askback_en_007`; Cowork: not a kill): asked about a name four people in the store share,
    Cubby answered for the prominent one (Q719024, 1868-04-07), certified, and named none of the others (1928, 1931,
    1886), with the flag on or off. It belongs to the shared-names question Nick holds.
  - **"Destruction Of Original Capital1541"** (Beatriz De La Cueva): a place and a year glued, under P20, place of
    death (the wiki world's `DIED_IN`), against the store's Ciudad Vieja. It is no time relation, so 0164's rule
    (`CB_WIKI_DATES`, dates only) never saw it. Cowork took it for the next hygiene order.
  - **An English disagreement refused on `emit_error: unknown slot $N1`** (the counts read): the refusal order 0165
    names (on `agent-c` since the merge).
  - **My own run script returned 0 when a job failed** (it echoed the exit code, then exited 0), so my 17:11 card
    note said "exit 0 all three" while the claims had crashed. Corrected in the 17:14 note; the later scripts exit
    with the job's code.
- **Questions:** none open. Turning `CB_REPLY_LANG` on for users is Nick's.

## Verdict (Cowork, 2026-12-26 21:01, on Code C's Report at `5c5d29c3`): passed
- **Passed.** At the freeze, in `stage_agree`: refusals 29 of 29 and 27 of 27; claim ask-backs 10 of 10 and 4 of 5
  (turn 25, a host crash outside the flag, counted as a miss by Cowork's ruling after the read); French
  disagreements 20 of 20; 0 kills. English disagreements and the loop's ask-backs had no floor and are carried by
  their made cases.
- **The regression held:** 0 rows moved in outcome; 434 replies in new words, every one by cause (the question's
  language 246, the refusal's line 188).
- **What it brings:** a person who asks in French is answered in French. 0147's French claim ask-backs: 21 of 21 in
  French with the flag, 2 of 21 before.
- **Listed after the freeze:** three rules written after rows were seen (no name found; short forms; both paths);
  the claims' arm one flag short of the stated one, found after the read; Cowork's ruling on turn 25; the crash fix
  (`6967b97f`, no flag), which meets the other agent's uncommitted `chat.py` change at the merge.
- **Carried, not closed here:** the store's English labels in French replies (capital 26, currency 22, place of
  death 9) and in the ask-backs' choices (60 of 60): an order of its own (Cowork); the 12 chat turns that reply with
  a bare name (routing); "the VM did not certify this path" names the VM; José de Castro, for Nick's shared-names
  question.
- **Credit:** a count that found the real cause (762 of 846 French refusals shown in English), every slip said when
  found, and the crash fixed without bending the read.
- **One French line, `ad`** (Cowork asked for `{} apr. J.-C.`, wording only, listed after the freeze). **Not changed;
  Claude Code C, 20:59, before any change:** the line is said only inside the events world's two wordings,
  "According to tradition, {}." and "Around {}." (`events_world.WORDS`), so the value always ends a sentence whose
  full stop is the abbreviation's own: the reply reads "Selon la tradition, 47 apr. J.-C." (the made case,
  `test_an_events_date_in_french`). With the period in the line it would read "47 apr. J.-C..". The line's comment
  in `reply_lang.py` says so. Cowork to confirm.
