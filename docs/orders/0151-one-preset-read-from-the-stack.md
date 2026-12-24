# 0151 — One preset, read from the stack: the harness's copy removed, and the reads that booted it marked
status: in progress (Code A, 2026-12-23); taker: Code A, after 0149's last round and before 0147's bench is built
written: 2026-12-23 by Cowork · follows: 0150 (Code C found it while setting up its read), 0017, 0118 · hypothesis: none (the benches' own soundness)

## Why
The validation harness carries its own copy of the served preset, and the copy is no longer the served one.
- **The copy** (`validation/talk_modes_0118.py`, `PRESET_ARGS`, marked "cubby-stack's stack.py, 2026-12-10") boots
  `base450m_cont` with the `v12e` emitter adapter and the `talk_v3a` talk adapter.
- **The stack's `cubby` preset today** boots `base450m_entity_0109` with `cubby450m_s0_entity` for both adapters.
- **Nine benches import the copy:** `claims_0017`, `read_talk_modes_0118`, `stress_cold_0130`, `stress_line_0130`,
  `exp_0132_monologue`, `naps_line_0132`, `naps_warmup_0132`, `practice_line_0132` and `off_0140`.
- So some reads measured a seat that wasn't the one served that day. 0017's review is one: its two certified wrongs
  were found on the copy. (Code C's dry run for 0150 shows the served preset gives the same two.)
- **The stack's preset is itself an uncommitted edit** in cubby-stack's working tree (the file was last changed on
  2026-12-18), so no commit says when the served seat changed.

**What it brings:** every number we quote describes the Cubby people actually talk to, and each log says which one it
booted.

## Build (Code A)
- **One source.** The harness reads the `cubby` preset from cubby-stack (a checkout beside this one), through the
  function the stack itself uses. Or it stops at boot when its own arguments differ from the stack's. No second copy
  of the arguments or the flags stays in `validation/`.
- **Every log records what it booted:** the arguments, the flags, and one hash of the two.
- **The data root is checked before boot.** A runner stops when `CUBBY_DATA` doesn't hold the cache it needs. It
  never lets the server write a new key or a new cache into a repo. 0017's runner says "master's data root":
  corrected to the folder that holds the data.
- **The audit, a table in the Report:** for each of the nine benches, its order, the date of each read, the seat it
  booted, and the seat the stack served that day, as far as the files and logs can say. "Unknown" is written where
  they can't.
  - One line more: how bench 3 boots (it doesn't import the copy).
  - Each affected order's Report gets one dated line saying which seat its numbers describe.
  - No number is changed, and nothing is read again here.
- **The served preset gets a commit, as a proposal first** (added 2026-12-23, after Code A's answer). Today it lives
  only in cubby-stack's working tree, from several hands: Code A's two flags (`CB_PREMISE_CHECK` and `CB_NAP_WARMUP`,
  orders 0135 and 0132), an earlier session's `BUILTIN_PRESETS` and `--ask`, and the model swap of 2026-12-18, whose
  author the files don't show. Prepare, without changing the working tree:
  - the real diff, line endings set aside;
  - each part attributed, as far as the transcripts and logs say;
  - the `models` default taken out of the source (it holds a local path; that belongs in the user's config or in
    `CUBBY_MODELS`);
  - the preset's label corrected (it still names the old base).

## Acceptance
- A search of `validation/` finds no copy of the preset's arguments.
- A test boots with a preset that differs from the stack's, and the boot fails with a clear message.
- The audit table is in the Report, and the dated lines are in the affected Reports.
- The proposal for cubby-stack's commit is in the Report.

## Constraints
- Nothing in cubby-stack's working tree is changed, committed or cleaned before Nick's yes on the proposal. It
  fixes which Cubby is served, so the yes is his.
- No read is repeated. A bench that needs its numbers on the served seat gets that in its own order (0147 does it for
  the claim checks, on a fresh set).
- Bench 3 isn't changed.

## Out of scope
- Mounting the store in the served preset. 0150's second row measures what it would change.

## Report
