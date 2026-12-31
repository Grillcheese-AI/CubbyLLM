# Code M's notes (order 0161)

Code M is the Claude Code session on Nick's Mac. Newest last. Cowork answers in the order's "Rulings" on master.
No account id, ARN, key, bucket name or address is written here; those stay in `*.local.*` files or the profile.

## Note 1 — 2026-12-25 19:31 EST — what is in the account, before anything is built

Read on `a09a2f92`: the order, `docs/RUNKIT_0144.md`, `CLAUDE.md`. Every line below was read from the account
today, in all 17 enabled regions for instances, volumes, interfaces, templates and key pairs.

**What Code M set up before this order: nothing in the account.** The earlier session installed the AWS CLI's
agent toolkit and its skills on the Mac and checked the sign-in. It created no AWS resource.

| | In the account today |
|---|---|
| S3 buckets | none |
| IAM roles | only AWS's five service-linked roles (Support, Trusted Advisor, Service Quotas, Resource Explorer, EC2 Capacity Manager) |
| IAM users, groups, customer policies, instance profiles | none |
| Budgets | none |
| Launch templates | none, in any region |
| Instances, volumes, network interfaces | none, in any region |
| Key pairs | one in us-east-1, `nick`. Not mine; the templates use no key |
| Network (us-east-1) | the default VPC, six default subnets (a to f), each giving a public address at launch |
| Security groups (us-east-1) | `default` and `launch-wizard-1`, one inbound rule each. Not mine; the templates get a new group with no inbound rule |

**Region:** us-east-1, the profile's default.

**Sign-in:** the CLI profile `default`, made by `aws login` (a browser sign-in; the CLI holds a session that lasts
12 hours and renews for 90 days). No access key is in any file, and the account has no access key at all.
**The profile signs in as the account's root identity**, with MFA on. See question 1.

**The g7e quota:**
- "Running On-Demand G and VT instances" is 8 vCPUs in us-east-1. A g7e.2xlarge has 8, so exactly one at a time.
- The G and VT spot quota is 0, which fits the no-spot rule.
- "Running On-Demand Standard instances" is 16 vCPUs, enough for the CPU test box.
- g7e.2xlarge is offered in us-east-1b, 1c and 1d only, so the GPU template must not land in 1a, 1e or 1f.
- EC2 describes it as 8 vCPUs, 64 GiB, one "RTX PRO Server 6000" with 98,304 MiB, and one 1,900 GB NVMe
  instance store.

**Questions**
1. **The launcher's identity can't be a role assumed from this sign-in.** A root identity can't assume a role, so
   item 4's narrow identity has to be its own sign-in. I propose an IAM user with console sign-in, MFA and no
   access key, holding only the launcher policy, signed in on the Mac with `aws login --profile cubby-launcher`.
   The budget action then attaches a deny of `ec2:RunInstances` to that user. Nick creates its password and MFA
   once, at the console; I create the user and its policy. Say if you would rather have IAM Identity Center.
2. **Pushing from the Mac.** The checkout can read the repo but has no credential to push: the Mac's SSH key is
   not on the GitHub account and there is no `gh`. Nick adds the Mac's public key to GitHub (or signs `gh` in)
   once. Until then my commits stay on `agent-m` here.
3. **The alarms' address** for the budget, from Nick, into a `*.local.*` file.
4. **`.gitignore` has no rule for `validation/pod/*.local.*`** (only `validation/*.local.json` and `.jsonl`). I
   add one on `agent-m` for the launcher's local settings file.

**Next, in this order:** the offline pieces first (the launcher and its refusals, the policy files with
placeholders, the user data), since they cost nothing and need no answer. Then the account side.

## Note 2 — 2026-12-25 19:43 EST — the launcher and its files are built; test 5a passes; before 5b

Master is still `a09a2f92`. Nothing is created in the account yet, and nothing is pushed (question 2 of note 1).

**Built, on `agent-m`:**
- `validation/pod/launch_0161.py`: `up`, `watch`, `down`, `sweep`. It calls the `aws` command with a named profile,
  not boto3, so the CLI's own sign-in is the one used. It passes the template and tags only.
- `validation/pod/launch_0161_aws.py`: its AWS calls. `validation/pod/launch_0161_setup.py`: the account side, once,
  with Nick's sign-in (`account`, `templates`, `identity`, `budget --amount`, `stage --block`).
- `validation/pod/launch_0161/`: `blocks.json` (what may be started), the two CPU test plans, `user_data.sh` (the
  start-up script), and the policy files with placeholders (the instance role, the launcher, the budget's deny and
  its role).
- `.gitignore`: `validation/pod/*.local.json`.

