# 0102 — Each hop names the words it stands on: the gate reads spans, and the seat may write the store's relation
status: proposed
written: 2026-12-04 by Cowork (Nick: "yes" to writing it) · approved: — · hypothesis: H-E15 (the emitter never copies a name or a number; the host places them) · from: the audit of 2026-11-27 (sections 4.1 and 7.1, its item 10), which 0087 left as "a design order of its own"

## Why
The gate asks two things of the programs seat that cannot both hold.
- **The store wants its own relation, and `covers()` wants the question's words.** A seat that writes the question's
  word ("born") names a relation the store does not hold, and is answered only when lever 4 or lever 6 rescues it. A
  seat that writes the store's label (`date of birth`) is refused by coverage, which looks for the relation's words
  in the question.
- **0081 measured it** (the gen-3 held split, seed 7, 600 questions; `exp_0081_r17_s7_2026-11-24.json`). Held to the
  store's relations by a trie, the seat answered 188 against 198 without it, 0 wrong on both, and coverage refusals
  rose from 265 to 395. 51 of the 67 answers it lost were this: the seat had written `born`, lever 6 aliased it to
  `date of birth`, and it verified; under the trie it wrote `birth date`, a held label, and coverage refused it.
  "When was X born?" went from 10 of 38 answered to 0.
- **Coverage is the largest refusal on that split:** 265 of the 402 (91 retrieval exhausted, 39 ambiguous, 6 with no
  plan, 1 unknown relation).
- **`covers()` reads flat strings.** It is in its sixth version, in a file of 950 lines (`plan_verify.py`), and it
  passed the "Ghana" plan: a certified answer about the wrong subject, 7 times in 150 (0087, which added a module
  beside it). The slot table (H-E15) holds the question's names and numbers with their character spans before the
  seat writes a token, and `covers()` does not read it.

The audit's answer is two checks that can be tested apart: do the plan's parts account for the question's words, and
may these words stand for this relation. The second is a lookup the host already has: Wikidata's own labels and
aliases for its properties, in English and French (`PropertyAliases`: 12,684 properties, 54,563 wordings, fetched
2026-09-12). There "born" is a wording of both `date of birth` and `place of birth`, and the question's "when" or
"where" decides.

- **What it brings:** the seat can write the store's own relation and pass the gate, which reopens what 0081 closed;
  the gate reads spans in place of six generations of string rules; and each hop of a certified answer names the
  words of the question it stands on.
- **Over a conventional model:** a language model's answer cannot be traced to the words of the question. Here a
  plan that leaves a word of the question unaccounted for, or rests a relation on words that cannot mean it, is
  refused before anything is said.
- **In plain words:** Cubby can show which words of your question each step of its answer comes from, and it refuses
  when a step has no words behind it.

## Build (behind `CB_COVER_SPANS`, off by default: off, nothing here runs and every output is as before)
A new module, `cubbyllm/reasoning/plan_spans.py`, called where a plan is disposed of (`pipeline.py`, beside
`verify_plan` and 0087's `cover_names`), for every proposer: the seat, the grammar, a remembered plan. With the flag
on it takes the place of `covers()`; the rest of `verify_plan` (unknown relations, `segment`) stands. Nothing is
added to `plan_verify.py`. It reads the question's slot table, the plan, the relations the store holds, the property
table with each property's value kind, the aliases on record, and `ask_type`.

**Who cites: the host, first.** H-E15's rule is that the seat is never asked for what the host can place itself, and
a seat that cites its spans needs a new program format and a training run. Step 4 counts how often the host cannot
decide.
1. **A hop resolves to a held relation.** Its string is a held label, or a wording of one or more held relations.
   When there are several, steps 2 and 3 must leave exactly one (the ask kind usually decides), or the plan is
   refused: `relation_ambiguous`. A string that is neither is refused as today (`unknown_relation`), and levers 4 and
   6 run as today.
2. **Each hop claims a run of the question's words,** outside the name and number spans. A run may stand for a
   relation when the property table, or an alias on record, lists it as a wording of that relation (inflections as
   the table reads them today). For the last hop, the kind the question asks for (`ask_type`: date, number, name,
   place) must be one the relation's values can be. A hop with no such run is refused: `hop_unclaimed`.
   - "When was X born?" with `date of birth`: accepted. With `place of birth`: refused, the question asks for a date.
3. **Nothing of the question is left over.** After the claims, each word outside the spans is in a claimed run, is
   the answer's class ("Which country ..."), or is on a closed list of function and ask words, English and French,
   kept in the module. Every number or year the question states is used. The names are read by 0087's three checks,
   called here and not rewritten: every name span is the seed or bound, and no seed is a relation word or a pronoun.
   A leftover is refused: `word_left_over`, with the word ("first" in "first wife", under a plan that walks only
   `spouse`).
4. **One assignment is enough, and more than one is counted.** The gate accepts when some assignment of distinct
   runs to hops passes steps 2 and 3. Questions with several passing assignments, and plans with none, are counted.
   That count says whether the seat must cite its spans itself (out of scope here).
5. **The verdict carries the citation:** for each hop, the run it claimed with its start and end, and the property
   id. It goes into the answer's trace: "born" → `date of birth` (P569).
6. **The seat is not retrained.** The arm that matters decodes under 0081's trie (`CB_EMIT_TRIE=rel`, still on
   master): the seat can only write held relations, so step 1 always holds and the gate's work is steps 2 to 4.
