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
| **The ceiling** | `session_ceiling_usd` in the plan: $40 for the first session (Nick, 2026-12-25), whose go holds once 0161's 5a and 5b pass and Cowork has read them. While it is `null` the kit refuses to start. The session's hours are the ceiling over `usd_per_hour`. Cowork's plan needs at least 9.5 hours, about $32 at that price |
| **The price** | `usd_per_hour` is 3.3631, from two third-party trackers. Confirm it on AWS's own page for the region the quota is in |
| **The budget** | the alarms at 50, 80 and 100% of the ceiling (below). They are an account setting, so Nick creates them |
| **The box** | on demand only (Nick: no spot), in a region where the account has g7e quota |
| **The go** | Nick's word in the inbox, naming the ceiling |

## Once, at home: the bucket, the role, the budget, the code, the lifecycle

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
   - Order 0146's item 3 folder goes in the same manifest, named `qfhrr_targets`. Its positions index the corpus's
     `entities.u32`, so that shard must be 0109's, byte for byte. Without the folder, the `qfhrr` phase is skipped.
5. **The code, without GitHub.** The box holds no GitHub credential, and it does not need the repo to be public. It
   takes the code from the bucket, through the role it already has:
   - Write the archive with `python validation/pod/kit_0144_checks.py code <the manifest's commit> <folder>`. It is
     `git archive` of that one commit, without `validation/logs` (623 of the tree's 708 MB). It comes to about 37 MB,
     with a `.sha256` beside it.
   - Run the two `aws s3 cp` lines it prints. They put both files under `code/` in the prefix.
6. **The lifecycle rule, the backstop for the inputs:**
   - Write it with `python validation/pod/kit_0144_checks.py lifecycle 0144-s1 <folder> [days]`.
   - Under the prefix, `inputs/` expires 14 days after upload by default.
   - An upload left half done anywhere under the prefix is aborted after a day.
   - Weights, checkpoints and logs never expire. They leave S3 by hand, after they are home (below).
   - `put-bucket-lifecycle-configuration` **replaces the bucket's whole lifecycle**. Run the `get-...` line it
     prints first. If the bucket already has rules, add them to the file before the `put`.

## The launch (Nick)

- **AMI:** a GPU deep-learning image whose NVIDIA driver is R570 or higher, with a torch built for CUDA 12.8 (the
  `cu128` wheels). The build check refuses anything else, in words, in the first minute.
- **Instance:** g7e.2xlarge, on demand, with the role attached. Set **shutdown behaviour to terminate**: the session's
  state lives on S3, so the hard stop then also ends the root volume's charge.
- **Disk:** put the work folder on the instance's own NVMe (`lsblk`; mount it if the image has not).

On the box (the role reads the prefix; no other account is used):
```
mkdir -p ~/CubbyLLM && cd ~/CubbyLLM
aws s3 cp s3://<bucket>/0144-s1/code/ . --recursive && sha256sum -c code-*.tar.gz.sha256   # must print OK
tar xzf code-*.tar.gz && gzip -dc code-*.tar.gz | git get-tar-commit-id                   # must print the commit
python validation/pod/kit_0144_checks.py build                     # the build check alone; exit 0 = passed
tmux new -s kit 'python validation/pod/kit_0144.py --work <nvme>/kit --remote s3://<bucket>/0144-s1 --until rate \
    2>&1 | tee -a <nvme>/kit/kit.out'
```
- **The first run stops after `rate`** (step 4a, about an hour). Cowork reads `runs/rate.json` on S3: the tokens a
  second and the largest micro-batch at the approved shape (S 2,048 and S 1,024), at the fallback, and with flex
  on; and the resume check. The pair goes on its word: the same line without `--until`, within the box's
  30-minute wait (below), or on a new box after it.
- **A restarted box** (a failure, or the next day) runs the same line. It fetches the plan, the state and the newest
  checkpoint slot from S3. It also checks its own build again and gets only the hours the ceiling has left.

## What the kit does

**The kit's first act**, before the remote or any check, is the box's own stop. It runs `sudo -n true`, then
`sudo shutdown -h +<the ceiling's whole hours>`, then the exact minutes left once the state is read. A box where
`sudo` asks for a password starts no work and says so in the state on S3; stop it by hand.

| Phase | |
|---|---|
| `self` | The self-check, a few seconds, on every box. It checks that `sudo` asks no password, sees the stop scheduled (`/run/systemd/shutdown/scheduled`, or `shutdown --show` where the image keeps it elsewhere; it fails only when neither shows it), cancels it and schedules it again. It also puts a small object under the prefix (`checks/`) and reads it back, and writes the state and reads it back. Any failure ends the session |
| `build` | Checks the driver (R570+), CUDA (12.8+), compute capability 12.0, `sm_120`, at least 90 GiB, and a bf16 matmul on the card. Any failure ends the session |
| `fetch` | Fetches the manifest's inputs (sha256-checked) and the newest slot of an arm under way |
| `kernels` | Runs the Triton kernel tests on this card; a failing kernel is turned off for the run |
| `rate` | Benches each rate shape for tokens a second and the largest micro-batch under 92% of the card. Then, at the approved shape, it hard-kills a 60-step run at its first slot and runs it again: it must resume, every loss finite, the last losses under the first |
| `pair` | Trains both arms with **one** set of settings, written once to the state: `CB_STEPS`, `CB_MICRO`, seed, tokens a step, S, the schedule, the corpus. A batch is a function of (seed, step, micro, phase), so the arms read the same batches and the same held-out (`5b10f642`). Slots go to S3 as they land, and the stable phase's end goes to S3 the moment it is written |
| `qfhrr` | Order 0146's block (`qfhrr_0146` in the plan; `kit_0146_qfhrr.py`): a bench sizes `CB_STEPS` for the block's minutes a run, then the runs in the approved order, each read after it (dev, held-out, bpc). Past the block's hours, arm U's seed 1 is dropped, then its seed 0 |
| `done` | Uploads every log and the state, then runs the plan's `stop_command` |

- **The stop by the clock:** before each phase the kit reads the hours the ceiling has left. That is `used_h` in the
  state, carried across boxes, less a 30-minute reserve for the last upload.
- Each arm's trainer gets what is left, less the later arms' share, as its wall limit. At the limit it saves, uploads
  and stops.
- The OS shutdown scheduled by the kit's first act is the stop if the kit itself hangs or is killed.
- **A kit that ends on a failure stops the box 5 minutes later.** That covers an exception, a failed check, a phase
  that did not finish, and uploads failing for 20 minutes or the upload thread dying. Before the stop it writes why
  in the state on S3 (`ended`, and the last 20 in `ends`) and sends the logs up. If you are at the box,
  `sudo shutdown -c` keeps it. Ctrl-C only records. A kit that can't start (no plan, no remote) stops the box too.
  The next box prints the last end before its first phase.
- **`--until` is a wait, capped at 30 minutes** (`until_wait_min` in the plan). After `rate` the box stops 30
  minutes later unless the next line starts on it first; that line schedules the ceiling's stop again. A box after the
  cap records "no next line" as an end, and resumes from S3.
- **What failed uploads can lose is bounded.** The watcher ends the trainer after 20 minutes of failed uploads. A slot
  lands every 30 minutes (`CB_CKPT_MIN` 30 in the plan's `base`). So at most 20 + 30 = 50 minutes of training
  are lost, plus the 5 minutes before the stop. Terminate stays: what never reached S3 is gone with the box.

## What comes home

Only the final weights, the stable-phase end, the last checkpoint and the logs, all from S3. The pair's reads run at
home on those weights (the facts at 30, 60 and 100 exposures, on unseen wordings and against never-shown facts).

**Then the inputs leave the bucket** (Cowork, 2026-12-25):
- Once every file that came home matches its sha256, Nick runs `aws s3 rm s3://<bucket>/0144-s1/inputs/ --recursive`
  with his own credentials. The box's role cannot delete.
- The copies at home are the originals and stay.
- The lifecycle rule is only the backstop, if this step is forgotten.
- The weights stay on S3 until Cowork has read them at home.

## Ruled by Cowork (2026-12-25 01:18)

- **The pair's shape:** d 768, L 12, 12 heads over 3: tied 182.5M against separate 280.8M, the same 84.2M trunk.
- **`hours_each`: 3.0**, for a session of at least 9.5 hours: rate 1, the pair 6, 0146's arms 2, the reserve 0.5.
  If Nick's ceiling gives fewer, the three scale in proportion, and Cowork is told before the launch.
- **The corpus:** step 4b's mix, option (b) (`validation/builders/mix_0144.json`), with the development facts at 30,
  60 and 100 exposures.

## Tonight's first launches, with the launcher (0161's ruling 6; Cowork, 2026-12-31 00:47)

From master's root. `launch_0161.local.json` (git-ignored) holds the region, the bucket, `admin_profile` (Nick's own
IAM sign-in, for the setup) and `profile` (`cubby-launcher`, for the launcher). The launcher calls `aws` by name, so
the AWS CLI's folder must be on the PATH. Before and after each box, a note in all three inboxes.

1. **Stage, as `admin_profile`.** Time each upload.
   - The code, one archive a prefix:
     `python validation/pod/launch_0161_setup.py stage --block selfcheck --aws <aws.exe>`, then the same with
     `--block selfcheck_hold` and `--block rate`.
   - The rate slice: about 30M training tokens of the mix as it stands, the screen's drop list applied inside the
     blocks, the tokenizer and 0144's manifest (`pod_inputs.json`):
     `python validation/pod/stage_rate_0144.py --out <folder> --tokens 30000000 --commit <the staged commit>
     --tokenizer <grillcheese_bbpe128k.json> --drop validation/logs/screen_0144_drop_2026-12-25.json.gz
     --report validation/logs/screen_0144_2026-12-25.json --fracs validation/logs/stage_sizes_0144_2026-12-25.json
     --cache the13=<the 13's cache>@<a _holdout.json for them> --cache c3=<c3's cache>`.
     Then `aws s3 cp <folder> s3://<bucket>/0144-s1/inputs/ --recursive --only-show-errors --profile <admin_profile>`.
2. **The self-check (5c):**
   `python validation/pod/launch_0161.py up --block selfcheck --until self --commit <the staged commit> --watch`.
   The self-check's line, how it saw the stop, the box ending itself, its state on S3; then `sweep --dry` finds
   nothing tagged.
3. **The kill (5d):** `python validation/pod/launch_0161.py up --block selfcheck_hold --until self --commit <the staged commit>`;
   `watch` until the state says `waiting`; then `sweep`, which ends it; then `sweep --dry` finds nothing tagged.
4. **Stop. Cowork reads 2 and 3 and gives the word for the g7e.**
5. **The rate:** `python validation/pod/launch_0161.py up --block rate --until rate --commit <the staged commit> --watch`;
   afterwards `sweep`.
   The box's ceiling is $10 (2.97 h) and it waits 2 minutes after `rate`.

`up` needs `--commit` when a prefix holds more than one archive: a commit's name says nothing of its age (on
2026-12-31 the first box took `cab4a371757b`, the older archive, because it sorts last; Code A ended it).

