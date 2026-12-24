# 0151 — One preset, read from the stack: the harness's copy removed, and the reads that booted it marked
status: done (accepted by Cowork, 2026-12-23) but for the stack's commit, waiting on Nick's yes; taker: Code A, after 0149's last round and before 0147's bench is built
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
- **One source: `validation/served_preset.py`.** It reads the `cubby` preset through cubby-stack's own `Stack` (its
  `stack.json` and built-in presets) and `preset_argv`, the function that builds the brain's command line. It finds
  the stack through `$CUBBY_STACK`, else a `cubby-stack` checkout beside this one or beside any folder above it, so
  a worktree under `validation/logs` finds it too. Nothing is copied.
  - `talk_modes_0118.brain_served` boots through it, and so do the nine benches and `exp_0092_serving`, which
    carried a second copy. Their `PRESET_ARGS`, `PRESET_ENV` and `PRESET_NOW` are gone.
  - The probes that load a trunk with a named adapter (`exp_0095`, `0097`, `0099`, `0128`, `head_*`) aren't boots
    of the served preset, and are left as they are.
- **Every log records what it booted.** Each boot appends its record (the arguments with `{models}` kept, so no local
  path is logged; the flags; one sha256 of the two) to `<raw output>.booted.jsonl`. The first record pins the rest:
  a later chunk on another preset stops, naming both hashes. `CB_PRESET_SHA` pins one by hand. Each reader puts
  `booted` into the committed log.
- **The data root is checked before boot.** It must hold `host.key`, `hdc_world.sqlite`, `wikidata_cache` and
  `web_cache`; otherwise the run stops, telling you to point `CUBBY_DATA` at the folder that holds the data. So no
  new key and no empty cache is written into a worktree. The "master's data root" in 0017's and 0140's runners is
  corrected to that wording.
