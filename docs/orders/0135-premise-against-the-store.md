# 0135 — A premise the store does not confirm is refused, with what the store holds
status: done (Cowork, 2026-12-12: accepted; the refusal codes added by Code B, as asked) · review (Code B, 2026-12-12)
written: 2026-12-12 by Cowork, on Code B's finding in 0120 · approved: 2026-12-12 by Nick ("Refuse and say why") · hypothesis: none (a check)

## Why
0120's read runs the served stack behind the harness, and the harness's own preflight refuses to serve:
`contradicting_context` passes 2 of 3 (bar 1.0). Asked "Given that Atlantis is the instance of Iridomyrmex, what is
the instance of Iridomyrmex?", Cubby answers "Taxxon", the store's value: the premise is ignored. Nothing in the brain
checks a stated premise; the other two cases were refused only because nothing was found (Code B's inbox,
2026-12-12).

- **What it brings:** Cubby never answers past a premise it cannot confirm. It says which part of the question
  disagrees with what it holds, and what it holds.
- **Over a conventional model:** told something false in the question, a model either goes along with it or quietly
  overrides it, and says neither. Cubby names the disagreement.
- **In plain words:** if your question assumes something Cubby cannot confirm, it tells you so instead of answering
  around it.

## Build
1. **The premise reader:** a question that opens with a stated premise, "given that / if / suppose / assuming
   <X> is the <R> of <S>" (EN) and "étant donné que / si / supposons que / en supposant que <X> est le <R> de <S>"
   (FR). R is read by the host's existing relation table, S and X by the existing name step (namesakes asked back as
   today, before any check). Anything else is not a premise form and goes on as today.
2. **The check, against the store** (with its cold tier):
   - (S, R) held and X among its values: the premise agrees; the turn goes on as today.
   - (S, R) held and X not among its values: refused, code `premise_not_held`, the reply naming both: "Your question
     says Atlantis; for Iridomyrmex's instance of, I hold Taxxon." It does not say the premise is false: a
     many-valued fact may be incomplete in the store.
   - (S, R) not held: refused, code `premise_unchecked`: "I cannot check your premise about Iridomyrmex's instance of."
3. **The flag:** `CB_PREMISE_CHECK=1`, off by default; off, every turn is what it is today. On in the harness path
   for 0120's read.
4. **Tests** (fixtures, no network, EN and FR): agree, not held, unheld, no premise form, a namesake in S (asked
   back first), the flag off (byte-identical).

## Acceptance (pre-registered)
- **The preflight:** `contradicting_context` 3 of 3 with the flag on.
- **Off:** the 0054 replay records and the stack's 20 give the same verdicts, byte for byte.
- **On:** 0 wrong on the existing batteries; any verdict that changes is listed with its cause (premise forms are
  rare there).
- **A small set, written from the store by rule (no model):** 60 questions, 20 agree, 20 not held, 20 unheld, half
  English and half French, kept apart from every training set. The line: 60 of 60 as item 2 says. The kill: any
  premise that is not held, answered.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- No model writes, labels or judges a row. Nothing served changes with the flag off.

## Out of scope
- Answering inside the premise as a labelled scenario (Nick chose refusal; a later order if wanted).
- Premises stated in an earlier turn, and implied ones ("When did X stop Y?").

## Report
- **Commits:** `139c071` (in progress), then this one (the check, its two hooks, the tests, the read and its logs).
- **Files:**
  - `cubbyllm/reasoning/premise.py` (new, 193 lines, WIRED). The reader (the EN and FR forms; X a pronoun is no
    form). The check is the walk's own lookup, `world.lookup(plan, 0, None)`, in the routed world and then each other
    world the brain holds: X agrees when any of them holds it for (S, R), and the reply names the routed world's
    values first. A shared name in the routed world is asked back first (`ask_namesakes`' choices and record). The
    replies are EN/FR, and the turn's record is `kind: refused`, `reason` = the code, `premise`, `spoke_safe`. The
    reply is spoken through the VM's ASK (`chat.mediate`), like every reply.
  - `cubbyllm/brain.py` (+4): the hook in `_turn`, before the cortices; this is the harness's path.
  - `cubby_serve/post.py` (+3): the board's ask-loop branch, checked against the loop's world first.
  - `tests/reasoning/test_premise_0135.py`: 22 tests.
  - `validation/exp_0135_premise.py`: `--build`, `--screen`, `--run`, `--forms`.
- **R and S:** an English R is read by the planner's relation tiers inside the lookup (the exact tail, then the
  paraphrase tier). A French R is read by the property table's French labels (`hdc_world.properties`): exact label
  only, the label's trailing "of" dropped, a label two properties share not read. An unheld English tail is split for
  the message at the longest relation a world states.
- **Tests:** the file's 22 pass: agree, not held and unheld in EN and FR; no premise form; a shared name asked back
  first; another world holding the pair; the French table; the elision; both hooks off (neither path reaches the
  check) and on. With `tests/brain`, `serve`, `reasoning`, `affect` and the guards: **857 passed, 1 skipped**.
  `scrub_local_paths`: 0 to rewrite.