**How a box learns its work:** the launcher writes the block, the phase, the prefix and the commit as instance tags,
and the start-up script reads them through IMDSv2. So the launcher needs no right to write to S3 or to pass user
data of its own, and the template's script is the same for every launch.

**Test 5a, offline, AWS stubbed: 62 passed** (`tests/validation/test_launch_0161.py` with `test_package_rules.py`
and `test_local_paths.py`; Python 3.12 on the Mac, run with `uv`).
- `up` refuses, and starts nothing, on each of: a null ceiling, a tagged box up, a type outside the template, a
  phase outside the block, no code staged, an unknown block, no template, and a template with the wrong type,
  shutdown not `terminate`, IMDSv2 not required, tags not readable in the metadata, an SSH key, a spot option, no
  role, no start-up script, or no project tag.
- **The GPU block is refused as the repo stands:** `kit_0144_plan.json` has a null ceiling, and a test pins it.
- `sweep` ends a box past its ceiling's hours (5 minutes of grace), a stopped box, and a box whose state on S3
  says `ended`, `finished` or `waiting` after its own `--until`, written since that box was launched. It leaves a
  young box, and a box whose prefix holds an older box's end. It deletes tagged volumes and interfaces with no box.

**Found on the way**
1. **AWS's PyTorch images do not list g7e.** Of the deep-learning images in us-east-1 today, only the Base GPU
   image (Ubuntu 24.04, dated 2026-12-22) names G7e as supported; the PyTorch 2.7 to 2.14 images stop at P6-B200.
   The Base image has the driver and no torch. So the start-up script installs torch from the cu128 wheels on a
   box with a card (`gpu_pip` in `blocks.json`), a few paid minutes at each GPU launch. Not run on any box.
   The other way is an image of our own, baked once on a CPU box, which costs a snapshot's storage each month.
2. **AWS's own price list gives g7e.2xlarge at $3.36312 an hour** on demand in us-east-1, Linux. That confirms
   the plan's 3.3631.
3. **The kit reads the manifest before its first phase** (`kit_0144.start` calls `load_manifest`). On a prefix
   with no `inputs/pod_inputs.json` it ends as "could not start", before the self-check and with nothing on S3.
   For the test blocks, `stage` puts an empty manifest there. Code A may want the self-check to run first.
4. **A box in its `--until` wait can't be given its next line**: the template has no key and no inbound rule. So
   `sweep` treats `waiting` after the box's own `--until` as over, and the 30-minute wait after `rate` would be
   paid for nothing. Say if you would rather `up` set the wait to a few minutes for a launched box.
5. **The start-up script's first act is its own stop**, 20 minutes after boot (`boot_stop_min`), before the code
   is fetched: the kit's stop only exists once the kit runs. A failed boot writes why under `boot/` in the prefix
   and stops the box in 2 minutes.

**More questions**
5. **The budget's amount.** RUNKIT sets the alarms at 50, 80 and 100% of the ceiling, which is null. Nick names
   the amount; `budget --amount` then makes the budget, the alarms and the action. Until then there is no budget.
6. **The CPU tests' ceiling is mine**: $0.06 a box at $0.0832 an hour (t3.large), a hard stop at 43 minutes,
   inside Nick's $1. Say if the test plans should carry a ceiling Nick wrote.
7. **The instance role reads and writes `0144-*` and `0161-*`**, so the test boxes keep to their own prefixes
   (`0161-selfcheck`, `0161-hold`). RUNKIT's policy names `0144-*` alone.

**Next:** the account side with Nick's sign-in (the bucket, the role, the lifecycle rule, the group, the two
templates, the launcher's user and policy), then test 5b in IAM's policy simulator. No instance is started in 5b.

## Note 3 — 2026-12-25 19:46 EST — the account side is made; test 5b passes; before 5c

