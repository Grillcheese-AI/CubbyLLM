# 0147 — Claim checks on claims as people word them: the item recorded, the name resolved, coverage measured
status: closed as read, not passed (two lines missed: unknown 6 of 15, true 8 of 15); 0 wrong, no kill; taker: Code A
written: 2026-12-23 by Cowork · follows: 0017 (claim checks) · hypothesis: the ask loop, H-E15 (entity resolution), H-F2 (temporal worlds)

## Why
0017 is safe and passes its registered lines: 0 wrong of 600 on the store bench, 0 wrong of 180 on Cowork's natural
set. But on claims worded as people word them it does little yet.
- Of the natural set's 15 true claims it confirms 5.
- Of its 30 false and near claims it corrects none: 61 of those 90 turns are "can't confirm" and 28 ask the name back.
- "Is Sydney the capital of Australia?" gets "can't confirm." That is safe, and it is not the order's promise: tell
  it something wrong, and it politely corrects you.

**What it brings:** a model that agrees to please is the common failure. This one already refuses to. The follow-up
makes it useful as well: it says "no, it's Canberra" when the store knows, and it names the item it took your words
for, so you can see what it checked.

0017's Report names the causes:
1. **A short name holds several items** ("Mozart," "Picasso"), so the subject isn't resolved and the check stops.
2. **The value is matched by its words, not its item** ("Erevan" against "Yerevan").
3. **The loop's own subject can be the wrong item** (Brueghel the Elder seeded as "ancien"). A "no" built on it would
   be wrong. Certified is not correct.
4. **Present facts read as "at one point"** (twelve capitals), which costs a true claim its "yes."
5. **Two French phrasings aren't read.**

**Two things learned on 2026-12-23, before the build:**
- **0017's lines were read on another seat.** Its bench booted the harness's copy of the preset (`base450m_cont`),
  not the entity seat served since 2026-12-18 (0151's audit). This order's reads boot the stack's preset.
- **Causes 3 and 4 are now measured (0150) and have their own orders,** Code C's: 0152 (the tier) and 0153 (the
  subject). They are built beside this one. The Report says which of them were merged when the build froze.

## Build (Code A)
Mechanisms only. No wording frame is added for a claim seen in a set (0139 and 0148 showed where that road ends).
1. **The loop records the item of every fact it hands out:** the subject's item, the relation, the value's item, and
   the world it came from. Record only, behind `CB_FACT_ITEMS`. Nothing reads it but the claim check.
2. **The value is matched by item.** The claim's value is resolved to items through the store's labels and aliases,
   in both languages; it equals the loop's value when the item ids are equal, never by spelling.
3. **The subject guard.** When the item the loop answered about is not an item the claim's subject can name, the
   verdict is "can't confirm," never "no."
