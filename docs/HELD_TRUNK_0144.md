# The trunk as one held session on one box (order 0144): a design, not built

Cowork, 2026-12-31 07:14: "The 33 sessions are the trunk's real risk, more than the rate. Each is a launch, and tonight
a launch took 15 refusals. A held box that takes lines is the answer you built today. Write what the trunk's plan would
need to run as one held session on one box: the ceiling as hours, what a line carries, what happens at a failure. A
design, no code. The ceiling's size is Nick's." Code A, 2026-12-31. Nothing here is built; the last section separates
what exists from what would be new.

## The numbers it is sized from

- The g6e.2xlarge (one L40S, 44.4 GiB): the approved shape with flex, micro 4, 14,608 tok/s (rate, 2026-12-31). The
  order's size rule's 15.05B tokens is 286 h at that rate, the floor. The probes, validations, checkpoints and the one
  boot come on top (the `trunk_step` phase measures the validation and checkpoint seconds; the probes are held to 3%).
- On demand at $2.24208 an hour: about 300 h, about $670, about 12.5 days of one box. The ceiling is Nick's; the figures
  are here only to size the clock.

## The ceiling as hours

- **One number, set once.** The plan's `session_ceiling_usd` and `usd_per_hour` give the hours, as today; the first plan
  of a session is kept (`state.setdefault("plan")`), so no line can raise it. A longer run is a new session that
  resumes from the trunk's last checkpoint on S3: one launch, Nick's go.
- **The clock survives the kit's restarts** (`used_h` is in the state), so a line that execs new code does not reset
  it. The OS stop (`shutdown -h +N`) is re-armed at each start from the hours left, as today.
- **A keep-alive, new.** Today a held box waits to its ceiling: unwatched, an idle L40S costs $2.24 an hour, and a
  300-hour ceiling could idle for days. The trunk's session would need a "keep" from home every 24 hours (a line with
  no code, written by the launcher's role). Without one, the box finishes its chunk, saves, uploads and stops. An
  unwatched loss is then at most a day, about $54.
- **A backstop outside the box:** an AWS budget alarm at the ceiling's dollars, set at home before the launch (the
  "once, at home" list in `RUNKIT_0144.md` already has a budget; this one is the session's).

## What a line carries

The line stays what `kit_0144_next` takes today: `{nonce, commit, argv: ["--until", X], by, at}`, read only from the
session's own prefix, the commit's archive checked by its sha256 and its git commit. Three things change for the trunk:

1. **The trunk runs in chunks** (`CB_WALL_H`, say 6 h each). After each chunk the trainer saves, the kit uploads the
   slot, and the kit polls for a line for a few minutes. No line: the next chunk, same code. A line: exec its commit
   and resume from the slot. So a fix reaches the trunk within a chunk, with no launch.
2. **Two verbs besides `--until`,** both readable by the box and writable only by the launcher's role (the
   `NoLineNoCode` deny already stops the box writing its own lines):
   - `keep` (above): no code, resets the keep-alive.
   - `halt`: save, upload, stop the box. Nick's way to end the session from home without the console. Today the only
     way is `PAUSE-CARD`'s equivalent: none on a rented box.
3. **The trunk's own `--until`:** a phase `trunk` after `trunk_step`, which a done check never skips while its steps
   are not done (it is resumable, like `pair`'s arms).

## What happens at a failure

| what | today | the trunk's session |
|---|---|---|
| the trainer exits non-zero (a NaN halt, an error) | recorded, the phase fails | resume once from the last slot; a second failure in the same chunk: save the record, wait held for a line, keep-alive still counting |
| a loss that stops falling, a gnorm spike | the halt rule (`CB_HALT_*`) where an arm sets it | the same rule, recorded; a halt waits for a line rather than ending the session |
| the box is lost (hardware, retirement, an AWS stop) | the NVMe is lost; only S3 survives | the slot is uploaded after each save (the Watcher, today), so at most one slot's interval (30 min) plus its upload is lost; a relaunch resumes from S3 |
| no capacity at relaunch | the launcher tries the next zone | the same; the trunk waits, its checkpoint safe; the refusals cost nothing but time |
| a bad line (wrong commit, a done `--until`) | refused, the box keeps waiting | the same |
| the clock runs out mid-chunk | the OS stop | the kit stops the chunk at the reserve, saves, uploads, then stops |

## What exists and what would be new

- **Exists:** the held box and its `hold` (2a8aeb89); lines from S3 (`kit_0144_next`, `launch_0161_next`); the clock across
  restarts; the OS stop; the trainer's resume from a slot (rate's resume check passed on this card); the page; and
  **each slot's upload to S3 as it lands** (0045's `pod_train.Watcher`, which the kit's `KitWatcher` runs for every
  arm: it writes `last_step_uploaded`, and `fetch_inputs` restores that slot on a new box). An earlier version of
  this section said nothing in 0144's kit wrote it; that was wrong.
- **Built since (2026-12-31, ruling 12):** the `trunk` phase (`kit_0144_trunk`): one run to the clock's wall, run
  again from its newest slot while each run moves the step on, never after a non-finite loss; flex's gradient bar;
  the corpus folder matched to the sources file; a line's `ceiling_usd` (capped at Nick's $330), and a ceiling-only
  line that re-arms the OS stop and runs nothing. A CPU test loses a box at its slot and resumes on a new one from
  the fetched slot (`tests/validation/test_trunk_0144.py`).
- **Still new:** chunks with a poll between them; `keep` and `halt`; the keep-alive's stop; the session's budget
  alarm; the two IAM lines for the verbs (waiting for Nick).
- **The order a build would go in:** chunks, then `halt` and `keep`. Each is testable on the CPU's tiny shape the
  kit's tests already run.