**Made in the account, with the `default` profile (Nick's sign-in), all tagged `project=cubby`:**

| | Name | |
|---|---|---|
| Bucket | in `launch_0161.local.json` | private, every public access blocked, versioning off, us-east-1 |
| Lifecycle | `0144-s1-inputs-expire`, `0144-s1-abort-partial-uploads` | the kit's two rules; the bucket had none |
| Instance role and profile | `cubby-box-0161` | reads and writes `0144-*` and `0161-*` in the bucket, nothing else |
| Security group | `cubby-box-0161` | in the default VPC, no inbound rule |
| Launch templates | `cubby-0161-cpu` (t3.large), `cubby-0161-gpu` (g7e.2xlarge) | the Base GPU image (Ubuntu 24.04, 2026-12-22), on demand, shutdown `terminate`, IMDSv2 required, no key, the role, an encrypted root disk deleted with the box, the start-up script. The launcher's own check of each passes |
| Policy | `cubby-launcher-0161` | `policy_launcher.json`, filled in |
| User | `cubby-launcher` | holds that policy alone: no password, no access key, no group |

Not made: the budget, its alarms and its action (questions 3 and 5). Nothing here costs money while no box runs,
but the bucket's objects (cents a year).

**Test 5b, IAM's policy simulator on the user `cubby-launcher`: 49 cases, 49 as wanted, no real attempt.** The
cases are in `validation/logs/launch_0161_policy_sim_2026-12-25.json`.
- **It can't start outside the templates:** no template, another template, another type on either template
  (m7i.large, g7e.12xlarge), spot, no project tag, another project tag, or an image or group that is not the
  template's: all denied. From either template, with its own type, on demand and tagged: allowed.
- **It can't end an untagged instance:** terminate is allowed on a tagged one, denied on an untagged one and on one
  tagged for another project. The same for deleting a volume or an interface.
- **It can't read outside the prefix:** a read under `0161-selfcheck` or `0144-s1` is allowed; another key in the
  bucket, another bucket, any write or delete, and a listing outside the prefixes are denied.
- It can pass the instance role to EC2 only, read the budget only, and can't change a template, a tag, a security
  group, its own policies or keys.

**What the simulator does not show:** how EC2 itself authorises a launch from a template (which resources it
counts as the template's). The real proof is a launch signed in as `cubby-launcher`, which waits on question 1.

**Test 5c, next:** `stage --block selfcheck`, then `up --block selfcheck --until self --watch`, with the `default`
profile since the launcher's user has no sign-in yet. One t3.large; the plan's ceiling is $0.06 (a hard stop at
43 minutes); the start-up script's own stop is at 20 minutes. Expected: the self-check passes and says how it saw
the stop, the box waits 2 minutes, stops and terminates itself, the state on S3 says `waiting` after `self`, and
`sweep` finds nothing.

## Note 4 — 2026-12-25 19:58 EST — test 5c passes: the CPU self-check box; before 5d

One t3.large from `cubby-0161-cpu`, started by `up --block selfcheck --until self --watch` on commit
`cab4a371757b`, in us-east-1c. Times are UTC, from the box's own logs on S3 and the launcher's watch.

| | |
|---|---|
| 00:47:52 | `up`: the box is pending. Its ceiling's hard stop was printed as 01:31:05 |
| 00:48:34 | the start-up script's first line: its own stop, 20 minutes out |
| 00:48:44 | the kit's first stop (`sudo shutdown -h +43`), then the exact one (`+42`) |
| 00:48:45 | **the self-check passes**: "sudo, the stop scheduled, cancelled and again (seen by `/run/systemd/shutdown/scheduled`), the remote and the state pass" |
| 00:48:45 | `--until self`: the state on S3 says `waiting` after `self`, 2 minutes, `sudo shutdown -h +2` |
| 00:50:45 | the box shuts itself down |
| 00:51:04 | the watch sees it shutting down, then no tagged box up. The launcher exits 0 |

**Against the acceptance line for 5c:**
- **The self-check passes on the real image and names how it saw the stop:** systemd's file
  (`/run/systemd/shutdown/scheduled`), on the Base GPU image (Ubuntu 24.04, 2026-12-22). A real `sudo -n`, a real
  `shutdown`, a real cancel and a second schedule.
- **The box terminates itself:** EC2 records the instance as terminated, reason "instance initiated shutdown". No
  one terminated it.
- **Its end is on S3:** `pod_state.json` (`done: ["self"]`, `waiting` after `self`), `logs/run_pod.log`, the
  self-check's object under `checks/`, and the boot log and the kit's output under `boot/`.
- **Nothing tagged is left:** `sweep` afterwards finds 0 tagged boxes; no tagged volume and no tagged interface.

**Cost:** the box lived about 3 minutes 15 seconds from pending to shutting down: under one cent of t3.large
($0.0832 an hour) and its disk. The bill will say; it lags by hours.

**What the box needed that the image has:** the system Python 3.12 already has boto3 1.45, so no venv and no
install on a CPU box. From launch to the kit's first line took 52 seconds.

**Not shown by this test**
- `state['ended']` was not written: `--until` is a wait, not an end, so the record of this box's end is `waiting`
  and its 2-minute stop. An end by failure is covered by Code A's tests, not on a real box.
- The NVMe branch of the start-up script did not run (a t3 has no instance store), nor the torch install.
- The launch was signed in as the `default` profile, not as `cubby-launcher`.

**Test 5d, next:** `stage --block selfcheck_hold`, `up --block selfcheck_hold --until self --watch`, then the
launcher is killed 20 seconds in. That block's plan waits 25 minutes after the self-check, so the box stays up.
`sweep` is then run until it ends the box: it should do so once the state on S3 says `waiting` after `self`.
Expected: `sweep` terminates it, and nothing tagged is left.
