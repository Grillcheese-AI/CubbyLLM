# 0120 — Think mode: Cubby proposes where a request goes, the harness decides whether it runs, the VM still certifies
status: in progress (Code B, 2026-12-11; after 0129, as queued in the inbox; 0110's hour and 0117's Fisher read wait for Nick's word) · approved (Nick: "yes"); taker: Code B, after 0110's step 2 (its place against 0117 is Nick's call), unless Nick names Code A
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("While the answer is confirmed by the vm, cubby needs a minimum of thinking autonomy to be able to decide where to route the request", then "yes" to writing it as an order) · hypothesis: H-E27 (new, `docs/hypotheses/07_E_hardware_economics_and_the_seats.md`)

## Why
Today the route is hand-written rules: the thalamus in `cubbyllm/brain_route.py` (patterns for questions, wh-facts,
"write me...", help) picks the turn's kind, and the kind's grant picks the tools (`GRANTS` in
`cubby_serve/harness_rules.py`). Rules miss phrasings and cannot try a second place when the first one refuses. The
harness's docstring says the model never decides which tool runs. Nick's word changes that sentence, not the rest: the
model **proposes** the route from a closed menu; the registry still **decides** whether it runs (deny by default,
grants by kind, budgets); the VM still certifies every fact. A wrong route costs time or a refusal, never a wrong fact.
- **What it brings:** Cubby finds the right place for a request it was not written a rule for, and tries another place
  when the first refuses.
- **Over a conventional model:** an agent picks tools freely and nothing checks what comes back; Cubby picks too, inside
  a menu the harness enforces, and nothing is said that the VM did not certify.
- **In plain words:** Cubby decides for itself where to look for an answer, and if it looks in the wrong place it looks
  again; it never makes something up.

## Build
1. **The menu (closed):** `facts` (the store, then the VM), `math` (0119's helper, then the VM), `plans` (the step
   loop), `web` (0093's news and events; `fetch`, only where the kind grants it), `memory` (the memory cortex),
   `record` (what Cubby saw and heard, 0096 and 0098), `talk`. Each names a turn kind and its tools; anything else falls
   back to today's thalamus.
2. **The proposer:** the emitter seat writes the route as a call in its own program form (an ordered list, up to 3
   items); the host checks every item against the menu before anything runs. No new protocol in the text a user sees.
3. **Retry:** when a route ends in a refusal, the next item runs, within 3 routes and the frame's budget (8 tool calls,
   10 s); every attempt is in the ledger and the certificate.
4. **Training rows, rule-labelled** (no model writes them): sets whose kind is known by construction (fact questions
   -> `facts`, 0119's generated mathematics -> `math`, GSM8K train -> `plans`, 0093's news questions -> `web`, the talk
   set's turns -> `talk`, 0110's watch questions -> `record`), and outcome rows from the ledger, where route A refused
   and route B certified (B is the label). Held sets per item, never trained on. Sets already on disk; a download waits
   for Nick's yes.
5. **The harness's docstring** says the new rule: the model proposes the route; the harness decides whether it runs.
6. Behind `CB_THINK=1`, off by default.

## Acceptance (pre-registered)
- **Arms:** T (today's thalamus), P (one proposed route), P+R (proposed, with retries).
- **Route read:** on the held sets, the share of turns each arm sends to the right item, per item.
- **Line (end to end, a mixed held set in fixed proportions):** P+R right at least T's + 5 points, spoken wrong not
  above T's, the median added time at most 300 ms.
- **Kill:** spoken wrong above T's, or right not above T's.
- **Reported:** how often a retry rescued a turn; routes the host rejected (outside the menu); the proposer's time.

## Constraints
- Rules in `CLAUDE.md` hold. The grants, `NEVER_LIVE` and `NO_EXTERNAL` are unchanged: a proposal cannot widen what a
  kind may do. Held sets are never shown to a writer or trained on.

## Out of scope
- Experts chosen per request (H-E25, 0117); tools beyond the menu; a route spanning several turns.

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
