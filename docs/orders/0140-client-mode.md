# 0140 — Client mode: every turn through the harness, nothing out of the building, and a log the firm can read
status: done (accepted by Cowork, 2026-12-23; 0139's 200 questions run in client mode on 2026-12-23, nothing out)
written: 2026-12-16 by Cowork · approved: 2026-12-16 by Cowork, within Nick's non-negotiable line (locked 2026-12-15:
"Self-hosted, it never leaves the building: not to a cloud API, not to GRL's servers, not in a lookup") and the
engineering order (second, after 0139) · hypothesis: none (an engineering step)

## Why
A firm that runs Cubby on its own machine must be able to see that nothing left the building. The guide says how it
is made real: outbound connections that could carry client data are blocked; Cubby looks in its own local copies
first; a live lookup to a public source carries no client data, is logged and shown, and stays off until the firm
turns it on; and an audit log shows the firm that nothing left. Two findings make this the next step:
- 0130's 5-turn check (`ba95e01`): the board's chat path (`post._board_turn` -> `loop.ask`) bypasses the harness, so
  a question asked there gets no frame, no budget and no ledger row. A log that misses a door proves nothing.
- 0139 gives Cubby a firm's own files; from then on, a stray outbound call could carry them.

- **What it brings:** one switch, and the box answers only from what it holds, refuses every connection out, and
  keeps a log a firm (or its auditor) can read: "this many questions; 0 connections out".
- **Advantage over conventional models:** a cloud assistant is a connection out by design, and its privacy is a
  promise. Here it is a property you can check on the machine itself.
- **In plain words:** turn it on and Cubby can't talk to the internet; its log proves it.

## Build (`CB_CLIENT_MODE=1`, off by default)
1. **One door.** Every path that answers a user goes through the harness: POST `/turn`, the board's chat and the
   board's ask. Each turn gets its frame, its budget and its ledger row, whatever the door. A test lists the routes
   that reach `loop.ask` or `_turn` and fails on any that is not wrapped, so a new door can't be added unwrapped.
2. **Nothing out.** In client mode, an egress guard at the socket level (`socket.socket.connect` and
   `create_connection`) allows loopback and the addresses the firm lists for its own network, and refuses everything
   else, with a ledger row for each refusal. The HTTP clients the code uses go through it; a test tries each one.
3. **Lookups off by default.** Live Wikidata, the web (0093) and the news feeds (0024) are off in client mode. A firm
   may turn one on by name; its host goes on the allow list, and every call is logged with what was sent. A test pins
   that no text from the firm's world (0139) appears in any outbound payload.
