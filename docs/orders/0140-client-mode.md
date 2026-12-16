# 0140 — Client mode: every turn through the harness, nothing out of the building, and a log the firm can read
status: in progress (Code A, 2026-12-16: step 1, one door, first; bench 3 of 0084 runs at night)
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
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
