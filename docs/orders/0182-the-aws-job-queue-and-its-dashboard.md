# 0182 — The AWS job queue: approved jobs run one after another on the g7e, inside the credits, with a dashboard on the box
status: review (the Report drafted 2027-01-02 on Nick's word; items 1 to 3 (the queue, the ledger, run) not built, in its Questions); was in progress (Code A, 2026-12-30 23:31: the offline parts in the gaps, the dashboard's page first, on a made sample (Cowork 23:29); 0180's reads and 0161 keep the first claim); approved (Cowork, 2026-12-30 15:29, on Nick's word)
written: 2026-12-30 by Cowork · follows: 0161 (the launcher), 0144 (the run kit) · hypothesis: none

## Why
0161's launcher starts one box for one session, by hand: `up`, `watch`, `down`. Nick has $1,000 of AWS Activate
credits and one g7e.2xlarge's quota (8 vCPUs in us-east-1). The trunk alone is about 238 box-hours.
- **The gap:** a session ends and the next one waits for a person, or a box costs money while nobody looks. Nick
  also has no view of a run while it trains.
- **What it brings:** each job Nick approves runs in its turn, one box at a time, and stops at its ceiling. Nick
  opens a page on the box and sees the loss, the cost so far and what the model writes, every 500 steps.
- **In plain words:** a to-do list for the rented GPU that runs itself, can't overspend, and shows its progress.

## Nick's words (2026-12-30, to Cowork)
- **Builder:** "Code A, after 0180". Code M has not started 0161, so 0161 goes to Code A as well. (It had started:
  0161's ruling 4.)
- **The credits:** the split proposed as A (below), "with frequent logs so I can follow, per example generations
  every 100", and "generate chats, instructions, etc... so we can evaluate more". Also: "We need a dashboard on the
  aws machine we can check to see the progress".
- **The dashboard and the generations, again (about 23:08):**
  - "do not forget the dashboard page to check the status on the server";
  - "with generation every 500 (multiple generation styles: chats, bilingual, historical, fact based, instruction,
    etc)";
  - "maths (gsm8k examples), programs";
  - "multi-turn chats".
  - So the interval is 500 steps, not 100, and the styles are his list.
- **Autonomy:** "Run the approved queue". Each job still needs his go and its ceiling first. After that the queue
  runs in order, one box at a time.

## The budget (Nick's, 2026-12-30)
At $3.3631 an hour on demand (one tracker, Vantage, read 2026-12-30; AWS's own price list gives $3.36312 for
us-east-1, read by Cowork the same day: the hours are the dollars over the price):

| envelope | dollars | about, box-hours | what |
|---|---:|---:|---|
| the 1B trunk | 800 | 238 | 0144's trunk run (Nick, 2026-12-24: $800, on demand) |
| the first session | 40 | 11.9 | 0161's 5c: the self-check, the kill, then 0144's rate, the pair and 0146's arms |
| other jobs | 110 | 32.7 | each with its own go and ceiling from Nick: 0146's arm B, 0142's shard, the hearing research order once written |
| tests and inference | 140 | 41.6 | test boxes, short test jobs, and running a trained model on a box, each with its own go and ceiling from Nick (Nick, 2026-12-31: "we will keep it for tests", "or for inference"); the Free Tier and "Explore AWS" credits, which AWS spends first |
| the reserve | 50 | | storage, transfer, and what the credits don't cover; never given to a job |

- The five add up to $1,140. No job is given more than its envelope holds. The reserve is never spent on a box.
- The first bill shows what the credits don't cover.

**The credits as the account shows them** (Nick's Credits page and the account's own list, read 2026-12-30 23:58):
- $1,140.00 in four credits, $0.01 of it used so far by the account's estimate.
  - AWS Activate, Founders: $1,000.00, to 2028-12-31. The first three envelopes and the reserve are this credit.
  - AWS Free Tier: $100.00, to 2027-12-19.
  - Two "Explore AWS" credits of $20.00 each (an EC2 launch; a cost budget), to 2027-12-19.
