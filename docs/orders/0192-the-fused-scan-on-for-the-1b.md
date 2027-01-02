# 0192 — The fused MinGRU scan on for the 1B, and the micro batch benched again
status: in progress (Code A)
written: 2027-01-02 by Claude (project thread, on Nick's "yes" to items 2 and 3 of the speed read) · approved: Cowork, 2027-01-02 07:19, on Nick's "keep working autonomously until the full 1B run can start" · hypothesis: none (an engineering order: a kernel that changes no number)

## Why
- **The fused scan was never on for order 0144.** `cubbyllm/model/backbone/mingru.py` reads
  `TRITON = os.environ.get("CB_MINGRU_TRITON") == "1"`, so the kernel is off unless the flag is `1`.
  - The kit's `kernels` phase (`validation/pod/pod_phases.kernels`) runs `test_mingru_triton.py` and records
    `on` when it passes.
  - But `kit_0144_train.env_for` (and `pod_phases.base_env`) only write a flag when its verdict starts with `off`,
    and then write `0`. Nothing writes `1`, and `kit_0144_plan_g6e.json`'s `base` does not name the flag.
  - So the rate bench, the pair and the trunk's first leg all ran the torch log-domain scan: two `logcumsumexp` in
    float32 and their reversed backward. The trainer prints which one it used (`scan: ...`), so the box's logs can
    confirm this.
- **What the kernel gave before:** on the 450M with the link, 46,001 against 50,253 tok/s (+9.2%). The scan's
  share went from 10.7% to 3.1% of the step
  ([`speed_check_spatial_run4_g4_2026-10-21.json`](../../validation/logs/speed_check_spatial_run4_g4_2026-10-21.json)).
  The 1B has 20 MinGRU layers out of 30, so the share is probably no smaller. The kernel also keeps fewer float32
  tensors for backward, so a larger micro batch may fit.
- **The kernel is exact and already trained with.** Its values and gradients are pinned against the torch path by
  `tests/model/backbone/test_mingru_triton.py`. 0107's runs and 0143's notebook trained with it. The highway mixer
  that base-v2 uses (conv 4, silu gate) takes it too (`highway.py`, after the conv).
- **What it is worth:** the full run is sized at 15.05B tokens (114,822 steps, `trunk_0144.json`). At about 30% MFU
  on the L40S, that is on the order of 240 box-hours, so each 1% of step time is about 2.4 hours (about $5 at
  $2.24 an hour). This is an estimate. The box's own rate (tok/s, micro, MFU) is on the box and in S3, not in the
  repo.

## Build
0. **One profiled step first, on the held box, at the trunk's shape** (the approved shape with flex on,
   `approved_flex`, with the plan's base and fixed keys). Use `validation/speed_check.py` with the trunk's
   environment and `CB_SPEED_OUT` set. It runs the kernel tests, then `profile_base.py` for `torch` and `mingru`.
   The log goes to `validation/logs/speed_check_1b_0192_<date>.json`: each variant's tok/s, MFU and the split by
   kind.
   - If the trunk is training on the card, this waits for the trunk's next stop, or for a line from Cowork. It does
     not preempt a running leg.
1. **A passing kernel is turned on, not only a failing one off.** In `kit_0144_train.env_for` (and the same in
   `pod_phases.base_env`), an `on` verdict writes the flag as `1`, an `off` verdict writes `0`, and a skipped
   verdict writes nothing.
   - This applies only to `CB_MINGRU_TRITON` and `CB_FUSED_CE`: their kernels change no number.
     `CB_ATTN_TRITON` has no effect on `GQAAttnMixer`, so it is left as it is.
   - The plan's `base` still wins where it names a flag, so a plan can hold a kernel off on purpose.
2. **The rate phase's micro bench, again, with the scan on,** at `approved_flex`. Report the largest micro that fits
   under 92% of the card and its tok/s, beside the bench the leg started from. `CB_TOKENS_PER_STEP` stays at
   131,072, so only the split between micro and accumulation changes.
3. **The trunk's next leg takes the new settings** only on Cowork's line (below). A slot saved with the torch scan
   resumes with the kernel, since the weights are the same parameters. The trainer's resume check
   (`keep CB_MICRO x accum the same`) holds at a fixed tokens a step.

## Acceptance (pre-registered)
- **Tests:**
  - `tests/validation/test_kit_0144.py` gains a case: an `on` verdict gives `CB_MINGRU_TRITON=1` in `env_for`'s
    environment, an `off` verdict gives `0`, a skipped one leaves it unset, and a plan key overrides the verdict.
  - `tests/model/backbone/test_mingru_triton.py` passes on the box's card (the kernels phase already runs it).
- **On the box (the profile and the bench):**
  - **Line:** with the scan on, tok/s at the trunk's shape and its current micro is at least 5% above the torch
    scan's, same session, same card, nothing else running.
  - **Line:** a 60-step run with the scan on, resumed from a torch-scan slot, has every loss finite, and its first
    10 losses are within 1% of the same steps with the torch scan. The batches are the same, since a batch is a
    function of the seed and the step.
  - **Kill:** under 2% faster, or a loss off by more than the tolerance. The flag then stays off for 0144, and the
    profile's split is reported.
  - **Reported, not a line:** the largest micro that fits and its tok/s; the MFU against the card's 362 TFLOPS
    (marked unchecked, as the plan marks it); the split by kind, before and after.

## Added on approval (Cowork, 2027-01-02 07:19)
- **The fused scan now carries the trunk's gradient, so one more test:** the fused scan against an fp64 direct
  recurrence on a small case, forward and backward, under 1e-5 relative L2 (the direct recurrence reads 1.6e-7).
  Any miss: the trunk on the torch scan instead, and Cowork is written.
- **Every gradient check holds the scan at torch,** and each reading records the scan it ran with.
- **Built** on `code-a/0161-nostop`: item 1 in `kit_0144_train.env_for`; items 0, 2 and the acceptance as the kit's
  `scan_ab` phase (`kit_0144_steps.scan_ab`, `scan_check_0144.py`), run on the kept g6e before the trunk's line.

## Constraints
- Rules in `CLAUDE.md` hold. No change to the model code: the kernel and its flag exist.
- **The held g6e stays up** (Nick, 2027-01-02: keep it running no matter what). Nothing here stops or replaces it.
- The profile and the bench run under the kit's lock, one at a time. They never run beside the trunk.
- Nothing in this order launches a box or changes the budget or the ceiling.

## Out of scope
- A fused linear + cross-entropy kernel in place of `fused_ce.py`'s chunked loss: its own order, once the profile
  gives the head's share at this shape.
- Merging the MinGRU's three projections into one matmul (it changes the checkpoint layout), FP8, and the
  shortlist softmax (0050's stage 2b, killed).
- `CB_NO_FLEX`'s dense-mask path in training: the trunk runs flex. A banded non-flex path and its parity test would
  be their own order.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
