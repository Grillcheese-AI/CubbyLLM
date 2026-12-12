# 0133 — The Lab: a live test bench for Cubby (chat, settings, models, trace, body, senses)
status: step 1 done (Cowork, 2026-12-11; built in React on Nick's "use react seems like the best fit", added to cubby-stack and cubby-auth on "add the lab to the cubby-stack and auth", merged on "that lab board is perfect, yes merge"); steps 2 and 3 open: each sense or learning panel by the taker of the order it shows
written: 2026-12-10 by Cowork · approved: 2026-12-10 by Nick · hypothesis: none (a tool)

## Why
The board (order 0027, `dashboard/board/`) shows Cubby to its users: chat, the journey of an answer, mood, the
knowledge store, plugins. Testing Cubby live takes more than that, and today it is spread out:
- the server's flags and models are set at boot (`cubby_serve/cli.py`: `--cubby450m`, `--emitter-adapter`,
  `--talk-adapter` ...);
- a turn's events are on `/loop/stream`, its chain on `/audit/<id>`, the tools in the harness's ledger;
- the hormones are on `/board/mood`;
- each sense has its own command.

The Lab puts them on one page, for the owner, with knobs.
- **What it brings:** one place to talk to Cubby and watch everything it does with a turn: the route, the program,
  the VM's certificate or refusal, the tools and their budgets, the hormones moving, and the senses firing.
  Temperature and the modes can be changed per test, and models swapped without a restart.
- **Over a conventional model:** an LLM playground shows tokens in and tokens out. The Lab shows a mind's working
  parts, and every answer's proof.
- **In plain words:** a cockpit for Cubby, where you can try anything and see exactly what happens inside.

## Build
**Step 1 (Cowork):** `--lab` / `CB_LAB=1`, off by default; `/lab` for the owner only (the audit identity), never
through the public front door.
1. **Files:**
   - `dashboard/lab/` (the page: its HTML, JS and CSS, in the board's style and logos);
   - `cubby_serve/lab.py` (its routes);
   - one line each in `get.py` and `post.py` to hand `/lab` paths over.
2. **Chat:** a turn goes through the board's own path (`_board_turn`: sense, route, ask loop or chat) with the
   Lab's settings for that turn only. The reply comes with the whole audit record.
3. **Settings, for the Lab's turns only** (never the served preset, never another user's turn):
   - temperature, top-k, and the new-token caps per seat;
   - talk mode (0118);
   - think mode (0120) and monologue (0132), when present;
   - the stress budget's scale (0130);
   - a short list of flags that are safe to change at runtime, each named.
4. **Models:**
   - **The list:** a scan of `$CUBBY_MODELS` for base exports (`config.json` and `model.safetensors`) and
     adapters (`<kind>_lora.safetensors`, with their `.json`), each with its size and metadata.
   - **Swapping an adapter** (programs or talk) is hot. The trunk keeps adapters as host tensors and copies the
     delta in, so it takes seconds.
   - **Swapping the base** reloads the trunk. The page asks first, and the server refuses while a turn runs.
   - **A/B:** the same message sent to two model settings, one after the other, side by side with both traces.
5. **The trace,** live: the turn's events from the loop's ring (question, plan, walk, hops, facts, VM, answer,
   paraphrase) on a timeline with times; the harness's ledger rows (each tool, its effect, the budget used); the
   refusal code and the form key (0126).
6. **The body:**
   - the hormones over time, as curves: dopamine, serotonin, noradrenaline, oxytocin and cortisol, plus adrenaline,
     CRH and ACTH with 0130;
   - the Lövheim cube;
   - the eight Plutchik scales from -10 to +10;
   - 0127's outcome frames and 0130's stress load, when present.
7. **State:** which models are loaded on which seat, the flags in effect, the card's lock (0132), and the uptime.

**Step 2, the senses** (each panel by its order's taker; the Lab gives each a slot):
- **the eye:** drop a video and watch it (0096). It shows the frames' change, the spike raster and the cuts
  (0110), with 0125's encoder and 0129's decoder when on.
- **the ear:** drop audio to get the transcript (0098), and the hearing cortex's rasters per cell type (0131). A
  "pangram test" button runs 0131's read on the stored readings.
- **the text SNN:** the typed message's spikes (0097).

**Step 3, learning:** the naps and the inner-dialogue log (0132), the danger map (0130), the gap keys (0126), and
the striatum's expectations.

## Acceptance (pre-registered; pinned by tests)
- **Off:** without `--lab`, `/lab` answers 404 and the server is byte-identical.
- **Owner only:** `/lab` refuses anyone but the audit identity, and is not served through the front door.
- **Settings stay in the Lab:** a Lab turn at temperature 0.9 and a board turn sent at the same time get their own
  settings each; the board's turn is identical to a run with the Lab off.
- **Model swap:** switching the talk adapter to another and back gives byte-identical greedy replies on 20 fixed
  turns. A base swap is refused while a turn runs.
- **The trace is complete:** a turn's timeline holds every event `/loop/events` has for its id.
- **Cost:** the Lab adds at most 20 ms (p95) to a turn, against `/turn` with the Lab off.

## Constraints
- Rules in `CLAUDE.md` hold. No local paths shown to anyone but the owner; the page's text has none (models are
  named by their folder under `$CUBBY_MODELS`).
- The Lab changes nothing served. Turning a flag on where Cubby is served stays Nick's call.
- The card is shared: a base swap or an A/B run takes the card's lock.

## Out of scope
- Users other than the owner, a mobile layout beyond what the board's CSS gives, and editing training data.