4. **The log a firm reads.** The ledger is append-only and hash-chained (if it is not yet), and
   `python -m cubby_serve.audit --since <date>` prints a summary: turns answered, by door; which world answered (the
   firm's files, public knowledge, or "I don't know"); lookups made, with their hosts; connections refused. Editing
   one line breaks the chain, and the summary says so.

## Acceptance (pre-registered)
- **Off:** byte-identical on 0104's development turns.
- **One door:** the route test passes; 0130's 5-turn check run again through the board's chat path: 10 of 10 turns
  with a harness report.
- **Nothing out:** with client mode on and lookups off, 0104's development turns and 0139's 200 test-firm questions
  make 0 outbound connections (the guard's count, and a packet count on the loopback-only test), and a planted call
  to an outside host is refused and logged.
- **One lookup on:** connections go only to its host; every call is logged with its payload; 0 payloads hold firm-world
  text (the test above).
- **The log:** the chain verifies on a clean run; one edited line is caught; the summary's counts match the ledger's.
- **Kill:** any outbound connection with client mode on and lookups off, or any answered turn without a ledger row.
- **Then:** 0130's harness line runs through the board's path, set A unchanged, as ruled on 2026-12-15.

## Constraints
- CLAUDE.md's rules hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).
- The guard sits in the serving process, not in tests only; the off path loads none of it.
- No client data in any committed file, log or test.
- No outside model or service.

## Out of scope
- Who may see which file (per-user access): the next order on 0139's line.
- The box: signed updates, full-disk encryption, remote access per session (the box's own order).
- The sealed cloud (planned in the guide; built only if prospection shows demand).

## Report
**Client mode (`CB_CLIENT_MODE=1`) holds on the served brain, and no kill fired.**
- Off, 0 of 150 development turns differ.
- Lookups off: 0 connections out on those 150 turns.
- With Wikidata on: 39 calls, every one to its host and logged with its URL; none carried a planted name, and a
  firm-text lookup was refused before it was sent.
- Every turn has its ledger row, and the chain verifies.

One acceptance item is not checked here: 0139's 200 questions, because its reader is on `agent-b` only. A real packet
count was not run either (see below).

- **Commits:**
  - `b5265c3`: status.
  - `52eb000`: one door.
  - `b77ce9d`: the ask loop's resident VM session behind the harness.
  - `655b40e`: client mode, steps 2 to 4.
  - `2fc600a`: the guard counts by lookup and address.
  - `207b1b4`: the audit counts the chain's links.
  - The last commit: the runs' logs, the audit's `conversation` label, and the measurement script.
- **Files:**
  - **New:** `cubby_serve/doors.py`, `egress.py`, `client_mode.py`, `client_screen.py` and `audit.py`;
    `validation/off_0140.py`.
  - **Changed:** `harness.py`, `harness_doors.py`, `harness_think.py`, `harness_wiring.py`, `post.py`, `lab.py`,
    `ledger.py` (the chain), `cli.py` (307 to 310 lines, the reason in `655b40e`), `sources/http.py` and
    `sources/safe_fetch.py`.
  - Off, `client_mode.before` and `after` return after checking the flag, and the guard (`egress`) is never imported
    or installed (`test_off_the_serving_modules_load_without_the_guard`).
- **Tests:** 20 new.
  - `tests/serve/test_doors_0140.py`, 9: the route test lists every route that reaches `loop.ask` or `_turn` and fails
    on one not wrapped. Unwrapping `/ask` fails 3 of them.
  - `test_egress_0140.py`, 5:
    - each HTTP client the code uses is refused outside, and each refusal is a row;
    - asyncio is refused too;
    - loopback and the firm's network are allowed;
    - a lookup's host is allowed only while its call runs, on its thread;
    - off, the serving modules load without the guard.
  - `test_client_mode_0140.py`, 6: lookups off by default; one on reaches only its host; firm text is never sent; the
    chain catches an edited line; the summary's counts are the ledger's; the same refusal in a later boot is counted
    again.
  - `tests/serve`: 194 passed.
  - The full suite: 3,185 passed, 58 skipped, 1 failed. The failure is
    `tests/sources/test_wikidata_parallel.py::test_on_the_same_facts_no_pause_and_at_most_four_in_flight`, 0092's
    wall-time test, and 0140 does not touch its code. It fails under load: once in the full suite, and once in a
    three-run loop of its file alone. Its file then passed 10 of 10 on reruns.
- **Measured** (the home card, the served brain: the cubby preset's args and flags as served today, `--web off`, the
  board's path `post._board_turn`):
  - **Off** (`validation/logs/off_0140_2026-12-16.json`):
    - 0104's 150 development turns (62 ask, 88 chat), `cubby_serve` at `4579f04` (before 0140) against HEAD.
    - **0 differ:** what is said, the certified part, the kind and the route.
    - Each play has its own empty chat store. Two earlier pairs are in the log: one on the board's real chat store
      (80 chat replies differed, from the store; see below) and one on 0118's older flags (0 differ).
  - **One door** (`validation/logs/harness_check_0130_board_2026-12-16.json`): 0130's 5-turn check, through the
    board's chat, gives **10 of 10 turns with a harness report**.
  - **Nothing out, lookups off** (`validation/logs/client_0140_nothing_out_2026-12-16.json`): the same 150 turns in
    client mode.
    - The guard counts **0 out** and 0 refused. The OS lists no non-loopback socket for the process or its children
      after any turn.
    - The planted call to 203.0.113.9 is refused, with 1 ledger row.
    - The audit counts 150 turns, all through the board door, and the chain verifies (331 links).
    - By the audit's labels as committed: 86 conversation, 1 public knowledge (a task answered about Cubby itself)
      and 63 "I don't know". The run's log carries the older labels (87 public knowledge); see below.
  - **One lookup on (Wikidata)** (`validation/logs/client_0140_wikidata_2026-12-16.json`): set A's first 25 questions,
    with the source on its own empty cache.
    - **39 calls, all to `www.wikidata.org`** (one address). Every call is a ledger row with its URL, and the audit
      shows the same 39 with that host.
    - **0 payloads hold a planted name.** Nothing went out to another host, and the planted outside call is refused.
  - **The screen** (`validation/logs/client_0140_wikidata_screen_2026-12-16.json`): the same 25 questions, all planted
    as the firm's text.
    - **18 lookups refused as "firm text" before any socket opened; 0 sent; 0 out.**
    - The ledger keeps the refused URL withheld, so the firm's text is not in the lookup row.
  - **The log:** the chain verifies on every run. In the tests, an edited line breaks it at that link, `audit` exits 1,
    and the summary says BROKEN.
  - **Kill:** none fired. 0 connections out with lookups off, and every answered turn has its ledger row (150 of 150,
    25 of 25).
- **Not verified here:**
  - **0139's 200 test-firm questions in client mode: run 2026-12-23, after 0139 merged (`74d2770`).**
    - The command: `off_0140.py client --dev <the 200 as one-turn conversations>`, lookups off.
    - The result: 200 turns; the guard's out 0 and refused 0; OS remote sockets []; the planted call outside a turn
      refused; the chain ok with 709 links; kill false.
    - The audit: "I don't know" 197, conversation 2, public knowledge 1.
    - The served brain mounts no firm world, so this checks the egress line, not the answers. The answers are 0139's
      own read, through `cubbyllm.worlds.firm.answer`. Log: `validation/logs/client_0140_firm0139_2026-12-23.json`.
  - **A packet count.** In its place: the guard, which sits in the process at the socket calls Python makes, and the
    OS's socket list after each turn. The OS list only sees sockets still open at a turn's end, and a native library
    that opens its own sockets would pass the guard. A capture on the loopback-only test, e.g. pktmon, needs admin
    rights; that is Nick's.
  - The board's other doors (the Lab, the coach, the eye's line) were not run on the card. The route test covers them.
- **Found on the way:**
  - **The ask loop's VM session bypassed the harness.** The ask loop runs `CubelangSession.run`, not
    `run_program_proto`, so its VM runs were not charged to the turn. Fixed in `b77ce9d` (`install_session_door`).
  - **Ledger rows are content-addressed, so the same event in a later boot is the same row.** The guard's row names
    restart at `egress:1` each boot. The audit now counts the chain's links, one per event (`207b1b4`). Today's
    refused boot left two links and no new row: it repeated 2026-12-15's.
  - **0118's copy of the preset's flags is from 2026-12-10.** It lacks `CB_PREMISE_CHECK` and `CB_NAP_WARMUP`, and
    without the first the harness's boot check refuses to serve. `off_0140.py` adds both (`PRESET_NOW`). Other runners
    that import `talk_modes_0118.PRESET_ENV` still boot on the older flags.
  - **Plays through the board's path write to the board's real chat store** (0118's, 0130's, and my first two). The
    store is append-only, so nothing is lost, but the board's last-500 view now holds test turns. Each play now has
    its own store (`--chat-store`).
  - **The audit counted chat replies as "public knowledge".** A turn row carries its kind, and an answered chat turn
    is now "conversation".
  - **The served preset's Wikidata cache already holds set A's requests**, so a lookup-on run on it opens no socket.
    The run gives the source its own empty cache.
  - **A screened lookup is two rows:** the refused lookup, and the connection it would have opened. Both are counted.
- **Questions:**
  - Should the other runners' `PRESET_ENV` follow the served preset (one copy, read from cubby-stack's
    `BUILTIN_PRESETS`), or stay pinned per order?
  - Should the board's real chat store be cleaned of test turns? Moved aside, not deleted; that's Nick's store.
- **2026-12-23 (order 0151): which Cubby these numbers describe.** The off check and the client runs of 2026-12-16 booted 0118's copy with the two 2026-12-15 flags: the served seat and flags of that day. The firm run of 2026-12-23 booted the same, while the stack served `base450m_entity_0109` with `cubby450m_s0_entity`, so it describes the earlier seat.
