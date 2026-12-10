# 0119 — Math helpers before the VM: SymPy and Z3 propose, the VM checks, the steps shown in LaTeX
status: in progress (Code A, 2026-12-10; Nick: "yes"); taker: Code A, after 0118 (it built 0085's certificates and 0078's step loop), unless Nick names Code B
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("lets add some tools per example for basic maths we can use sympy before sending to the vm", then the latexexpr link and a Z3 example) · hypothesis: H-E26 (new, `docs/hypotheses/07_E_hardware_economics_and_the_seats.md`)

## Why
Cubby's arithmetic is the step loop's: the emitter writes one operation, the VM runs it. A question that already holds
its mathematics ("what is 3/4 + 2/3", "solve 2x + 3 = 11", "15% of 240", "expand (x + 1)^2") needs no model to write
it, and the bare base cannot do it (0109's read on the card: 0 of 50 two- and three-number additions, 1 of 25
subtractions, the tokenizer's numbers). Nick, 2026-12-10: use SymPy for it, before the VM.

A proposal of 2026-11-25 to run SymPy inside the VM was set aside (order 0086) for three reasons, and this design meets
each: (1) SymPy runs on the host as a sandboxed helper (a Paneer helper, Nick's name), never inside the VM; (2) nothing
is passed to `sympify` or `eval`: a grammar parses the mathematics into a tree built from SymPy objects; (3) SymPy's
result is a proposal and never a verdict: the VM checks it, and what the VM cannot check is refused.
- **What it brings:** exact answers to explicit mathematics (fractions, percents, equations, expansions) in
  milliseconds, each checked by the VM, and the working shown as a mathematician writes it.
- **Over a conventional model:** an LLM computes a sum token by token and can be wrong silently; here a computer
  algebra system computes, an independent check confirms, and the steps are shown with their values.
- **In plain words:** for a maths question Cubby uses a calculator, double-checks the result, and shows its working.

## Build
1. **The inventory first** (in the Report before any read): which checks the VM can do exactly today (the step
   loop's operations; integers, decimals, exact fractions; powers and roots), so each kind below is either checkable
   or refused, never spoken unchecked.
2. **The parser** (a grammar over numbers, the four operations, powers, parentheses, %, √, one or two named variables,
   `=`, and the words "solve", "expand", "factor", "simplify" in English and French): a tree of SymPy objects, exact
   (`Rational`, never floats). A test feeds code-shaped input (`__import__('os')`, attribute access, lambdas,
   strings) and the parser must reject every one.
3. **The helper** (sandboxed: its own process, a 2 s wall cap and a memory cap, no files, no network; registered in
   the harness as `Tool("paneer.math", effect="propose", needs={"calc"})`, with `calc` added to the fact, task, chat
   and help grants): evaluate; solve one equation in one variable up to degree 4; expand, factor, simplify in one or
   two variables. `9**9**9` and the like hit the cap and are refused (a test pins it).
4. **The check, by kind, on the VM:** evaluate, the VM recomputes the same tree as step programs and must reach the
   same value; solve, each root substituted by the VM makes both sides equal, and the roots are said to be all of them
   only when their count (with multiplicity) is the degree; expand, factor and simplify, both forms evaluated by the
   VM at 16 random rational points in exact arithmetic, "equal at points" as 0086 names it, said as such. A kind the
   VM cannot check per step 1 is refused.
5. **Showing the work** (Nick's latexexpr link): each certified step rendered as `x = expression = substituted =
   value`, the form latexexpr prints, with the VM's values passed in, never a value the renderer computed. latexexpr is
   LGPL and documents float values with examples in Python 2 syntax: use it only if it installs and runs under
   `python3` and passes values through unchanged; otherwise write a small renderer of the same form. Shown in the
   audit view and on request ("show the work"), and in chatty mode (0118) when asked.
6. **A second helper, Z3** (Nick, 2026-12-10, his bat-and-ball example; `z3-solver`, MIT, a 16.9 MB wheel for
   Windows, not yet installed): systems of integer and boolean constraints, `paneer.logic`, sandboxed as the first.
   Its terms are built from step 2's tree or read by Z3's own SMT-LIB parser (`parse_smt2_string`); never Python's
   `eval`, which the example uses and which `{"__builtins__": None}` does not make safe. The VM checks a model by
   substituting its values into every constraint; it is called **the** solution only when the VM shows it is unique (a
   square linear system with a non-zero determinant, computed by the VM), else "a solution". "No solution" (Z3's
   unsat core) is not something the VM can check, so it is said as a refusal that names the conflicting constraints,
   never as a certified answer.
7. **Where it is called:** the host sends a turn's explicit mathematics (found by the parser, not by the model) to the
   helper, then the VM. Word problems stay with the step loop (0115); the emitter writing an equation for the helper
   to solve is a later order. Behind `CB_MATH_HELPER=1`, off by default.

## Acceptance (pre-registered)
- **The set:** rule-generated questions (seeded, held; English and French templates), 500 of each kind: integer and
  decimal arithmetic (2 to 5 numbers), fractions, percents, one linear equation, a quadratic with integer roots,
  expanding a product of two binomials; for Z3, square linear systems of 2 to 4 integer unknowns with a unique solution,
  and the same with one constraint flipped so none exists. No model writes them.
- **Line:** on arithmetic, fractions, percents, linear equations and the solvable systems, right on at least 99% of
  each; on every kind, 0 spoken wrong; every unsolvable system refused with its conflicting constraints named. Refusals
  reported per kind with their reason.
- **Kill:** any wrong answer the VM certified, or any input the parser ran as code.
- **Reported:** the helper's and the VM check's times (median, p95); the bare base on the arithmetic kinds with a
  3-shot prefix, for comparison (it scored 12 of 100 on 0109's mixed read).

## Constraints
- Rules in `CLAUDE.md` hold. The helper proposes; only the VM certifies. No `eval`, `exec` or `sympify` on any text.
- SymPy (BSD) is already installed under `python3`; `z3-solver` (MIT) is installed under `python3` for step 6;
  latexexpr is installed only if step 5's check passes.

## Out of scope
- Word problems written as equations or constraints by the emitter (the bat and the ball as two constraints); MATH
  (order 0086); a MoWM `algebra` world (0086's stage 0).

## Report
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