If anything is not as expected: `python validation/pod/launch_0161.py down`, say what was seen, start nothing else.

**The page, at home:**
- From the mirror (every 5 minutes, and outlives the box):
  `python validation/pod/dash_view.py --s3 0144-s1 --profile cubby-launcher --aws <aws.exe> --open`.
- Through the tunnel, when the boot log shows the Session Manager agent running, as Nick's own sign-in (the
  launcher's policy has no `ssm:StartSession`); the box's id is in `up`'s line:
  `aws ssm start-session --target <the box's id> --document-name AWS-StartPortForwardingSession
  --parameters "portNumber=8790,localPortNumber=8791" --profile <admin_profile> --region <region>`, then open
  `http://127.0.0.1:8791` (8791, so the mirror's page can keep 8790).

## Plan B: the g6e.2xlarge (0161's ruling 7; Nick, 2026-12-31 02:18)

One L40S (Ada, compute capability 8.9, 45 GiB as AWS lists it), 8 vCPUs, $2.24208 an hour on demand in us-east-1,
offered in us-east-1a to 1d. It takes all 8 vCPUs of the account's G limit, as the g7e does: the two never run
together, and `up` refuses while any tagged box is up. The g7e stays plan A. **Nothing here launches without Nick's
go;** Cowork's word comes first.

1. **Its template, a copy of the g7e's with its type alone changed** (the same image, user data, group, role,
   tags), as `admin_profile`:
   `python validation/pod/launch_0161_setup.py templates --only gpu_g6e --like gpu --aws <aws.exe>`. Nothing else
   of the account is read or changed; run again, it says the template is already the copy.