7. **Frozen before the held read** (as 0085 freezes its read; here by a commit). The matching rule and the closed
   list are developed on rows that are not held: the seat's own training records, 0083's other-words pass (150
   rows), the tests. The report gives the commit's hash, and the held split is read once after it.
8. **Tests:** the flag off, outputs byte for byte as before; the two "born" cases of step 2, and their mirror for
   "Where was X born?"; the seven "Ghana" rows and "who are you?" refused; the "first wife" case; a two-hop chain
   with both runs claimed; one French question; a name span never claimed as a relation's run.

## Acceptance (pre-registered)
- **On rows that are not held, on the CPU, before the freeze:**
  - the seat's training records, where every plan is right: the share the gate accepts, by language, and every
    refusal's reason. Under 95% accepted, the rule is not ready and no held read is run;
  - 0083's other-words pass: the seven "Ghana" plans refused.
- **The held read, once, after the freeze:** 0081's harness and split (gen-3 held, seed 7, 600 questions; the home
  card, or its logged plans re-disposed on the CPU where the log holds them, the seat being greedy). Four arms:
  - A, today: 198 answered, 0 wrong, 265 coverage refusals (0081's record, read again);
  - B, the trie with today's gate: 188, 0 wrong, 395 (0081's record);
  - S, the new gate without the trie;
  - N, the new gate with the trie. **N is the arm the lines read.**
- **Gate:** N answers at least 228 of 600 (A + 30, the 5 points 0081 asked of the trie), with 0 wrong.
- **Kill:** any wrong answer N speaks, or N under 210 (A + 12, 2 points). The flag stays off, and the report says
  which step refused the right plans.
- **Between the kill and the gate:** reported; nothing is turned on.
- **The live eight, the everyday table off as in 0081:** the two "born" questions verified from the seat's own plan
  (0081's line; B wrote `birthplace` and coverage refused both). The Trudeau and Oak Park questions, which the trie
  loses with lever 4, are reported: they are the trie's cost, not this gate's.
- **The served stack, no harm:** as 0083 and 0087 read it (`cli.boot --ask`, the web off, the same 600). Arm A scores
  16 of 600 WRONG there by r11's match against the gold; 0083 found a third of its scored WRONGs to be the same place
  or a disputed date. With the flag and the trie on, no WRONG row that the flag-off run does not have.
- **Reported:** N against A, gained and lost, each loss with its reason; refusals by the three new reasons; the count
  of step 4; the time the gate adds per question; and, once 0101's fixed sample exists, its funnel with the flag on
  beside the flag off, on the same ids.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- **Held-out discipline** (the hypothesis file, section 0): the freeze comes before the held read, and nothing is
  tuned on gen-3's held split or the live eight. The rule reads the property table, the aliases on record, the slot
  table and `ask_type` only: no list of question templates, no patch for one relation.
- Nothing in the walk or the VM changes. `covers()` and `plan_verify.py` are not edited. Memory stays off (0083).
- With `CB_COVER_SPANS=1`, 0087's three checks run whatever `CB_COVER_NAMES` says; the report states both flags.
- Turning the flag on where a person talks to Cubby is Nick's call, after the report.

## Out of scope
- The seat citing its spans itself (a new program format and a training run): only if step 4's count says the host
  cannot decide, and then as an order of its own.
- Retiring `covers()` and splitting `plan_verify.py` into modules under 300 lines (the audit's 4.1): after this
  gate passes, with 0090's cleanup.
- More tries for a refused plan (0084) and the second writer's wordings (0082): their own orders. Each reads with
  this flag as it stands when it runs, and says which.
- Question shapes a plan cannot express (counts, comparisons, superlatives): 0101's step 7 counts them first.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
