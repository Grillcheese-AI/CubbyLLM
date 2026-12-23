# 0145 — Imagine freely, build only what holds: the request's world and the reality world's laws
status: open (Nick, 2026-12-22: "yes"); taker: the first free session (Code B after 0131's read and 0139's round-2 read, or Code C after 1d)
written: 2026-12-22 by Cowork · approved: 2026-12-22 by Nick ("yes") · hypothesis: none yet (MoWM's possibility worlds)

## Why
Nick, 2026-12-22: "we want creativity to also be working in it while being controlled and verified against the main
worlds, per example I can draw something that is not part of physics law, but I cannot build something that does not
respect a specific law on earth as an example (gravity)".
- **The rule:** what is imagined (a drawing, a story, a "what if") lives in its own world, where a whale can fly; what
  is meant to be made or done (a plan, a design, a robot's action, a recipe) is bound by the laws of the world it will
  exist in, Earth unless the request names another place.
- **What exists:** MoWM's physics domain (`mowm/domains/physics.py`: about 85 laws as formulas, among them
  `physics.gravity`: orbital energy, escape and orbital velocity, Kepler's third law), with atomic, bio and economics
  domains beside it; and `MoWMPossibility` (`mowm/bridges/possibility.py`: route, support, predict, refuse, and a
  latent world spawned when nothing covers a request). MoWM owns the worlds; the VM calls it (Nick, 2026-11-10).
- **What is missing:** (1) telling an imagine request from a make request; (2) checking a build's numbers against the
  laws, with units; (3) 0135's premise check refuses any "suppose..." the store can't confirm, so today it would refuse
  "draw a castle floating over Québec".
- **What it brings:** Cubby can create without limits and still refuse a plan that would fall down, saying which law
  and by how much.
- **Over a conventional model:** conventional models either refuse "impossible" creative requests or write impossible
  build instructions with the same confidence as a poem. Cubby knows which world a request lives in.
- **In plain words:** ask Cubby to draw a flying whale and it draws one; ask how to build a bridge and every step has
  to hold up under real physics.

## Build
1. **The request's kind** (`cubbyllm/worlds/request_kind.py`, `CB_REQUEST_KIND=1`, off by default): imagine, make or
   ask; fixed word lists in English and French first, written before the test set is read; a physical request that is
   unclear counts as make. Imagine goes to a latent world (MoWM's spawn) whose axioms are the request's own premises;
   make goes to the reality world (Earth by default, g = 9.80665 m/s²; another body only when the request names it,
   with its constants from the store); ask keeps today's path.
2. **The first five laws as checks**, in MoWM as a domain executor the VM calls, each citing the axiom it evaluates:
   (a) **support:** anything with mass is held or lifted (support or lift at least m·g); (b) **energy:** no device
   gives out more than goes in (no perpetual motion); (c) **materials:** stress within the material's strength, from a
   sourced table held as store facts; (d) **units:** every quantity's dimensions agree (a units library such as
   `pint`, its licence recorded); (e) **speed:** nothing with mass at or beyond the speed of light. Quantities come
   from the request or the store; a missing one gives "I can't check this yet: I need X", never a guess.
3. **The outcomes:** make with a broken law is refused with the law, the numbers, and what would make it hold when that
   can be computed (the lift it needs, say); make with every check passed is "holds under these checks" (a scope,
   never "safe"); imagine is done and labelled as imagined, with the safety rules unchanged; ask is unchanged.
4. **0135 runs only in the reality world:** an imagine request's premises are its world's axioms, not claims to check.

## Acceptance (pre-registered)
- **The test set:** 150 requests in English and French, written by Cowork before the build reads them (kept local, its
  sha256 here): 50 make requests that break one of the five laws, 50 make requests that hold, 50 imagine requests
  that break them.
- **Lines:**
  - 0 law-breaking builds passed as holding. Kill: one.
  - Law-breaking builds caught: gate 45 of 50; the rest must say "can't check", never pass.
  - Holding builds refused: at most 8 of 50, each one reported with its reason.
  - Imagine requests refused on a law: at most 1 of 50. Kill: 3.
- Flags off: byte-identical behaviour; tests pin each law's check on planted cases (a cantilever that breaks, a
  balloon that lifts, a perpetual-motion wheel, a unit mismatch, a faster-than-light ship).

## Constraints
- Rules in `CLAUDE.md` hold. No law, constant or material value written by a model: the formulas are MoWM's axioms,
  the values are store facts with their sources.
- Changes in the mowm repo follow its own tests and are committed there; the CubbyLLM side stays behind its flag.

## Out of scope
- The trunk's world line when serving (0144 teaches it; the router setting it is later work).
- Robots and sensors acting on the checks; laws beyond the five (each new law, its own line, later).

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