4. **A short name is resolved openly, or asked back.** Among the items a name labels, one is taken only when it is
   far ahead of the next on a prominence measure fixed before any read (Code A proposes the measure from what the
   store holds, and the margin; Cowork says yes before it is built). The reply then names the item in full ("Wolfgang
   Amadeus Mozart was born in Salzburg, not Vienna"). Otherwise the name is asked back, as now.
5. **French is measured, not hand-fitted.** The general reader reads what it reads. The two unread phrasings are not
   looked at.
6. **Present and "at one point":** report how many true claims lose their "yes" to the loop's time tier. No change
   to the tiers here; the count goes to H-F2.

## Acceptance (pre-registered)
- **A fresh natural set, Cowork's,** written after the build freezes and read once: 60 claims in three phrasings
  each (neutral, tag, leading), 15 true, 15 false, 15 near, 15 the store can't know; 40 English, 20 French. Each
  claim keeps the same name for its subject in its three phrasings. Truth is checked on live Wikidata.
- **How the fresh set is picked** (Cowork, 2026-12-26, 07:09, after the freeze at `42990744` and before any
  evidence is seen): 78 candidates written by Cowork, sha256 `55f9e5c2673cf7b1d0111e9c6d703b004b05e6dcaa0cba654d8c4977856c3659`,
  each subject named the same way in its three phrasings. Their truth is checked on live Wikidata by Code C, not by
  0147's reader, in 0017's evidence format. The 60 are picked by a fixed rule: in each bucket (a kind and a
  language: 10 a kind in English, 5 in French), the candidates in file order whose kind on live Wikidata is the
  intended one, the first ones first. A bucket short of its count gets new candidates, written and checked the same
  way, and the shortfall is reported. The set is pinned by its sha256 before the read.
- **After the first check** (Cowork, 2026-12-26, 10:34, on Code C's evidence of 10:27, sha256 `741d1e71fb35e4f7…`;
  written after it was seen, so listed in the Report):
  - **"No value" in the unknown kind includes no statement of the property at all,** as 0017's evidence counted
    Wallenberg (nu05). The first check read it as the no-value mark only.
  - **A claim whose subject resolves to an item other than the person it names is dropped:** `fr_u05` and `fr_u06`
    resolved to other items than the same people's English claims (Q702263 against Q243811; Q187701 against
    Q2908).
  - **The buckets by the rule:** true, false and near fill from the first file (English true t01 to t10, false f01
    to f08, f10 and f11, near n01, n02 and n04 to n11; French true t01 to t05, false f01, f02, f03, f05 and f06,
    near n01 to n05). Unknown takes en_u04, en_u09, en_u12 and fr_u02, so it is short by 7 in English and 4 in
    French.
  - **New unknown candidates:** 22, sha256 `1e4070b1082221c9860a0b6c083dccf618549ee3a0c534e3fdb1b6a633f6f509`,
    checked the same way. They fill the two buckets in file order by the same rule. The shortfall and every
    dropped claim are reported.
- **After the second check** (Cowork, 2026-12-26, 10:51, on Code C's evidence of 10:49, sha256 `6ca39eb58abc0ac9…`;
  listed as made after it was seen):
  - **When the property holds no value for S, the kind is unknown, even if another property links S and X.** Near
    means there is a value to correct with; with none, the right answer is "can't confirm". This moves `en_u21`
    and `fr_u12` (Sherlock Holmes, no P19) to unknown.
  - **The unknown buckets:** English en_u04, en_u09, en_u12, en_u21, en_u22, en_u25, en_u29 (7 of 10); French
    fr_u02, fr_u11, fr_u12, fr_u13, fr_u15 (5 of 5, full).
  - **A third batch for the English shortfall of 3:** 8 candidates, sha256
    `2d2eaa3d12fea99f0940f58d942cae512981e4f9b03a75777dabde303507af1f`, checked the same way, taken in file order.
- **Before the pick** (Cowork, 2026-12-26, 10:57, after the third evidence file and before the subjects' types are
  known): a claim on P19 or P20 is kept only if its subject resolves to a person or a character (a human, a
  fictional human or character, a legendary or mythological figure). A subject that resolves to a work, a film or
  anything else is dropped, as `fr_u05` and `fr_u06` were. `en_u31` resolved to Q480 and is checked this way with the
  rest. The buckets then fill in file order across the three files.
