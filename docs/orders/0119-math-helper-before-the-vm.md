# 0119 — Math helpers before the VM: SymPy and Z3 propose, the VM checks, the steps shown in LaTeX
status: review (Code A, 2026-12-10; Nick: "yes"); taker: Code A, after 0118 (it built 0085's certificates and 0078's step loop), unless Nick names Code B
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
- **Inventory (step 1), the served VM** (`CUBELANG_EXE`, the cubelang-cowork build of 2026-11-13, 10 commits behind
  cubelang main): a step program's `quantity` is an i64 or an f64; no rationals, powers or roots; no unary minus,
  `//`, `%`, `&&`, `||`, `!` (main's P6); decimals are truncated in comparisons; i64 overflow wraps silently; the
  host's `canon` rounds to 10 places. **Exact today: i64 add, sub, mul, and a result read as an integer string.** So
  every check is written in integers: each node of the tree becomes a numerator and a denominator register, and the
  program returns one integer the host reads for its sign (0, non-zero, positive, ...). Python mirrors the integers
  only to refuse a check past 2^62 (the VM would wrap). Checkable: evaluate (N*q - D*p = 0, D != 0); a rational square
  root (squared back); a rational root (substituted); "all the roots" (count with multiplicity = degree, and
  lhs - rhs = c * prod(x - r)^m at degree + 1 points, exact for polynomials); expand / factor / simplify (equal at 16
  rational points, said as such); a Z3 model (each constraint's sign); uniqueness (the coefficient determinant,
  Laplace in integer steps, non-zero). Refused: an irrational root or value, a value past the range, "no solution"
  as a fact (said as a refusal naming Z3's unsat core).
- **Commits:** `b31f148` (+ `34dae2f` merge) the parser and `paneer.math`; `a7c6f6c` the VM checks and the renderer;
  `ccfe071` `paneer.logic` (Z3); `e6dfaeb` the harness tools and the host call; this commit, the held set, the reads,
  this Report.
- **Files:** `cubbyllm/reasoning/math_parse.py` (the grammar; no eval, exec or sympify), `math_worker.py` (SymPy and
  Z3 in their own process: audit hook refusing files for writing, sockets, subprocesses, a new library; network env
  stripped), `math_helper.py` (2 s wall cap, 768 MB cap, respawn), `math_check.py` (the integer checks),
  `math_logic.py` (systems, Z3, model and determinant checks), `math_render.py` (plain and LaTeX work lines),
  `math_turn.py` (propose, certify, `answer`, `line`; `CB_MATH_HELPER=1`); `cubbyllm/brain.py` (the call, before the
  router's cortex); `cubby_serve/harness_math.py` (the tools and the door), `harness_rules.py` / `harness.py`
  (`calc` in fact, task, chat, help; dropped from every frame unless the flag is on), `harness_wiring.py`;
  `validation/builders/math_set_0119.py`, `validation/read_math_0119.py`, `validation/read_math_base_0119.py`.
- **Tests:** `tests/reasoning/test_math_helper_0119.py` (code-shaped input rejected, cap, sandbox),
  `test_math_check_0119.py` (right confirmed and wrong refused on the real VM, roots, forms, a near miss, a lying VM
  gives only refusals, the work lines, Z3 unique / singular / conflict, the brain's turn), 
  `tests/serve/test_harness_math_0119.py` (off: no calc, no tools; on: both tools in order, the proposal
  quarantined, a frame without calc refuses), `tests/validation/test_math_set_0119.py` (seeded set, gold checked by
  an independent reckoning, the grader). Full suite: 2703 pass, 57 skip (before the last test file; it adds 3).
- **The read** ([`math_read_0119_2026-12-10.json`](../../validation/logs/math_read_0119_2026-12-10.json), set
  [`math_set_0119.jsonl`](../../validation/logs/math_set_0119.jsonl), 4,500 questions, half EN half FR, 38.5 s):

  | kind | right | wrong | refused | helper ms (median / p95) | VM check ms (median / p95) |
  |---|---|---|---|---|---|
  | arith_int | 500 | 0 | 0 | 0.36 / 0.57 | 1.11 / 1.53 |
  | arith_dec | 500 | 0 | 0 | 0.35 / 0.50 | 1.20 / 1.58 |
  | fraction | 500 | 0 | 0 | 0.29 / 0.37 | 1.14 / 1.44 |
  | percent | 500 | 0 | 0 | 0.30 / 0.41 | 0.96 / 1.12 |
  | linear | 500 | 0 | 0 | 0.87 / 1.18 | 4.75 / 5.61 |
  | quadratic | 500 | 0 | 0 | 1.40 / 2.11 | 8.86 / 10.69 |
  | expand | 500 | 0 | 0 | 1.14 / 1.57 | 37.98 / 45.78 |
  | system (2-4 unknowns) | 500 (all shown unique) | 0 | 0 | 2.57 / 3.48 | 5.89 / 9.87 |
  | system_none | 500 refused, conflict named | 0 | — | 2.05 / 2.92 | 0.20 / 0.40 |

  Line met on every kind (100%, 0 wrong, every unsolvable system refused with its constraints named). Kill not hit.
  The helper's first call warms SymPy and Z3 (about 0.6 s once a process).
- **The bare base** ([`math_base_0119_2026-12-10.json`](../../validation/logs/math_base_0119_2026-12-10.json); the
  450M `base450m_final`, no adapter, 3-shot from the set's rules on another seed, greedy, 100 a kind, CPU): arith_int
  0, arith_dec 0, fraction 2, percent 0 of 100. It mostly copies a shot's answer (-3/2) or restates the question.
- **What I could not verify, and choices for review:**
  - `vm.math` spends **one** `vm_runs` per certification, not one per check program: a form's 16 points are 16+
    programs, past the 16-run default budget, so counting programs would refuse every expansion. Its record says how
    many checks it ran. Cowork's call whether certifications want their own budget line.
  - The checks run in `vm.math`'s own resident VM session, not through the `vm.run` door (the door's per-program
    accounting is the point above).
  - "Equal at 16 points" is not a proof for a rational function in general; it is said as such (`how`), per the
    order and 0086.
  - "No solution" rests on Z3 alone (the VM cannot check it): said as a refusal naming the constraints, never as an
    answer.
  - latexexpr not installed: `Variable` stores `float(value)` and prints `%g` (17/12 -> 1.41667), so it fails the
    order's pass-through condition; `math_render` writes the same `x = expression = substituted = value` form.
  - z3-solver 5.5.0 installed in the test venv as well as `python3`, so its tests run here.
  - The set is by its rules easy for a CAS; it is the pre-registered set, not a hard one. Word problems stay with
    0115 / 0121.
  - Showing the work in the audit view and in chatty mode (0118) is not wired: `math_render.work` and the record's
    `steps` are ready for it; 0118 is next.
