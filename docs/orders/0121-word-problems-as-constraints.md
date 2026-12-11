# 0121 — Word problems as constraints: the emitter states the problem, Z3 solves it, the VM checks the solution
status: in progress (Code A, 2026-12-11; approved by Nick: "yes"); taker: Code A, after 0119 (it builds the Z3 helper this order uses), unless Nick names Code B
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
<!-- the taker fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