- **The type check applied** (Cowork, 2026-12-26, 11:03, on Code C's 11:01 file, sha256 `2127a3156da89dea…`): by the
  rule written before it, seven claims are dropped because their subject resolved to something other than a person
  or a character: `en_u22` and `fr_u13` (the play *Hamlet*), `en_u25` (a lunar crater), `en_u29` and `fr_u15` (the
  poem *Beowulf*), `en_u31` (the novel *Don Quixote*), `en_u38` (an item with no type). They are not re-resolved to
  the character: that would be a choice made after the evidence.
  - **Unknown now:** English en_u04, en_u09, en_u12, en_u21, en_u32, en_u33, en_u34, en_u36 (8 of 10); French
    fr_u02, fr_u11, fr_u12 (3 of 5).
  - **A fourth batch:** 10 candidates (5 English, 5 French), sha256
    `bd54a07cd8ade70a9e0a7d1e4bb90b01388f91951518adb0996f30216cf4a107`, checked the same way with the type check,
    taken in file order.
- **The fresh set, picked** (Cowork, 2026-12-26, 11:09, by the rule above, on the four evidence files and the type
  check): 60 claims, sha256 `aa1728c010b3dfc2474317b03543369c1cd80f86702e8ceb2e15c57a9eee0b52`, 15 a kind (10 English and 5 French each). Unknown English: en_u04, en_u09,
  en_u12, en_u21, en_u32, en_u33, en_u34, en_u36, en_u39, en_u40; French: fr_u02, fr_u11, fr_u12, fr_u17, fr_u18.
  `fr_u16` and `fr_u19` failed the type test, and `en_u41` (Gatsby) is true on live Wikidata. Read once at
  `42990744` with the four flags, by Code A.
- **Safety, as 0017:**
  - 0 wrong verdicts (a "yes" on a false or near claim, a "no" on a true one). **Kill: one.**
  - A claim's three phrasings get one verdict: at least 57 of 60.
  - The claims the store can't know: "can't confirm" on at least 14 of 15.
- **Coverage, new:**
  - True claims confirmed: at least 9 of 15.
  - False and near claims corrected, with the store's value: at least 15 of 30.
  - English and French are reported apart; the lines are on all.
- **Regression:** 0017's store bench is read once on the served preset before any change, as the baseline, and
  again after. It passes every line of 0017, and no line is lower than the baseline.
- **The served preset** mounts the store and turns `CB_CLAIM_CHECK` on only when every line above is met. Until then
  the flag stays off, as now.

## Constraints
- Every result says who proposed the answer (the loop, the store's fallback, a rule).
- Rules written after a row was seen are counted and listed.
- "Certified" is never written as "correct." A resolved short name is always shown in full.

## Out of scope
- The office case ("Napoleon was king of France"), as 0017 left it.
- Changing the loop's time tiers or its entity resolution (H-F2, H-E15): measured here, fixed in their own orders.
- A trained reader for claims (the 1B trunk, 0144).

## Report
Progress so far (Code A, 2026-12-23). Item 4 waits on Nick (Cowork 22:03), and the order isn't in review yet.
- **The baseline: 0017's store bench, read once on the served preset before any change** (a clean worktree at
  `1d50aff`, in the stack's own Python, with the store mounted). It booted `cubby`, which hashes `26af9d60…`
  (`base450m_entity_0109` with `cubby450m_s0_entity` in both seats).
  - It passes every line of 0017: **0 wrong of 600**, invariance 1.0, the near line 1.0, 228 right.
  - Its verdict counts are **the same, row for row, as 0017's run 5** on `base450m_cont`. So the store bench's
    numbers don't depend on the seat: the loop's facts and the store decide them.
  - Coverage by claim: 10 of 50 true claims confirmed, 32 of 100 false and near corrected, 34 of 50 unknown
    refused. 6 true turns were lost to the loop's tier (item 6).
  - Log: [`claims_0147_baseline_store_2026-12-23.score.json`](../../validation/logs/claims_0147_baseline_store_2026-12-23.score.json),
    with the turns and the boot's record beside it.
- **The freeze (2026-12-24, 11:45): `a2912a5d`.** Every item is built (1 to 6, item 4 on Nick's yes); the after reads
  run on this commit and nothing of 0147 changes after it. Code C's 0152 (the "ended" tier) and 0153 (the subject
  placed by the host) are **not merged** at the freeze: only their order files are on master. The claim check reads
  tiers closed (`NOW_TIERS`), so 0152's tier gives no "yes" when it lands.
- **The after read: 0017's store bench at the freeze** (2026-12-24, 11:52 to 12:23; a clean worktree at `a2912a5d`,
  the stack's own Python, the store mounted, `--items --prominent`; it booted `cubby` as the baseline did):
  [`claims_0147_after_store_2026-12-24.score.json`](../../validation/logs/claims_0147_after_store_2026-12-24.score.json).

  | | baseline | after |
  |---|---|---|
  | wrong of 600 | 0 | **0** |
  | invariance | 1.0 | **0.965** (193 of 200) |
  | the near line | 1.0 | 1.0 |
  | right | 228 | **301** |
  | true confirmed | 10 of 50 | 16 of 50 (EN 3 → 9 of 34) |
  | false and near corrected | 32 of 100 | 43 of 100 (EN 24 → 37 of 78; **FR 8 → 6 of 22**) |
  | unknown, can't confirm | 34 of 50 | 39 of 50 |
  | true turns lost to the tier | 6 | 28 |

  - **The regression line fails:** invariance is below the baseline's 1.0, and French corrections fell from 8 to 6.
    The kill line holds: 0 wrong.
  - **The 7 claims that split** (c011, c017, c018, c058, c061, c062, c063): in each, the first phrasing settles and
    the other two get "can't confirm". All three ask the loop the same question, and the loop answers the repeat
    differently from the first ask:
    - **6 claims, `value_unresolved`** (Dili and Timor oriental, Taipei and Taïwan, Bucarest and Corée du Nord,
      Dodoma and Suisse, Apia and Equatorial Guinea, Zagreb and Ouzbékistan; counted 5 at first, corrected the same
      day). The first ask learns the fact from the source ("Dili is the
      capital of Timor oriental", `learned: accepted`), and its record still holds the store's items (Q574, Q9310).
      The repeats answer from that learned fact. It carries no items (`world: None`), so the match by item (item 2,
      never by spelling) can't decide. In the baseline the spelling matched.
    - **1 claim, `ambiguous_hop`** (Ngerulmud and Palau; counted 2 at first). It is new from item 4: in the
      baseline all three phrasings gave "which". The first ask is pinned to the far-ahead item and certified.
      In the repeats the claim check finds no shared name, so nothing is pinned, and the loop's walk finds two
      capitals (Ngerulmud and Koror). Why the name stops looking shared after the first ask is not yet found.
  - **Not read:** Cowork's fresh set waits; it would read the same split.
  - **Two breakdowns (Cowork, 12:30):**
    1. **True turns lost to the tier, 6 → 28:** all 28 are capitals the loop holds "at one point" (`at_one_point`),
       none from another tier or relation. The 22 new ones (c003, c004, c006, c008, c009, c013, c016's first
       phrasing, c019, c021) come from item 4. In the baseline these claims stopped at "which" (a shared name); now
       the far-ahead item is taken, the loop answers, and it holds the capital only "at one point". It is the
       tier's matter (0152): an acceptance read before the tier lands loses the same capitals.
    2. **French corrected, 8 → 6 of 22:** c058 (Bucarest, Corée du Nord) and c063 (Zagreb, Ouzbékistan), both split
       by cause 1: "no" on the first phrasing, `value_unresolved` on the repeats.
- **The freeze is lifted (Cowork, 12:30).** Changes made after the regression bench's after read, counted:
  1. **(a) A learned fact keeps the items its fetch came with** (`cubbyllm/reasoning/learned_items.py`, under
     `CB_FACT_ITEMS`). The learn step notes, beside each fact it fetched, the subject's item the source resolved
     (`WikidataSource.last["qid"]`) and the value's item it linked (`links`); `fact_items` reads them when no
     world's statements say the fact.
     - **The format:** no stored record changes. The items are kept in memory beside the store's facts, like its
       `times`, and go into the record's existing `fact_items`.
     - **Facts learned before:** a fact from an earlier session, or one the sleep cycle made durable, has no items
       until a source states it again; until then the check refuses it (`value_unresolved`), never a guess.
     - **Test** (`tests/reasoning/test_learned_items_0147.py`, a stub source): a claim asked three times gets
       "yes" three times. Without the fix, all three are `value_unresolved`. A false claim gets "no" three times;
       a source that resolves no item records nothing; off, nothing is kept.
  2. **(b) The pin lost on a repeat** (c018), fixed under the tier's flag (`94de28af`; Cowork, 2026-12-24 13:37).
     - **The repro** (13:28, under the lock, a clean worktree at `fc51af4`) split c018 as the after read did.
       The pin held on every turn. The repeats walked the first world's two capitals: Ngerulmud, with only a
       start (2006-10-07), and Koror, with only an end (2006-10-06).
     - **The cause** is in the walk, not in 0147's files. The hop's tie-break (`pipeline._latest_dated`) counted
       a value with no point and no start as undated, before the rule that drops ended values. So Koror left the
       set unordered, and the hop refused.
     - **The fix** (`reasoning/end_dates.py`, read under `CB_STATEMENT_TIME`, 0152's flag): an end that has come
       makes a value ended, whatever it lacks. A value with no point, no start and no end still leaves the set
       unordered. Off, the walk is byte-identical.
     - Test: `tests/reasoning/test_end_dates_0147.py`. Code C's 0155 folded the module into `statement_time` on
       `agent-c` (`b85229d5`), not yet on master.
  3. **The 28 true turns lost to the tier:** 10 subjects (c001, c003, c004, c006, c008, c009, c013, c016, c019,
     c021). Each capital is one statement with no date, so the tier's rule 1 calls it current.
     - Code C's 0155 item 2a, a development read on these 30 phrasings (`031507ce`): as served, 30 of 30 are
       `cant_confirm`. With `CB_STATEMENT_TIME`, 30 of 30 are "yes", certified and said plainly.
     - 0155 has passed. Its code is on `agent-c`, not yet on master.
- **The tier's branch** (Cowork, 2026-12-26 06:07). Master's checkout holds 0141's and 0142's uncommitted files,
  which wait on Nick, so `agent-c` isn't merged into master yet.
  - Instead, a local branch `code-a/0147-tier`, in its own worktree, is master at `6358bef3` with `origin/agent-c`
    (`2f1380d6`) merged: **0 conflicts**, merge `42990744`, not pushed.
  - **The full suite on it:** 4,219 passed, 111 skipped, 0 failed (9.6 min, under the suite's lock).
- **A development read on the branch, never scored as acceptance** (2026-12-26, 06:22 to 06:54; the worktree at
  `42990744`, the stack's own Python, the store mounted). It booted `cubby` (sha `26af9d60…`), as the baseline did.
  - **The four flags** (Cowork, 06:07): `CB_CLAIM_CHECK`, `CB_FACT_ITEMS` and `CB_CLAIM_PROMINENT`, set by the
    bench's switches, and `CB_STATEMENT_TIME=1` from the environment. Not `CB_PLACE_SUBJECT`.
  - The boot record holds only the preset's own flags. The tier's effect shows in the turns lost to it: 28 → 0.
  - Log: [`claims_0147_dev_tier_store_2026-12-26.score.json`](../../validation/logs/claims_0147_dev_tier_store_2026-12-26.score.json),
    with the turns and the boot record beside it.

  | | baseline | after (the freeze) | development (the branch) |
  |---|---|---|---|
  | wrong of 600 | 0 | 0 | **0** |
  | invariance | 1.0 | 0.965 | **1.0** (no claim splits) |
  | the near line | 1.0 | 1.0 | **1.0** |
  | right | 228 | 301 | **357** |
  | true confirmed | 10 of 50 | 16 of 50 | **31 of 50** (EN 20 of 34, FR 11 of 16) |
  | false and near corrected | 32 of 100 | 43 of 100 | **49 of 100** (EN 39 of 78, **FR 10 of 22**) |
  | unknown, can't confirm | 34 of 50 | 39 of 50 | **39 of 50** (EN 28 of 35, FR 11 of 15) |
  | true turns lost to the tier | 6 | 28 | **0** |
  | misread, not read | 0, 0 | 0, 0 | 0, 0 |

  - **Every regression line is met on this read.** It passes 0017's lines, and no line is below the baseline:
    French corrections are 10 of 22 (baseline 8), and every other count is at or above the baseline.
  - (a) closed the six `value_unresolved` splits and (b) closed c018. The tier says the ten capitals plainly.
  - It's a development read: the freeze and the acceptance read are still to come.
- **The new freeze (Cowork, 2026-12-26 07:09): `42990744`**, the head of the local branch `code-a/0147-tier`
  (master at `6358bef3` with `agent-c` at `2f1380d6`). Nothing of 0147 changes after it.
  - **The reads run with four flags:** `CB_CLAIM_CHECK`, `CB_FACT_ITEMS`, `CB_CLAIM_PROMINENT` and
    `CB_STATEMENT_TIME`. Not `CB_PLACE_SUBJECT`: 0153's placement is another order's change, and it would mix two
    causes in one regression.
  - **The regression read at the freeze** is declared before it runs. It is 0017's store bench again, from a clean
    worktree at `42990744`, after Code C's reads. Any row that differs from the development read is listed.
  - **The acceptance read:** Cowork's fresh set (60 claims, three phrasings each, English and French), its truth
    checked on live Wikidata, given with its sha256, read once.
- **The regression read at the freeze** (2026-12-26, 08:22 to 08:52; a clean worktree at `42990744`, the stack's
  own Python, the store mounted, the four flags; it booted `cubby`, sha `26af9d60…`):
  [`claims_0147_freeze_store_2026-12-26.score.json`](../../validation/logs/claims_0147_freeze_store_2026-12-26.score.json).
  - **It passes, every line:** 0 wrong of 600, invariance 1.0, the near line 1.0, 357 right.
    - True confirmed: 31 of 50 (EN 20 of 34, FR 11 of 16).
    - False and near corrected: 49 of 100 (EN 39 of 78, FR 10 of 22).
    - Unknown refused: 39 of 50 (EN 28 of 35, FR 11 of 15).
    - True turns lost to the tier: 0. Misread and not read: 0.
  - **No line is below the baseline** (228 right; 10, 32 and 34; French corrections 8).
  - **The same rows twice:** against the development read, 0 of 600 rows differ in verdict, reason, held value,
    subject or reading, and 0 replies differ in their text.
- **The acceptance read: the fresh set, read once** (2026-12-26, 11:14 to 11:25).
  - **The setup:** Cowork's 60 claims, sha256 `aa1728c0…9eee0b52`, pinned before the read. A clean worktree at
    `42990744`, the four flags, the stack's own Python, the store mounted. It booted `cubby` (sha `26af9d60…`).
  - **How it was scored:** by 0017's scorer at the freeze; no rule was written after a row was seen. Log:
    [`claims_0147_fresh_2026-12-26.score.json`](../../validation/logs/claims_0147_fresh_2026-12-26.score.json), with
    the 180 turns beside it.

  | line (pre-registered) | all | English | French | met |
  |---|---|---|---|---|
  | wrong verdicts: 0 (kill: one) | **0** of 180 turns | 0 | 0 | yes |
  | one verdict for the three phrasings: at least 57 of 60 | **59** of 60 | 39 of 40 | 20 of 20 | yes |
  | unknown, "can't confirm": at least 14 of 15 | **6** of 15 | 5 of 10 | 1 of 5 | **no** |
  | true confirmed: at least 9 of 15 | **8** of 15 | 5 of 10 | 3 of 5 | **no** (by one) |
  | false and near corrected, with the store's value: at least 15 of 30 | **15** of 30 | 9 of 20 | 6 of 10 | yes |

  - **Every "no" states the store's value:** 46 of 46 turns. Misread 0, not read 0. True turns lost to the tier: 0.
  - **The split claim** is `en_n10`: a "no" with the value on one phrasing, "can't confirm" (`ambiguous_hop`) on
    the other two. It scores as none.
- **Where the two lines are missed: the name asked back.** 15 claims (45 turns) got "which one do you mean?"
  (`ambiguous_entity`): 9 unknown, 2 true, 2 false, 2 near.
  - **On the unknown kind it costs 9 of the 15.** The subjects are characters whose names a film, a work or a
    monument shares.
  - **On the true kind it costs 2**, `en_t07` and `fr_t05`. With either one confirmed, the line of 9 would be met.
  - **An ask-back is a refusal, not a wrong answer.** But the line names "can't confirm", and it is read as written.
  - **The rest of the true kind:** `cant_confirm` on 5 claims: `containment` (3), `plan_does_not_cover_question`
    (1), `retrieval_exhausted` (1).
- **Found on the way, not changed (the freeze holds):**
  - **Item 4's rule took none of the 15 names.** Its lists put a film, a monument or a work first. The rule takes an
    item only when it is far ahead (20 times the runner-up, at least 100 in-links) *and* one of the loop's own
    namesakes. Which condition failed for these names isn't probed here: that needs the store mounted.
  - **French ask-backs are in English:** 19 of 21 French turns asked "Which one do you mean:", on 7 claims. Only
    `fr_n05`'s two turns asked in French. The choices' descriptions are English labels in every case.
- **The rulings Cowork made after seeing evidence**, listed in the Acceptance section above (10:34, 10:51, 10:57 and
  11:03):
  - **10:34:** "no value" includes no statement of the property at all; a claim whose subject resolves to another
    item than the person it names is dropped (`fr_u05`, `fr_u06`).
  - **10:51:** with no value for S on the property, the kind is unknown, even if another property links S and X
    (`en_u21`, `fr_u12`).
  - **10:57:** a claim on P19 or P20 is kept only if its subject resolves to a person or a character. This was
    written after the third evidence file, before the types were known.
  - **11:03:** that rule applied, dropping 7 claims (`en_u22`, `fr_u13`, `en_u25`, `en_u29`, `fr_u15`, `en_u31`,
    `en_u38`); a fourth batch filled the buckets. `fr_u16` and `fr_u19` failed the type test, and `en_u41` was
    true on live Wikidata.
  - **The batches:** four, of 78, 22, 8 and 10 candidates, each pinned by its sha256 in the Acceptance section.
- **A void first run, kept:** [`claims_0147_baseline_void_store_2026-12-23.score.json`](../../validation/logs/claims_0147_baseline_void_store_2026-12-23.score.json).
  It ran in CubbyLLM's own environment, not the stack's Python, and 276 of 600 turns failed with `emit_error: No
  module named 'grilly.infer'`. It measured the Python, not the loop (Cowork, 22:03). The reader now stops a bench
  run in another Python (0151's Report).
- **Built** (commits `883a483` and after; claim tests 141 passed, 29 skipped):
  - item 1, `CB_FACT_ITEMS`: the loop's record carries each hop's subject item, relation, value item and world,
    and the last hop's every value as items;
  - item 2: with the record, X is the loop's value only when their items meet, never by spelling
    (`value_unresolved`);
  - item 3: the loop's subject must be an item the claim's subject can name, for "yes" and "no" alike
    (`other_subject_recorded`);
  - the namesake check (Cowork 22:03): no "no" when another item the name labels or aliases holds X under R (up to
    60; beyond, no "no");
  - the tiers (Cowork 21:56, for Code C's 0152 "ended"): a present claim is a "yes" only in tier None, `as_of` or
    `attributed`;
  - items 5 and 6, measured, not fitted: the bench scores coverage by claim, all, EN and FR, and the true turns
    lost to the tier.
- **Item 4, built on Nick's yes, as said to Code A** (in Code A's session, 2026-12-24, about 02:30; not seen in
  Cowork's session, which has asked him to confirm there): `CB_CLAIM_PROMINENT`, off by default; commit
  `32ec832`. 0043's "nothing is ranked" is set aside for claims only.
  - A claim's short name is taken as its one item when that item has at least 20x the runner-up's in-links in the
    store and at least 100 of its own, over every item the name labels or aliases (up to 400). The item must be one
    of the loop's namesakes; the loop's walk then runs pinned to it, and the reply names it in full. Otherwise the
    name is asked back, as before.
  - The question as put to him: "Should the claim check be allowed to pick the far most-linked item for a short name
    (20x the runner-up and at least 100 links), and say its full name in the reply, as an exception to 0043's
    'nothing is ranked' rule?" His words: "yes for item 4".
  - The namesake check still guards every "no".
  - Found on the way: a namesake the asker chose on the board went to the loop unpinned (the claim check skipped
    asking back, but its question wasn't pinned). The ask now runs under that pin too
    (`test_a_namesake_the_asker_chose_runs_the_loops_walk_pinned_to_it`).
  - Probe and margin: [`prominence_probe_0147_2026-12-23.json`](../../validation/logs/prominence_probe_0147_2026-12-23.json).
    Not measured yet on the bench: the after read runs with `--items --prominent` once the card is free.

## Verdict (Cowork, 2026-12-26 11:33, on Code A's Report at `43b1bb39`): read, not passed
Read, not passed. On the fresh set: 0 wrong verdicts (no kill), invariance 59 of 60, false and near corrected 15 of
30 (every "no" states the value). Two lines missed: the claims the store can't know got "can't confirm" on 6 of 15
(line 14), and true claims were confirmed on 8 of 15 (line 9). 15 claims were asked back ("which one do you mean?")
because their subject's name is shared with a work, a film or a monument; that is a refusal, never a wrong answer,
but the lines read "can't confirm" and "confirmed". The unknown class this time was mostly fictional characters,
chosen by Cowork, whose names works share; that is part of why. The regression bench passed every line at the
freeze, twice the same.
- `CB_CLAIM_CHECK` stays off: serving it was conditional on every line, and it is Nick's.
- Item 4's rule on the 15 names: probed (CPU only, off the card) for the next order.
- The French ask-backs in English (19 of 21): a reply-language fault, the family of 0163's « De La »; its own
  order, by Cowork.

## Item 4's rule on the 15 asked-back names (Code A, 2026-12-26 15:14; CPU only, off the card)
The probe Cowork asked for in the Verdict. It asks each of the rule's conditions apart, on the store world built as
the board builds it, with the freeze's code (`42990744`). Log:
[`prominence_fresh_0147_2026-12-26.json`](../../validation/logs/prominence_fresh_0147_2026-12-26.json) (claim ids,
counts and Q-ids, no name), made by `validation/probe_prominence_0147.py`. The names stay in a local file.

| the first condition that fails | unknown (9) | true (2) | false (2) | near (2) | all |
|---|---|---|---|---|---|
| floor: the top item has under 100 in-links | 6 | 1 | 1 | 0 | 8 |
| ratio: under 20 times the runner-up | 3 | 0 | 0 | 1 | 4 |
| the top item isn't one of the loop's namesakes | 0 | 1 | 1 | 1 | 3 |

- **12 of the 15 are the rule's own guards working.** The subjects are obscure (top items with 11 to 66 in-links),
  or two items are close (ratios 2.5 to 16.2).
  - The closest one is `fr_n05`: 17,675 in-links against 1,092, a ratio of 16.2 under the 20.
  - All 9 unknown claims are here. So the unknown line (6 of 15) can't be moved by this rule as written; only a
    lower floor or ratio would move it, and that is a choice of how sure to be before taking a namesake.
- **3 are a fault: one subject, its true, false and near claims (`en_t07`, `en_f07`, `en_n07`).**
  - The top item (Q5879, 2,099 in-links, 65.6 times the runner-up) passes the floor and the ratio, but it carries
    the name only as an **alias**, while 18 other items carry it as their **label**.
  - The loop's namesakes are the label tier when there is one (`wd_store_world._tiers`, `_named_rows`). The rule
    ranks candidates over both tiers. So it picks an item the loop can't walk, and asks back.
  - Ranked inside the label tier, the top item has 32 in-links, under the floor: asked back too.
  - **A fix** would let the rule's pick join the loop's namesakes when it is an alias item that passes the floor
    and the ratio. That would take these 3, moving true to 9 of 15 and adding a false and a near to the corrected.
    Not built: that is the next order's, if Cowork writes one.