## Report
### Step 1 (Cowork, 2026-12-11)
- **Commits:** on `cowork/0133` (not pushed). cubby-stack's part is `7a33d6a` on its own branch,
  `cowork/0133-lab`, made from `cowork/tenants` in a worktree, so the uncommitted work in its checkout is left alone:
  - `python cubby.py start brain --lab` for one start, or `"lab": true` under `brain` in `stack.json`, gives the
    brain `CB_LAB=1`;
  - its card links to `/lab`, and says when the page is not built;
  - the board client's operator role (the owner) gets `lab:use`, added to an older `policy.json` on the next `up`;
  - its smoke test: 44 checks held, two of them new.
- **Files:**
  - `cubby_serve/lab.py`: the routes. `GET /lab` and `/lab/assets/...` (the page), `/lab/api/state`, `/models`,
    `/body`, `/live?since=N`; `POST /lab/api/turn`, `/swap`, `/ab`. One Lab turn at a time.
  - `cubbyllm/emit/overrides.py`: the turn's settings in a context variable (`scope`, `current`, `clean`, with
    limits: temperature 0 to 2, top-k 1 to 1000, new tokens 1 to 4096).
  - `cubbyllm/emit/seats_450m.py`: four lines in `Cubby450mTrunk.generate` read them. Nothing set, nothing changes;
    a cap never raises a seat's own.
  - `cubbyllm/emit/seat_swap.py`: `find_trunks`, `describe`, `swap_role` (under the trunk's lock, the same layout and
    base checks as a plugin's role, the old folder back when a check refuses), `scan_models`.
  - `cubby_serve/get.py`, `post.py`: the hand-over, a few lines each, before any other route.
  - `cubby_serve/auth_gate.py`: `/lab` guarded, with `lab:use`.
  - `dashboard/lab/`: the page, React 18.3.1 + Vite 5.4.21 + TypeScript 5.6.3 (CubbyConsul's versions), the board's
    tokens imported from `dashboard/brand/`. No other dependency. `dist/` and `node_modules/` are ignored: build
    with `npm ci && npm run build` in `dashboard/lab`.
  - `tests/serve/test_lab_0133.py` (17 tests) and `dashboard/lab/src/util.test.ts` (12).
- **The page:**
  - **Live:** the chat (each reply with its verdict, time, talk mode and settings; an A/B switch sends one message
    to two settings, B optionally on another adapter, side by side). Then the settings, per seat; the trace (the
    record's facts, where the time went when `CB_STAGE_TIMES=1`, every event on a timeline you can open, the whole
    record); and the body (the five hormones over the last 30 minutes, the Lövheim cube, the eight Plutchik scales).
  - **Models:** each trunk's seats, each with the adapters of its kind to swap in, and the models' folder.
  - **State:** seats and flags.
  - **Senses** and **Learning:** a slot per later panel, naming its order.
- **Tests:** 17 passed (`test_lab_0133.py`); `tests/serve` with the package and guard tests, 168 passed;
  `dashboard/lab`, 12 passed, and the build typechecks. `tests/serve/test_harness_math_0119.py` does not collect
  (`No module named 'tests.serve'`), on master too.
- **Measured, against each acceptance line:**
  - *Off:* without `CB_LAB=1`, `/lab`, `/lab/api/state` and `POST /lab/api/turn` answer exactly as an unknown path
    (test). The generate hook leaves every argument as given outside a Lab turn (test).
  - *Owner only:* every `/lab/api` route answers 403 to anyone but the audit audience (test). **Changed from the
    order:** the page itself (`/lab` and its script and styles, no data) is served to anyone while the Lab is on,
    because a browser fetches a page's script without the token. Behind cubby-auth all of `/lab` needs a sign-in
    with `lab:use`.
  - *Settings stay in the Lab:* a Lab turn at 0.9 and a turn on another thread at the same moment: 0.9 and nothing
    (test). Over a running server, a Lab turn's record saw its settings, and they were gone after it (test).
  - *Model swap:* a talk adapter swapped and back restores the seat and the trunk's name; an adapter with another
    layout or base is refused and changes nothing (tests, on a trunk whose base is not loaded). **Not measured:**
    the 20 greedy turns, byte for byte, before and after (needs the card).
  - *The trace is complete:* a Lab turn returns the events of its own thread and their children. Another thread's
    event, emitted during the turn, stays out (test). **Not measured** against `/loop/events` on a live server.
  - *Cost:* **not measured** (needs a served Cubby).
- **Rendered:** the built page, run against stubbed routes in Chromium at 1440 and 420 px wide. No horizontal
  scroll, no console error but the stub's own 404 on `/auth/me`. Seen: a turn, its trace, an A/B pair with a swap,
  and the Models tab.
- **Not built in step 1:**
  - the base swap (still a restart with another preset), so nothing yet refuses it while a turn runs;
  - the card's lock (0132 has not landed);
  - think mode, monologue and the stress budget's scale (0120, 0132, 0130 not landed);
  - the list of runtime-safe flags (the State tab shows the flags read-only);
  - the harness's ledger rows (the board's path has none; the whole record is shown).
- **Not verified here:** a served Cubby with the 450M on the card. The card is shared with Code A and B, so I did
  not load it.
- **Found on the way:**
  - In current Chromium, `scrollIntoView` returns a promise. An effect written `() => el.scrollIntoView()` handed
    React a promise as its cleanup and blanked the page on the second turn. Fixed with a block body. The board's
    plain JS has no effects, so it is not affected.
  - A Lab turn is not kept in the board's chat. The order said "the board's own path": it runs `_board_rec`
    (sense, route, ask loop or chat) in the talk mode, but not the store, so an experiment at another temperature
    does not join the conversation on the board.
- **Questions:**
  - A Lab turn goes through the ask loop like a board turn, so it lands in the loop's history. Should the Lab's
    turns be marked there, or kept out, so a run at temperature 1.5 never feeds learning?
