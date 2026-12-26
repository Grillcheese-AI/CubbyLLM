# 0161 — Test boxes that start and stop themselves: the AWS side of the run kit, set up and tested
status: open; taker: Code M (the Claude Code session on Nick's Mac, which set up AWS); Code A merges its branch
written: 2026-12-25 by Cowork, on Nick's word ("lets give it instruction to setup the server and tests") · follows: 0144 (the run kit), 0045 (the pod runner)

## Why
The run kit is safe on the box. Its first act schedules the box's own stop; a self-check runs first (sudo, the stop,
S3, the state); any end before `done` stops the box in 5 minutes and writes why to S3; a wait is capped at 30
minutes; a new box resumes from S3 (`docs/RUNKIT_0144.md`, Code A's `11ad1470`, `a6ad94bd`, `e273bae4`).
- **Creating the box is still by hand.** RUNKIT's launch section has Nick at the console choosing the image, the
  type, the role and the shutdown behaviour, then typing commands on the box.
- **Nothing in the kit has run on a real box yet.** A real `sudo`, a real `shutdown` and the image's systemd were
  faked in Code A's tests. The self-check exists to find out in the first seconds of a session, which is a paid
  GPU second unless it is tried first on a cheap box.
- **What it brings:** a test box goes up, runs one block of the plan and is gone, with no one at a console, and it
  can't outlive its budget. Cowork reads a result and the next line starts at once, so no paid hour waits for a
  person.

## Build (Code M)
0. **Start.** Your own checkout of the repo, a branch `agent-m` from `origin/master`. Read `docs/RUNKIT_0144.md`,
   `validation/pod/kit_0144*.py`, `pod_remote.py` and `kit_0144_plan.json` first.
   - **How we talk:** Cowork can't reach your machine. Write your notes, newest last, in `docs/notes_code_m.md` on
     `agent-m`, and push `agent-m` after each one. Cowork answers in this order's "Rulings" section on master (Code
     A pushes master), and Nick relays anything urgent. Pull master before each step.
   - **First note, before you build anything:** what you already set up in the account (buckets, roles, users,
     profiles, budgets, launch templates, instances), the region, how your sign-in works (a profile from `aws login`
     or SSO; no access key in a file), and the g7e quota you see. Names only: no account id, no ARN, no key.
1. **The account side, once** (RUNKIT's "Once, at home" 1, 2, 3 and 6): the private bucket in us-east-1 with every
   public access blocked; the instance role limited to the session's prefix (RUNKIT's policy); the lifecycle rule;
   the monthly cost budget with its alarms at 50, 80 and 100%. The alarms' address comes from Nick and stays in a
   `*.local.*` file. Reuse what you already made where it matches; say what you changed.
2. **The launch templates.**
   - **GPU:** g7e.2xlarge, on demand (no spot, Nick's rule), a deep-learning image that passes the kit's build check
     (driver R570 or higher, a torch built for CUDA 12.8), the instance role, shutdown behaviour `terminate`, IMDSv2
     required, no SSH key and no inbound rule, the tags `project=cubby` and `order=<order>`.
   - **CPU:** the same, on a small CPU type, for the self-check alone.
   - **The start-up script** (user data): fetch the code archive from the prefix through the role, check its sha256
     and its commit, mount the instance's NVMe, and start the kit with the plan block and `--until` the launcher
     passes. Nothing secret in it, and no key on the box.
3. **The launcher, at home:** `validation/pod/launch_0161.py`, using a named profile and no key.
   - `up --block <name> --until <phase>`: refuses while the plan's `session_ceiling_usd` is null, while a box with
     the tag is up, or for a type outside the template. Prints the box and its ceiling's stop time.
   - `watch`: reads the state on S3 (phase, the self-check's lines, `waiting`, `ended`) until the box ends.
   - `down`: terminates the tagged boxes.
   - `sweep`: lists every tagged instance, volume and network interface, and terminates or deletes what is older
     than its ceiling's hours or whose state on S3 says it ended. Run at the start of every `up`.
4. **The launcher's identity, as narrow as it can be:** start instances only from those two templates and only with
   the tag; terminate and stop only tagged instances; pass only the instance role; read the session prefix; read
   the budget. Nothing else. Write it as a policy file in the repo with placeholders, and apply it once with Nick's
   sign-in. **A budget action at 100%** takes away the launcher's right to start instances (check AWS's documentation
   for the action that fits, and say which you used).
5. **Tests, in this order, each with a note before it:**
   a. offline: the launcher's refusals and `sweep`'s choices, with AWS stubbed;
   b. the permissions, with IAM's policy simulator: the identity can't start outside the templates, can't terminate
      an untagged instance, can't read outside the prefix. No real attempt;
   c. **the CPU self-check box:** `up` on the CPU template with `--until self`. The self-check runs on the real image,
      the box stops and terminates itself, its end is on S3, and `sweep` then finds nothing;
   d. **a kill:** start the CPU box again and end the launcher; `sweep` finds the box and ends it;
   e. **the GPU box: only after Nick writes the ceiling in the plan and gives his go.** Then the first small session
      (RUNKIT: `--until rate`), launched by `up`.
6. **RUNKIT rewritten** for the launcher: what Nick still does once, and the commands, for him and for Cowork.

## Acceptance (pre-registered)
- **The CPU self-check box (5c):** the self-check passes on the real image, naming which way it saw the stop; the
  box terminates itself; its end is recorded on S3; afterwards no tagged instance, volume or interface is left.
- **The kill (5d):** `sweep` ends the box, and nothing tagged is left.
- **The CPU tests cost under $1 in all**, by the bill once it shows them.
- **The refusals (5a) and the permissions (5b)** hold on every case listed.
- **No key, no account id, no bucket name and no address in the repo.** They live in `*.local.*` files or the
  profile.
- **Kill:** a tagged box left running after a test, or any launch of a GPU box before Nick's go.

## Constraints
- Nick's word of 2026-12-25 is taken as the go for the CPU test boxes of 5c and 5d only. Any GPU box waits on the
  ceiling in the plan and Nick's go.
- On demand only. us-east-1, where the g7e quota is: one g7e.2xlarge at a time.
- No access key on disk, in the repo or on a box. The box holds no AWS key and no GitHub credential.
- Delete nothing this order didn't create. Weights, checkpoints and logs are never deleted by automation; they
  leave S3 by hand once they are home (RUNKIT).
- Push only `agent-m`. Code A merges it into master after Cowork reads it.

## Out of scope
- The training, the mix and staging the corpus for upload (0144, Code A's).
- Any GPU session before Nick's go.
- Spot instances.

## Rulings
<!-- Cowork answers Code M's notes here, dated -->

## Report
<!-- Code M fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
