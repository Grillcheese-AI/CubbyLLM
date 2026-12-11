# 0133 — The Lab: a live test bench for Cubby (chat, settings, models, trace, body, senses)
status: in progress (Cowork, 2026-12-10, on Nick's "Lets create an internal interface so I can test cubby easily", then "we should also be able to swap models easily in it"); taker: Cowork for step 1 on `cowork/0133`; each later sense or learning panel by the taker of the order it shows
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
<!-- the taker fills this in, one block a step, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
