# 0121 — Word problems as constraints: the emitter states the problem, Z3 solves it, the VM checks the solution
status: blocked (Code A, 2026-12-11: the rows, the read and the notebook are in; the training and the read, about 2 h on an A100 and about 14 units, wait for Nick's word; Report finding 1 (arm C as built is H-E19's one-pass shape) and question 2 are for Cowork first); taker: Code A, after 0119 (it builds the Z3 helper this order uses), unless Nick names Code B
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick ("yes", to "Should I write the word-problems-as-constraints order?", after his Z3 bat-and-ball example) · hypothesis: H-E28 (new, `docs/hypotheses/07_E_hardware_economics_and_the_seats.md`)

## Why
The emitter solves a word problem as a plan: one VM step a turn, the values written back, k tries voting and the answer
spoken at m of k (0078). With S1's adapter that is **32 right, 0 wrong, 88 refused** on 0078's 80:200 dev split. H-E19
found where it fails: the 450M picks the **order** of later steps poorly (per step 0.55), and a whole program in one
pass was worse (5.5% against the step loop's 22.9% on the 236 program-first held-out problems).

A set of constraints has no order. "The bat costs 100 more than the ball" is `bat = ball + N2` wherever it sits in the
problem; each sentence becomes one constraint, and the solver, not the model, finds the order. Nick's Z3 example is the
shape: two constraints, Z3 gives bat 105 and ball 5. Here the VM then checks the values in every constraint, and the
answer is spoken only when the VM shows it unique and the votes agree. **Certified is not correct:** a constraint set
the emitter wrote wrong can have a valid solution, so the wrong count against the gold is the line, as everywhere.
- **What it brings:** the emitter only translates each sentence into a relation, which is the part a small model can
  do; the solving and the checking are exact.
- **Over a conventional model:** an LLM works a word problem out token by token and an early slip carries to the end;
  here the problem is stated, solved by a solver and checked, and a wrongly stated problem is caught by the vote or
  refused.
- **In plain words:** Cubby writes down what the problem says, a solver finds the numbers, and Cubby checks them before
  answering.

## Build
1. **The form:** the question with its numbers as the host's slots (`N1`, `N2`, as `emitter_data.slot_record` places
   them); the emitter writes unknowns, one constraint a line over unknowns and slots (0119's grammar), and the unknown
   asked for. No digits are copied by the model.
2. **Rows, converted by rule** (`validation/builders/constraints_0121.py`): `import_tinygsm`'s kept records (part 0,
   and parts 1 and 2 if 0115 brought them), each program's assignments as equations (`v = expression` over earlier
   variables and slots), its return as the asked unknown. **Every row is solved by 0119's Z3 helper and checked by
   the VM; a row whose answer differs from the program's is dropped and counted.** The eval questions out by
   import_tinygsm's 10-word rule, GSM8K's dev and test and the 236 held-out on its list, as 0115 does.
