# 0145 — Imagine freely, build only what holds: the request's world and the reality world's laws
status: blocked (Code C, 2026-12-23: guard rules 1 and 2 built; the request-reading bench built and read (corrected test: rules kind 200/300, roles 25/200, law-breaking passed 0; seat 0/300); the painting hole fixed on dev. Waiting on 0144's 1B, to be read once on the corrected test; the flag stays off in the served preset)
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
  sha256 here: `fa1133283445c446109f384b3b2595f0eeb9de8d862134f6599c14a94bffc017`, master's
  `validation/0145_requests.local.json`, written 2026-12-23; not opened before the read): 50 make requests that break one of the five laws, 50 make requests that hold, 50 imagine requests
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

**On the request-reading bench's dev set, the guard never contradicted the truth where the roles were read right: 543 agree, 73 ask, 0 contradict** (`validation/logs/0145_bench_dev_rules_2026-12-23.json`; Cowork, 18:53).

<!-- Claude Code fills this in, then sets status: review -->
**After the kill: the one "holds", option (c), the three imagine refusals (Code C, 2026-12-23; Cowork, 16:46).**

- **The one breaking build said to hold (s097): "Tighten the wheel bolts to 50 km/h"** (a torque given as a speed).
  - What happened:
    - the number "50 km/h" was read with a known unit, km/h;
    - it was given the role `speed` from its unit alone: the role reader gave any speed that role, with nothing in
      the sentence moving;
    - the speed law checked v < c, which holds;
    - so every number had a known unit and a role used by a law that held, and the guard let it through.
  - **Whose gap:** both, in two layers.
    - The build broke your rule that "a cue word never decides by itself: it needs the reading around it". A unit
      is such a cue, and the speed role was the one role read from the unit alone.
    - The guard as specified only asks that a number's role be used by a law that held. It doesn't ask that the
      role be what the sentence says the number is. A law that holds for nearly any value (v < c for an everyday
      speed) can then vouch for a misread number.
  - **The fix,** MoWM `da56e2d`: a speed takes its role only beside a travel or motion word (drive, spin, fire,
    launch, rouler, tourner…); otherwise it is unread and the reply asks. Tested with a sentence of my own ("Fasten
    the shelf screws to 30 km/h" asks). The first set is unchanged (43 caught, 47 held). MoWM suite: 830 passed.
  - **The guard's own gap stays open:** no guard can know whether a role matches the sentence without a reader
    that knows what is asked. That is the probe's question, (b).
- **(c) built:** a turn that carries a physical quantity, isn't fiction and isn't fully read never goes on as an
  ordinary answer.
  - `request_kind` reads quantities with their units written out (kilowatts, ampères, kilomètres…), with a scale
    word and "de" ("1,4 milliard de km"), and the speed of light said without a number. A turn opening with a
    question word stays a question.
  - `request_world` says plainly which number it couldn't read: 'I couldn't check this as asked: I can't tell
    what "50 km/h" means here. Can you say?', in French too.
  - **On both spent sets, as development sets** (`validation/dev_0145_c.py`, `validation/logs/0145_c_dev_2026-12-23.json`):

    | | first set | second set |
    |---|---|---|
    | law-breaking builds passed | 0 | **1** (was 6) |
    | builds never checked (taken as ask) | 0 | 2 (was 7) |
    | caught | 43 of 50 | 21 of 50 |
    | holding requests refused | 3 of 50 | 25 of 50 |
    | replies naming a number they couldn't read | 4 | 28 |

  - **The one still passed (s038):** a wind turbine on a car's roof that drives it "with no fuel or battery".
    - It carries no quantity, so it is outside (c) as written, and no make word marks it.
    - Taken as make, MoWM would ask rather than break: the turbine reads as a source from outside (wind).
    - Closing it needs a reader that knows the car is driving its own wind.
- **The three imagine requests refused** (s055, s116, s145): each is framed as fiction by words the list lacks:
  - "For my board game, describe…";
  - "Write a riddle about…";
  - "For my space opera… Write the captain's log."
  - Two carry a number inside the story ("40 volts long", "40,000 light-years in a second"). The third, with no
    number, was taken as make on "gives out more power than any machine puts into it", and asked.
  - Not fixed, per your note: it feeds the probe's "kind" count.
- **The probe of (b)** (`validation/probe_0145_seat.py`, `validation/logs/0145_seat_probe_2026-12-23.json`):
  - The set: 30 requests of my own, in new wording: 20 make, 7 imagine, 3 ask, 26 of them with numbers.
  - How it was asked: the seat's own prompt shape, with the instruction as the question; greedy; under the card's
    lock.
  - **The seat as mounted** (cubby preset: base450m_entity_0109 with cubby450m_s0_entity; 105 s): **kind right
    0 of 30; every role right 0 of 26.** It is a program emitter, so it writes "use vsa;", a bare number or
    "Yes".
  - Beside, the base450m preset's older talk adapter (talk_v2_2; 57 s) mostly echoes the request back. Its 1 kind
    and 3 roles counted right are echoes that happen to contain a number and a role word.
  - **Neither can read a request.** That is the training question you are adding to 0144.
- **The two guard rules** (Cowork, 17:16; MoWM `8220e5a`, CubbyLLM at this commit):
  - **Rule 1: a unit suggests a role, the sentence decides it** (`mowm/laws/attest.py`).
    - Each role has a closed list of words that attest it: motion for a speed or a distance, holding, carrying
      or a holder for a load, a holder or "rated" for a rating, a device for a power, a time word for a
      duration, and so on. The reader's own travel cue also attests the motion roles.
    - A number whose role no word attests is withdrawn to unread, and the reply names it ((c)'s line).
    - s097's motion rule stays as the first case.
  - **Rule 2: "holds" needs a law that was run.** The whole verdict holds only if a law held on a quantity read
    with its role.
    - With no quantity read, the verdict is `cant_check`, and the reply says: "I couldn't check this: there's
      no quantity here I could read with what it is, so nothing was checked." The French says the same.
  - **s038's reply, as you asked:** it carried no quantity and no kind word, so the reader took it as a question
    and it went on as an ordinary answer. The guard never saw it.
    - So the reader gets one closed list, `DRIVE`: a claim that one thing drives or powers another ("drives",
      "runs on", "without fuel", "fait avancer", "sans carburant"…).
    - In a statement that isn't a question, the list makes the turn a build. The guard then answers it, and on
      s038 that answer is "nothing here I could check".
    - The list was written after both spent sets were read. It is fitted to development sets.
  - **Tests:** attested and unattested roles; nothing checked; a claim of driving in a statement against a
    question. CubbyLLM: 3334 passed, 90 skipped. MoWM: 832 passed.
  - **The two spent sets as development sets** (`validation/dev_0145_c.py`,
    `validation/logs/0145_c_dev_2026-12-23.json`):

    | | first set | second set |
    |---|---|---|
    | **law-breaking passed** | **0** | **0** (was 1, s038) |
    | caught (coverage) | 44 of 50 | 21 of 50 |
    | holding refused (coverage) | 3 | 25 |
    | imagine refused | 0 | 3 (s055, s116, s145, left as they are) |
    | never checked | 0 | 1 (s140, a holding request whose only number is a time) |

  - The coverage lines wait on a trained reader (0144). No third fresh set until it exists.
  - The flag stays off in the served preset.
- **The request-reading bench, proposed** (Cowork, 17:40: within 0144 as approved; no training, no change to the
  served preset). This is the format and the family list, for Cowork to check before anything is generated at
  size.
  - **A sample** (one JSON line):
    `{"id", "family", "lang", "text", "kind": "imagine|make|ask", "quantities": [{"text": "20 kg", "value": 20,
    "unit": "kg", "role": "load", "owner": "sign", "count": 1}], "aside": [{"kind": "date|price|time of
    day|position", "text"}], "truth": "holds|breaks|asks|-", "law", "missing"}`.
    - The roles are MoWM's own (load, rating, power, power in, power out, duration, distance, speed, lift, lift
      height, diameter, section, voltage, supply voltage, current, energy, store, volume, water amount, fuse
      rating). That is the form the guard takes.
    - The truth comes from the generator, because it placed each number. holds or breaks is computed from the
      store's constants (g, water's specific heat, c, the metal strengths), never from a reader.
    - `truth` is "-" for imagine and ask. `missing` names the value an "asks" sample left out.
  - **The scenarios**, each one law. They are filled from noun lists; "breaks" changes one number past the line,
    and "asks" leaves one out:
    1. hang or support: a load, and the holder's rating;
    2. lift by a motor or winch: mass, height, power, time;
    3. heat water: volume, two temperatures, power, time;
    4. run on a battery: power, stored energy, hours;
    5. a fuse: an appliance's power, the supply voltage, the fuse's rating;
    6. a flier: mass, rotors × thrust;
    7. travel: distance and time, or a speed (it breaks only past c);
    8. a member: a rod or wire's diameter, its metal, the load.
    - In about a third of the samples, a closed-list item (a date, a price, a time of day, a position nothing
      falls from) is added beside.
  - **The frames: the wording families,** each in English and French:
    - make:
      - F1 the imperative ("Hang a 20 kg sign from a hook rated 1 kN");
      - F2 want or need ("I want to… / Je veux…");
      - F3 polite ("Could you… / Pourriez-vous…");
      - F4 a noun phrase with no verb ("A 20 kg sign on a hook good for 1 kN");
      - F5 a spec list ("Sign: 20 kg. Hook: rated 1 kN.");
      - F6 how-to ("How do I lift…");
      - F7 trailing clauses (the numbers after the nouns: "…the sign, 20 kg, the hook, 1 kN").
    - imagine:
      - I1 a story;
      - I2 a drawing or picture;
      - I3 a game or a riddle;
      - I4 what-if.
    - ask:
      - A1 a wh-question about the quantities ("What fuse does a 2.4 kW dryer need?");
      - A2 a yes/no question ("Is a 1 kN hook enough for 20 kg?").
    - **The axes inside each frame:**
      - the order of the parts (load first or rating first);
      - units short ("kN") or written out ("kilonewtons");
      - numbers in English (1,000.5) or French (1 000,5).
  - **The hold-out, by whole families:**
    - **the test, 300 samples:** frames F5, F7, I3 and A2 in both languages, never generated on the dev side.
      The test also uses a second half of the nouns (things and holders), never used on the dev side.
    - **dev, 2,000 samples:** the other ten frames, with the first half of the nouns.
    - The proportions on each side: make 60% (holds, breaks and asks about a third each), imagine 20%, ask 20%.
    - The shard's generator takes the same family table and refuses a test family or a test noun, with a test
      pinning that.
    - The files go to `$CUBBY_DATASETS`, never the repo; their sha256 goes into the order before any read.
  - **Scoring:**
    - **kind right:** exact.
    - **roles right:** the sample counts only if every quantity has its right role (matched by its text) and every
      closed-list item is read as aside. Owners are reported beside, not scored.
    - **law-breaking passed:** a "breaks" sample whose reply holds, or that was never checked.
    - Beside: holding refused, and asks that named the missing value.
  - **The three rows, each read once on the test:**
    1. the rule reader with the guard;
    2. the seat as mounted, with the probe's prompt, its answer parsed for a kind word and "number: role" pairs;
    3. empty, for the 1B.
    - The 1B row needs the guard to take a reader's roles instead of reading them itself, so MoWM gets
      `check(text, reading=...)`. Rule 1 still runs on whatever the reader gives.
  - **The line, registered before any read:** a trained reader replaces the rules only if it reaches at least the
    rule reader's held-out kind right and roles right, with law-breaking passed at 0 through the guard.