- Each of the four lists 271 products, Amazon Elastic Compute Cloud and S3 among them.
- AWS applies the credit that expires soonest first (its Billing guide), so the $140.00 goes before the $1,000.00.
- **The $140.00 is the envelope for tests and inference** (Nick, 2026-12-31 00:00: "we will keep it for tests",
  "or for inference"). AWS spends these credits first whatever the job, so the envelopes are the ledger's
  count, not the credits' own.
- No date presses: the nearest expiry is nearly a year away.

## Build (Code A)
0. **Order of work:** 0180 first. Then 0161, offline (5a, 5b) and the account side. Then this order, offline. The
   first launch is 0161's 5c, on Nick's go (given: $40, 0161 ruling 2), once 5a, 5b and this order's offline tests
   pass and Cowork has read them.
   - **The sign-in:** Nick signs in on the PC himself (`aws login`, a named profile). No access key goes into a file.
   - **First note, before anything is built:** what already exists in the account (Code M's set-up), listed with
     Nick's sign-in, names only: no account id, no ARN, no key.
1. **The queue, `validation/pod/jobs.json`** (in the repo, nothing secret). Each job has:
   - an id, its order, the kit's blocks and `--until`, and the jobs it waits on;
   - `ceiling_usd` and `go`, both Nick's, both null until Cowork writes his words in (as with `session_ceiling_usd`).
     A job with either null never starts. The queue never writes either field.
2. **The ledger** (on S3 and in a `*.local.*` file): each job's box-hours times the confirmed price, reconciled once a
   day with the budget's actual figure (read only). A job whose ceiling would take its envelope past its dollars is
   refused.
3. **`launch_0161.py run`:** sweep, take the next runnable job, `up`, `watch`; at its end record the spend and the
   result; then the next.
   - One box at a time.
   - A job that ends before `done` resumes from S3 once on its own, inside its ceiling. A second end before `done`
     stops the queue until Cowork's word.
   - The stops stay as 0161 builds them: the box's own stop at the job's ceiling, `sweep`, and AWS's budget action
     at 100%.
4. **Notes:** at each job's start and end, a note in all three inboxes, as the card notes are written.
5. **The dashboard, on the box:**
   - **Reached without opening the box:** a read-only page bound to 127.0.0.1 on the box, opened through Session
     Manager's port forwarding. No inbound rule, no SSH key, no public address. The instance role gets Session
     Manager's managed-instance policy. Nick's sign-in may open a session only on boxes with the tag. RUNKIT gives
     Nick the one command.
   - **As the account and the PC stand (Cowork, 2026-12-30, end of day):** of the three things the tunnel needs,
     two are in place.
     - The box's role holds Session Manager's managed-instance policy (attached by Cowork with Nick's own sign-in).
     - The PC has the Session Manager plugin for the AWS CLI, version 1.2.936.0 (installed by Nick). A terminal opened
       before the install doesn't find it until it is opened again.
     - Whether the image runs the Session Manager agent is checked on no box yet. The first box's boot log says
       (`68ea8d16`).
   - **What it shows:** the job and its block, the step, train and validation loss, tokens a second, the card's use and
     memory, the box's age, the job's spend against its ceiling and the program's against $1,140, the time left, and
     the latest generations.
   - **Generations every 500 steps** (Nick, 2026-12-30; it was 100) on a small probe set, **in styles** (his list):
     - chat turns, one at a time;
     - multi-turn chats: the probe gives the earlier turns of a conversation and the model writes the next one, at
       two, four and eight turns in, so the page shows whether it holds the thread;
     - bilingual turns: English, French, and a turn that changes language;
     - historical questions: a year, an era or a place in the past;
     - fact questions;
     - instructions;
     - maths: sums, and word problems in GSM8K's form ("gsm8k examples"). **Every one is fresh, written by Cowork
       in that form; none is GSM8K's own.** The two screened splits both belong to order 0078, which is open: dev
       is its deciding set and test its final read. Train was never screened, and the mix's `plans` are generated
       in GSM8K's form. (Code A's facts, 2026-12-30 23:30. Cowork had written "train only", then "a screened
       split".) Nick may ask for GSM8K's own items; 0078's reads would then leave them out.
     - programs: a short program asked for in words, in Python, JavaScript, SQL and Bash. The mix's one code source
       holds each at 6% or more of its documents (Code A's count over 5,000 of them). It holds no CubeLang as
       code, so none is asked for unless Nick wants it.
     The page groups them by style, the newest step first, and keeps earlier steps to compare. Cowork may add a
     style before the sets are frozen, never after the first job starts.
   - **At each checkpoint,** the full probe set, saved to S3 with the step. If every 500 steps would take more than
     3% of the wall time, the kit widens the interval to keep 3% and says so on the page.
   - **The probe sets are Cowork's,** written fresh for this order. They are never a held set of any order, never in
     the mix, and never used later as a test.
   - **The generations are for watching and reading.** No line is scored on them. The trunk's scored evaluation is
     its own order, with its own held set.
   - **Mirrored to S3 every 5 minutes,** so the page outlives the box. `validation/pod/dash_view.py` shows the same
     page at home from S3 when no box is up.
6. **RUNKIT** gets the queue, the dashboard command and what Nick still does by hand.

## Acceptance (pre-registered)
- **Offline, AWS stubbed:**
  - a job with a null `go` or `ceiling_usd` never starts;
  - a job that would pass its envelope is refused;
  - two boxes never run at once;
  - a second end before `done` stops the queue;
  - the ledger's sums match the jobs' hours times the price.
- **On the first session (0161's 5c):**
  - the page opens through the tunnel and shows every field above;
  - the box's security group has no inbound rule;
  - the S3 mirror is never older than 10 minutes;
  - after the box ends, `dash_view.py` shows its last state.
- **The probe's cost, reported:** generation time as a share of wall time, at the interval the kit kept.
- **Kill:** a box started without a job's `go` and `ceiling_usd`; a box left running after its job ends; an inbound
  rule on a box; a job's spend past its ceiling; a key on disk, in the repo or on a box.

## Constraints
- 0161's constraints hold: on demand only, us-east-1, one g7e.2xlarge, no access key anywhere, no AWS key or GitHub
  credential on the box, delete nothing this work didn't create, and weights, checkpoints and logs never deleted by
  automation.
- Each job's go and ceiling are Nick's. Cowork writes them in from his words. The queue reads them.
- No held or test set of any order enters the probe sets or the mix.
- No account id, bucket name or address in the repo.

## Out of scope
- The training itself and the mix (0144).
- The trunk's scored evaluation: its own order, with a held set Cowork writes.
- Spot instances. A second box.

## Report
<!-- Claude Code fills this in, then sets status: review -->
Drafted on 2027-01-02 from master's commits of 2026-12-30 and 2026-12-31, for Code A or Cowork to correct before the
status moves. **Items 1 to 3 are not built:** `jobs.json` holds the five envelopes and no job, and there is no
ledger and no `launch_0161.py run`. The sessions so far ran on 0161's `up` and its next line, one at a time, by hand.
What is built is item 5, the dashboard, with its probes.
- **Commits:**
  - The order and its amendments (Cowork): `7f70f90`, `089cb30`, `40a0e2d`, `73ab4e3`, `900672b`; in progress `5669ab0`.
  - The page on a made sample: `50da3d0` (the state, its check, the chart, the page, `dash_view.py` on 127.0.0.1,
    live with no reload), `76bd3d8` (the logo, a table view), `53f801a` (the program's meter against the envelopes'
    sum, read from the state).
  - The writer and the mirror: `b036edd` (`dash_box.py`: the state each minute, to S3 every 5 minutes and at the end;
    `jobs.json` with the envelopes), `8877495` (`dash_view --s3`, the page at home from the mirror).
  - The probes: `c97d81f`, `420056c` (the maths items fresh, in GSM8K's form, none its own), `52ed934` (Cowork's
    set in unchanged, 69 probes, 16 small; the trainer's `CB_GEN_SET`; the 3% rule), `f546691` (the set's bytes kept
    on Windows), `8e20096` (the sample shows the small set).
  - The first session: `7760389` (the plan shows the page and logs the probes), `bed4b2c` (with 0144 and 0161: the
    probes timed in the rate phase, the 3% planned over every probe).
  - From Nick's reading of the g6e's page: `3714d1d` (no "of 0"), `33cd607` (the run named, the step line, the last
    validation by domain), `8464c35` (a fixed-step run logs its total), `ac80a58` (the page says when the box has moved on).
  - The tunnel's boot-log line is 0161's `68ea8d1`.
- **Files:** `validation/pod/dash_state.py`, `dash_sample.py`, `dash_chart.py`, `dash_page.py`, `dash_detail.py`,
  `dash_view.py`, `dash_box.py`, `dash/dash.css`, `dash/dash.js`, `jobs.json`, `probes_0182.json`, `kit_0182_probe.py`;
  `validation/gen_probe_0182.py`, `validation/time_probe_0182.py`; hooks in `validation/train_base.py` (over 300
  lines before; each commit gives the reason) and `validation/pod/kit_0144.py`; `docs/RUNKIT_0144.md` (the page's two
  commands). Tests `tests/validation/test_dash_0182.py`, `test_dash_box_0182.py`, `test_dash_detail_0182.py`,
  `test_gen_probe_0182.py`, `test_time_probe_0182.py`.
- **Tests:** the last counts in the commits: the page 15 (`53f801a`), the writer and mirror 10 (`ac80a58`), the
  detail 5 (`33cd607`), the probes 6 with a 10-step CPU run of the trainer (`52ed934`), the probe timing 5 (`bed4b2c`).
  Re-run on 2027-01-02 in a container without torch, with 0161's files: 160 passed, 1 skipped, 3 failed, all on
  `import torch` (two of them 0182's: the trainer run and the timed run).
- **Measured:**
  - **Offline, AWS stubbed:** none of the five lines can be read: the queue and the ledger they test are not built.
  - **On the first session:** the session was the held g6e, not 0161's 5c on a g7e.
    - The page was read by Nick during rate and pair (his words are in `3714d1d` and `33cd607`). Which way he opened
      it, the tunnel or the mirror, no commit says.
    - The box's group has no inbound rule: Code M's `cubby-box-0161` was made without one (0161's ruling 4); not
      read again on the box.
    - The mirror's age, and `dash_view.py` after the box ends: not read yet (the box is held).
  - **The probe's cost:** the rate phase times the small and full sets on the resume checkpoint and writes
    `tok_s_without` and `tok_s_with` to `rate.json` (`bed4b2c`). The figure from the g6e is not in a commit.
  - **Kill lines:** no box was started without a go and a ceiling (each has its ruling in 0161); no inbound rule was
    made; no key on disk, in the repo or on a box, as far as the commits show. "A job's spend past its ceiling" has
    no job to read yet.
- **Not verified here:** the page through Session Manager; the S3 mirror on a real box; the probes' share of wall
  time at 500 steps on a card; the generations on the trunk (the trunk's first leg is 0144's).
- **Found on the way:**
  - A bench has no sized total, and the page printed "step 10 of 0" (`3714d1d`). A fixed-step run wrote no record of
    its total either (`8464c35`).
  - The newest run with a step record is not always the one the box is on: the page showed rate's run while pair
    benchmarked (`33cd607`), and the tied arm's line after the box had moved to the separate arm (`ac80a58`).
  - The probe set's checksum changes on a Windows checkout unless end-of-line conversion is off (`f546691`).
  - The 3% plan looped forever when nothing fit; caught by its test, it now says `fits: false` (`bed4b2c`).
- **Questions:**
  - Items 1 to 3 (the queue, the ledger, `run`) and 4 (the inbox notes) are not built. Should they stay in this
    order, with the status left at `in progress`, or go to an order of their own, so this one reviews the dashboard?
  - The first job Nick named outside the queue is the trunk's leg on the held g6e at $330 (0161's ruling 12). Should
    the ledger count it against the trunk's $800 envelope once it is built?
