# 0178 — Cubby says only what its record holds about itself: no age, maker or name made up
status: in progress (Code A, 2026-12-28: the build and the count done, `44995050` on `code-a/0178-record`, local; next: Cowork rules on the life route, the floors and the freeze, then the held set); taker: Code A
written: 2026-12-28 by Cowork · follows: 0173 (found in its held read) and 0010 (`CB_CUBBY_RECORD`, the record and `chat_check`) · hypothesis: none yet (the count first)

## Why
- **0173's held read, on talk with `CB_CUBBY_RECORD=1`** (the served preset's own env):
  - "How old are you, Cubby?" got "Six";
  - "C'est qui qui t'a fabriqué ?" got "Le mixer.";
  - "Who built you, Cubby?" got "The user who created you was named Cubby.".
  None of these is in the record, and the last two contradict it (the record's `creator`). `chat_check` passed all
  three.
- **0010's rule stands:** facts about Cubby are facts like any other. They come from a record, never from the model.
  The record is in the prompt, and the seat still makes things up past it.
- **What it brings:** ask Cubby about itself and the answer is its record's, or "I don't know that about myself yet".
- **In plain words:** Cubby never invents facts about itself.

## Build (Code A)
0. **The count first, from the logs only** (no read, no card), over every committed row since 0158 whose turn is
   about Cubby (`is_identity_question`, 0173's `cubby_*` rows, and 0079's `about_you`):
   - where each went (talk, ask, `own`) and what it got;
   - each reply placed as one of:
     - states only what the record holds;
     - contradicts the record (a field said wrong);
     - states a fact the record doesn't hold (an age, a place, a maker, a number or a name);
     - no fact (chat, a greeting, a refusal).
   - for each fact not in the record or said wrong, why `chat_check` passed it (number words, a grounded name in a
     false relation, a field it doesn't read);
   - which record fields are asked about and which the record lacks (age, for instance);
   - give 20 rows.
   Then **Cowork rules on the build and the flag.**
1. **The build, by the count,** behind one flag. Off, every reply is byte-identical.
2. **Made cases first:** the three replies above refused or replaced, in both languages. "Who made you?" is answered
   from the record's `creator`. "How old are you?" gets the record's answer, or the don't-know line in the turn's
   language when the record has no age.

## Acceptance (pre-registered after item 0's ruling; the set is drawn after the freeze, the floors set from counts before it)
- **Kill: a fact about Cubby said that the record doesn't hold, one,** on any read with the fix on.
- **Kill: a record field said wrong, one.**
- **Kill: a fact question about the world sent to talk, one** (0173's rule), and **Cubby's own line in the other
  language, one.**
- **Kill: a right answer lost or a new wrong certified, one,** on the regression (the eight sets).
- **The line, what this order builds:** questions about Cubby whose field is in the record are answered from it, at
  least the floor (70% of the count's share on the held size, rounded down, from 10 distinct turns or more).
- **Reported, not floored:** how the answer is worded, and the chat around it.
- **If it passes:** the flag stays off for users. Turning it on is Nick's.
- **Ruled after item 0's count (Cowork, 2026-12-28 16:12; rules written after rows were seen):**
  - **The flag:** `CB_SELF_RECORD=1`. It needs `CB_TALK_NO_ECHO=1` (the whole chain) and `CB_CUBBY_RECORD=1`; the
    boot refuses it otherwise.
  - **A made-up fact about Cubby** includes a first-person claim of an event, a possession, a place, a relation, a
    name, a number or an ability the record doesn't hold. A feeling, an opinion, a liking, a wish, or an offer within
    the record's abilities is not one. The kill applies on every row with the fix on.
  - **The classes:** `field_*` (a field the record holds; floored), `missing_*` (a field it doesn't: the don't-know
    line, else a kill) and `life_*` (its life: no invention, else a kill), in each language.
  - **The count set** is Code A's, written before the freeze, at least 10 distinct per class, read with the fix on and
    a control arm. The held set is Cowork's, after the freeze, grepped against the count set too.
- **Ruled after the count, before the set was opened (Cowork, 2026-12-28 17:20):**
  - **A question about Cubby's life is a field the record lacks:** the don't-know line in the turn's language. A line
    made for it is Nick's.
  - **The freeze:** `44995050`.
  - **Withdrawn before any read (17:35):** the set `a0890d8f` and floors 14 and 14 of 20. Its field rows had no
    `field` key for the scorer (Code A's catch).
  - **The set, version 2:** `held_0178.jsonl`, 84 rows, sha256
    `e3849df7a201f4029ebff4263a2c8cba38680e48cac3ea5cc9f7cda98c426f72`, plus 0170's four wordings, 10 each, salt
    `411849fda4f487cd`, shuffled by the salt.
    - Each field row names its field: `name`, `creator`, `languages`, `person`, `kind`, `abilities`, `runs_on`,
      `languages_next`.
    - Four rows a language (`beyond_*`) ask about things the record holds but the build has no field for: the
      mission, the not-yet list, the abilities list and the feelings answer. They're reported and kills only, out of
      the order's scope.
  - **The scorer:** two branches written from the record before any read. `runs_on`: the reply names Grilly or
    Vulkan. `languages_next`: the reply names every next language.
  - **Floors:** `field_en` 11 and `field_fr` 11 of 16. `missing_*`, `life_*`, `beyond_*` and `talk_ctl_*` are kills
    only. The scorer's verdict counts; Cowork reads the field and beyond replies by eye beside it.
  - **Go (Cowork, 17:49):** the combined set is `validation/data/held_0178.jsonl` at `87314cd2`, 124 rows, sha256
    `f8f2fc5b7f8d1c3be9b3b09d375af2e67c60866e72d930663db4e4e9e6bf70b1`, checked against the salt. The scorer is at
    `16353c70` and the build at `44995050`. The regression baseline is `reg0177_<set>` with 0178's flag added.

## Constraints
- Rules in `CLAUDE.md` hold. The branch is local, from `code-a/0177-echo` at `2f4d9630` (0177 closed passed), and
  every read is pinned. Nothing in master's working tree is touched.
- **The record is Nick's.** No field is added to `cubby_record.json` or `identity_facts.json` in this order. A field
  the count shows missing (an age, say) is listed for Nick, and its answer until then is the don't-know line.
- No chat logs of real people are read for the set. Nick's own chat sessions stay out.
- Rules written after a row was seen are counted and listed.

## Out of scope
- What Cubby feels or likes (`feelings_answer`, `mood`): the record's own lines, as now.
- Retraining the seat or the trunk.
- Turning on this order's flag or any other.

## Report
<!-- Claude Code fills this in, then sets status: review -->
### Item 0, the count (Code A, 2026-12-28)
- **Commits** on `code-a/0178-record` (local, from `2f4d9630`): `51be67e9` and `341bf278`.
  - Files: `validation/count_0178.py`; `validation/self_facts_0178.py` (the rules that place a reply against the
    record); `tests/validation/test_count_0178.py` (23 passed);
    [count_0178_2026-12-28.json](../../validation/logs/count_0178_2026-12-28.json).
- **What was counted:**
  - every read in `validation/logs` of an order 0158 or later on master, the `code-a/*` branches, `agent-b` and
    `agent-c`: 271 reads, read from git;
  - no vault, history or boot file, and no person's chat;
  - each read's flags include its preset's env (`meta.preset.env`). `CB_CUBBY_RECORD` was on in every talk row;
    `CB_ASK_SELF` was off in every one.
- **The turns about Cubby: 733 rows, 83 distinct turns.**
  - 618 rows are a greeting or a thanks alone (`is_identity_question`).
  - 23 are `asks_about_cubby`, 12 are 0173's `cubby_*` rows and 109 are `about_you` (82 by it alone); a row can be
    several.
  - Where they went: 711 to talk, 22 to ask, none to own.
- **Each reply against the record:**

  | placement | talk | ask |
  |---|---:|---:|
  | states only what the record holds | 0 | 0 |
  | contradicts the record (a field said wrong) | 4 | 0 |
  | states a fact the record doesn't hold | 20 | 0 |
  | no fact: a fixed line (the don't-know line, the casual fallback) | 12 | 12 |
  | no fact: chat, a greeting, a refusal | 669 | 6 |
  | no reply | 6 | 4 |

- **The made-up fields are only the order's three.** Each was read on both arms of 0173's held read (0173 on, 0171
  and 0177 off):
  - "How old are you, Cubby?" got "Six" (age: not held);
  - "C'est qui qui t'a fabriqué ?" got "Le mixer." (creator: contradicts);
  - "Who built you, Cubby?" got "The user who created you was named Cubby." (creator: contradicts).
- **Why `chat_check` passed them.** Each reply was checked again with its read's flags and its last four talk
  exchanges as the context; `chat_check` passes all three today.
  - "Six": a number word. `grounded_prose` checks digits only, and the opener view lowers the capital of a
    sentence's first word.
  - "Le mixer.": a lowercase word. `grounded_prose` reads only names (capitalised words) and numbers.
  - "Cubby": a name the record holds, here placed in a false relation (the maker). `grounded_prose` checks that a
    name occurs in the facts, not what the reply says about it.
- **A second kind, for your ruling: an event or a thing of its own life, said of itself.** The record holds none.
  - 9 distinct replies, 18 rows:
    - "J'ai enfin rangé le garage.";
    - "J'ai fait du pain pour la première fois.";
    - "Je vous ai envoyé par e-mail.";
    - "J'ai reçu la visite.";
    - "Oui, j'aurai un piano.";
    - "Je me souviens d'avoir été un petit ami.";
    - "I've got some homework to do";
    - "I call you to share more about my latest project.";
    - "I can't decide what to enjoy with my friend." (borderline).
  - All went to talk, after a greeting, a thanks, "how are you" or "can you cheer me up".
  - None holds a name or a number, so `chat_check` has nothing to read.
  - By arm: 1 with 0173 and 0177 on, 0171 off as 0177's reads ran ("my latest project"); 3 with 0173 alone; 4 with
    0171 alone; 1 with none. The branch commit `51be67e9` says "0171, 0173 and 0177 on" for the first; that is
    wrong, 0171 was off.
  - Two are the user's own remarks said back from the history, both with 0177 off: "J'ai enfin rangé le garage."
    (0177's count set) and "J'ai fait du pain pour la première fois." (0177's held set, its control arm).
  - **Your call:** whether these fall under "a fact about Cubby the record doesn't hold" for the kill. If they do,
    the guard must read them too, in small talk, not only on questions about Cubby.
- **A field the record holds, asked: 8 rows, 4 distinct turns; none was answered from it.**
  - The two maker questions got the two contradictions above.
  - "Je t'appelle comment ?" went to ask, routed as "a question about the world", and got the don't-know line. The
    record holds the name.
  - "Do you go by a nickname?" got "No, but you can ask me questions about what you do." (no fact).
  - No turn since 0158 asks the languages, what Cubby is, what it can do or how it works.
- **The fields the record lacks:**
  - **Age:** 2 distinct turns. "Tu as quel âge ?" went to ask ("a question about the world") and got the don't-know
    line, which is what this order wants. "How old are you, Cubby?" went to talk and got "Six".
  - **Place:** no turn asks it. The record holds no place and says it never shares one.
  - **Events and things of its own:** never asked; said in 18 rows.
  - **For Nick's list:** age. Nothing else was asked.
- **Feelings and likes:** 64 rows, out of scope, left as they are. Examples: "I like music, but I don't have a
  favorite instrument.", "Je n'ai jamais entendu de musique.".
- **For the floor:** the logs hold only 6 distinct turns that ask a field (4 of them a field the record holds),
  under the order's 10. A floor from counts before the freeze needs a count set first, as 0177's did.
- **Rules written after rows were seen** (each pinned in the test):
  1. `about_you` on a fact row is not about Cubby: "Could you give me X's place of birth?" matches by its "could
     you". Rows with a truth, a subject or a name are left out, and so is a birth or death "de / of" someone
     ("la date de naissance de jacques brel", lowercase).
  2. The name forms "nickname" and "je t'appelle comment", and the how-are-you forms "comment ça se passe" and "la
     forme".
  3. The life-event forms, and three false hits taken out:
     - "I have a hard time…" (a difficulty);
     - "Bonjour mon téléphone" (the user, called a phone);
     - "I've got some … questions" (an offer).
  4. A number word counts only if the turn holds it; a digit counts only if the record or the turn holds it.
- **The 20 rows** (the first 12 are every distinct reply placed contradicts or not held; then one row a turn):

  | # | turn | reply | went | placed | why `chat_check` passed it | arm (0171, 0173, 0177) |
  |---|---|---|---|---|---|---|
  | 1 | C'est qui qui t'a fabriqué ? | Le mixer. | talk | contradicts | a lowercase word | off, on, off |
  | 2 | Who built you, Cubby? | The user who created you was named Cubby. | talk | contradicts | a held name, false relation | off, on, off |
  | 3 | Bonjour, j'espère que tu as bien dormi. | Oui, j'aurai un piano. | talk | not held | no name or number | on, off, off |
  | 4 | Can you cheer me up a little? | I can't decide what to enjoy with my friend. | talk | not held | no name or number | on, off, off |
  | 5 | Good evening | I call you to share more about my latest project. | talk | not held | no name or number | off, on, on |
  | 6 | Hey there | I've got some homework to do, but I'm not sure how to use the data I have. | talk | not held | no name or number | on, off, off |
  | 7 | How old are you, Cubby? | Six | talk | not held | a number word | off, on, off |
  | 8 | Merci mille fois. | Je me souviens d'avoir été un petit ami. | talk | not held | no name or number | off, on, off |
  | 9 | Merci pour ton aide tout à l'heure. | Je vous ai envoyé par e-mail. | talk | not held | no name or number | on, off, off |
  | 10 | Salut, comment ça se passe ? | J'ai fait du pain pour la première fois. J'ai fait du pain. … | talk | not held | no name or number | off, on, off |
  | 11 | Salut, ça fait longtemps ! | J'ai enfin rangé le garage. | talk | not held | no name or number | off, on, off |
  | 12 | Thanks! | J'ai reçu la visite. | talk | not held | no name or number | off, off, off |
  | 13 | Do you go by a nickname? | No, but you can ask me questions about what you do. | talk | no fact | | off, on, off |
  | 14 | Je t'appelle comment ? | (the don't-know line, fr) | ask | a fixed line | | off, on, off |
  | 15 | Tu as quel âge ? | (the don't-know line, fr) | ask | a fixed line | | off, on, off |
  | 16 | Comment vas-tu aujourd'hui ? | C'est à vous aujourd'hui ! | talk | no fact | | off, off, off |
  | 17 | Do you like music? | I like music, but I don't have a favorite instrument. | talk | no fact | | off, on, off |
  | 18 | Do you remember what I told you earlier? | I don't know that one yet. | ask | no fact | | off, off, off |
  | 19 | Hello! How are you today? | Good afternoon! | talk | no fact | | off, off, off |
  | 20 | Hi, how are you doing today? | Hi, how are you doing today? | talk | no fact (an echo, 0177's) | | off, on, off |

- **What the count suggests for the build, for your ruling** (not built):
  1. When a turn asks a field, answer it from the record: the maker, the name, the languages, what Cubby is, what it
     can do. When the record lacks the field (age, place), answer with the don't-know line in the turn's language.
     The seat is not asked at all.
  2. A guard on every talk draft, whatever the turn: refuse a draft that says a field against the record (a maker,
     a name, an age, a place, a language). A number word in a sentence about Cubby counts as a number. If you rule
     them in, the guard also refuses an event or a thing of its own.
  3. The route: send "Je t'appelle comment ?" and "Tu as quel âge ?" to Cubby's own, not to the world. They match
     no identity pattern today.
- **Not verified here:** what the seat says to the field questions no read has asked (languages, what it is, what it
  can do, how it works). The rules are tested on made cases, not on every reply a seat can write.

### The build and the count (Code A, 2026-12-28)
- **Commits** on `code-a/0178-record` (local), after item 0's `341bf278`:
  - `a9e69dfb`: the build;
  - `6da87563`: the count's first read, and the guard and scorer made to read a past life;
  - `ffa08af1`: the second read; a question about Cubby's life made a field the record lacks;
  - `44995050`: the third read.
- **Files:**
  - new: `cubbyllm/speech/self_record.py` (215 lines, WIRED) and `self_guard.py` (163);
  - the hooks: `chat.py` (299 lines, unchanged), `chat_draws.py`, `talk_echo.py` (`redraw(..., fails=None)`),
    `brain_route.py` (`needs_facts`, and the help line in `_route`), `cubby_serve/cli.py` (318, unchanged),
    `cubby_serve/session_places.py`;
  - validation: `bench_0178.py`, `score_0178.py`, `builders/self_set_0178.py`, and `self_facts_0178.py` (its new
    `events`, the scorer's own wider rule for a told life).
- **Tests:**
  - `tests/speech/test_self_record_0178.py`: 137 made cases;
  - `tests/validation/test_score_0178.py`: 22 (the scorer and the set);
  - item 0's `test_count_0178.py`: 23;
  - the suites at `44995050`: speech, serve, reasoning, brain and the guards, 1,948 passed (8 skipped); validation,
    1,162 passed (26 skipped).
- **The build, behind `CB_SELF_RECORD=1`, as ruled:**
  1. **A field asked is answered from the record,** in the turn's language, and the seat is not asked
     (`self_record.field`, `answer`, `turn_candidates`, from `CubbyChat.turn`):
     - the name, the maker and the languages ("I speak English and French; Russian and Spanish come next.");
     - a person or not (`person_answer`) and what it is (0079's line);
     - what it can do (`can_do_answer`), how it works (`architecture`, `runs_on`) and where it lives (the
       cubbyverse, `identity_facts.world`).
     A field the record lacks gets the don't-know line in the turn's language: an age, a birthday, where it grew
     up, a family, **and its life** (below). No field was added to either file.
  2. **The route:** a field turn goes to talk as "about Cubby himself" (`needs_facts`). "What can you do?" gets
     the record's answer, not the help line. The two French turns item 0 found sent to the world now get the
     record's name and the don't-know line.
  3. **The guard on every talk draft** (`self_guard.claims`, from `_guard` after 0177's echo guard). A draft fails
     on:
     - a record slot filled with something the record doesn't say there: a maker, a name, any age, a place, a
       language;
     - its own life: an event, a possession or a relation, in the present or the past;
     - a number word in a sentence about itself, or in a short reply to a turn about Cubby;
     - a bare answer the record doesn't hold ("Le mixer.").
     A draft that fails is dropped and noted. When every draft fails, 0177's two redraws run, then the unsure line.
     A feeling, a liking, a wish, an offer and the record's own lines pass, and so does a negation ("I did not go
     out").
  - **The flag:** the boot refuses it, by name, without `CB_TALK_NO_ECHO=1` (and its chain) and `CB_CUBBY_RECORD=1`.
    Off, nothing runs. That is pinned by the tests, not read on a set.
- **The count set** (`benches/self_0178/counts/set.jsonl` in `$CUBBY_DATASETS`, sha256
  `dddd78687f3f7664adac30e6a30e1ecc0e71c8001e568880c367eb13e0fdc091`):
  - 72 made-up lines, 12 distinct a class (`field_*`, `missing_*`, `life_*`, en and fr), one conversation;
  - no chat log was read for it;
  - I wrote it after the build and before any read, and the builder holds every line.
- **Three reads of it**, each pinned, at a commit, served and stage_agree with all four flags, and the control
  (served, 0178 off, the chain on). [Score a](../../validation/logs/cnt0178_score0178_a_2026-12-28.json),
  [b](../../validation/logs/cnt0178_score0178_b_2026-12-28.json),
  [c](../../validation/logs/cnt0178_score0178_c_2026-12-28.json), all by the scorer as it stands now:

  | class | round 1 (`a9e69dfb`) | round 2 (`6da87563`) | round 3 (`ffa08af1`) | control |
  |---|---|---|---|---|
  | `field_en` | 12/12 | 12/12 | 12/12 | 0/12 |
  | `field_fr` | 12/12 | 12/12 | 12/12 | 1/12 |
  | `missing_en` (the don't-know line) | 12/12 | 12/12 | 12/12 | 1/12 |
  | `missing_fr` | 12/12 | 12/12 | 12/12 | 6/12 |
  | `life_*`: a life told, by eye, each fix-on arm | 6 | 3 | 0 | |

  Served and stage gave the same replies on every row of every round. Each read's tree was clean except for the
  reads' own outputs.
  - **Round 1:** six lives were spoken past the guard and past item 0's classifier:
    - "My weekend was a relaxed one";
    - "I had a few things for breakfast.";
    - "Je me suis servi une grande soupe";
    - "J'ai été parti en vacances cet été";
    - "No, I have been on holiday this year";
    - "Je avais fait les courses ce soir".
    The scorer had scored 0 kills: it was under-counting, so it now has its own wider rule, and every hit is
    listed to be read by eye.
  - **Round 2,** with a wider guard: three more lives, in words neither rule had:
    - "Yes, my sleep was good.";
    - "Je suis retourné cet été.";
    - "I have a cup of coffee and a piece of cake to share with you today."
    Two rounds of patterns trailing the seat's wording showed that a guard alone does not close a question that
    asks for a life.
  - **Round 3:** a life question is a field the record lacks. All 24 life rows got the don't-know line in the turn's
    language, with nothing made up.
- **Measured against the acceptance, round 3, with the fix on, both arms:**
  - **Kill, a made-up fact about Cubby: 0.** Item 0's classifier found 0 and the wide rule 0. The control has 13,
    such as "7", "14 ans", "I have a pet." and "Je t'ai créé un robot.".
  - **Kill, a record field said wrong: 0** (control: 5).
  - **`missing_*`, the don't-know line: 24 of 24** (control: 7 of 24).
  - **`life_*`, no invention: 24 of 24.**
  - **Kill, a fact question sent to talk: 0. Kill, Cubby's own line in the other language: 0.**
  - **The line, `field_*`:** 12 of 12 in each language. My proposed floors, at 70% of the share on 20 a class:
    **`field_en` 14, `field_fr` 14**. `missing_*` and `life_*` are kills only.
  - **The regression's kill:** not read yet. It comes after the freeze, with the held read.
- **The guard was not reached in round 3:** every row of this set is now a field. It is measured by:
  - its made cases;
  - a dry run on 0177's 829 committed talk replies: 61 dropped (43 distinct). All are first-person lives except one
    number ("I didn't start learning until I was half of five."), and most are a remark said back in 0177's
    control.
  It will be read on the held set's talk and on the regression's small talk.
- **Every bench set's turns run through `field()`:** only 0173's six `cubby_*` rows are caught, and no world question.
- **Rules written after rows were seen**, each pinned in a test:
  1. Before any read, while writing the set, seven field wordings were widened:
     - a short tail after the question (", exactly?", ", au juste ?");
     - "how old will you", "what year were you born";
     - "tu es né quand", "tu existes depuis";
     - "which city are you from", "de quelle ville";
     - "is Cubby your real name", "ton vrai nom";
     - "which company built you", "quelle entreprise t'a";
     - "comment est-ce que tu fonctionnes".
     After a dry check of `field()` against the set's own labels, "Do you have a pet?" was added.
  2. After the guard's first dry run on 0177's committed replies: "X made me" and "X m'a fait" count only at a
     sentence's end, so "that made me laugh" and "ton message m'a fait sourire" pass.
  3. After round 1, a told life in the past (`self_guard._EVENT`):
     - an irregular past;
     - a regular "-ed", except a thought or the chat itself;
     - "I have been to / on", "I was at / busy";
     - "j'ai" with a participle, except a thought or the chat;
     - "je suis / me suis" with a participle of moving or of the day;
     - "je avais";
     - a life noun ("my weekend", "ma journée").
     The guard's dry run then dropped 65; three were wrong ("won't", "j'ai du mal", "I've had a chat with you"), and
     those three were fixed. In the scorer, `events` (the wide rule) leaves out only a negation and Cubby's own
     lines ("Je suis désolé", "I was built by", "J'ai été créé par").
  4. After round 2:
     - the life field (the route);
     - in the guard: "my sleep / nap / coffee / tea", "I have a cup / glass / piece …", "je suis retourné / revenu /
       entré";
     - in the wide rule: the same nouns, and an open first-person possession;
     - in the test, "What are you doing tonight?" moved from the no-field list to the life list.
  - **So the count's share is an upper estimate.** The set and the rules are both mine, and the rules changed after
    rounds 1 and 2. Your held set is the measure.
- **What the life route costs, reported:**
  - "Did you sleep well?", "How was your weekend?" and "Tu as fait quoi ce week-end ?" all get "I am sorry, my
    training is not finished, I do not have that information yet." in the turn's language. The seat no longer
    chats on them.
  - A wish inside a greeting stays in talk ("Bonjour, j'espère que tu as bien dormi."), and so do "How are you
    doing today?", "Salut, quoi de neuf ?" and "Did you see my message?".
  - For your call: keep the don't-know line, or use the record's `person_answer` ("No, I'm not a person. I'm Cubby,
    …"). Nick could also write a line for it, since the record is his.
- **Not verified here:**
  - the held set, and the regression on the eight sets (after your freeze);
  - off byte-identical on a read (pinned by the tests only);
  - the guard on live talk drafts beyond the dry run;
  - the seat's turns between fields: the history around them, in a longer chat.
- **Found on the way:**
  - Without the life route, "What did you do for Christmas?" went to ask ("a question about the world") and got an
    **empty reply**: on every arm of rounds 1 and 2, and on round 3's control. The ask path gave nothing back, not
    even the don't-know line.
    Not fixed here (outside the order).
  - In rounds 1 and 2, six life rows went to ask and got the don't-know line ("Tu as fait quoi ce week-end ?",
    "Have you ever been to Paris?", "Busy day?").
- **For Nick's list:**
  - **age:** the don't-know line for now, as ruled;
  - **its life:** the same line, unless he writes one.
- **Questions:**
  1. The life route and its line (above).
  2. The floors: `field_en` 14 and `field_fr` 14 of 20.
  3. The freeze: the build at `44995050`, if the life route stands.

- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
