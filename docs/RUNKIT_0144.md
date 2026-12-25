# The first small rented session (order 0144): the launch sheet

One g7e.2xlarge (one RTX PRO 6000 Blackwell, 96 GB), on demand, for step 4a (the rate) and the small pair (tied
against separate tables, with 0146's arms in the same session). **Nothing here is launched by a coder.** Renting,
the ceiling and the budget are Nick's; the plan's values are Cowork's to approve. The kit is
`validation/pod/kit_0144.py`; its checks are in `kit_0144_checks.py`, its training phases in `kit_0144_train.py`,
and what it runs in `kit_0144_plan.json`. It is order 0045's pod runner (`docs/POD.md`) with three changes: an S3
remote, a build check first, and a stop by the clock.

## What Nick decides before a launch

| | |
|---|---|
| **The ceiling** | `session_ceiling_usd` in the plan. While it is `null` the kit refuses to start. The session's hours are the ceiling over `usd_per_hour` |
| **The price** | `usd_per_hour` is 3.3631, from two third-party trackers. Confirm it on AWS's own page for the region the quota is in |
| **The budget** | the alarms at 50, 80 and 100% of the ceiling (below). They are an account setting, so Nick creates them |
| **The box** | on demand only (Nick: no spot), in a region where the account has g7e quota |
| **The go** | Nick's word in the inbox, naming the ceiling |

## Once, at home: the bucket, the role, the budget

1. **A private S3 bucket** in the box's region. Block all public access, keep versioning off. Use one prefix per
   session, e.g. `s3://<bucket>/0144-s1`.
2. **An instance role** that can only read and write that prefix. The kit takes its credentials from boto3's chain
   (on EC2, the role), so no key is ever set on the box, in a command or in a log:
   ```json
   {"Version": "2012-10-17", "Statement": [
     {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::<bucket>/0144-*"},
     {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::<bucket>",
      "Condition": {"StringLike": {"s3:prefix": ["0144-*"]}}}]}
   ```
3. **The budget and its three alarms:**
   - Write the files with `python validation/pod/kit_0144_checks.py budget <ceiling> <folder>`.
   - Put the address in the alarms file.
   - Run the `aws budgets create-budget ...` line it prints, with the account id.
   - The budget is a monthly COST budget on unblended cost, with credits and refunds filtered out (`RECORD_TYPE`).
     AWS's API pages show the filter's shape but not those two values, so check the budget's actual spend against
     the bill after the first hour.
   - Billing data reaches the budget hours late. **The alarms are the backstop; the clock is the stop.**
4. **The inputs:** the corpus that step 4b's manifest names, and the tokenizer, staged with 0045's manifest
   (`pod_inputs.json`: each file's sha256 and the commit the box checks out). Upload it under `inputs/` in the prefix.
   This waits on step 4b's mix being approved.

## The launch (Nick)

- **AMI:** a GPU deep-learning image whose NVIDIA driver is R570 or higher, with a torch built for CUDA 12.8 (the
  `cu128` wheels). The build check refuses anything else, in words, in the first minute.
- **Instance:** g7e.2xlarge, on demand, with the role attached. Set **shutdown behaviour to terminate**: the session's
  state lives on S3, so the hard stop then also ends the root volume's charge.
- **Disk:** put the work folder on the instance's own NVMe (`lsblk`; mount it if the image has not).

On the box:
```
git clone <this repo> ~/CubbyLLM && cd ~/CubbyLLM && git checkout <the manifest's commit>
python validation/pod/kit_0144_checks.py build                     # the build check alone; exit 0 = passed
tmux new -s kit 'python validation/pod/kit_0144.py --work <nvme>/kit --remote s3://<bucket>/0144-s1 --until rate \
    2>&1 | tee -a <nvme>/kit/kit.out'
```
- **The first run stops after `rate`** (step 4a, about an hour). Cowork reads `runs/rate.json` on S3: the tokens a
  second and the largest micro-batch at the approved shape (S 2,048 and S 1,024), at the fallback, and with flex
  on; and the resume check. The pair goes on its word: the same line without `--until`.
- **A restarted box** (a failure, or the next day) runs the same line. It fetches the plan, the state and the newest
  checkpoint slot from S3. It also checks its own build again and gets only the hours the ceiling has left.

## What the kit does

| Phase | |
|---|---|
| `build` | Checks the driver (R570+), CUDA (12.8+), compute capability 12.0, `sm_120`, at least 90 GiB, and a bf16 matmul on the card. Any failure ends the session. Then it schedules `sudo shutdown -h +<minutes left in the ceiling>` |
| `fetch` | Fetches the manifest's inputs (sha256-checked) and the newest slot of an arm under way |
| `kernels` | Runs the Triton kernel tests on this card; a failing kernel is turned off for the run |
| `rate` | Benches each rate shape for tokens a second and the largest micro-batch under 92% of the card. Then, at the approved shape, it hard-kills a 60-step run at its first slot and runs it again: it must resume, every loss finite, the last losses under the first |
| `pair` | Trains both arms with **one** set of settings, written once to the state: `CB_STEPS`, `CB_MICRO`, seed, tokens a step, S, the schedule, the corpus. A batch is a function of (seed, step, micro, phase), so the arms read the same batches and the same held-out (`5b10f642`). Slots go to S3 as they land, and the stable phase's end goes to S3 the moment it is written |
| `done` | Uploads every log and the state, then runs the plan's `stop_command` |

- **The stop by the clock:** before each phase the kit reads the hours the ceiling has left. That is `used_h` in the
  state, carried across boxes, less a 30-minute reserve for the last upload.
- Each arm's trainer gets what is left, less the later arms' share, as its wall limit. At the limit it saves, uploads
  and stops.
- The OS shutdown scheduled at `build` is the stop if the kit itself hangs.

## What comes home

Only the final weights, the stable-phase end, the last checkpoint and the logs, all from S3. The pair's reads run at
home on those weights (the facts at 30, 60 and 100 exposures, on unseen wordings and against never-shown facts).

## Open for Cowork

- **The pair's shape:** the plan proposes d 768, L 12, 12 heads over 3: tied 182.5M against separate 280.8M, the same
  84.2M trunk. d 1,024, L 12 (280.5M against 411.5M) is the larger choice.
- **`hours_each`:** `null` splits the hours left after `rate` evenly between the arms. Set it to leave room for 0146's
  arms.
- **The corpus:** step 4b's mix, with the development facts at 30, 60 and 100 exposures.
