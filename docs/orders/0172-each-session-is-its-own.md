# 0172 — Each session is its own: nothing one user says or does reaches another user's turn
status: in progress (Code A, 2026-12-27; Cowork, 18:05: "yours after 0171", started once 0171 went to review); taker: Code A; next: item 0, the inventory and a test per item (no read, no card), then Cowork rules on each fix
written: 2026-12-27 by Cowork · follows: 0171 (its determinism line found the first; its inventory found four more) · hypothesis: none (serving)

## Why
Under `CB_API_ROLES=1` each API session has its own conversation (`api_sessions.CONVERSATION`) and shares a mood
with its company or user (`MOOD`). The rule since 2026-11-13: no turn sees another session's words. 0171 found that
the rule did not hold:
- **Fixed in 0171 (`e5568404`):** `_novelty_seen`, 0079's novelty baseline. One user's turns moved how new another
  user's first turn read.
- **Still shared, by 0171's inventory:**
  - `_turns`: the talk seed counts every draw since boot, so one user's traffic moves another's reply. 0171's
    `CB_TALK_SEED` replaces it, but only under its flag.
  - `_care_high` (`CB_CHAT_CARE`): one turn's high distress stays for every session.
  - `facts_kept` (`talk_format`): one session's spoken facts reach another session's prompt, and the list only
    grows.
  - `watch` / `watch_lines` (`CB_EYE`): the owner's video lines reach every session's talk prompt.
- **None of these reached users:** `CB_API_ROLES` is off in the `cubby` preset, so there are no sessions in what
  users get today. They must be fixed before sessions are turned on for anyone.
- **What it brings:** a firm can let several people talk to Cubby at once, and nothing one person says, feels or
  shows reaches another person's conversation.
- **In plain words:** what you tell Cubby stays in your conversation.

## Build (Code A)
0. **The inventory, complete, and a test per item** (no read, no card):
   - every attribute that the chat, the brain or the server writes while a turn runs, wherever it lives;
   - each placed in `CONVERSATION`, in `MOOD` (shared with the company or user by Nick's rule of 2026-11-13), or
     shared on purpose, with the reason;
   - for each one shared by mistake, a test that fails today: two sessions, one turn in the first, and the second
     session's turn shows the first's state;
   - say how the inventory was made, so that a new attribute can't slip past it (for example, a test that lists
     every attribute a turn writes and fails on one that isn't placed).
   Then **Cowork rules on each fix.**
1. **The fixes:** each attribute shared by mistake goes into `CONVERSATION` (or `MOOD` where Nick's rule puts it),
   and `fresh()` starts it empty. No flag is needed: this restores a rule already in force, and `CB_API_ROLES` is
   off for users.
2. **The guard against the next one:** the inventory test from item 0 runs with the suite.

## Acceptance
- **Kill: one attribute shared by mistake** that the two-session test still shows after the fix.
- **Kill: one attribute a turn writes that the inventory test doesn't place.**
- **Kill: a right answer lost or a new wrong certified** on the regression (the six sets of 0162 to 0167, row by
  row, as in 0169 to 0171). Expected: no row moves, since those reads run without `CB_API_ROLES`.
- **A two-session read** under `CB_API_ROLES=1`, with a set of turns written for this order (no real people's
  chats):
  - session A says facts, distress and a name;
  - session B asks its own questions;
  - B's replies and prompts carry nothing of A's. One that does is a kill.
- **If it passes:** `CB_API_ROLES` stays off for users. Turning it on is Nick's.

## Constraints
- Rules in `CLAUDE.md` hold (< 300 lines a file, `__wiring__`, tests pin the claim).
- No real people's chats are read. Nick's own chat sessions stay out.
- The branch is local, from agent-c, as for 0169 to 0171. Nothing in master's working tree is touched.

## Out of scope
- What the mood is, and whether a company should share one: that is Nick's rule of 2026-11-13.
- Turning on `CB_API_ROLES`, `CB_CHAT_CARE`, `CB_EYE` or any other flag.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
