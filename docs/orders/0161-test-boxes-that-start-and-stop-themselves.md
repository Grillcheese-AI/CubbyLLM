# 0161 — Test boxes that start and stop themselves: the AWS side of the run kit, set up and tested
status: review (the Report drafted 2027-01-02 from the 12-30 and 12-31 commits, on Nick's word; gates 2 and 3 and the bill in its Questions); was in progress (Code A, 2026-12-30: the offline parts, 5a, while 0180 waits for the card; Cowork 22:53); taker: Code A, after 0180, on Code M's recovered files (ruling 4: Code M did start); one g7e for everything (ruling 1); the first session's ceiling $40, Nick's go once 5a and 5b pass (ruling 2)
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

4. **Code M did start, and its work is found (2026-12-30, 22:52).** Ruling 3's "has not started" was wrong. Cowork read
   the account and the bucket tonight, on Nick's word ("I would like to focus on setting up aws for the next stage
   now").
   - **What Code M did on 2026-12-25,** from this order's first version (it never pulled ruling 1):
     - the launcher and its files, and 5a: 62 passed on the Mac, with the two package tests;
     - the account side, all but the budget;
     - 5b: 49 cases in IAM's simulator, 49 as wanted;
     - two t3.large boxes, the first version's 5c and 5d, inside that version's go and its $1. The first passed the
       self-check and ended itself. The second reached its wait; CloudTrail then shows one TerminateInstances, which
       fits `sweep` ending it. Code M's notes stop at note 4, before 5d's own note.
     - No GPU box has run.
   - **Nothing was pushed** (the Mac had no credential for GitHub), and the Mac is gone (Nick, 2026-12-30). The work
     is in the code archive Code M staged for its test boxes: commit `d78d339773d4` of `agent-m`, on `a09a2f92`.
     Cowork unpacked it beside the checkouts on Nick's yes; Code A's inbox says where. The two templates' start-up
     script is that archive's `user_data.sh` with its three placeholders filled, and the same otherwise.
   - **In the account, names only:**
     - from Code M: the bucket (every public access blocked); the role and profile `cubby-box-0161`; the group
       `cubby-box-0161` with no inbound rule; the templates `cubby-0161-gpu` and `cubby-0161-cpu`; the user
       `cubby-launcher` holding the policy `cubby-launcher-0161`;
     - from Cowork tonight, on Nick's yes, from Code M's own policy files and under its names: the policy
       `cubby-budget-deny-0161` and the role `cubby-budget-action-0161`. The role may attach or detach that one
       policy on that one user and nothing else (IAM's simulator, 5 cases).
   - **Nick's, at the console (his answers of 2026-12-30):** two IAM sign-ins with MFA, his own for the setup and
     `cubby-launcher` for the launcher, so that nothing on the PC signs in as root; the budget `cubby-0144` at $40 a
     month with credits and refunds left out, its alarms at 50, 80 and 100%, and the action at 100%.
   - **The budget's action is a backstop, not the stop.** AWS updates a budget up to three times a day, 8 to 12 hours
     apart (its own documentation). The stops that count are the box's own (the start-up script's, then the
     ceiling's) and `sweep`.
   - **Code A builds on Code M's files, not from nothing.** Bring them to a branch from master in one commit that
     names their source (Code M, `d78d339773d4`): the launcher's three modules, `launch_0161/`, its test file,
     `docs/notes_code_m.md` and the `.gitignore` rule. Master's own copies of the kit, the plan, RUNKIT and this order
     stay as master has them.
     - **5a again on master, now:** offline, no card. One of its tests pins the repo's plan at a null ceiling, which
       master no longer has ($40, ruling 2). Pin that refusal on a made plan, and say so.
     - **5b again once Nick's own sign-in is on the PC:** the simulator, read-only. Not as root.
     - **Ruling 1 stands.** The CPU blocks and the CPU template stay as they are and nothing starts them. Code M's
       two CPU boxes are recorded as found, not as this order's 5c: the first session is on the g7e, as 5c lists.
     - **The account side is not run again.** `account`, `templates`, `identity` and `budget` wait for Cowork's word:
       what they would make is there, and a second run of `templates` would make a new version.
     - **Still to do:** the launch signed in as `cubby-launcher` (the simulator doesn't show how EC2 authorises a
       launch from a template); the torch install on the Base image (`gpu_pip`, run on no box yet); the NVMe branch;
       item 6.
   - **Ruling 2's price check is done.** AWS's own price list gives g7e.2xlarge at $3.36312 an hour, on demand, in
     us-east-1 (Cowork, 2026-12-30; Code M read the same on 12-25). The plan's 3.3631 stands.

5. **The account at the end of 2026-12-30 (23:54), read back by Cowork as `nick-admin`.**
   - **Sign-ins (Nick, at the console):** `nick-admin` (his own, administrator) and `cubby-launcher`, each with a
     password he set and a passkey. `cubby-launcher` also holds `SignInLocalDevelopmentAccess`, which `aws login`
     needs. Neither has an access key.
   - **On the PC:** the profile `nick-admin` is signed in. The two profiles that signed in as root are signed out
     (Nick's yes). The launcher's profile is not signed in yet: that comes after the second 5b is read.
   - **The budget (Nick, at the console):** `cubby-0144`, a monthly cost budget of $40 on unblended cost with credits
     and refunds left out; alarms on actual cost at 50, 80 and 100%, one address each; one action at 100% of actual,
     automatic, standing by: it attaches `cubby-budget-deny-0161` to the user `cubby-launcher` through the role
     `cubby-budget-action-0161`. The month's spend so far reads $0.008.
   - **For 0182's tunnel:** `cubby-box-0161` holds `AmazonSSMManagedInstanceCore` (Cowork, as `nick-admin`), and the PC
     has the Session Manager plugin (Nick).
   - **5a and 5b, by Code A on Code M's files:** 5a 63 passed; 5b on the account as it was, 58 cases, 58 as wanted.
     Cowork read both.
   - **A gap 5b showed, and its fix:** the launcher's policy allowed either type with either template. The file now
     pairs each template with its own type (`021f1408` on `code-a/0161-launcher`). It goes into the account with
     `identity` on Cowork's word (given 23:43), and 5b runs again after it.
   - **Before the first launch, still:** that second 5b read by Cowork; the launcher's sign-in on the PC; 0182's
     offline lines and its writer for the dashboard; the session's code and inputs staged.

6. **The first launches, on Nick's words of 2026-12-31 (00:46).** Cowork put Code A's plan to him in two questions.
   - **"Yes, CPU first":** ruling 1 is amended on his word. The self-check (`selfcheck`) and the kill
     (`selfcheck_hold`) run on two t3.large boxes before any GPU box. Each is capped at $0.06 by its own plan, from
     the tests envelope (0182). They are the first launches the sign-in `cubby-launcher` makes.
   - **"Tonight, when ready":** then one g7e box for `rate` alone (`--until rate`), the same night.
   - **That box's ceiling is $10, not $40** (Cowork's cap inside Nick's $40, said in the question he answered): about
     2.97 hours at the plan's price, so a hung kit can't run for 11.9. Its wait after `rate` is 2 minutes, not 30:
     nothing can hand a box its next line (Code M's note 2, finding 4). The other $30 of the first session is for
     the pair and 0146's arms, on a later word.
   - **The gates, in order:**
     1. staged, as `nick-admin`: the code for the three blocks, and for `rate` a slice of about 30M tokens of the mix
        as it stands, with the tokenizer and 0144's manifest;
     2. `selfcheck`: the self-check passes, the box ends itself, and nothing tagged is left;
     3. `selfcheck_hold`: `sweep` ends the waiting box, and nothing tagged is left;
     4. Cowork reads 2 and 3 in Code A's notes and gives the word for the g7e;
     5. `rate`, and after it `sweep` finds nothing.
   - **The launcher's `profile` key goes into the local file now:** that word is given with this ruling.
   - **Kill, as the order's:** a tagged box left running after a test; a launch other than these three; the g7e
     started before gate 4.
   - **0182's lines on the g7e:** the page at home from the mirror; the tunnel as `nick-admin` if the boot log shows
     the agent; the probe sets timed once after the resume check, so the page shows generations and the rate is
     reported with them and without.

7. **A second box, the g6e.2xlarge, prepared as plan B (Nick, 2026-12-31 02:18: "yes").** EC2 refused the g7e four
   times that night for capacity: once with no zone at 01:53, then us-east-1b, 1c and 1d between 01:59 and 02:02.
   Nick asked "can we get another box ?", was shown what his limit allows, and said yes to preparing this one.
   - **What the account's own listings gave** (us-east-1, on demand, Linux, read by Cowork that night as
     `nick-admin`): the g7e.2xlarge, one RTX PRO 6000, 96 GiB of card memory, $3.36312 an hour, in 3 zones; the
     g6e.2xlarge, one L40S, 45 GiB, $2.24208 an hour, in 4 zones. Both take all 8 vCPUs of the G limit, so only one
     of the two can run at a time. No Reserved Instance is listed for the g7e.2xlarge there, and Capacity Blocks
     don't support it.
   - **The g7e stays plan A.** Round 2 at 03:00 stands, and the tries go on in the morning on Cowork's word.
   - **To prepare, and nothing more until Nick's go for a launch:**
     - a second GPU template, like the first in every line but its type;
     - the launcher's policy with a third pair, that template with its own type: the file first, read alone in the
       simulator, then `identity` on Cowork's word, then 5b and the dry run again with the new cases;
     - a block and a plan of their own, on a prefix of their own under `0144-`, with this box's price and a $10
       ceiling, from the tests envelope (0182);
     - the kit's card checks told what an L40S is. A shape that doesn't fit in 45 GiB is written down as not
       fitting, with the size that did; it doesn't end the phase.
   - **What it is for:** the same rate block, to learn whether the 1B fits on the smaller card and what the trunk
     would cost there. It is not the g7e's rate and doesn't stand in for it.
   - **Never two boxes.** A g6e is not started while a g7e try is under way, and the reverse.

8. **The g7e is tried every 15 minutes through the night (Nick, 2026-12-31 02:48: "yes").** Nick: "how about an A100
   ?", and of a higher limit, "yea but still would not guarantee availability". Cowork answered that nothing on AWS
   reserves the g7e ahead of time, that a box once started is kept until it is stopped, and asked: "Do you want
   the launcher to keep retrying for the g7e every 15 minutes through the night?" Nick: "yes".
   - **What his yes covers:** ruling 6's launch and nothing wider. One g7e.2xlarge, the `rate` block alone, the $10
     ceiling, the 2-minute wait, the same plan and the same staged archive and slice.
   - **A round:** `sweep --dry` at 0, then us-east-1b, 1c and 1d in turn, stopping at the first that starts. A
     round every 15 minutes. "Six tries at most" (Cowork's own cap) is lifted for this night only.
   - **It ends, whichever comes first:** a box starts; 08:00 Eastern on 2026-12-31; a file named `PAUSE-AWS` at
     master's root (Nick's hand or Cowork's), read before each round; or any answer from EC2 other than
     insufficient capacity, which is written to Cowork as it came and not retried.
   - **Never two boxes.** No g6e is started while this runs. The g6e stays prepared, as ruling 7 says.
   - **When a box starts:** the kit runs and stops itself as built. Code A writes the start, then `rate.json`, the
     probes' seconds and each unproven point, in its inbox. Cowork reads them at its checks.
   - **What AWS showed that night, read by Cowork as `nick-admin`:** Capacity Blocks refuse the g7e.2xlarge and the
     g6e.2xlarge in us-east-1 ("not supported"). For the P types the account's Capacity Block limits are all 0.
     The A100 comes only as 8 to a box (p4d.24xlarge at $21.957642 an hour, p4de.24xlarge at $27.44705), 96
     vCPUs each, against a P limit of 8. The one-H100 box (p5.4xlarge, $6.88 an hour) needs 16.
   - **For the trunk, proposed by Cowork and not yet Nick's:** stage everything first, get the box by the same
     patient tries, and keep it until the trunk is done, in one sitting.

9. **The night's loop is the g6e's, as Nick said to Code A** (recorded by Cowork, 2026-12-31 03:45, as Code A reports
   it; Cowork did not hear it). At about 03:32 Nick said "start g6e" in Code A's session. Code A stopped the g7e's
   loop first, and the g6e was refused for capacity in us-east-1a, 1b, 1c and 1d between 03:34 and 03:38. Asked what
   runs next, Nick chose "g6e loop".
   - **So ruling 8's loop stands replaced:** the g6e.2xlarge, `rate_g6e` alone, the $10 ceiling, a round of the
     four zones every 15 minutes from 03:45 until a box starts or 08:00, with ruling 8's four ends.
   - The g7e isn't tried while it runs. Every g7e try of that night before it was refused for capacity.

10. **A started box is held, and its ceiling is $20, as Nick said to Code A** (recorded by Cowork, 2026-12-31 04:50,
    as Code A reports it). The first g6e (04:16 to 04:20, about $0.16) ended on a fault of ours: `tokenizers` was
    unpinned in the box's list and the newest has no `token_to_id`. Nick, in Code A's session: "Restage, g6e
    loop", then "do not kill the machine hold on to it", then "make the ceiling 20$".
    - **So, for the g6e's session `0144-g6e-s2`:** a plan key `hold`. A box that ends or fails stays up to its
      ceiling's own stop (8.92 h at $2.24208), and neither Code A nor `sweep` ends it before. Without the key
      nothing changes. The loop tries until 08:00.
    - **Cowork's two conditions were met before it ran:** every line of the box's list pinned, with a test, and
      the list proved at home up to the card (`box_list_0161_home_2026-12-31.log`).
    - **Still open:** the Session Manager agent is unknown on these templates, so a held box is seen through the
      mirror only. Idle hours bill at the box's rate.

11. **The held g6e goes on to the next step, as Nick said to Code A** (recorded by Cowork, 2026-12-31 06:26, as Code
    A reports it). A g6e.2xlarge started at 05:33:57 in us-east-1a, after 15 refusals, on the $20 held session.
    Nick, in Code A's session: "do not shut down the instance, you can run the cpu test on it then start the next
    gpu step", and, on the first shapes' figures, "with flex attention is the way I think".
    - **So, on that box, inside its $20:** the next-line reader is started on it and takes one line, which is its
      test; the line is `--until pair`. The line is written as `nick-admin`, since the launcher has no write yet.
    - **Cowork's condition before flex is anyone's attention for the trunk:** flex's values are compared with the
      reference attention's on that card. `rate` times flex; it does not check it.

12. **The 1B trunk's first leg runs on the held g6e until Monday, as Nick said to Code A** (recorded by Cowork,
    2026-12-31 07:30, as Code A reports it). Nick, in Code A's session: "I am leaving from home tonight and coming
    back on monday so I will need to do it from where I will be", then "continue running on the box until I ocme
    back and make the dashboard live on the box". His answers there: the ceiling "$230 (to Monday noon)"; what it
    runs, "Start the 1B trunk"; about 20 GB of the token cache uploaded, "Yes, ~20 GB"; the dashboard, "Both".
    - **Cowork's three answers, the same morning** (0144 and 0191 hold the detail):
      - **The mix of this leg:** the sources that are built, in the second mix's shares, scaled to sum to one: the
        13 pinned shards, 0109's and 0115's, and 0191's new ones less EM-DAT (not uploaded until Nick says). The
        sources 0144 has not built yet (facts, creative, commonsense, the new conversations, the schema plans,
        request reading, routes) are not in this leg. They come in later legs.
      - **Flex:** the trunk runs on flex only if the gradient check holds: every layer's largest difference at or
        under 5% of that layer's largest reference gradient, and the two norms within 1%. If it does not hold, no
        trunk starts on that box, and it runs the ready steps.
      - **The settings:** the plan's fixed keys, and the steps sized to the full run, so Monday's checkpoint is a
        slot a later leg resumes.
    - **Each slot is uploaded as it is saved,** before the trunk starts. No weight, checkpoint or log is deleted by
      automation.
    - **The ceiling became $330, as Nick said to Code A afterwards** (recorded 08:01, as Code A reports it): "in fact
      let the machine run until im back as I dont know if it will be monday or tuesday yet, would be sad to miss
      one day of training". $330 at $2.24208 is 147.2 hours. The kit refuses any ceiling above it.

## Report
<!-- Claude Code fills this in, then sets status: review -->
Drafted on 2027-01-02 from master's commits of 2026-12-30 and 2026-12-31 (Code A's, Code M's recovered files, and
Cowork's rulings), for Code A or Cowork to correct before the status moves. The GPU session itself (the held g6e, the
trunk's first leg) is 0144's and is reported there.
- **Commits:**
  - Code M's files and 5a on master: `740ca7a` (Code M's launcher from `d78d339773d4`, unchanged), `6434bd3` (the
    no-ceiling refusal on a made plan).
  - 5b and the paired policy: `1e0ecbb`, `ccff070`, `e15a2d6` (58/58 on the account as it was), `bc4a14d`, `88cabf6`,
    `021f140` (each template paired with its own type), `7af7a0e` (58/58 with v2), `8488e65`, `ba9ab1e`.
  - The dry run as the launcher: `acaa902`, `46b6551`, `a8746c5`, `f645b6c`.
  - The boot log and the tunnel: `68ea8d1`.
  - Ruling 6's launches: `bed4b2c` (with 0144 and 0182: the $10 ceiling, the 2-minute wait, RUNKIT's commands),
    `f2c0fb5` (`up --commit`), `0dcb4dc` (`up --zone`, EC2's refusal in one line).
  - Ruling 7, the g6e as plan B: `4c2892d`, `247286f`, `4a13ca0`, `f4e3a28`, `e95232c` (identity v3: 5b 61/61, the
    dry run 16/16).
  - Ruling 8's loop: `fb07919` (`retry_0161.py`).
  - Ruling 10, the held box: `0649fdf` (tokenizers pinned), `2a8aeb8` (the plan's `hold`, every `gpu_pip` line pinned).
  - Ruling 11, the next line: `3593622` (`kit_0144_next.py`, `launch_0161_next.py`, the IAM written, not applied),
    `7583539` (a line to a done phase refused).
  - Cowork's rulings: `ec94d5e`, `196face`, `c7392a5`, `dfe8322`, `024e3b5`, `24fee86`, `6a19a09`, `71e4e8d`,
    `3b3a84e`, `f9d46c5`.
- **Files:** `validation/pod/launch_0161.py` (300 lines), `launch_0161_aws.py`, `launch_0161_setup.py`,
  `launch_0161_next.py`, `launch_0161/` (blocks, plans, policies, trust files, `sim_cases.json`, `user_data.sh`),
  `sim_0161.py`, `dry_0161.py`, `retry_0161.py`, `kit_0144_next.py`, `kit_0144_plan_g6e.json`; `docs/notes_code_m.md`;
  `docs/RUNKIT_0144.md`; tests `tests/validation/test_launch_0161.py`, `test_launch_0161_ceiling.py`,
  `test_launch_0161_setup.py`, `test_ceiling_0161.py`, `test_sim_0161.py`, `test_dry_0161.py`, `test_retry_0161.py`,
  `test_g6e_0161.py`, `test_next_0161.py`.
  Logs: `validation/logs/launch_0161_policy_sim_2026-12-30.json`, `launch_0161_policy_sim_file_2026-12-30.json`,
  `launch_0161_policy_sim_paired_2026-12-30.json`, `launch_0161_policy_sim_g6e_file_2026-12-31.json`,
  `launch_0161_policy_sim_paired_g6e_2026-12-31.json`, `launch_0161_dry_run_2026-12-31{,_b,_c,_d,_e}.json`,
  `stage_g6e_0161_2026-12-31.json`, `box_list_0161_home_2026-12-31.log`.
- **Tests:** 5a on master, 63 passed (`6434bd3`, the venv). The last counts in the commits: `test_next_0161` 28 with
  the kit, launcher and sim suites, 107 passed (`7583539`); 247 passed across kit, pod, dash, launcher and the path
  guard (`2a8aeb8`). Re-run on 2027-01-02 in a container without torch: the 0161 and 0182 files, 160 passed, 1
  skipped, 3 failed, all three on `import torch` (one in `test_g6e_0161`), none on the launcher.
- **Measured:**
  - **The refusals (5a):** hold, 63 of 63.
  - **The permissions (5b):** hold on every case. 58 of 58 on the account as it was (`e15a2d6`), which showed the
    crossed type and template allowed; 58 of 58 after the paired policy, the crossing denied (`7af7a0e`); 61 of 61
    with the g6e's pair (`e95232c`). Beside the simulator, EC2's own dry run as `cubby-launcher`: 16 of 16 as wanted
    (`_e`). One case differs from the simulator by design: a request without `project=cubby` is allowed, because EC2
    merges the template's tags into it, so the box is tagged anyway (`46b6551`, `a8746c5`).
  - **The self-check (5c):** passed on the real GPU image on the first g6e box (04:16, us-east-1b: self, build with
    the L40S lines, fetch and kernels all passed, `0649fdf`). That box then died in rate on an unpinned
    `tokenizers` and Code A ended it at 04:20:52; `sweep` found nothing at 04:27. On CPU, Code M's t3.large of
    2026-12-25 passed and ended itself (ruling 4). Code A's first t3.large of 2026-12-31 ran an older archive and
    was ended by `down` about a minute in (`f2c0fb5`). **The gate-2 and gate-3 results that came after it are not
    in the repo** (see Questions).
  - **The kill (5c):** by Code M on 2026-12-25, `sweep` ended the waiting t3.large (CloudTrail, ruling 4). Code A's
    gate 3 is as above.
  - **Under $3 for the self-check and the kill:** not read yet; the bill hasn't been checked in any commit.
  - **No key, account id, bucket or address in the repo:** held. The test file checks the committed files for a
    12-digit number and a key, and each log was scrubbed to placeholders (the commits say so).
  - **Kill lines:** no tagged box was left running after a test (each end the commits record is followed by `sweep` at 0); no
    launch came before Nick's go (each launch has his word in a ruling).
- **Not verified here:**
  - The g7e was never started: EC2 refused it for capacity on every try (rulings 7 and 8).
  - Whether the image runs the Session Manager agent: the boot log line exists (`68ea8d1`), but no commit reads it.
  - The next line's IAM (`WriteTheNextLine`, `NoLineNoCode`) is in the files only, not in the account (`3593622`).
  - Item 6 is done as far as RUNKIT now carries the launcher's commands, plan B and the held box; no commit calls it
    the rewrite the order asks for.
  - Whether the held g6e (ruling 12, $330, 147.2 h) has ended, and `sweep` after it.
- **Found on the way:**
  - `up` took the prefix's archive that sorts last, not the newest: a commit's name says nothing of its age. Now
    `--commit` is required when a prefix holds more than one (`f2c0fb5`).
  - The g7e was refused for capacity in every zone through the night; the g6e was found after 15 refusals (ruling
    11). Nothing on AWS reserves a g7e.2xlarge ahead (ruling 8).
  - An unpinned `tokenizers` (1.0.1 has no `token_to_id`) killed the first g6e's rate; every `gpu_pip` line is now
    pinned and tested (`0649fdf`, `2a8aeb8`). boto3 is still unpinned, from the start-up script.
  - A kit started with `--until` a phase already done runs past it into the next phase; the next line now refuses
    that (`7583539`). A kit started by `up` with such an `--until` looks to skip the same way (read in the
    code, not tested).
  - The launcher's error text lost EC2's code behind the encoded authorization message; it is now left out (`46b6551`).
  - IAM keeps five versions of a policy; `managed()` now deletes an old one only at that cap (`f4e3a28`, `e95232c`).
- **Questions:**
  - Gates 2 and 3 of ruling 6 (the CPU self-check and kill by Code A, after the wrong-archive box): Cowork gave the
    word for the g7e at 01:52, which ruling 6 puts after them, but their lines are in the inbox only. Should they be
    written here, or in a log?
  - Does the acceptance's "the box terminates itself" count from Code M's t3.large, or does it want a GPU box that
    ends itself? Every GPU box so far was ended by hand or is held.