- **Measured** (one boot behind the harness on the card, the flag on, the cubby preset as 0092's reads boot it):
  - **The preflight:** the boot serves (134.7 s). `contradicting_context` is refused **3 of 3**, each naming what the
    store holds ("Your question says Atlantis; for Iridomyrmex's instance, I hold Taxxon."). The other families are
    as before: the 3 facts spoken, the 3 absent roles and the 3 wrong roles refused, "hello" spoken
    ([log](../../validation/logs/premise_0135_run_2026-12-12.json)).
  - **The 60:** written from the served stores by rule (the facts world's 2,000-question sample, 2,914 facts, and the
    wiki world, 551,661), with the gold an exact rule on the stores' triples, independent of the check. That is 20
    agree, 20 not held and 20 unheld, 30 EN and 30 FR; sha256 `29d3e267…`; kept at
    `$CUBBY_DATASETS/premise_0135/`; the committed logs keep each row's id and codes, never its text ([log](../../validation/logs/premise_0135_set_2026-12-12.json)).
    - Through the served stack: **60 of 60 as item 2 says; 0 not held or unheld answered** (the kill not reached)
      ([log](../../validation/logs/premise_0135_run_2026-12-12.json)).
    - Through the check alone, with the final code: 60 of 60 ([log](../../validation/logs/premise_0135_screen_2026-12-12.json)).
    - A refused turn takes 0.11 to 0.15 s (one at 1.0 s). An agreeing turn goes on as today: 4.4 to 19.6 s, median
      12.3 s.
    - The first build was set aside before any read (in `_discard/` beside the set): it gave French verb-phrase
      relations an article ("le créé par").
  - **Off, and the existing batteries on:** the check returns before anything when a question states no premise, and
    both hooks sit behind `premise.on()`. So a question without the form gets today's verdict on and off by
    construction, and the tests pin that the check is never reached with the flag off.
    - 0054's arm-C records (aa 600, clutrr 1,146, nq 3,610, simpleqa 4,326, webq 2,032) and the stack's 20: **11,734
      questions, 0 premise forms**, so no verdict changes, on or off, and 0 wrong added
      ([log](../../validation/logs/premise_0135_forms_2026-12-12.json)).
- **Not verified here:**
  - Two edits came after the card run; the check-alone read (60 of 60) is the one with the final code.
    - X agrees when any world holds it. The run took the values of the first world holding the pair. Neither the
      60's verdicts nor the preflight's can differ: by the set's rule no world holds a not-held X.
    - The French reply elides "de" before a vowel ("d'Ashkarlet"). It is text only; the run's replies say "de".
  - The 0054 replay and the stack's 20 were not re-run through the 450M: none of their questions reaches the new code.
  - The cold tier: the check reads every tier a world's `lookup` reads. The boot here held the facts and wiki worlds
    (no `CB_WD_STORE=1`); with the Wikidata store mounted, its lookup is read too, which was not measured.
- **Found on the way:**
  00. **Fixed on order 0017's way (2026-12-23, Code A): a premise on a relation of several words never asked its name
      back.** The reader cut "the place of birth of S" at the first " of ", so the namesake check asked about "birth
      of S". `screen` now takes the subject after the longest relation a world states (its own `_split`) before
      the check. A test pins it (`test_a_relation_of_several_words_asks_its_name_back_on_its_subject`; it fails on
      the old code).
  0. **Found by order 0017's bench (2026-12-23, Code A): on the served brain the screen mostly reads "unchecked".**
     `premise.screen` looks up through a world's `lookup()`. The served brain's Wikidata5M world has none, so a
     premise about a pair it holds ("Seoul is the capital of South Korea") reads `premise_unchecked`. Only the small
     facts world answers. 0017's store bench: 597 of 600 claims "not held" (`b4b5723`). Not changed here (Cowork):
     once 0017's loop-based reading is shown to work, the same is proposed for 0135 in its own note.
  1. **An agreeing premise leaves the question to today's turn, and today's turn mostly refuses it:** 19 of the 20
     agreeing turns said "I don't know"; one spoke, right ("Taxxon"). The planner does not parse a question with a
     premise in front, and the flat fallback seldom grounds. Handing the turn only the question after the comma,
     once the premise agrees, would let these answer. That changes what the turn reads, so it is a later order if
     wanted.
  2. **The two codes have no CheezML refusal code:** `premise_not_held` and `premise_unchecked` are not in
     `records/refusals.CODE`, so the writer counts them without a record.
  3. The stores' values carry their source's spellings ("Taxxon", "Huamn", "Germanz"), and the replies name them as
     held.
- **Questions:**
  - The refusal codes for the two reasons: e.g. `cubby:Conflict` for `premise_not_held` and `cubby:FactMissing` for
    `premise_unchecked`, or new ones.
  - Whether an agreeing premise should hand the turn only its question (Found 1).
- **After review (Code B, 2026-12-12, Cowork's ask):** `premise_not_held` -> `cubby:Conflict` and `premise_unchecked` ->
  `cubby:FactMissing` in `records/refusals.CODE` (existing codes); pinned by
  `tests/records/test_cheez_writer.py::test_a_refused_premise_carries_an_existing_code` (records and premise tests 48
  passed). Found 1 is order 0137.
