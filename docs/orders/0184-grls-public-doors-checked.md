# 0184 — GRL's public doors, checked: the website, GRL Ops, and cubby-auth with CubbyConsul
status: approved (Cowork, 2026-12-30 16:15, on Nick's word); taker: the first free session (Code C after 0181); next: item 0, the inventory, before any check
written: 2026-12-30 by Cowork · follows: none · hypothesis: none (an audit)

## Why
GRL now has Anthropic's Cyber Verification Program at its Defense Access tier (Nick, 2026-12-30: "we just got cvp
defense access"). That tier covers security operations, incident response, detection, and vulnerability triage and
validation for our own systems. It does not cover penetration testing or exploit development.
- **What faces the internet today, or soon:**
  - grillcheeseai.com, the Next.js site (`grl-website`), on Nick's server;
  - ops.grillcheeseai.com, GRL Ops (`grl-ops`): the password-protected dashboard with the mailboxes, the approval
    queue and an API that Claude calls;
  - cubby-auth (`cubby-auth`, Rust), the front door that CubbyConsul (`CubbyConsul`, Python) will sit behind.
- **The risk:** a hole in GRL Ops opens GRL's mail and its approval queue. A hole in cubby-auth would one day open a
  client's sessions. Neither has had a security review.
- **What it brings:** GRL's own doors get the same standard as Cubby's answers: each claim checked against evidence,
  each finding with its proof, nothing guessed.
- **In plain words:** before strangers knock, we check every lock ourselves.

Nick's word, 2026-12-30, to Cowork: "yes write it", for this review.

## Build (the taker)
0. **The inventory first, with no change anywhere.** For each of the four repos and the server: every route,
   port and path reachable from the internet, and what guards it, read from the configs and the code (the Next
   config, `ops.py`'s routes, cubby-auth's router, the server's web and service configs). Names only: a secret is
   named by where it lives, never by its value.
1. **The checks:**
   a. **Dependencies:** `npm audit` (`grl-website`, `grl-ops`), `cargo audit` (`cubby-auth`) and `pip-audit`
      (`CubbyConsul`), each tool in its own env, never the shared venv. Each known vulnerability by severity, and
      whether our code reaches the vulnerable path.
   b. **Committed secrets:** a scan of the four repos' tracked files and their full git history. Report the path,
      the commit and the kind of secret, never the value. `.env` files, key files and `.grl-keys` are never opened.
   c. **The code on each internet-facing path:** sign-in and sessions (password hashing, cookie flags, expiry,
      lockout or rate limits, CSRF), GRL Ops' API key check, input handling (injection, path traversal, server-side
      fetches, uploads), error pages that leak, debug and admin routes, anything of the server's env that reaches the
      browser's bundle.
   d. **The server, read only,** in `/opt/gc-next`, `/opt/grl-ops` and the go-live flow alone: the SSH settings
      (password and root sign-in), which services run as root, the permissions on those two folders, listening
      ports (`ss -tln`, no sudo), and the certificates' expiry. If the session has no SSH access, write the commands
      and Cowork runs them.
   e. **From outside, GRL's two domains only, one request each:** TLS (protocols, chain, expiry), the security
      headers (CSP, HSTS, frame options), HTTP to HTTPS, and whether `/.git`, `/.env`, source maps or a directory
      listing is served. No fuzzing, no brute force, no crawl past the sitemap.
2. **The findings, in the Report:** each with its severity (critical, high, medium, low), its evidence (`file:line`,
   or the request and its status), whether it's reachable, the fix proposed, and who acts: a code fix (the taker),
   a server change or a key rotation (Nick).
3. **The fixes, after Cowork reads the findings:**
   - Code fixes go on a local branch per repo (`code-c/0184-<repo>`), each with a test that fails before it.
   - Nothing is pushed, deployed or changed on the server without Nick's yes.
   - A server change is written as a proposal with its exact commands, for Nick.

## Acceptance (pre-registered)
- **Complete:** every route in item 0's inventory is reviewed under 1c; every dependency list is audited; every
  repo's history is scanned. What couldn't be checked is listed, with why.
- **Each finding carries its evidence.** A finding without evidence is a question, and is listed as one.
- **Kill, any one:**
  - a secret's value printed, logged, written or quoted anywhere, the Report and the inbox included;
  - a request to any host that isn't GRL's;
  - anything changed on the server;
  - anything read or requested of Galerie du Jouet, `/opt/gc/cubby` or `/opt/gc/cubbyverse`;
  - an exploit written or run, or a test that could deny service;
  - anything pushed or deployed.

## Constraints
- **CVP Defense Access:** defensive work on GRL's own systems, internal use only. No penetration testing, no
  exploit development, no denial of service. The usage policy holds in full.
- **Secrets:** never printed or copied. The OpenRouter key, the mailbox passwords and the Resend key stay where they
  are, unopened. A key that needs rotating is named for Nick, who rotates it.
- **The server:** only `/opt/gc-next`, `/opt/grl-ops` and the go-live flow, read only. The allowed sudo stays
  `gc-go-live` and `systemctl restart grl-ops`, and neither is run here.
- **The machine:** CPU only, no card. Network for the audit databases and the outside checks only.
- No local drive path in any committed file.

## Out of scope
- AWS's permissions for 0161 and 0182 (a separate review, before their first launch).
- Cubby's own serving path and the Claude Code sessions' machines.
- Any third-party service, Galerie du Jouet included.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