2. **The launcher's policy, a third pair** (`policy_launcher.json`: the template with `g6e.2xlarge` alone): the file
   first, alone in the simulator, as `admin_profile`:
   `python validation/pod/sim_0161.py --profile <admin_profile> --aws <aws.exe> --file-only --out <log>`.
   Then `identity` on Cowork's word, then 5b (`sim_0161.py` on the user) and the dry run (`dry_0161.py`, as the
   launcher) again, with the new cases: its own type allowed, each crossing with the g7e's template denied.
3. **Its block and plan:** `rate_g6e` in `blocks.json`, prefix `0144-g6e-s2` (`0144-g6e-s1` was the first box's
   session, at $10); `kit_0144_plan_g6e.json`, the g7e's plan with this box's price, `"card": "l40s"`, a $20
   ceiling (8.92 h; Nick, 2026-12-31) and `"hold": true`: the box is kept to its ceiling, a failure or the wait
   after `--until` included, and `sweep` ends it only past its ceiling's hours. Don't `down` it: that is Nick's. The code, as `admin_profile`:
   `python validation/pod/launch_0161_setup.py stage --block rate_g6e --commit <the staged commit> --aws <aws.exe>`.
   The same rate slice, byte for byte, copied in S3: `aws s3 cp s3://<bucket>/0144-s1/inputs/
   s3://<bucket>/0144-g6e-s2/inputs/ --recursive --only-show-errors --profile <admin_profile>`.