3. **Arm C:** an adapter on the emitter seat (today's base; S1's recipe; rows rendered as one document a problem), k 8
   tries, Z3 then the VM on each, the answer spoken at m 7 of 8 and only when unique (0119's rule); else refused.
4. **Arm Cs, only if C lands between the gate and the kill:** the same rows recut one constraint a turn, the host
   showing the constraints so far (the step loop's shape), its own adapter.
5. Training on Colab at Nick's word on units; the timing and the estimate go to him first.

## Acceptance (pre-registered; `exp_0078_dev_read.py`, the real VM, 80:200, k 8, m 7)
- **Gate:** arm C at least 37 right (S1's 32 + 5) and 0 wrong.
- **Kill:** fewer than 32 right, or any wrong.
- **Reported:** the 209 split; the 236 program-first held-out (the step loop's 22.9%, one pass's 5.5%); rows dropped at
  conversion and why; how many held-out problems the rule-converted form cannot state (an unknown defined only by a
  relation, as the bat and the ball); refusals by cause (no unique solution, the votes split, Z3's limit).

## Constraints
- Rules in `CLAUDE.md` hold. No model writes a row; held-out problems never trained on or shown to a writer. The speak
  rule is 0078's, unchanged; the helper proposes and only the VM certifies.

## Out of scope
- Rows written in the bat-and-ball shape by anything but a rule; MATH (0086); serving the arm before its gate passes.

## Report
- **Commits:** `890a801` (status), and the commit carrying this report (`[0121] rows, read and notebook ...`).
- **Files:**
  - `cubbyllm/reasoning/constraints.py` (new): the form (`Form`, `render`, `read`: a grammar that refuses what is not
    a set), `from_program` (a slot-form step program, by rule: one equation a block, the VM's left-to-right order
    bracketed, `assign 0; add x` is `x`), `fill` (slots only, `canon` decimals), `system` (unevaluated, 0119's
    `math_parse`), `solve` (Z3 Reals, in 0119's worker), `defined_in_order`, `certify` (every equation in the VM's
    integers, `math_logic.check_model`; unique when defined in order, or square linear with a VM determinant not 0).
  - `cubbyllm/reasoning/math_worker.py`: a text starting `constraints:\n` goes to `constraints.solve`; 0119's
    systems unchanged. And two fixes to 0119's worker (finding 6).
  - `validation/builders/constraints_0121.py` (new): TinyGSM's kept programs -> rows; each solved by the helper,
    certified by the VM, its gold checked; drops named; the eval ban again (`tinygsm_all.eval_banned`).
  - `validation/exp_0121_read.py` (new): arm C's read (`run`), the acceptance (`--score`: 80:200 at k 8, m 7, the
    gate and the kill, the 209, the 236, refusals by cause), and `--statable` (the gold programs through the rule).
  - `notebooks/_build_emitter_c_0121.py` + `emitter_c_0121.ipynb`: S1's recipe on the rows, then the read and the
    score, resumable. Unexecuted.
  - Tests: `tests/reasoning/test_constraints_0121.py` (18), `tests/validation/test_constraints_0121_build.py` (6).
  - Logs: `validation/logs/constraints_0121_2026-12-11.json` (the build), `statable_0121_2026-12-11.json`.
  - Data (git-ignored): `standin/data/out/constraints_0121.jsonl`, copied to the Drive's `emitter/` (same sha256).
- **Tests:** 24 new (18 + 6), on the real VM and Z3 5.5.0; with 0119's, 101 pass. While Bitdefender blocked
  `libz3.dll` (finding 6) the Z3 ones skipped with that reason instead of failing to collect; Nick restored the DLL
  (its sha256 matches the wheel's RECORD) and they ran again. Full suite: 2795 passed, 58 skipped, 1 failed (349 s, 4 threads). The failure is 0107's highway test, which asked for bit-equality across BLAS thread counts (2.4e-7 apart at 4 threads, equal at 1); it is fixed in its own commit and passes at 1, 4 and 6 threads.
- **Measured** (CPU; the acceptance lines wait for the card):
  - **Rows** (`constraints_0121_2026-12-11.json`, TinyGSM part 0, the part 0115 used): 340,881 read, **340,857 kept**
    (339,545 train, 1,312 val), **24 dropped, all "the VM's answer differs from the program's: a float's rounding in
    its gold"** (`tinygsm-83384320004829`: gold 4139999.9999999995, the VM's exact 4140000; `...005979`: gold "-0");
    0 dropped for an eval overlap at this stage (0078's filter had taken them; the 10-word check ran again on v12e val,
    the 236's file, GSM8K test and dev). Every kept row is **defined in order** (0 by a determinant). 16,939 (5.0%)
    write a constant neither the question nor the world holds. Unknowns 1 to 10 (1: 82,864; 2: 92,151; 3: 77,769;
    4: 37,683; 5: 25,321; 6+: 25,069). 523.6 s on 5 workers; the VM cubelang `426db4a`; out sha256 `f5bf268b...`.
  - **What the rule form can state** (`statable_0121_2026-12-11.json`, the gold programs converted, filled, solved by
    Z3, certified by the VM, equal to the gold): **80:200 120 of 120** (26 write a constant), **the 209: 209 of 209**
    (59), **the 236: 236 of 236** (0). None needs a relation: every gold program is a step program, so every form is a
    chain of definitions.
  - **The read, end to end, with a stand-in emitter** that writes each dev problem's gold form 7 times of 8 and a
    wrong set once (scratch, a check of the plumbing, not of a model): 120 right / 0 / 0 on 80:200, 209 / 0 / 0 on the
    209: the read's prompt is the rows' prompt and its slot tables fill every gold form.
  - **Gate / kill:** not read. The training waits for Nick's word on units.
- **Not verified here:** the training
  and the read on a card; the notebook (unexecuted); `TorchStepEmitter` with this
  adapter; the read's seconds a question.
- **Found on the way:**
  1. **The order's argument may not hold for arm C as built; the reasoning is the deliverable here.** Rows converted
     by rule are TinyGSM's step programs restated as definitions, in program order: 100% of the 340,857 are "defined
     in order", none a relation, and the order rules out relation rows not written by a rule. On the gold forms of dev
     and the 236, **1,380 of 1,626 later lines (85%) use an earlier unknown** (`s1 = s0 - $N3`). That is H-E19's
     one-pass shape: there, 87% of later gold steps chain from a register, the model chains 34% of the time ("a
     register name is a pointer with no content"), about 22% a later step, 5.5% one pass on the 236. The form changes
     the syntax (one line a block; 110 tokens a row against S1's 139), not what the model decides in one pass, and Z3
     orders nothing because a chain of definitions has one order. **My prediction: arm C lands near the one-pass arm,
     under the kill (32).** The pre-registered read settles it, and the training is about an hour.
  2. **Unit facts.** My first build slotted TinyGSM without the arithmetic world, while GSM8K's records and 0078's read
     place unit facts as `$K` slots (`[K1 = 4 weeks per month]`): 37 of the 329 dev gold forms needed a `$K` the read
     did not have. I stopped that build and gave both the world; the gold forms then read 329 of 329. S1's own TinyGSM
     step rows lack `$K` too (0 of 76,603 in `tinygsm_step_s0`, against 6,294 of 34,814 GSM8K base rows).
  3. The build's log hashed `\n` lines while Windows wrote `\r\n`: the builder now writes `\n`, and the file was
     converted; file, Drive copy and log agree.
  4. 0119's `parse_system` (one-letter names, at most 4 unknowns, integers) cannot carry TinyGSM's chains (up to 10
     unknowns, rationals), hence `constraints.py`, its own reader over 0119's `math_parse` and `math_logic`.
  5. The acceptance names `exp_0078_dev_read.py`, which runs the step loop; arm C's read is `exp_0121_read.py`, on
     0078's dev order and index (`load`), split (80:200) and speak rule (`held_read`, `choose_m`), unchanged: k 8
     sampled at 0.7 / top-k 40, m 7, uniqueness per try.
  6. **0119's worker and a libz3 that will not load** (Bitdefender flagged `libz3.dll` today, Cowork's note; the
     wheel matches PyPI's hash, so most likely a false positive, Nick's call). Three faults, fixed: `warm()` solved a
     Z3 system before the sandbox closed, so the whole worker died, SymPy kinds included; z3's "Could not find
     libz3.dll" print went to stdout, the answers' channel, where the helper read it as an answer; and the worker
     caught only `ImportError`, while a blocked DLL raises `Z3Exception`. Now each kind warms on its own, library
     prints go to stderr, and `math_logic.z3_missing()` (any error on `import z3`, the worker's verdict kept from
     before its sandbox closes) makes systems and constraint sets refuse with `no Z3 here (z3-solver): Z3Exception`
     while the other kinds answer, through the real sandboxed helper here. A test stubs the failing import (z3's
     print included). 0119's tests used `importorskip("z3")`, which does not catch `Z3Exception`; they skip now.
- **Questions:**
  1. **Nick:** train and read arm C as pre-registered? About 2 h on an A100, about 14 units: the training is about
     68 min (37.7M tokens a pass against S1's 208M in 378.4 min on the same recipe), setup about 10 min (cubelang's
     build), the read of 565 questions (two decodes each) 30 to 60 min. The rows are on the Drive.
  2. **Cowork:** given finding 1, run C alone (the claim's own test), or also Cs, one constraint a turn with the values
     written back as slots (what took H-E19 from 5.5% to 22.9%)? The order runs Cs only between the gate and the kill.
  3. S1 also trained on GSM8K's train programs (with their unit slots); the order names TinyGSM only, so they are not
     in. Add them?