- **Tests:** `tests/validation/test_served_preset_0151.py` (5), with a stand-in stack checkout:
  - the preset comes through the stack's own command line;
  - a boot on a preset that differs from the pinned one fails with "not the one this run started on" (pinned by
    argument, by `CB_PRESET_SHA`, and by a run's first boot);
  - the data root without the key fails;
  - no `PRESET_*` name is left in `validation/`.
  - `tests/validation` with the guard suite: 688 passed, 21 skipped.
- **The audit.**
  - **Sources:** the logs' dates, their commit times, and the stack's own boot log (`brain.log` in the stack's home,
    which prints each boot's base). The stack booted nothing between 2026-11-27 and 2026-12-18. The seat it served
    on a day with no boot is the one its tree held, read from the next boots: 2026-12-18's boots until 16:07 still
    loaded `base450m_cont`. The entity seat was first served at **2026-12-18 16:30:08** (CubbyServe at `f987315`).
  - **Flags:** `CB_TALK_CHECKED` and `CB_TALK_CAP` came 2026-12-04 (Nick); `CB_PREMISE_CHECK` and `CB_NAP_WARMUP`
    came 2026-12-15, after 18:30 (Code A).

  | bench | order | read (log) | booted | the stack served | same? |
  |---|---|---|---|---|---|
  | `exp_0092_serving` | 0092 | 2026-12-03 | cont · v12e · talk_v3a, 5 flags | the same | yes |
  | `talk_modes_0118` + `read_talk_modes_0118` | 0118 | 2026-12-11 | 0118's copy: cont, 7 flags | the same | yes |
  | `exp_0132_monologue` (boots 0092's copy) | 0132 | 2026-12-14 | cont, 5 flags | cont, 7 flags | seat yes; flags lack `CB_TALK_CHECKED`, `CB_TALK_CAP` |
  | `stress_line_0130`, `stress_cold_0130` | 0130 | 2026-12-14; 2026-12-15 (by 10:34) | 0118's copy | the same | yes |
  | `naps_line_0132` | 0132 | 2026-12-14; 2026-12-15 (by 10:34) | 0118's copy | the same | yes |
  | `naps_warmup_0132` | 0132 | 2026-12-15 (by 14:02) | 0118's copy (the arm sets `CB_NAP_WARMUP`) | the same | yes |
  | `practice_line_0132` | 0132 | no read logged | — | — | unknown |
  | `off_0140` (off check, client runs) | 0140 | 2026-12-16 | 0118's copy + the two 12-15 flags | the same | yes |
  | `off_0140` client, the firm | 0140 | 2026-12-23 | the same | entity_0109 · s0_entity ×2, 9 flags | **seat no** |
  | `claims_0017` (store and natural runs) | 0017 | 2026-12-23 | 0140's boot: cont, 9 flags | entity_0109 · s0_entity ×2 | **seat no** |
  | bench 3 (`bench3_0084`, its own `SEAT`, no preset) | 0084 | 2026-12-15 on | cont · v12e emitter only | cont until 12-18 16:30, then entity | until 12-18 yes, then **no** |

  - Dated lines went into 0017, 0084, 0092, 0118, 0130, 0132 and 0140. No number is changed, and nothing is read
    again.
- **The proposal for cubby-stack's commit** (not applied: Nick's yes first). The patch is
  `validation/logs/cubby_stack_preset_proposal_0151_2026-12-23.patch`.
  - **The real diff:** 5 files, 56 lines in and 16 out, with line endings set aside. Git itself counts the same:
    the tree's CRLF warnings are for later checkouts, and no file differs whole.
  - **Code A, 2026-12-15 (orders 0135 and 0132):** `CB_PREMISE_CHECK` and `CB_NAP_WARMUP` in the `cubby` env, with
    their comment, and their check in `tests/smoke.py`.
  - **A session in the cubby-stack folder, 2026-11-27 (its transcript):**
    - `BUILTIN_PRESETS`, so a copy in `stack.json` never stands in for the code's presets;
    - `--ask` in both presets;
    - the admin page's read-only built-in presets (`console/app.js`, `cubbystack/console.py`);
    - `RUNNING.md`'s paragraph, and the smoke checks for the frozen copy.
  - **Unknown author, 2026-12-18 between 16:07 and 16:29:**
    - the model swap: `cubby` to `base450m_entity_0109` with `cubby450m_s0_entity` in both seats, and `base450m` to
      the entity base, keeping its old adapters;
    - the `models` default.
    - No Claude Code transcript has an edit at that time. The stack's log shows that afternoon's boots trying other
      bases first (`more_A_9071`, `base450m_cont` without `grilly`). It looks done by hand.
  - **Changed in the proposal:**
    - the `models` default goes back to `None`. Nick's `stack.json` sets `brain.models`, so the stack resolves the
      same folder;
    - the `cubby` label becomes "Cubby (base450m_entity_0109, the s0_entity adapter in both seats)".
  - **For Nick to look at:** `base450m` now loads the `v12e` emitter on the entity base, and that adapter was trained
    on `base450m_cont`. If that preset is kept, its base or its adapters want a choice.
- **Not verified here:** no bench booted end to end on the new reader; that needs the card, and 0147 is the first
  read to do it. The record's hash is `26af9d60…` for today's `cubby` preset.
- **Added 2026-12-23, after review (0147's first baseline):** the reader also checks the Python. The stack boots the
  brain in its own Python (`brain.python` in `stack.json`), and the entity seat loads only there (it needs grilly2's
  `grilly.infer`). A bench started in another Python stops. A baseline run without this check failed 276 of 600
  turns on that module, and it is kept as void (0147's Report). Test: `test_a_bench_in_another_python_than_the_stacks_brain_stops`.
- **A test failed as committed (2026-12-23):** `test_no_copy_of_the_preset_stays_in_validation` passed only while
  `served_preset.py` was untracked. Committed in `0b07db5`, the test found `PRESET_ARGS` in that file's own docstring,
  which names the removed copy. Fixed in `883a483`, the same evening: the reader's own file is excluded from the
  search. Now 6 passed. Code C found it.
