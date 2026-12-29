# 0179 — A number or a name is held only as a whole word of the facts, not inside a longer one
status: in progress (Code A, 2026-12-28: item 0, the count from the logs, on `code-a/0179-whole`, local); taker: Code A
written: 2026-12-28 by Cowork · follows: 0178 (found in its held read) · hypothesis: none (a guard's rule, read on the logs first)

## Why
0178's held read showed it. 0010's `chat_check` passed "You are 12 years old." and "24 inches" because
`grounded_prose` (`cubbyllm/reasoning/ask_words.py`) holds a number when it occurs anywhere in the joined facts. It
falls back to `low not in hay`, a substring test, so "12" is held by the crisis line's "112" and "24" by its "24/7".
A capitalised word goes through the same fallback, so "Ann" would be held by "Annapolis". The guard also runs on
the ask loop's prose (`ask_claims`, `ask_profile`, `web_report_answer`), not only on chat, so the hole is on the
path that speaks certified answers.

**What it brings CubbyLLM:** the name-and-number guard checks what it claims to check. Every number and name
Cubby says must be one the facts hold, whole. A conventional model has no such guard at all. This one had a hole
the size of any number written inside another.
**In plain words:** Cubby can't borrow a "12" from a phone number to make up an age.

## Build (Code A)
- **Branch:** `code-a/0179-whole`, local, from `code-a/0177-echo` at `2f4d9630`, the last passed chain. That way
  the regression's baseline is `reg0177_<set>`. Nothing in master's working tree is touched.
- **Item 0, the count, before any code:** run `grounded_prose` as it is, and as it would be with whole-word
  holding, on every committed reply that went through it in a read of order 0158 or later. Read them from git, as
  0178's item 0 did, with each reply's own facts. That covers the ask loop's paraphrases, the web reports and
  `chat_check`'s chat replies.
  - **Count the replies whose verdict changes,** in two classes: a number held only inside a longer number, and a
    name held only inside a longer word.
  - **List every one:** the token, the fact that held it, and the reply.
  - Send me the list before the build, and I'll read each. A made-up value is a catch. A value the facts hold in
    another written form is a false refusal, and the build has to keep it.
- **The build, behind `CB_GROUND_WHOLE=1`** (off by default, and off nothing changes):
  - **A number** is held only if its `_num_key` is one of the facts' number tokens, or the entity's, or it is a
    whole token of `date_words(facts)`. There's no substring fallback.
  - **A capitalised word** is held only as a whole word of the facts, the entity or the date words, compared case
    aside. The possessive rule stays. Any other form item 0 shows the facts hold, such as a plural, is ruled on
    from that list before it's built, and listed.
  - `category_claims` is unchanged.
- **Tests:** the made cases ("12" against "112", "24" against "24/7", "7" against "24/7", "Ann" against
  "Annapolis", "574,482" against "574482" still held, "Haslam's" still held), and every item 0 row, pinned.

- **Ruled after item 0's count (Cowork, 2026-12-28 18:52). These are rules written after rows were seen:**
  - **The possessive** is stripped on both sides.
  - **A leading elided article** (d', l', j', m', n', s', t', c', qu', jusqu', lorsqu', puisqu') is dropped before
    the whole-word test, on both sides. On the reply's side, "d'Ivan" is then tested as a name.
  - **Item 0's catches are refused:** 20 on master's paths (#1–8, #10–13 and #16–23; #19 is among them). #9,
    #14 and #15 are held. #24 comes from 0178's branch-only record route.
  - **Item 0 runs again with the elision rule** before the build, and every changed reply is read by Cowork.
  - **0178's record-route reply (#24) goes to 0180.**

## Acceptance (pre-registered)
- **The gate:**
  1. Every made case above goes as written.
  2. Every item 0 row I read as a catch is refused with the flag on.
  3. Every row I read as a false refusal is held with the flag on.
- **The kill, on the regression** (the eight sets, pinned `m0175_2026-12-28`, read as `reg0177_<set>` with the
  flag added, served only, like `reg0177`; corrected by Cowork, 2026-12-28 19:16: "stage_agree" was the held reads'
  wording):
  - a right certified answer lost;
  - a new certified wrong;
  - a spoken reply that changes when its old wording held only whole tokens.
  Every changed reply is listed, and I read each one.
- **Reported:**
  - item 0's counts by class and by path (ask loop, web report, chat);
  - the regression's changed replies, by class;
  - what the guard now refuses that it passed before, with the fallback each one took.

## Constraints
- Rules in `CLAUDE.md` hold. The branch is local, and every read is pinned and at a commit.
- Rules written after rows were seen are counted and listed.
- Nothing is read from a real person's chats. Nick's chat sessions stay out.
- Don't open or name anything after the 0141 and 0142 files in master's working tree.

## Out of scope
- 0178's routing and guard: they go to 0180.
- Any other guard rule, and any change to `has_value` or `value_check`.
- Turning on this order's flag or any other.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
