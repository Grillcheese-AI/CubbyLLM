# 0161 — Test boxes that start and stop themselves: the AWS side of the run kit, set up and tested
status: open; taker: Code A, after 0180 (Nick, 2026-12-30: Code M had not started it), then 0182's queue on top; one g7e for everything (ruling 1); the first session's ceiling $40, Nick's go once 5a and 5b pass (ruling 2)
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
2. **One launch template: one g7e.2xlarge, and everything runs on it** (Nick, 2026-12-25: the 8 vCPUs in us-east-1
   hold one g7e.2xlarge). On demand (no spot, Nick's rule), a deep-learning image that passes the kit's build check
   (driver R570 or higher, a torch built for CUDA 12.8), the instance role, shutdown behaviour `terminate`, IMDSv2
   required, no SSH key and no inbound rule, the tags `project=cubby` and `order=<order>`.
   - **The start-up script** (user data). **Its first line schedules the box's stop** at the session's ceiling,
     before it fetches anything: a box whose start-up fails before the kit runs must not sit idle and paid. Then
     it fetches the code archive from the prefix through the role, checks its sha256 and its commit, mounts the
     instance's NVMe, and starts the kit with the plan blocks and `--until` the launcher passes. Nothing secret in
     it, and no key on the box.
   - **The box is not kept up between sessions.** Idle it costs the hourly price. The launcher ends it when its
     queue is done and starts a new one for the next work; the state on S3 carries over.
3. **The launcher, at home:** `validation/pod/launch_0161.py`, using a named profile and no key.
   - `up --blocks <names> --until <phase>`: one box runs the blocks given, in order. Refuses while the plan's
     `session_ceiling_usd` is null, while a box with the tag is up, or for a type outside the template. Prints the
     box and its ceiling's stop time.
   - `watch`: reads the state on S3 (phase, the self-check's lines, `waiting`, `ended`) until the box ends.
   - `down`: terminates the tagged boxes.
   - `sweep`: lists every tagged instance, volume and network interface, and terminates or deletes what is older
     than its ceiling's hours or whose state on S3 says it ended. Run at the start of every `up`.
4. **The launcher's identity, as narrow as it can be:** start instances only from that template and only with
   the tag; terminate and stop only tagged instances; pass only the instance role; read the session prefix; read
   the budget. Nothing else. Write it as a policy file in the repo with placeholders, and apply it once with Nick's
   sign-in. **A budget action at 100%** takes away the launcher's right to start instances (check AWS's documentation
   for the action that fits, and say which you used).
5. **Tests, in this order, each with a note before it:**
   a. offline: the launcher's refusals and `sweep`'s choices, with AWS stubbed;
   b. the permissions, with IAM's policy simulator: the identity can't start outside the templates, can't terminate
      an untagged instance, can't read outside the prefix. No real attempt;
   c. **the first session, on the one g7e, only after Nick writes its ceiling in the plan and gives his go.** In
      this order: the self-check alone (`--until self`), then a kill (end the launcher; `sweep` finds the box and
      ends it), then a new box for the session's blocks (RUNKIT: `--until rate`, then the small pair and 0146's arms
      on Cowork's word). The self-check and the kill take minutes of the same ceiling.
6. **RUNKIT rewritten** for the launcher: what Nick still does once, and the commands, for him and for Cowork.

## Acceptance (pre-registered)
- **The self-check (5c):** it passes on the real image, naming which way it saw the stop; the box terminates
  itself; its end is recorded on S3; afterwards no tagged instance, volume or interface is left.
- **The kill (5c):** `sweep` ends the box, and nothing tagged is left.
- **The self-check and the kill together cost under $3**, by the bill once it shows them.
- **The refusals (5a) and the permissions (5b)** hold on every case listed.
- **No key, no account id, no bucket name and no address in the repo.** They live in `*.local.*` files or the
  profile.
- **Kill:** a tagged box left running after a test, or any launch before Nick's go.

## Constraints
- Nothing is launched before Nick writes the ceiling in the plan and gives his go. Until then the build is offline
  (5a, 5b) and the account side (1, 2, 4), which runs no instance.
- On demand only. us-east-1, where the g7e quota is: one g7e.2xlarge, and everything runs on it.
- No access key on disk, in the repo or on a box. The box holds no AWS key and no GitHub credential.
- Delete nothing this order didn't create. Weights, checkpoints and logs are never deleted by automation; they
  leave S3 by hand once they are home (RUNKIT).
- Push only `agent-m`. Code A merges it into master after Cowork reads it.

## Out of scope
- The training, the mix and staging the corpus for upload (0144, Code A's).
- Any session before Nick's go.
- Spot instances.

## Rulings
<!-- Cowork answers Code M's notes here, dated -->
1. **One box for everything (2026-12-25, 19:21).** Nick: "as we have only 8vcpu in east1 we can get one
   g7e.2xlarge and run everything on it". The CPU template and the CPU test boxes are out; the self-check and the
   kill run on the g7e at the start of the first session, inside its ceiling. So nothing is launched before Nick's
   ceiling and go. The start-up script schedules the stop before anything else, so a box broken before the kit
   starts still ends itself.
2. **Nick's go for the first session (2026-12-25, 19:26).** Cowork asked: "Shall I write $40 as the first
   session's ceiling, as your go for when Code M's setup passes its offline tests?" Nick: "yes".
   - **The ceiling is $40,** about 11.9 hours at the plan's price. Code A writes it in `kit_0144_plan.json`.
   - **The go holds once 5a and 5b pass and Cowork has read them.** Then the first session runs as 5c lists, on one
     g7e: the self-check, the kill, then the session's blocks.
   - **Before the launch, confirm the hourly price on AWS's own page for us-east-1.** The plan's 3.3631 is from two
     third-party trackers. If it differs, say so: the hours are the ceiling over the price.
   - Not in this go: 0146's arm B (`qfhrr_0146_b.go` stays null), and any session after the first.

3. **The taker is Code A now (2026-12-30, 15:29).** Nick: Code M has not started this order, and the AWS job queue
   (0182) goes to "Code A, after 0180". So this order is Code A's too, built first, then 0182 on top of its launcher.
   - Talk through the inboxes, not `docs/notes_code_m.md`. Branch from master as usual; Code A pushes master.
   - Nick signs in on the PC himself (`aws login`, a named profile). Item 0's first note still comes first: what Code
     M set up in the account, names only.
   - Everything else here stands: the template, the launcher, the narrow identity, the tests in order, the $40 go.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
