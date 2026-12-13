# 0135 — A premise the store does not confirm is refused, with what the store holds
status: in progress (Code B, 2026-12-12; 0131's redo waits for its key and Nick's readings; before 0120's read, which waits for it)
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
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