4. **The card's lines:** the build check takes the plan's `card` (`kit_0144_checks.CARDS`): for an L40S,
   capability 8.9, a torch that runs sm_80 to sm_89 code (the cu128 wheels name sm_86, not sm_89), at least 44 GiB
   as torch reads it. Without the key, the g7e's lines (12.0, sm_120, 90 GiB) are as they were.
5. **A shape that doesn't fit is a result:** the rate phase writes `"fits": false` with the micros out of memory
   (`oom`), or the largest micro that ran (`largest_fit`) when only the larger ones failed, and goes on to the next
   shape. The resume check and the probes run at the first shape that fits. If none fits, `rate.json` says so for
   each and the block ends. Every record in `rate.json` names its card.
6. **The launch, on Nick's go:** `sweep --dry` shows 0 tagged boxes, then
   `python validation/pod/launch_0161.py up --block rate_g6e --until rate --commit <the staged commit> --zone <zone> --watch`,
   afterwards `sweep`. The page: `python validation/pod/dash_view.py --s3 0144-g6e-s2 --profile cubby-launcher
   --aws <aws.exe> --open`.
7. **A held box's next line** (`kit_0144_next`, `launch_0161_next.py`; Cowork, 2026-12-31 05:21): after `--until`
   or an end, a held box reads `<prefix>/next/line.json` every minute until its ceiling. A line names a commit and
   `["--until", <phase>]`, nothing else; the box takes only `code/code-<commit>.tar.gz` of its own session whose
   `.sha256` and `git archive` commit match, installs a changed `gpu_pip` only if every line is pinned, and runs the
   kit again from that code. A bad line is refused in the state (`next.last`). At home, the code staged first:
   `python validation/pod/launch_0161_next.py next --block <block> --commit <12 hex> --until <phase> [--dry]`. The
   write needs the launcher's `WriteTheNextLine` and the box role's `NoLineNoCode` in the account: `identity` and
   `account`, on Nick's go, then 5b (its `next` group).

## The trunk as one held session

A design, not built (Cowork, 2026-12-31 07:14): [`HELD_TRUNK_0144.md`](HELD_TRUNK_0144.md) -- the ceiling as hours, a
keep-alive and a halt, the trunk in chunks that take lines, and what happens at each failure.