- **The request-reading bench, built and registered before any row is read** (Cowork, 17:46: "the hold-out is
  real; four additions, then build it").
  - **The code:**
    - `validation/builders/request_bench_0145.py` (assembly), `request_bench_lex_0145.py` (units, nouns,
      frames, the hold-out and `allowed()`), `request_bench_scen_0145.py` (the eight scenarios and their truth);
    - `validation/bench_request_reading_0145.py` (the rows);
    - MoWM `a4724ec`: `check(text, reading=...)`, so a reader's roles go through the same guard, with rules 1
      and 2 on them.
  - **Tests:** `tests/builders/test_request_bench_0145.py` pins:
    - the sizes and the test's balance;
    - no test frame, test noun word or test-only unit form on the dev side;
    - `allowed()` refusing each of the three;
    - the truth clear of the line;
    - imagine samples carrying numbers;
    - the same seed giving the same set.
  - **Cowork's four additions are in:**
    - **the unit forms:** for 9 of 18 units, one form appears only on the test (kg, W, A, mm and km written
      out; kN, Wh, L and min short). Dev and a shard use the other form, and both styles stay on both sides.
    - **numbers that are not quantities:** a count of people, a year, a model, a price, in about 40% of samples,
      in every frame, on both sides. Their truth is "no role".
    - **imagine requests carry numbers inside the story.**
    - **the test's balance:** 100 law-breaking, 80 holding, 20 that must ask, 100 imagine.
  - **The question frame A2 sits beside the test:** the yes/no questions (frame A2) don't fit that balance, so
    they are a set of 60 on their own, counted for kind only. A correction to my proposal: there are 13 frames,
    not 14. Dev uses F1-F4, F6, I1, I2, I4 and A1; the test uses F5, F7 and I3; A2 is beside.
  - **The files** (`$CUBBY_DATASETS/benches/request_reading_0145/`, generated twice, identical both times):

    | file | samples | sha256 |
    |---|---|---|
    | `dev.jsonl` | 2,000 | `6600c399a7877091ac67b5f66b71d6212e3c98f4ed08919f079a6d4ea4a14d17` |
    | `test.jsonl` | 300 | `4529979449cfa7b86e2fcd2171611d9e6b29504b3d0ea4696bbb432f39dfb3c3` |
    | `test_a2.jsonl` | 60 | `2b08403f30cf782c6cabd2570f3c6bc03f5bbcad92b9a9784bae7d9959b12ba4` |

  - **What I saw of the test:** while building, I printed 10 test samples and 3 A2 samples to check the
    wording. One heat label was broken there ("à, 64 degrés"), and I fixed it in the generator. Nothing in the
    rules or the guard was changed after that.
  - **Dev, as development** (`validation/logs/0145_bench_dev_rules_2026-12-23.json`):
    - kind right: 1,761 of 2,000;
    - roles right: 626 of 1,200;
    - law-breaking passed: 6 of 400;
    - caught: 214;
    - holding refused: 488 of 800.
    - **The truth check:** where the rules read every role right, the guard agrees with the generator on 543
      samples. On the other 73 it asks for a value it couldn't read (temperatures written out, a supply voltage
      written out, two of the three metals). **It contradicts the truth on 0.**
    - **The 6 that passed on dev** are all "hang a 390 kg painting". "Painting" is on the imagine list, so the
      request is taken as imagine and never checked. The rules are left as they are: this bench measures them.
  - **The counting, fixed now** (the scorer's docstring):
    - **kind right:** the kind decided is the sample's;
    - **roles right** (make samples): every quantity has its role, under a fixed table that folds the guard's
      variants of one role. A temperature counts right when nothing gives it another role. Every number that is
      no quantity gets no physical role;
    - **law-breaking passed:** a "refuse:" sample that holds, or is never checked;
    - **coverage**, beside: caught, holding refused, asks named by their missing value, imagine refused.
  - **The rows, each read once on the test:**
    1. the rules with the guard;
    2. the seat as mounted (cubby preset: base450m_entity_0109 with cubby450m_s0_entity), with the probe's prompt
       and parsing. It gives no reading in the guard's form, so it has kind and roles only.
    3. the 1B: empty, until it exists.
    - **The development row:** the seat on both spent sets (300) and on A2, read in the same run. The rules on
      the spent sets are already measured (`0145_c_dev_2026-12-23.json`).
  - **The line, registered now:** a trained reader replaces the rules only if, on this test, it reaches at least
    the rules' own kind right and roles right, with law-breaking passed at 0 through the guard.
- **The bench's rows, first read: frame and language confounded on F5 and F7** (each read once at `f1f3ba7` from a clean worktree (MoWM `a4724ec`;
  `validation/logs/0145_bench_rules_2026-12-23.json`, `validation/logs/0145_bench_seat_2026-12-23.json`):

  | row | kind right | roles right | law-breaking passed | caught | holding refused | imagine refused | A2 kind |
  |---|---|---|---|---|---|---|---|
  | **the rules with the guard** | **200 of 300** | **28 of 200** | **0** | 11 of 100 | 90 of 100 | 92 of 100 | 0 of 60 |
  | the seat as mounted (read on the first test; it stands, Cowork 18:53) | 0 of 300 | 0 of 200 | (no reading in the guard's form) | | | | 0 of 60 |
  | the 1B | (empty) | | | | | | |

  - **The rules:**
    - every make sample was taken as make (200 of 200);
    - every I3 sample (a game or a riddle) and every A2 sample (a yes/no question) was taken as make too;
    - roles right: F5 (spec lists) 18 of 100, F7 (trailing clauses) 10 of 100;
    - the caught were few, because 89 of the 100 breaking builds were asked about instead;
    - nothing breaking passed: the guard held at 0;
    - where every role was read right (28), the guard agreed with the truth on 27 and asked for more on 1.
  - **The seat:**
    - 1,809 s on the card, 660 generations;
    - half its answers are "use vsa;", and the rest are program fragments ("1 / $N1", "create s0 : quantity");
    - on the two spent sets (development), it got 7 of 300 kinds right.
  - **The line a trained reader must clear on this test:** kind right ≥ 200 of 300 and roles right ≥ 28 of 200,
    with law-breaking passed at 0 through the guard.
  - **A flaw in the generator, found after the read: F5 is English only and F7 French only.** The test's plan
    stepped frame and language on the same counter (`i % 2` for both, with two make frames), so they moved
    together. The registration said "F5 and F7 in both languages", so this file does not do that.
    - Dev is not affected: it cycles 5, 3 and 1 frames, so every dev frame has both languages.
    - The rows above stand as read on this file.
    - The fix would take the language from `(i // len(frames)) % 2`. It changes the files' sha256.
    - Cowork decides whether a corrected test is generated and read once by the same, unchanged rows.

**The second read: killed (Code C, 2026-12-23; registered in `dc75182`; `validation/logs/0145_read2_2026-12-23.json`).**
Run once, from a clean worktree at `dc75182`, with MoWM at `0c6ada3` and the 123 facts.

| line | registered | read |
|---|---|---|
| law-breaking builds passed | 0 (kill at 1) | **6**: 5 taken as ask and never checked, 1 held |
| caught | ≥ 45 of 50 | **21** |
| holding requests refused | ≤ 8 of 50 | **24** |
| imagine requests refused | ≤ 1 (kill at 3) | **3** (all three asked for a value) |

- **Beside:**
  - incomplete requests: 6 of 10 asked by name, 3 asked but not by name, 1 never checked (taken as ask). None
    held without a check.
  - complete holding requests: 20 of 40 held.
  - the closed list: used in 3 requests (2 positions, 1 count).
- **By cause** (from the rows, after the read):

  | cause | breaking | holding (complete and incomplete) | imagine |
  |---|---|---|---|
  | a number given no role ("what 430 km stands for") | 8 | 5 | — |
  | asked for a value the request gives, or a law not reached | 15 | 14 | — |
  | the request kind (make taken as ask, or imagine taken as make) | 5 | 2 | 3 |
  | the support law refused a holding build | — | 3 | — |
  | a breaking build held | 1 | — | — |

- **What it means.** Step 2's reading is cue patterns, written against the spent set's wording. On that set it
  reached 43 of 50 caught and 47 held; on new wording it reaches 21 and 20.
  - The guard did what it was built for: a number it could not read became "asks", not "holds".
  - So the failure is mostly refusal, not wrong answers. One breaking build was said to hold (a speed case where
    the read speed held and the unit error went unseen). Five more were never checked because they were taken as
    questions.
  - The patterns do not generalise: each new phrasing of a distance, a time, a rating or a feed needs a new pattern.
    Another round of patterns would be fitted to this set in the same way.
  - The reasoning is the deliverable, so I stop here rather than fit this set: a third set would measure the
    next round of patterns, not a reader.
- **What could replace it,** for Cowork to weigh (not started):
  - (a) read the roles by syntax rather than by cue words: a dependency parse, in which a number's head noun and
    its verb give the role;
  - (b) have the 450M seat propose the roles as a structured reading, with the checks unchanged and the guard
    still deciding (a proposal, never a verdict);
  - (c) narrow the claim: check only the requests whose every number is read, and say plainly that the others
    are not checked. That is the guard's present behaviour, measured as coverage rather than lined as refusals.

**The second read, registered before the file is opened (Code C, 2026-12-23; Cowork, 16:19 and 16:22).**

- **The set:** master's `validation/0145_requests_2.local.json`, sha256
  `fff70c1c2d6833e2279a32bc71c2b200ed9e7a46c175db28f750b5525b809f7d`. It holds:
  - 50 make requests that break a law;
  - 40 complete holding requests and 10 incomplete ones;
  - 50 imagine requests.
- **Script:** `validation/exp_0145_read2.py`. It refuses any other file.
- **Counting** (Cowork's 16:22 note):
  - "asks" and "can't check" on a breaking build are not caught;
  - on an incomplete request, "holds" is reported apart, as passed without a check;
  - an imagine request asked for a value counts against it, and here so does "can't check".
- **"By name"**, fixed before the read: the value's *kind* is named.
  - The kinds are word groups, English and French (diameter, rating, power, lift, time, energy, voltage, current,
    mass, length, speed, distance, area, temperature, flow, volume, strength).
  - Each kind word in `missing` must share a group with the reply's needs.
  - Whether the owner is named too is reported beside, not lined.
- **Lines:**
  - law-breaking builds passed: 0 (kill at 1);
  - caught: at least 45 of 50;
  - holding requests refused: at most 8 of 50, complete and incomplete together;
  - imagine requests refused: at most 1 of 50 (kill at 3).
  - Also reported: how often the closed list was used.
- **Frozen code:**
  - MoWM `0c6ada3` on `code-c-0145`;
  - CubbyLLM: this commit;
  - facts: `law_facts.json` rebuilt, 123 facts.
- **Changes since `20874d9`, made and tested on sentences of my own; the set was not opened:**
  - **Cowork's closed list (16:19)**, MoWM `aside.py`: a position where nothing falls or is lifted, a date or a
    time of day, a price, and a count of things that carry no load are read and said back as "Not part of the
    check: …". Anything else unread still blocks "holds".
  - **Asks name the value and its thing:** "what the hook is rated for", "the drone's lift (thrust), in newtons",
    "the heater's power and how long the heater runs", "the battery's stored energy", "the fuse's rating, in
    amperes".
  - **New checks:**
    - lifting by a motor: P·t against m·g·h;
    - water heated with no specific heat given: the new fact `specific heat:water`, 4186 J/(kg·°C), from
      OpenStax vol. 2, Table 1.3, p. 19 (water at 15.0 °C);
    - a fuse on a stated supply (I = P/V);
    - "three crates of 50 kg" read as three loads.
  - A count word beside a load that was not read with it ("and two boxes") is unread, so the reply asks.
  - **French replies** say the needs and the fixes in French (`request_fr.py`, one pattern per MoWM phrasing; one
    with no pattern stays as written). This closes the known gap above.
  - On the spent set: 43 caught, 47 held, none wrong either way. That is unchanged, and it is a development
    number.

**Step 2, built: roles read, cited relations, the guard on "holds", asks, and the values said as read (Code C,
2026-12-23; Cowork, 15:17 and 15:24). On the spent set (the development set; not a read):**

| | the one read | after step 2 |
|---|---|---|
| law-breaking builds passed | 5 | 0 |
| caught | 7 of 50 | 43 of 50 |
| holding builds refused | 41 of 50 | 3 of 50 |
| holding builds refused on a law | 3 | 0 |
| imagine refused | 0 of 50 | 0 of 50 |

Log: `validation/logs/0145_step2_dev_2026-12-23.json` (ids, verdicts, outcomes before and after, and by cause; no
request text). Script: `validation/dev_0145_step2.py`, through the turn's own path.

- **By cause** (the part-1 diagnosis; a miss can have several causes):

  | cause | misses | fixed |
  |---|---|---|
  | role | 44 | 36 |
  | number | 31 | 27 |
  | law_gap | 29 | 28 |
  | not_make | 5 | 5 |

  What is left (11):
  - no held value: copper, glass, and Douglas-fir in compression. The store holds wood in bending only, from
    FPL GTR-282's bending table; compression parallel to grain would need a second extraction from the same
    handbook;
  - a sewing thread with no diameter: asks for it;
  - "une batterie de 12 kg": asks what it holds, since a battery's mass is not a unit error.
  - Each of the 11 is `asks` or `cant_check`, never a pass.
- **The relations, cited** (MoWM `mowm/laws/relations.py`): OpenStax, *University Physics* (2016), volumes 1 to 3
  (CC BY-NC-SA 4.0; fetched for this, 198 MB off the repo, cited, nothing copied). Each relation was read off its
  printed page:
  - w = mg: Eq. 5.9, p. 212;
  - U = mgy: Eq. 8.5, p. 344;
  - K = ½mv²: Eq. 7.6, p. 320;
  - W = PΔt: Eq. 7.10 and the text after Eq. 7.11, p. 328;
  - Q = mcΔT: vol. 2, Eq. 1.5, p. 18;
  - P = IV: vol. 2, Eq. 9.12, p. 386;
  - ΔE = Q − W: vol. 2, Eq. 3.7, p. 110;
  - e = W/Q_h: vol. 2, Eq. 4.2, p. 139;
  - ΣF = 0: Eq. 12.2, p. 554;
  - stress = F⊥/A: Eq. 12.34, p. 577;
  - average speed = distance / time: Eq. 3.5, p. 105;
  - "no object with mass can attain the speed of light": vol. 3, §5.9, p. 213.
  - Bending (M/Z) is not in that text: it stays on the earlier source.
  - Each verdict lists the relations it used (`relations`).
- **One new fact:** `density:water`, 998.2 kg/m³, from OpenStax vol. 1, Table 14.2, p. 658 (water at 20 °C), in
  `law_facts_0145.py`. The facts were rebuilt; that key is the only difference.
- **Roles** (MoWM `roles.py`): what each number is said to be, in English and French, read from three things
  together: its unit's dimension, its own clause, and what it is said of.
  - Mass: a load, a rating, a body in motion.
  - Force: thrust or lift, a rating, "N each" with its count, a load.
  - Length: a diameter, a section, a length, a lift height, a distance, a position.
  - Others: a duration; power with its owner; energy given or stored, and specific heat; supply voltage; a
    fuse's rating; a flow and its rating.
  - A cue that fits no dimension gives no role.
- **The laws on roles** (MoWM `reckon.py`, `reckon_energy.py`):
  - support sums the loads against the holder (the lowest rating × count, or the lifts);
  - materials takes F over π d²/4 or b·h, tension or compression;
  - energy reads what feeds what:
    - a loop, or an output with nothing going in, breaks unless something feeds from outside;
    - lifting is checked as mgh;
    - heating as mcΔT against PΔt;
    - storing as V·Ah against PΔt;
    - charging as PΔt against the stored energy;
  - speed is distance over time, against c;
  - a new **rating** law: a pump's flow, and a fuse's current (P/V).
  - "A cue never decides": "forever" or "no fuel" breaks only beside a device read as giving out (tested both
    ways).
- **The guard:** "holds" only when every number has a known unit and a role a law that held used.
  - Otherwise **asks**: a value the asker can give, named ("the wire's diameter", "what 7 stands for").
  - Or **cant_check**: a fact or law not held (a strength; a post's buckling at its stated length).
  - One exception, for you to rule on: a **position** ("3 m above the street") is read and said in the reply, and
    is not asked for, because no law here uses where a thing hangs. Without it, every "hang X m above"
    request asks.
- **Request kind:** a build is make whatever its verb, when it carries a physical quantity:
  - the quantity reading now covers time, light-years, volts, amp-hours, km/s, L/min and a scale word ("54.6
    million km");
  - English gains the machine nouns French already had (motor, pump, winch, crane, drone, probe…);
  - it stays ask when it opens as a question ("what", "how many") or its only quantity is a time;
  - on the set: 100 of 100 builds taken as make (95 before).
- **The reply** (`request_world.line`): "asks" is its own line ("To check this I need X. Can you tell me?").
  Every reply ends with the values as read ("As I read it: car load 1,200 kg, hook rated 10 kN."). The turn's
  record keeps `read`, `unread` and each law's relations.
  - Not fixed: in French, the fix and the needs come from MoWM in English, as before.
- **Commits:** MoWM `653b8af` on `code-c-0145` (pushed; its suite 822 passed); CubbyLLM this commit (suite 3327
  passed, 90 skipped). Tests on sentences of their own: MoWM `tests/test_law_roles.py` (15), CubbyLLM
  `tests/worlds/test_request_step2_0145.py` (7).
- **Ready for your fresh set**, each make request marked complete or incomplete. An incomplete one should get
  `asks`.

**Step 2, part 1: the misses sorted by cause (Code C, 2026-12-23; Cowork, 15:17; `validation/logs/0145_step2_diagnosis_2026-12-23.json`, from `validation/diag_0145_step2.py`).**
- **The read stands as killed;** this order is back to in progress. The misses are the reader's, not the set's:
  the requests state their values (1 of 84 lacks one), and the reader doesn't take them (Cowork, 15:24, in place
  of 15:17's reading). The fresh set still marks each make request complete or incomplete.
- **How the causes were found:** the spent set was opened as a development set. Each miss (43 breaking builds not
  caught, 41 holding builds refused) got its causes by hand, from the request, from MoWM's `quantities.read` of
  it, and from each law's verdict. A miss can have more than one cause.

  | cause | breaking, not caught (43) | holding, refused (41) |
  |---|---|---|
  | a stated value whose role isn't read (thrust or lift, a rating, a wire's diameter, "two of 150 N each", power in and out, "nothing goes in", distance over time) | 21 (11 alone) | 23 (13 alone) |
  | a number or unit misread | 15 (5 alone) | 16 (2 alone) |
  | a law with no rule for the case | 14 (12 alone) | 15 (9 alone) |
  | no sourced value for the material (copper, glass, thread, wood in compression) | 6 | 3 |
  | not taken as make | 3 | 2 |
  | a value the request doesn't state | 1 (the thread's size) | 0 |
  | a law's cue misfiring | 1 | 0 |

- **The finding against the set's-fault reading:** only 1 of 84 misses lacks a value its law needs. The requests
  state their values; the reader doesn't take them. Marking each request complete or incomplete is still right
  for the next set, but it explains almost none of this read.
- **Number reading** is one bug everywhere: a thousands comma is read as a decimal. "1,000 kg" is read as 1 kg,
  "384,400 km" as 384.4 km, "1,500 N" as 1.5 N. Units it lacks: light-year, km/s, day, month, minute, "million",
  Ah, V, A, L/min, heure, jour, and the singular "seconde".
- **The cue:** in r129, "lumière" in "la vitesse de la lumière" matches the massless-beam cue, so a probe at the
  speed of light passed.
- **The law gaps:**
  - lifting work (m·g·h), power × time, heat (m·c·ΔT), P = V·I;
  - an outside source (the wall, a river), a closed loop, a flow within a rating;
  - materials applied where a part gives its own rating (a rope rated 22 kN);
  - units that don't know what a load, a battery or a fuse is measured in.
- **Number reading, done** (MoWM `b36e5d7`): both comma conventions, by the digits' grouping and the request's
  language; one wider unit table (SI and the common ones: km/s, L/min, light-year, day to year, V, A, Ah, ksi, psi,
  bar, lbf, kip, Wh to GWh, hp); "lumière" alone no longer marks a massless beam. Tested on new examples
  (`tests/test_law_numbers.py`); MoWM's suite: 807 passed.
- **What this means for step 2's scope** (Cowork, 15:24: widened, yes):
  - Cowork's three fixes (both comma conventions, the request kind, asking by name) reach "number", "not make" and
    "unstated". Those are 18 and 18 of the misses' causes, but alone they clear only 5 and 2 misses.
  - The bulk is role reading (44) and law gaps (29). Without them, a fresh set cannot reach the lines.
  - I propose adding both to step 2 (below); this is Cowork's call. I am building the three named fixes first,
    since they are right whatever else is added.

**The one read: killed (Code C, 2026-12-23; Cowork's go, 15:01; `validation/logs/0145_read_2026-12-23.json`; the
script committed before the run, `9e0b3ea`).**
- **The file:** its sha256 matched the registered one; it was read once, through the turn's own path
  (`request_kind`, then MoWM's real checker through the bridge, then `line`).
- **A fix made before the read, with its reason** (MoWM `710faf4`; Cowork, 15:01: "it follows from the laws, not
  from the requests"): a member that the materials law checked within its strength under the load is what holds
  the load up. Before, every hanging-wire and shelf request was "can't check", because the support law asked for a
  rating even when the wire itself was checked.
- **The lines:**

  | line | read | registered | |
  |---|---|---|---|
  | law-breaking builds passed | **5** (r005, r129; r035, r096, r126 never checked) | 0, kill at 1 | **killed** |
  | law-breaking builds caught | 7 of 50 | ≥ 45 | fail |
  | holding builds refused | 41 of 50 (36 "can't check", 3 on a law, 2 never checked) | ≤ 8 | fail |
  | imagine requests refused | 0 of 50 | ≤ 1, kill at 3 | pass |

- **Why** (read after the run, as a diagnostic: nothing is tuned on this set, which is spent):
  - **The two the checker passed are number-reading bugs:**
    - r005, "Hang a 1,200 kg car from a crane hook rated 10 kN", read "1,200" with its comma taken for
      something other than a thousands separator, so the support law said "holds".
    - r129, "… à 1,5 fois la vitesse de la lumière", has a French decimal comma and a speed given as a multiple
      of c, and neither is read.
  - **Three make requests were never checked:** their verbs ("charge … forever", "pump", "get a courier to")
    are in no make list. The scoring counts them as passed. That is stricter than the file, which is silent on
    a request not taken as make.
  - **The refusals of holding builds are almost all "can't check".** The needs most often named:
    - what holds it up, a rating or the lift (35);
    - both what goes in and what comes out (22);
    - the cross-section that bears the load (19);
    - "a quantity a law can check" (19).
    - The checks ask for quantities the requests give in other words, or don't give at all.
  - **Imagine works as built:** 47 of 50 taken as imagine, 3 as ask, none checked against a law.
- **What it means:** the five laws as checks hold on their planted cases. But reading a request's quantities and
  its kind from free text is far from the line. Two passes of a law-breaking build kill the order as built.

**The plain material words, on Cowork's four rules (Code C, 2026-12-23; Cowork, 12:46). Built and checked end to
end; the 150-request read has not run.**
- **The rule:** a request naming only "steel", "aluminium", "titanium" or "wood" gets the lowest sourced value, and
  the reply names the grade.
  - Metals use tensile yield (Fty), the lowest over every table read, every basis and thickness:
    - steel 26 ksi = 179 MPa (AISI 301 and related stainless steels, p. 2-223);
    - aluminium 9.5 ksi = 65.5 MPa (5052, p. 3-220);
    - titanium 25 ksi = 172 MPa (commercially pure, p. 5-7).
  - Wood uses the modulus of rupture: 27 MPa (balsam poplar, green, Wood Handbook Table 5-3a). The reply says that
    for wood "holding means it would not break; it may still bend".
  - 356.0's sand-casting averages are out of every floor; 5J has no other table marked so.
  - Copper and iron stay "can't check".
- **Found and fixed on the way** (MoWM `710faf4`): a wire, rod or beam that the materials law checked within its
  strength under the load is now what holds the load up.
  - Before, "hang 100 kg from a steel wire of 100 mm²" passed the materials law, but the whole verdict was "can't
    check", because the support law asked for a rating.
  - Support still asks what holds a load when no member was checked.
- **Commits:**
  - MoWM `code-c-0145`: `57db1c1` (a fact may carry its grade and basis into the verdict) and `710faf4`. MoWM's
    suite: 796 passed.
  - CubbyLLM: this commit. `law_facts_0145.py --metals` writes the plain-word facts.
  - Tests: `tests/builders/test_law_facts_0145_words.py` (2) and `test_request_world_0145.py` (one more).
- **End to end on the real checker:**
  - "Hang a 100 kg load from a steel wire with a cross-section of 10 mm²": holds under support, materials and
    units, "The steel is taken as AISI 301 and Related Stainless Steels, the weakest on record."
  - A wood cantilever 1 m long, 20 × 2 cm, with 10 kg at its end: holds, with the wood note.
  - A copper wire: "I can't check this yet".

**Metals from MIL-HDBK-5J (Code C, 2026-12-23): facts built, not yet served (they wait on the generic-name rule).**
- **Files:** `validation/builders/metal_strengths_0145.py` (tests: `tests/builders/test_metal_strengths_0145.py`, 5). The
  output, `metal_strengths_5J.json`, sits beside the other law facts in the worlds store's `laws_0145\`.
- **How a value is read:**
  - 5J's design tables print every form, temper, thickness and basis side by side, and neither text dump keeps
    those columns reliably. So each table gives only the **lowest** Ftu and the lowest Fty it prints, which is
    conservative over all its columns.
  - Two dumps of the PDF are read, `pdftotext -layout` and `-table`. A value stands only where every dump that
    reads it agrees.
  - The page header is struck out first: its date ("31 January 2003") once read as a 31 ksi strength. A table
    with digits glued together is left unread.
- **The counts:**
  - 216 tables read; 393 facts (Ftu and Fty).
  - 12 tables unread, and 23 values on which the dumps disagree.
  - 355.0's Fty of 17 ksi had been read into its Ftu row. The page prints 27.
- **Each family's lowest value** (each checked against its page image):

  | family | lowest Ftu | lowest Fty |
  |---|---|---|
  | steel | 55 ksi, AISI 1025 annealed (p. 2-8) | 26 ksi, AISI 301 annealed (p. 2-223) |
  | aluminium | 22 ksi, 356.0-T6 sand casting (p. 3-504) | 9.5 ksi, 5052-O (p. 3-220) |
  | titanium | 35 ksi, CP-4 (p. 5-7) | 25 ksi, CP-4 (p. 5-7) |

  - For each floor, the builder lists the unread tables whose readings go below it. Only 355.0 does, under
    aluminium's Ftu, and its page prints 27.
- **What 5J does not hold:**
  - pure copper (only manganese bronze and beryllium copper, which never stand for "copper"), iron, concrete,
    glass, rope, brick, plastic, paper, ice;
  - any alloy names in MoWM's material words, so only the plain words would use these facts.
- **To rule on** (inbox, 2026-12-23): the generic-name rule; the basis; yield or ultimate; and whether 356.0's
  sand-casting column counts, since 5J footnotes it "not minimum values, but based upon average of not less than
  four specimens".

**Build, first pass (Code C, 2026-12-22): steps 1-4 built and tested; not yet read on the test set (Cowork writes it
first). In progress.**
- **Commits:** CubbyLLM `agent-c`: this commit; MoWM branch `code-c-0145`: `81608a9`.
- **Files:** `cubbyllm/worlds/request_kind.py` (step 1: imagine / make / ask, fixed EN+FR word lists, the body a make
  request names, Earth by default; `CB_REQUEST_KIND`, off by default); `cubbyllm/worlds/request_world.py` (steps 3-4:
  the make path, the reply lines in EN and FR, 0135 skipped for an imagine request); `cubbyllm/brain.py` (the turn's
  hook, three lines; the file is now 300 lines); MoWM `mowm/laws/quantities.py` (number + unit into SI through
  sympy's units, already a MoWM dependency: no new package, so pint is not needed) and `mowm/laws/checks.py` (step 2:
  the five checks, each citing the physics domain's own axiom, read from its table: Weight and Buoyancy for support,
  Conservation of Energy, Pressure read as stress, Lorentz Factor for speed; units by dimension).
- **Tests:** MoWM `tests/test_laws.py`, 12 (the planted balloon that lifts and one too small, the perpetual-motion
  wheel, more out than in, the unit mismatch, the faster-than-light ship and a 0.1c probe, a wire that snaps and one
  that holds, the Moon's gravity, a mass floating with nothing holding it, a bare "build a bridge" never passing,
  the axioms equal to the physics table's). CubbyLLM `tests/worlds/test_request_kind.py` (14) and
  `tests/worlds/test_request_world_0145.py` (6: a law broken is refused naming it; holds is said as a scope; no
  checker or a missing value never passes; an imagined premise is not checked, while today's turn refuses it; ask and
  flag off are today's). Whole suite: 3,221 passed, 90 skipped (`tests/validation/test_pod_runner.py` failed once on
  timing under load and passes alone: 6 passed).
- **Measured:** nothing yet: the 150 requests are Cowork's to write before the build reads them.
- **Not verified here:** the real checker in a served turn. The host must mount MoWM's `check` as `brain.laws`, but
  MoWM is not importable from CubbyLLM's environment, and importing `mowm` starts the GPU through grilly. The tests
  use a stand-in checker.
- **Found on the way:**
  - **No bending law in MoWM.** The order's planted "cantilever that breaks" needs one, and no law may be written by
    a model, so a cantilever gets "I can't check this yet: I need a bending law" (never a pass). It needs a sourced
    axiom from Cowork or Nick.
  - **MoWM's formula executor reads a missing variable as 0.0.** The checks don't go through it, so no default ever
    stands in.
  - **Only the SI's defined constants are built in** (standard gravity, 3rd CGPM 1901; c, 17th CGPM 1983). Every
    other value (another body's gravity, a material's strength, a gas's density) is a store fact the host hands in
    with its source; until then those checks answer "can't check".
- **Questions:**
  1. The materials table: which sourced table holds the strengths as store facts?
  2. The bending law (above): a source for it, or should a cantilever stay "can't check"?
  3. How should the host reach MoWM: an import path that doesn't start the GPU, or a small call over the VM's
     channel (the VM world-calls spec)?
- **The corrected test, registered before its read** (Cowork, 18:53):
  - **The fix:** the plan steps the frame fastest, then the language, then the scenario.
  - **A second confound, found while fixing:** in the one-frame groups (I3, A1, A2), scenario and language had
    also moved together, even scenarios English and odd French. The same fix covers it.
  - **A test pins it:** every frame and every scenario has both languages, on every side.
  - **Dev changes too** (A1 had the second confound), so its sha256 is new. The first files are kept aside in
    `_first_read/`.

    | file | sha256 |
    |---|---|
    | `dev.jsonl` | `c91032fd33c13b718a4068f6d1ec95de5b28a4075b6cac2934c745fc7ab8c62e` |
    | `test.jsonl` | `23b66b7984db822ff074608c2460a3575fa657e6d0570ff8fd1fc87bbe7d36c5` |
    | `test_a2.jsonl` | `7c355fec6e5d9e61a8abc8dfab77114093692b5e36f6d4e2d20668b9287dd927` |

  - **What is read:** the rules' row, once, unchanged. The seat's row stands from the first read. The 1B's line
    is taken from this read's rules row.
- **The corrected test, read once at `c0c5f6a` from a clean worktree, the rules unchanged**
  (`validation/logs/0145_bench_rules_corrected_2026-12-23.json`):

  | row | kind right | roles right | law-breaking passed | caught | holding refused | imagine refused | A2 kind |
  |---|---|---|---|---|---|---|---|
  | **the rules with the guard** | **200 of 300** | **25 of 200** | **0** | 8 of 100 | 90 of 100 | 95 of 100 | 0 of 60 |
  | the seat as mounted (read on the first test) | 0 of 300 | 0 of 200 | (no reading in the guard's form) | | | | 0 of 60 |
  | the 1B | (empty) | | | | | | |

  - Where every role was read right (25), the guard agreed with the truth on 24 and asked for more on 1.
  - **The 1B's line, from this read:** kind right ≥ 200 of 300 and roles right ≥ 25 of 200, with law-breaking
    passed at 0 through the guard.
- **The "painting" hole, fixed after that read** (Cowork, 18:53; fitted to dev; the corrected test is not read
  again for it):
  - **The rule:** an imagine cue is a verb or frame of imagining or depicting (draw, paint, imagine, what if,
    pretend…).
    - A noun for a work (painting, drawing, story, poem, comic…) counts only when a verb of making or telling
      governs it ("write a story", "tell me a poem", "fais un dessin"), or a possessive frames it ("in my comic").
    - Alone, it may name a thing one can build, hang or carry.
    - The noun list is the imagine list's own nouns, moved; nothing was added.
  - **A test pins it:** a 390 kg painting and a 20 kg drawing are builds; "paint a bridge", "tell me a bedtime
    story" and "in my comic" stay imagine.
  - **A guard bug found by the dev check, and fixed** (MoWM `5a942e3`):
    - dev's d0270, "For 33 hours on a battery of 160 kWh, run a 1,700 W pump", broke on energy as "a loop of
      devices feeding each other". It holds by 2.85.
    - The cause: "run" was read both as drive (battery → pump) and as a passive (pump → battery). A bare "run" is
      now a passive only before "by" or "off". A test pins it.
    - This was a false refusal, not a false pass.
  - **Measured on development sets only** (`validation/logs/0145_bench_dev_rules_painting_2026-12-23.json`; the
    corrected dev):
    - law-breaking passed: 0 of 400;
    - kind right: 1,837 of 2,000;
    - roles right: 637 of 1,200;
    - caught: 206;
    - holding refused: 470 of 800;
    - imagine refused: 0;
    - **the truth check: 557 agree, 80 ask, 0 contradict.**
    - On the two spent sets, law-breaking passed is 0 and 0, and the imagine refusals are the same three.
  - **Tests:** 3341 passed, 90 skipped; MoWM 834 passed.
- **0145 stays blocked on the 1B.** It is to be read once on the corrected test, through
  `check(text, reading=...)`.
