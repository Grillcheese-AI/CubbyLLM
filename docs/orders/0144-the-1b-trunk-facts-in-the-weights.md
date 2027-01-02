# 0144 — The 1B trunk on a rented card: the main facts in the weights, creativity kept, every document's world
status: open (Nick, 2026-12-22: "yes"; 2026-12-24: the quota is open, no bake-off, $800 on-demand only, both skill shards in; the AWS launch stays Nick's); taker: Code A
written: 2026-12-22 by Cowork · approved: 2026-12-22 by Nick ("yes") · hypothesis: 0109's line (H-E1)

## Why
Nick, 2026-12-22: the AWS Activate credits ($1,000) go on a g7e instance (one RTX PRO 6000, 96 GB) at "just about $3"
an hour once his GPU quota is unlocked, "to finally train the optimal 1B cubby trunk"; "I want the main facts and
entities to reside in the model so it at least has a base"; and "we want creativity to also be working in it while
being controlled and verified against the main worlds" (I can draw what breaks physics, I cannot build what breaks
gravity on Earth: that half is 0145).
- **This changes one rule of 0109.** Its entity lines were "not facts to memorize". Now the main entities' key facts
  are meant to be in the weights, as a base. The store still decides what is said: a fact the trunk recalls is spoken
  only when the VM finds it in the store, so a stale or wrong memory never reaches a user.
- **What the research says about putting facts in weights** (Allen-Zhu and Li, *Physics of Language Models*, Part 3.1,
  arXiv:2309.14316, and Part 3.3, arXiv:2404.05405; check both figures against the papers before quoting them in the
  Report): about 2 bits of knowledge per parameter, reached only when each fact is seen many times (on the order of a
  hundred); and a fact seen in one wording is stored but not retrievable in another, so each fact needs several
  wordings. A 1B trunk holds the main entities' facts, not all of Wikidata.
  - **Corrected on 2026-12-24, checked against the paper:** 2 bits a parameter is reached at 1,000 exposures.
    At 100 exposures an undertrained GPT-2 falls to about 1 bit a parameter, and architectures with a gated MLP
    (LLaMA, Mistral) sit 1.3 times lower still. Base-v2's feed-forward is a gated one (SwiGLU). So "about 100
    exposures" is not enough to assume: the small session measures it (the outside review, below).
- **What it brings:** the trunk recognizes the main entities and proposes the right fact more often, so fewer turns end
  in "I don't know" for the basics, and answers come faster.
- **Over a conventional model:** conventional models also hold facts in their weights, but nothing checks them before
  they are said, and fiction blurs into fact. Cubby's weights give the base, its store gives the last word, and every
  document it learned from carries the world it belongs to.
- **In plain words:** Cubby learns the basics by heart, like a person, and still checks its notes before answering;
  and it knows a novel from the news.

## Build (Code A)
0. **Before any rented hour:**
   - **The backbone is 0143's read.** If 0143's six small runs are still waiting when the quota opens, they may run on
     the g7e first (a few hours, Nick's go). The 1B shape is written here only after 0143 is read.
     *(Replaced on 2026-12-24: no bake-off. See "Decisions of 2026-12-24" below.)*
   - **Nothing is launched on AWS without Nick's go in the inbox, and the ceiling is his** (proposed: $800 of the
     $1,000, the rest for the hour's test, the reads and storage). Confirm the g7e's price and region on AWS's own
     page before the run and write them here.
1. **The shape:** about 1.0B parameters, counting a tied 128k head once if 0143 keeps the tie; the base's 128k BPE
   tokenizer unchanged; S = 1024 (or 0143's anchor window). d, L, heads and kv heads from 0143's winner, written here
   before step 4. Report the total and non-embedding counts.
2. **The core facts shard** (`facts`; `validation/builders/core_facts_0144.py`, numpy, from 0055's hot store, the
   2025-12-29 Wikidata dump that 0109's entity lines used; Wikidata is CC0):
   - **The main entities:** ranked by the number of Wikipedias with an article on them (sitelinks); K is set by the
     budget in step 4b and written here before the run; the count is reported.
   - **The facts:** each entity's truthy statements on a fixed property list per kind (person, place, organization,
     work, event, taxon, other), at most 8 an entity. Code A proposes the list in the inbox; Cowork approves it before
     the build. A dated value keeps its date; the trunk's knowledge date is the dump's, and the Report says so.
   - **The wordings:** at least 6 frames per property per language (English and French). Frames may be written by a
     model (Nick's rule of 2026-11-10: templates may be, facts never are); every value comes from Wikidata only.
     Two frames of each property never enter training: they are the "new wording" test.
   - **Exposures:** each kept fact about 100 times over the run, across its wordings, shuffled across entities.
   - **Held out:** 5% of the main entities' facts never shown (the "unknown" test), chosen by a seeded hash before the
     build; plus the two held-out frames for every shown fact.
   - **Filters:** 0142's (the WorldReasoner canary, third-party model names, the licence allowlist).
   - FactSense's English and French sentences for the same statements stay in `unified`, as natural wording.
   - **The small session's development facts** (Code A, proposed 2026-12-25; **approved (Cowork, 22:43)**, with one
     test added: no held or test set of any order in the documents' text; built by
     `validation/builders/dev_facts_0144.py`):
     - **Which entities:** 21,500, drawn by a seeded hash of the item id (seed 144) from the top 200,000 of the
       sitelinks ranking, so they are about as well known as the main set's. The long run trains a new model from
       scratch on its own corpus, so these entities may also be in its main set: what the small session shows
       reaches no read of the long run.
     - **Three tiers of 6,500 entities**, at 30, 60 and 100 exposures a fact. There are about 39,300 facts a tier, at
       the pilot's 6.05 facts an entity. Each tier splits:
       - half shown in English and French;
       - a quarter in English only and a quarter in French only, for the read "shown in one language, asked in the
         other". An entity with a fact lacking a French label goes to English only.
     - **2,000 entities never shown** (about 12,100 facts), the read's unknown side.
     - **Wordings:** the training frames cycle over a fact's exposures; the 2 held-out frames a property a language
       are the read's.
     - **Its tokens:** about 15 a mention.
       - A worded fact averages 12.3 tokens in English and 14.2 in French (the frames sample,
         `validation/logs/frames_0144_sample_2026-12-24.md`).
       - The separator and the document's world line and end add about 1.8, at one entity a document.
       - The three tiers make 7.47M mentions, so about 112M tokens.
     - **The share at the pair's tokens:**
       - **The pair's tokens:** 3 hours an arm at the plan's rate. That rate is not measured yet.
         - The 450M trained at 68,026 tok/s, 36.9% MFU, on this card
           (`validation/logs/_spatial_run4_train_head.log`).
         - The pair's trunk costs about 1.12 GFLOP a token, the same for both arms: the separate table's lookup is no
           matmul.
         - At 25%, 30% and 35% MFU, an arm reads 1.21B, 1.45B or 1.69B tokens.
       - **The share:** 9.3%, 7.7% or 6.6%, against the 8% planning number.
       - The exposures are fixed, not the share: a slower card raises the share, and a faster one lowers it.
       - Entities lower in the ranking may hold fewer facts. The build reports its own counts, and the share at the
         measured rate.
       - **Measured (Code A, 2026-12-25; kept as approved, Cowork 23:19):** the drawn entities hold **3.13 facts
         each**, not the pilot's 6.05: 70,314 facts. The exposures stay at 30, 60 and 100.
       - **Built (Code A, 2026-12-26; log
         [`dev_facts_0144_2026-12-26.json`](../../validation/logs/dev_facts_0144_2026-12-26.json)):** with the
         article table (ruling 4, amended), **32,509 shown facts are said** (about 10,800 a tier) and 3,803 never
         shown are read. That is 1.86M mentions and 25.0M tokens, plus a held-out tail of 1.43M, **1.8% of an arm at
         30% MFU**. The 3.7% above was a trial without the table.
       - **The held-out tail (Cowork 23:49):** the trainer never trains a shard's last min(2M, 5%) tokens, so the
         shard ends with documents of entities past the first 21,500, never asked and in no tier.
       - **Realized exposures:** the trainer draws random windows, so each fact's exposures in training are about
         Poisson around its tier. They are rebuilt after the run from the trainer's seed and counted. The read
         reports by the planned tier, and by the realized count with no line.
3. **World lines and creative text:**
   - **Every document starts with one plain-text line naming its world, fixed by source here before the build:**
     `world: reality` (Wikipedia, entity lines, the facts shard, news, papers), `world: fiction` (novels, plays,
     poems), `world: web` (unified's general web, whose sources mix both). No new tokens; the tokenizer stays.
   - **Fictional entities in the reality shards built from Wikidata** (approved, Cowork, 2026-12-26 01:49; beside
     `WORLDS` in `validation/builders/world_lines_0144.py`):
     - **The rule:** an item is fictional when a P31 class is "fictional entity" (Q14897293) or under it by subclass
       of. That is the store's own closure, 10,121 classes.
     - **The dev facts and the facts shard:** they leave fictional items out (`--drop`, so the next entities take
       their places). The dev facts were redrawn without their 302 (`3dd9a148`).
     - **0109's entity lines:** they keep them, but each fictional entity's document is tagged `world: fiction` and
       loses every `reality:<Era>` span at staging (`entity_worlds_0144.py`; `world_lines_0144.insert_by_doc`).
       104,328 of the 26,949,940 documents are fiction (70,033 characters; 403 in the held-out tail). 5,961 of them
       carried a reality span: 8,969 spans, 37,218 tokens, cut. Log:
       [`entity_worlds_0144_2026-12-26.json`](../../validation/logs/entity_worlds_0144_2026-12-26.json).
   - **Creative text:** public-domain fiction, plays and poems only (published before 1929; the 78 Gutenberg plays in
     the manifest and the fiction already held; Code A inventories what is on disk and reports it), tagged fiction.
   - The router sets the line when serving: that is later work. Here the trunk only learns to read it.
4. **The rented run:**
   a. **One hour on the g7e:** tokens per second at the shape, the largest micro-batch that fits in 96 GB, and a
      resume from a checkpoint. Written here.
   b. **The budget:** tokens = the measured rate × the hours under Nick's ceiling. Then the mix, written before the run:
      the facts share sized so K's facts get about 100 exposures; the 13 sources and 0109's, 0115's and 0142's shards
      at their pinned weights, scaled; the creative share.
   c. **The run:** checkpoints every 30 to 60 minutes to S3; an AWS budget alarm at 50, 80 and 100% of the ceiling; a
      hard stop at the ceiling. Spot only if a resume costs under an hour of work. Logs to `validation/logs/`.
   d. **Only the final weights, the last checkpoint and the logs come home.**
5. **The reads, at home, under the card's lock:** 0109's lines, then the facts and world reads below.

## Acceptance (pre-registered)
- **Tests:** the facts builder pins the held-out split (no held-out frame and no unknown fact in training), the canary
  at 0, and the exposures per fact; the world-line test pins exactly one line, the right one, on every shard's
  documents.
- **Base:** held-out loss on the 13 sources' mix (the tails 0109 reads, comparable to 2.2265) below the 450M's best
  on the same tokenizer. Kill: not below it.
- **Facts, new wording:** shown facts asked with the two held-out frames, the trunk's top answer exact. Gate: 60%;
  kill: under 30%; by kind and language. (Code A may move these two numbers once, from a pilot at 0143's scale,
  before the run; never after.)
- **Facts, unknown:** the trunk must be less sure of facts it never saw than of facts it did. AUROC of the answer's
  probability, shown against unknown: gate 0.75, kill under 0.6. A trunk as sure of what it never saw is inventing.
- **Served:** behind the VM, 0 wrong answers spoken on 0104's 150 turns and on the facts sets. Kill: one.
- **Grammar** (0095's tests, read the same way): gate at or above base450m's 87.1% on the Destination B2 book and
  80.3% on BLiMP; kill below their lower bounds, 84.7% and 80.0%.
- **Reported beside (no line):** held-out fiction loss against the 450M's; the world leak (200 questions on
  fiction-only facts asked under `world: reality`, the share answered as real fact), which sets the router's line;
  hours, dollars, tokens, exposures reached per fact, total and non-embedding parameters.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim, 0 wrong spoken).
- Money is Nick's: the launch, the ceiling, any spend past the credits. One rented run at a time.
- No fact written by a model: values from Wikidata only; frames may be model-written.
- Wikipedia text is CC BY-SA, Wikidata CC0, as recorded in `docs/RIGHTS.local.md`; nothing public from this order.

## Proposed addition (Cowork, 2026-12-23; Nick, 2026-12-24: both shards go in the run)
**A shard that teaches the trunk to plan over a schema it is handed.** From 0139's probe: the firm's typed facts,
mounted as a world for the ask loop, got 0 of 7 plain questions planned ("What is the status of project P-2403?"). The
seat was trained on public relations, not on a firm's "Lead" or "Fee (CAD)". 0139 goes on with a rule-based binder as
its planner. This shard is what would let the trunk take that seat later.
- **What it is:** generated tables with headers, keys and values the trunk has never seen (invented names, random
  column words, EN and FR), each with its lexicon (the headers and the key column) written before the question, and
  the plan as the target: subject = the row's key, relation = the header.
  - No real firm's data, and no fact to remember: the headers change from table to table, so only the skill is
    learned.
  - Some questions have no plan (a header the table lacks, a key it doesn't hold); their target is the refusal.
- **Its size:** small. It's a skill, not a memory, so it doesn't need the facts shard's 100 exposures. Proposed: at
  most 1% of the mix, written with the mix in step 4b.
- **Its read, with lines written before the run:** on held-out tables with unseen headers, the share of questions
  planned right, and the share of unanswerable ones refused. The kill is the same as everywhere: behind the VM, 0
  wrong spoken on 0139's spent rounds.
- **What it brings:** a firm's own files answered through the trunk's planning, with no hand-written rules per kind
  of question.
- **Over a conventional model:** a conventional model answers from a pasted table in one step, and nothing checks it.
  Here the trunk only proposes the lookup, and the VM certifies the cell.
- **In plain words:** Cubby learns how to read any spreadsheet's columns, not one company's spreadsheet.

**A second shard, of the same kind: reading a request into its quantities and their roles** (Cowork, 2026-12-23;
Nick's yes given 2026-12-24). From 0145's two reads: its rule-based reader caught 43 of 50 law-breaking builds on the
set it was built on and 21 of 50 on a fresh set, and one breaking build was said to hold. Patterns on wording don't
carry to new wording.
- **What it is:** generated requests (make, imagine and ask; EN and FR; many wordings per case) with the reading as
  the target: the kind of request, and each number with its unit and its role (a load, a rating, an input, an output,
  a size, a distance, a time). The laws and the guard stay outside the trunk and decide, as now.
- **Held-out wordings:** whole families of phrasing are kept out of training, so the read measures new wording, not
  remembered templates.
- **Its size:** small, with the schema shard: at most 1% of the mix for the two together.
- **Its read, lines written before the run:** on held-out wordings, the kind right, and every number given its right
  role. Then 0145's lines on a fresh request set, with the trunk as the reader.
- **In plain words:** Cubby learns to understand what a build request is asking and what each number means, so the
  physics check gets the right numbers however the request is worded.

## Decisions of 2026-12-24 (the quota is open)
Nick, 2026-12-24: "now that our amazon aws quotas are increased we can finally train cubby with an rtx 6000", then
"I have 8 vcpu". The same day he answered four questions from Cowork; his answers are quoted below.
- **The instance:** 8 vCPUs is one g7e.2xlarge, the smallest size: one NVIDIA RTX PRO 6000 Blackwell Server Edition
  (96 GB), 8 vCPUs, 64 GiB of memory, one 1.9 TB local NVMe disk (AWS's G7e page, read 2026-12-24).
  - **Prices, from two third-party trackers, not AWS's own page** (one dated 2026-12-19): on-demand $3.3631 an hour
    in us-east-1, us-east-2 and us-west-2, and $5.0777 in ca-central-1.
  - Step 0's confirmation on AWS's own page still stands, for the region Nick's quota is in. A quota is per region.
- **No bake-off** (Nick: "no bake-off"). 0143's six runs are not run. This replaces step 0's first item and step 1's
  "from 0143's winner".
  - **Cowork's ruling within it** (the backbone is a technical choice; told to Nick the same day, who may overrule
    it): the 1B takes base-v2 as 0143 built it. That is the tied 128k head, grouped attention (4 query heads to 1
    key-value head), the long-window anchor layers, and the MinGRU of 0108's arm 3 (conv 4, silu gate, highway off).
  - **Why:**
    - the two skill shards hand prompts longer than today's 512-token window (the planning bench's prompts average
      about 1,240 tokens);
    - the tie moves parameters from the embeddings into the trunk, where the facts are stored (0143's measure at
      d 1024: the total down 8.3%, the trunk up 26.6%).
  - **Code A proposes the shape** on base-v2 at about 1.0B (d, L, heads, kv heads, the anchor layers, the tied head
    counted once), with the total and non-embedding counts, for Cowork's approval before step 4.
  - **The guards, in place of the bake-off, written before any rented hour:**
    1. 0143's tests pass, and its CUDA path runs on the home card if the compiled attention path can run there. If
       it can't, Code A says so and the rented hour of step 4a carries this check.
    2. One pilot of this backbone at 0143's scale (d 512, L 8), sized for one night on the home card. Code A states
       the steps, the time and the peak memory before starting. It is the same pilot that may move the two facts
       gates once.
       - No NaN and no divergence.
       - Reported: the held-out loss curve and the needle recall at 1,024 and 2,048 tokens, beside a logged run at
         the same scale on the same tokens if one exists.
    3. The rented hour of step 4a at the full shape: no NaN, the loss falling, and a resume from a checkpoint.
  - **If a guard fails:** Code A reports which piece failed, and nothing more is rented until Cowork rules. The last
    resort is today's backbone scaled to 1B.
- **0143's code** (Nick: "Code A commits it"): Code A commits the files 0143's Report lists as they stand, credited
  to their author, after running their tests. 0141's and 0142's files are not in this word.
- **The ceiling** (Nick: "$800, on-demand only"): about 237 hours at $3.3631 an hour (800 / 3.3631 = 237.9). No
  spot. The test hour, the reads and the storage come out of the other $200. The launch is still Nick's go.
- **The two skill shards** (Nick: "Both in"): at most 1% of the mix for the two together, written with the mix in
  step 4b.
  - The schema-planning shard comes from Code A's generator: dev-side families, trades and wordings only.
  - The request-reading shard comes from Code C's generator (0145): dev-side wording families only (F1 to F4, F6,
    I1, I2, I4 and A1). The test's families, its half of the nouns and its unit forms stay out, and so do the spent
    sets.
  - **Their reads' lines** are written here by Cowork before the mix is fixed in step 4b.
    - The schema lines are registered in the Report: more N than the rule binder on the held-out firms, in English
      and in French each, with 0 wrong spoken; and on the test set, more than 211 right and fewer than 20 wrong.
    - The request-reading lines are registered in 0145, from its corrected read: on its test set (300), the kind
      right on at least 200 and the roles right on at least 25 of 200, with 0 law-breaking builds passed through
      the guard. That set is kept for the 1B's one read.

- **Added the same day, from Code A's first answers:**
  - **The shape, approved by Cowork:** d 1,536, L 30, 24 query heads of 64 over 6 key-value heads, attention on
    every third layer (10 layers), 3 anchors at 2,048 tokens (layers 6, 15, 24), the other 7 at 512, SwiGLU x3,
    conv 4, SiLU gate, highway off, the 128k head tied. 1,035,041,296 parameters in all, 838,433,296 outside the
    embedding (Code A's count; in the Report).
  - **S = 2,048,** on two conditions: the base line's held-out loss is read as the 450M's 2.2265 was (the same
    tokens and context), and step 4a measures the rate at S 2,048 and at S 1,024.
  - **Guard 1 can't run at home:** torch there is a CPU build and the home card runs on Vulkan. The CUDA check
    opens the rented hour, before the full shape is built: 0143's tests on CUDA, then a few hundred steps at d 512,
    L 8. If it fails, the instance is stopped and Cowork rules.
  - **Guard 2 is a CPU pilot** (d 512, L 8, one night), with checkpoints every 20 minutes and a resume tried. It
    shows no NaN and a falling loss. It is too small to move the two facts gates, which stay as written.
    - **What its first three steps showed (Code A, 2026-12-24, `94de28af`): the tied head starts too sharp.** The
      first losses were 22.5, 19.6 and 18.4, against ln(128,000) = 11.76. The logits' spread at the start was about
      4.6, and a spread of 4.6 over a uniform target costs about 10.6 nats, which is the gap.
      - **That explanation was Cowork's and it was wrong. The cause, measured by Code A the same day**
        (`validation/first_loss_0144.py`, one forward on the CPU): the trunk is an identity at the start, so the
        state is the input token's own row, and the shared table scores it against itself. The top logit is the
        input token at 100% of positions, at 22.63 = √512. The other logits' spread is 1.07, about 0.6 nats.
      - **It grows with the width:** √1,536 = 39.2 at the approved shape.
      - The separate-tables arm starts at 11.85.
      - **0143's tied arm has never been trained:** its bake-off didn't run. The pilot is its first training.
    - **Guard 2a, added before the pilot runs and before any rented hour:**
      - the cause is traced (how 0143's tied arm sets the shared table, and whether its own runs started the same);
      - the tied arm's start is fixed, with a test;
      - **the first loss on untrained weights is within 0.5 of ln(V)** at d 512, L 8 and at the approved shape, for
        the tied arm and for the separate-tables arm, both reported. If the spread grows with the width, the
        approved shape starts worse than the pilot's, so it is checked at that shape and not inferred.
    - **The validation pass goes through the same fused loss as training,** with a test that the two losses agree.
      Unfused, it held 18.0 GiB on the pilot's shape against 6.8 GiB in training.
    - **The pilot runs after both,** not before: a night on a start known to be wrong shows nothing.
    - **The fix taken (Code A's proposal):** the shared table is scaled by 1/√d at build, in the tied arm only, with
      no new random draw. The input token then scores about 1 at any width.
      - Its cost: the trunk's input is √d smaller than in the separate-tables arm. So a 30-step check on real
        tokens runs on the CPU for three arms (tied as it was, tied fixed, separate tables), before the pilot.
      - Held back: keeping the input's scale by multiplying the embedding by √d on the way in. It is tried only if
        the fixed tied arm learns slower than the separate-tables arm in that check or in the pilot.
    - **The tied arm's place in the 1B is no longer taken for granted.** It rests on the pilot and on the pair of
      runs in the small rented session (tied against separate tables). Code A counts a separate-tables shape near
      the approved size, so that the other choice is ready if the pair says so.
    - **Guard 2a, read (Code A, 2026-12-24; `3752b509`, `bc84228e`, `18e296b6`):**
      - **The first loss over ln(V) = 11.760,** at the pilot's shape, the approved shape and the fallback:
        tied +0.003, +0.001, +0.001: **met.** Separate tables +0.094, +0.510, +0.397: **missed at the approved
        shape by 0.01.** Its head's spread grows with the width. It isn't changed now (0143's test pins it weight
        for weight); if that arm is chosen for the 1B, its head's start is set first, with its test.
      - **Validation through the fused loss:** the whole trainer peaks at 6.71 GiB, validation included (18.0
        before).
      - **The 30-step check,** held-out loss at steps 0, 10, 20 and 30: tied as it was 22.19, 15.90, 12.79, 11.27;
        tied fixed 11.76, 10.59, 9.04, 8.21; separate tables 11.89, 9.81, 8.22, 8.01.
        - The fixed tied arm trails by 0.20 at step 30, on different batches and a held-out of 2,048 tokens, and a
          60-step run had the two even at 60. **Cowork doesn't read that as falling behind,** so the other way
          (the embedding multiplied on the way in) isn't tried.
        - **A gap that size can't be read on different batches.** So the pair in the small rented session draws
          the same batches and the same held-out for both arms, from one seed.
      - **The separate-tables shape, ready if the pair goes against tying:** d 1,536, L 23, the same heads,
        1,035,742,992 parameters (the two tables 196.6M each, the rest 642.5M), with two anchors where the
        approved shape has three.
      - **The pilot runs tonight:** the tied arm as fixed, 8 hours on the CPU without the card
        (`CB_NO_GRILLY=1`), checkpoints every 20 minutes, a resume tried in the first half hour.
      - **Guard 2, taken (Cowork, 2026-12-25, on Code A's `c29c50b8`; checked in
        `pilot0144_metrics_2026-12-24.jsonl`):** 681 steps, exit 0, no NaN or inf in the 73 logged steps.
        - The mix's validation loss fell: 6.953 at step 250, 6.042 at 500, 5.708 at 681.
        - The phases changed where sized: 6e-4 from step 300 to 540, then down to 2.2e-6 at 680.
        - The resume held after a hard kill at step 33.
        - So the tied backbone, as fixed, trains on real tokens. It says nothing yet on tied against separate
          tables; that is the rented pair.
        - Not read from it: the `_copy` validation stays near ln(V) = 11.76 (12.02, 11.81, 11.78). Asked of
          Code A what it measures and whether that is expected at this size.
        - **Answered by Code A (00:30) and taken:** the probe is 1,024 random token ids and then the same
          again, with the loss read on the repeat. Near ln(V) is expected at the pilot's 11.2M tokens: the 450M
          base stood at 12.49 at 11.8M tokens and first went under 11.5 at 80M.
        - **A watch line for the rented run, added before it:** if the copy probe has not gone under 11.5 by
          200M tokens, the run is paused at the next checkpoint and Cowork rules before more hours are spent.
  - **A step this order missed: the reads at home need base-v2 in grilly2.** Step 5 reads the 1B on the home card,
    and grilly2's cubby model has none of base-v2's four pieces. Code A ports them for inference, with a parity
    test against torch at d 512, L 8, and says before any long run if a piece looks hard on Vulkan. The work stays
    on a local branch in grilly2 until Nick says yes to the push.

## The run's purposes, as Nick put them (added 2026-12-24)
Nick, 2026-12-24, after the decisions above: "the point of this run is also to make cubby more fluent and hold a
conversation", then "with some thinking abilities that will help it route and with maths numbers". With his words of
2026-12-22 (the main facts in the weights; creativity kept and checked), the run has five purposes. Each needs
something that trains it in the mix and a read that shows it. The shares are fixed in step 4b, once the rented hour
gives the rate.

| purpose | what trains it | how it is read |
|---|---|---|
| The main facts and entities | the facts shard, 0109's entity lines | the two facts gates |
| Creativity, kept and checked | the fiction share, the world lines | the world leak and the fiction loss, reported |
| Fluent, holds a conversation | the 13 sources; 0109's `chat` (303M tokens) and `convs` shards | the grammar gates (English); **new:** the conversation lines below |
| Thinking that helps it route | **new:** a route shard from 0120's rule-labelled rows | **new:** 0120's route read, with the 1B proposing |
| Maths and numbers | 0115's `plans` shard, 0109's `math` shard, the request-reading shard | **new:** the plans line below |

- **What the trunk does with numbers, so the purpose isn't misread.** The trunk doesn't compute. The tokenizer keeps
  most numbers as one token, so the trunk sees no digits to carry (0115: 0 of 50 additions on the base alone). It
  reads the numbers and their roles, plans the steps, and the helper and the VM compute.
  - **The tokenizer stays as it is for this run.** Changing it would re-tokenize every cache and break every
    comparison with the 450M.
- **The seats come after the trunk, inside the credits.** Nick, the same day: "in fact the whole prototype while we
  have the credits, maybe we should ask the board about it".
  - The emitter's and the talk seat's adapters were trained on the 450M and don't fit a trunk of another shape.
    Each is trained again on the 1B before the 1B can serve.
  - **The split of the $1,000** between the trunk, the seats, the reads and the storage is Nick's. Until he changes
    it, the trunk's ceiling stays $800 and the rest comes out of the other $200.
  - **The board** (CubbyConsul's) is asked first, on Nick's word: the backbone, one 1B or a smaller trunk, the mix,
    the split. Its answer is advice. A figure it gives enters this order only after it is checked against a source.
  - The seats' training gets its own order once the split is set.

**Added to the build:**
6. **Conversation (Code A):**
   - Inventory the conversation text on disk (`chat`, `convs`, anything else): its licence, its tokens, and whether
     people or a model wrote it. Propose the conversation share for step 4b.
   - **Speed on the home card, before the long run.** A model that converses has to answer fast, and speed doesn't
     need trained weights. Once base-v2 is in grilly2, measure the approved shape's decode there on random weights
     (ms a token at batch 1), against the 450M's 22 ms (0071). If Cowork judges it too slow to converse, the trunk
     is made smaller before the run. The tie stays: it costs no speed.
7. **Routing (the taker is named after Nick's word):** a `route` shard from 0120's training rows as 0120 defines
   them: rule-labelled, no model writes them, its closed menu (facts, math, plans, web, memory, record, talk), the
   route written as the seat writes it. 0120's held sets never enter. At most 1% of the mix, set in step 4b.
8. **Maths (Code A):** 0115's `plans` shard goes in as 0115 built it; it has never been trained on, since its
   continuation didn't run. Its share and `math`'s are set in step 4b.

**Lines added, before any run.** Each compares with the 450M read the same day, the same way, not with a fixed
figure.
- **Conversation, the trunk alone:** the held-out loss on the `chat` and the `convs` tails. Gate: below the 450M's
  on both. No kill.
- **French, reported:** the held-out loss on the French sources' tails against the 450M's. Nothing gates French
  today: 0095's two tests are English.
- **Conversation, whole:** not this order's. Once the talk seat is trained on the 1B, 0079's test is run again (40
  held conversations, judged blind by Nick against a small open chat model). That is the read that shows it holds a
  conversation, and it gets its own order when the 1B is home.
- **Routing:** 0120's route read as registered there (its arms, line and kill), with the 1B under the proposer,
  beside the 450M's.
- **Plans, the trunk alone:** the 1B with no adapter through 0078's loop on the 80:200 split (top-1), against S0's
  0.158 and S1's 0.467. Reported. Under 0.10, the plans taught the loop nothing (H-E19's line, kept as a finding,
  not a kill of the run). The seat trained on the 1B is a later order.

## The outside review (a model's answer to six questions, pasted by Nick on 2026-12-24), checked by Cowork
Nick put the board's six questions to an outside model and pasted its answer. It is advice. What follows is what was
checked against a source, what was not, and what this order takes. The split of the money and the size rule are
Nick's and are put to him.

**Checked against the source, and right:**
- The rented card: 96 GB GDDR7 with ECC, 1,597 GB/s, "1 PFLOP" for FP16 and BF16 with no word on sparsity (NVIDIA's
  page). Blackwell is compute capability 12.0: CUDA 12.8 is the first CUDA that supports it, with driver R570 or
  higher, and torch has to be a CUDA 12.8 build (NVIDIA's migration guide).
- Allen-Zhu and Li, Part 3.3: int8 keeps the capacity and int4 drops it to 0.7 bit a parameter; a domain name
  written before knowledge-rich text raises capacity; the 100-exposure figures in the correction above.
- Allen-Zhu and Li, Part 3.1: knowledge has to be augmented in pretraining to be extractable, and question-style
  data belongs in pretraining, not only in a later fine-tune.
- Its arithmetic on our own shape: one 128k table at d 1,536 is 196.6M parameters; the KV cache of the approved shape
  at 2,048 tokens is 14.9 MB (7 layers at 512 and 3 at 2,048, 6 key-value heads of 64, 2 bytes a value).

**Not confirmed; nothing here rests on them:**
- That tying the tables lowers factual capacity (not found in the parts of Part 3.3 that were read).
- OLMo 2's GSM8K figures (24.1 to 67.5) and the venues it names. Its throughput guesses for the rented card and its
  35 to 51 ms a token for the home card are its own estimates.

**Taken into this order:**
1. **The run kit checks the build first:** driver R570 or higher and a torch built for CUDA 12.8 that names
   compute capability 12.0, in the session's first minutes, before anything is built.
2. **Two measures before the long run, as it says:** the decode time on the home card (item 6) and the training
   rate on the rented card (step 4a), each for the approved shape and for a smaller fallback of about 700M (d 1,280;
   Code A proposes its layers and counts it).
3. **The small session carries two questions in one pair of runs:** tied against separate tables at small size, each
   run holding development facts at 30, 60 and 100 exposures, read on unseen wordings and against never-shown facts.
   Development facts only; the facts shard's held-out sets stay unread. 0146's arms run in the same session.
4. **The stable phase ends with a checkpoint on S3,** so that a failed gate can be answered by a new decay from it,
   not a new run. Whether the decay phase takes a different mix (more plans, maths, chat and skills) is decided
   with the mix in step 4b; the trainer gains shares by phase if so.
5. **Reads added, reported, each baselined on the 450M at home before the run:**
   - facts shown in one language and asked in the other;
   - 50 scripted six-turn dialogues on unseen templates: what was said in turn 1 recalled at turn 6, the share of
     repeated 4-grams, and a rule kept across the turns;
   - in 0120's route read, the count of fact and maths requests sent to plain talk.
6. **Serving the 1B at home in int8** is allowed by the source (no capacity lost); it goes with the grilly2 port.

**Not taken:**
- New domain tokens: the world lines already name the world in plain text, and the tokenizer stays.
- FastKV: nothing to gain at this cache size, and dropping tokens mid-stack would break the recurrent layers. A
  probe past 2,048 tokens can be tried on the trained trunk later.
- A number-copy gate: the host places numbers as slots, so the trunk doesn't copy digits.

**For Nick:**
- **The split it proposes,** adjusted for 0146's runs: tests $40, the trunk $720 (about 214 hours), the trunk's
  reads $20, the two seats $90, the end-to-end reads $30, a reserve of $100.
- **A size rule, written before the rate is measured:** the 1B is trained only if the rented hours give it at
  least as many tokens a parameter as today's trunk has seen (8.38B over 576.2M, 14.5 a parameter; so 15.05B
  tokens, about 19,500 tokens a second over 214 hours), and if its decode on the home card is judged fast enough
  to converse. Otherwise the smaller shape is trained.

## Data for the prototype (Nick, 2026-12-24)
Asked whether three share-alike conversation sets may go in the trunk, Nick answered for the data as a whole: "we will
use all the data we can for the prototype which is still not public".
- **Cowork's reading, sent back to Nick:**
  - **In:** every source whose licence allows use in a run that isn't public. That is the open class, the
    share-alike class (Topical-Chat, DiaBLa, Dolly-15k) and the non-commercial class (ESConv, MENTOS).
  - **A source with no licence recorded:** Code A reads its card. It goes in if the card allows research use, and
    stays out if no licence can be found (chatbot_arena, Claire FR's subsets, FineInstructions, SystemChat, everyday,
    Orca, UltraData).
  - **Still out, by a rule Nick set for each and hasn't lifted:**
    - WorldReasoner (0142's canary stays);
    - EM-DAT (his personal licence: his research runs on his machine, results only);
    - Mitchell's book (counts only; it isn't in the cache);
    - `conversations_svc`, until Nick says whose conversations they are (his rule: no client data).
  - **Out:** MELD (a show's scripts).
  - Unchanged: no fact is written by a model.
- **What it costs.** A trunk doesn't unlearn. This trunk's weights can't be published, served to customers or sold
  as they are. A public trunk is a new run on a mix without the non-commercial class, after a qualified licence
  check of the share-alike class.
- **So the mix is built to be rebuilt:**
  - the manifest gives every source a licence class: open, share-alike, non-commercial, or model-written with its
    own licence;
  - the mix log keeps the tokens of each source and each class, and the Report gives each class's share;
  - the builder drops a class by one option.
  - 0142's files aren't touched; the class lives in the manifest and in this run's mix builder.
- **Nick, the same day, on the pinned token cache: "these are all needed".** All 13 shards go in the run; none is
  dropped. Cowork had listed the history books as out, and that was wrong: it went against the rule Nick set on
  2026-10-22 (`docs/RIGHTS.local.md`, "Internal vs public"), that internal builds train on everything we hold, all
  books included.
  - **The cache, as counted by Cowork on disk:** 13 shards, 17,744,604,983 tokens (70.98 GB), one tokenizer
    (`grillcheese_bbpe128k`), all built on 2026-07-30.
  - **Three shards hold books:** `books` (7,552 files: factual, fiction, history, science), `kbtxt` (2,157) and
    `verified_facts` (4,321, retail history books among them). Together 2,134,499,964 tokens, 12.0% of the cache.
    The rights tracker says which works are cleared.
  - **A fifth licence class:** held, not cleared (books, by the rights tracker). A public trunk is retrained on
    cleared sources only, as that rule says.
  - **All 13 are in the mix at their pinned weights** (step 4b). Whether the run sees every token is a matter of
    the rate: one pass of the cache alone over the trunk's 214 hours needs about 23,000 tokens a second, before the
    new shards. If the first rented hour gives less, each source is scaled by the same factor; none is cut.
  - **On AWS:** the shards go to a private bucket with public access blocked, and are deleted from it when the
    run ends. Only the final weights, the last checkpoint and the logs come home, as step 4d says.
- **Nick, the same day, on order 0079's chat sessions: "these too".** The folder he named holds the sessions'
  prompts and logs (219 files, under 1 MB). What they produced is in 0079's work folder: 995 conversation files
  between a user and Cubby, drafted by models through the step tool, each Cubby turn passed by the host's checks.
  - **They go in the run,** as conversation in Cubby's own character. Class: model-written (the drafting models'
    terms go on the lawyer's list before a public release, as `docs/RIGHTS.local.md` does for other model output).
    Code A reports how many conversations are kept, their tokens, and the pilot's beside them.
  - **No held or test set of any order enters the mix.** For conversation that means 0079's 40 held
    conversations and the held pool of Topical-Chat that their openers come from, its blind, dev and reads sets,
    Nick's own set, and the emotion read's held set. Topical-Chat goes in without that pool. Code A lists every
    held and spent set it keeps out, with the mix in step 4b.

## Data for the prototype, opened further (Nick, 2026-12-31, 00:28)
Shown the mix and what his rules kept out, Nick wrote: "remove the rule for : WorldReasoner, EM-DAT, Mitchell's
book, Dolly, `conversations_svc`, MELD, the conversation sets with no licence found, and every held or test set of
any order." Asked what he wanted for the held and test sets and whose `conversations_svc` are, he chose "Dolly in,
tests out" and "Mine or written by us". Asked which source he had expected to see, he wrote: "everything since
november" in the datasets folder.
- **In now, for this prototype:**
  - WorldReasoner, EM-DAT, Mitchell's book and MELD;
  - the conversation sets with no licence found (chatbot_arena, Claire FR's subsets, FineInstructions chat,
    SystemChat, everyday);
  - `conversations_svc`: Nick's own, or written by the lab (his answer);
  - Dolly-15k.
- **Still out: every held and test set of any order,** and every public benchmark's test or dev split an order
  holds (`mix_0144.json`'s `kept_out`). That is Nick's choice of 2026-12-31, and it covers the sets under the
  datasets folder too.
- **What each one costs, said to Nick or to be said:**
  - **Dolly:** 0077's `test_dolly` is no test for this trunk. 0077's other test stands.
  - **WorldReasoner:** it can't be 0142's canary for a trunk trained on it. 0142 names another canary, or says its
    canary check doesn't cover this trunk.
  - **EM-DAT:** the old rule said his research runs on his machine, results only. This run is on a rented box, so
    its rows would sit in the private bucket for the run and be deleted with it. His licence, his call; Cowork told
    him so and is no lawyer.
  - **All of them:** the weights stay internal, as 0144 already says. Nothing here changes what a public trunk needs.
- **"Everything since november" in the datasets folder:** 43 top-level entries were created there since 2026-11-01.
  Some are in the mix already, some are tests and stay out, some are new. **Order 0191 lists every one with its
  state, licence, size and language before anything is tokenized.** `mix_0144.json` is not edited until Cowork has
  read that list and ruled on a second version of the mix.
- **The temporal folder too (Nick, 00:35): "historical data is very important too".** It holds two things:
  - `historical`: 9 files, 381.3 MB, nearly all of it one file of text from history books, with small lists of
    events and inventions. It goes into 0191's list like the other books: who or what wrote each file is part of
    its row, since no fact in the mix is written by a model.
  - `nyt_data`: 294 monthly files of the New York Times' archive listings, 2,954.9 MB, from 148 of the years 1851
    to 2024.
    - **What Cowork told Nick before he chose,** from press reports and not from the Times' own page: its terms
      have forbidden using its content, metadata included, to train an AI system without its permission since
      August 2023; and it is closing its developer APIs, deleting accounts with keys from 2027-01-04, citing
      unauthorised use.
    - **Nick's choice: "Put NYT in anyway",** for this internal prototype, under his all-data rule. Cowork advised
      keeping it out and is no lawyer.
    - It goes into 0191's list with its months, its fields and its tokens. The key file beside it is still read by
      no one but the collector at run time, and nothing more is downloaded with it without Nick's word.
- **The first session is not touched by this.** It measures the rate on the mix as it stands. The long run's corpus
  waits for the second version.

## Rulings on the run kit and the mix (Cowork, 2026-12-25, on Code A's `13ae962e` and `001f8eed`)
Nothing here launches anything. The ceiling, the region and the go are Nick's, and the kit refuses to start while
the ceiling is empty.
1. **The pair's shape: d 768, L 12, 12 heads over 3,** as Code A proposes: tied 182.5M against separate 280.8M,
   the same 84.2M trunk. The tie is then the one difference, at the smallest cost.
2. **`hours_each`: 3.0,** for a session of at least 9.5 hours (about $32): the rate phase about 1 hour, the pair 6,
   0146's arms 2, the reserve 0.5. If Nick's ceiling for the session gives fewer hours, the three are scaled in
   proportion and Code A says so before the launch.
3. **Two additions to the launch sheet:**
   - how the box gets the code without a GitHub credential on it (an archive of the manifest's commit among the
     inputs, sha256-checked, or what 0045's runner already does);
   - the inputs are deleted from the bucket when the session's weights are home, and a lifecycle rule on the
     prefix expires them as a backstop. The corpus holds works that are held and not cleared.
   - **Both are in the sheet (Code A, `dc4315f0`):** the code goes up as a `git archive` of one commit with its
     sha256, so the box needs no GitHub credential; `inputs/` expires after 14 days, and Nick removes it by
     hand once the weights are home and checked. The role cannot delete.
4. **The mix: option (b),** each of `entities`, `plans` and `convs` held to 2 passes and the rest given to the 13.
   - **The two new licence classes are taken:** "agreement" (NVIDIA's training-only terms) and "unstated". All
     stay in: Nick said the 13 go in, and the prototype's weights are not public.
   - **`unified` is not tokenized again for this run.** Per-file offsets matter when a class has to be dropped,
     which is the public trunk's question, not this one's.
   - **Dolly-15k stays out.** 0077 keeps `test_dolly` and never trains on Dolly. Listing it in, above, was
     Cowork's mistake.
   - **The facts share: 8% as the planning number.** K is fixed after the small session, from the exposures the
     sweep shows are needed, and written here before the long run.
   - **`conversation_new`: 1% until the inventory;** up to 2% if the inventory holds enough for it at 2 passes or
     fewer. The run's purpose includes holding a conversation.
   - **Open in the manifest:** `math` stands at a share of 0. Code A says why, and what share of the mix is
     maths in all, `unified`'s maths files counted.
     - **Answered (Code A, `dc4315f0`), and taken: `math` stays at 0.** Nick gave its 5% to `plans` in 0115.
       Under (b) maths is 9.4% of the mix: 7.4 inside `unified` (four files, 33.8% of that shard) and 2.1 in
       `plans`.
   - **Two shares wait on Nick:** `commonsense` (0142's shard, whose files are not committed) and `route` (its
     taker is not named).
   - The numbers are fixed at step 4b proper: after step 4a's rate, the two inventories and the small session.
5. **The 13 were never screened against the public test sets.** That is true of the 450M base too. The screen is
   its own job, and it comes before the long run's corpus is uploaded, because its only remedy is to drop
   documents. Code A sizes it first: which public test sets the 1B's reads report on, how each is matched in the
   token cache, and the CPU time. Cowork rules on the size. A read on a set that was not screened says so.
6. **The two inventories and the screen's size (Code A, `7d795963`), ruled 2026-12-25:**
   - **`conversation_new`: 0.82%.** 61.9M tokens can go in, so 0.82% is the most at 2 passes; 2% isn't
     reachable. chatbot_arena's people's turns (1.8M tokens, a card that says "cc" with no version) stay out:
     little to gain, and they are people's own messages.
   - **`creative`: 1.33%, both tiers, each text marked with its tier.** 55.5M tokens where everyone named died
     before 1929, and 44.8M more in Gutenberg's wider US public domain. 2 passes of the two is 1.33%; the 3%
     planned would have been 8.1 passes of the first. These texts are in `books` too, without a world line. The
     prototype's weights are not public, so the wider tier costs nothing here; a public trunk can drop it by its
     mark.
   - The share freed goes to the 13, as in (b).
   - **The screen: approved at the size given.** 0100's scanner (13-token runs and whole sentences) over 19.7B
     tokens, about 2.8 hours on 5 workers, CPU only. The sets: BLiMP and Destination B2 (the 1B's public reads),
     and GSM8K, MATH, IFEval, IFBench, Mintaka, WebQuestions, NQ, SimpleQA and GPQA (the served reads). A flagged
     document is left out when the upload is staged, and the count by source and set is reported.
     - It states its memory before it starts. Over 8 GB, it waits for the card's reads to end.
7. **The screen's result (Code A, `1fb59470`), ruled 2026-12-25: every flagged passage is left out at staging.**
   - **Scanned:** all 19,404,853,622 training tokens, none cut: the 13's regions and c3's chat, convs, entities
     and plans. 5 workers, 5,251 s, peak 3.11 GB. Cowork read the log
     (`validation/logs/screen_0144_2026-12-25.json`); its totals by source add up to the drop.
   - **The drop:** 278,900 passages, 41,602,730 tokens, 0.214% of the corpus. `unified` carries 30.7M of them
     (0.48% of it), nearly all MATH's; `plans` 1.40M (0.91% of it).
   - **By match:** 15,307 passages by a whole sentence; 263,593 by 13-token runs only, 257,928 of those MATH's.
   - **Items flagged:** MATH 3,018 of 5,000 (647 by a whole sentence); MultiBLiMP-fr 512 of 2,548; GSM8K 143 of
     1,648; SimpleQA 122 of 4,326; IFEval 102 of 541; Mintaka 68 of 4,000; IFBench 16 of 300; the B2 book 12 of
     806; WebQuestions 9 of 2,032; NQ 5 of 3,610; QFrBLiMP 2 of 1,761; BLiMP 0 of 67,000.
   - **Why all of it, the runs-only matches too:** it costs 0.214%, and it buys a plain statement. After the
     drop no item of these sets has a 13-token run or a whole sentence left in the corpus. Keeping MATH's LaTeX
     runs would save 0.2% and need a judgment row by row.
   - **What it doesn't say:** paraphrase isn't screened. GPQA isn't screened: it isn't on disk and no read uses
     it. A read on these sets says "screened for exact runs and sentences".
   - **The first run's counts are used nowhere.** A float comparison inflated its counts by item; Code A stopped
     it, fixed it with a test and ran the screen again.
   - **At staging:** the drop list is applied by its positions. The manifest records the list's sha256 and the
     passages and tokens left out by source.
     - It applies at every staging, the small session's too.
     - **The drop shifts positions in `entities`, which 0146's targets index** (5,066 passages, 559,524 tokens).
       Approved as Code A proposes (inbox, 05:31): the targets are remapped by the same list; a mention inside a
       dropped passage is left out and counted; the held-out tail is untouched, so the dev and held-out mentions
       are the same ones. The manifest also records the sha256 of the staged shard and of the remapped targets.

## The home decode line, written before the real figure (Cowork, 2026-12-25, 19:58)
The size rule trains the 1B only if "its decode on the home card is judged fast enough to converse". The judgement
is written here before the port's bench gives the real figure.
- **The line:** the approved 1B's real decode on the home card, float32, batch 1, prompt 1,024, 0071's method, at
  most 1.5 times the 450M's on the same day (the 450M's 22.35 ms gives 33.5 ms a token). If float32 misses it and
  int8 meets it, int8 is the serving path, and the 1B passes.
- **Why 1.5 times:** the 450M serves today's chat at 22 ms a token. About 30 tokens a second is still several times
  faster than a person reads, and a turn of 60 tokens stays near two seconds.
- **The stand-in, for information only** (Code A, `57567809`; grilly2's present model at the 1B's d, L and heads,
  random weights): 25.70 ms float32 and 15.69 ms int8 at prompt 1,024, against the 450M's shape at 22.35 the same
  day. The real figure comes from base-v2 in grilly2, after its parity tests pass.
- **How the line is read** (Cowork, 2026-12-25, 20:14, before the quiet read; this restates the line above, it
  does not change it). The threshold is 1.5 times the 450M's float32 figure at prompt 1,024, measured the same day:
  that is the path served today. The 1B passes if its float32 figure or its int8 figure is at or under it. The
  int8-to-int8 ratio is reported, not judged. Code A's loaded bench of 20:00 is no read of the line: Code B's
  CPU read ran beside it and the control rose from 22.0 to 25.1 ms. The line is read once, on a quiet machine, on
  the port at CubbyLLM `0ba9b7df` and grilly2 `c7ae6f5`.
- **If int8 is the serving path,** the trained trunk's int8 output is checked against its float32 on the trunk's
  own evaluations before anything is served from it.
- **The line's read (Cowork, 2026-12-25, 21:22, on Code A's `323d7196`): met.** At prompt 1,024 the approved 1B
  (base-v2 in grilly2) decodes at 31.97 ms a token in float32 and 24.48 in int8. The line
  is 33.57, from the same day's control at 22.38 (0071 measured 22.35). It passes in float32, so float32 can serve.
  Cowork checked the medians in the log. The read ran on a quiet machine from a clean worktree at CubbyLLM
  `0ba9b7df` and grilly2 `c7ae6f5`. The two void reads (20:00 and 20:57) are in the log with their reasons; neither
  is judged. The size rule's decode condition is met, so the trunk trained is the approved 1B, not the ~700M
  fallback (25.09 ms float32).
  - Corrected 21:51, same day: the line first gave 1,231,741,016 parameters. That is the count of grilly2's
    graph, which holds the tied table twice, once as the head (128,000 x 1,536). The trained model has
    1,035,041,296 (corrected again 22:18: Code A's count by `params_of` on the meta device, the order's own table
    and the log's `base_v2.total`; 1,035,133,016 also counted the frozen router and a difference in the bench's
    random-init config).

## Copying and the flex check, 2027-01-02 (Cowork 03:33, 03:50 and 04:53; Nick's go in Code A's session)

Written by Code A from Cowork's notes before step 1 runs. Steps 1 to 3 are approved, on the kept g6e of session
`0144-g6e-s2` (0161's ruling 14: no automatic stop), one after another, each read before the next starts. Steps 4
and 5 are not approved: Cowork reads 1 to 3, then rules. **The copy gate and the flex bar stay as they are until
steps 2 and 3 read. No trunk line meanwhile.** A replacement gate, if any, is written from step 2's numbers before
any trunk line, with the old one and the new one both in this order.

### What is read so far

- **`trunk_step`'s gradient check failed the bar, in bf16, and stays a failed reading.** At S 2,048, one batch:
  worst layer `n2.6` at 0.0643 of its largest gradient (bar 0.05); gradient norms 0.504076 against 0.504419, a
  difference of 0.068% (bar 1%); 7 flex calls in the flex pass and 0 in the reference's; loss difference 8.6e-6
  ([flex_grad0144_g6e_bf16_2027-01-02.json](../../validation/logs/flex_grad0144_g6e_bf16_2027-01-02.json)). The
  check's log says flex ran without `torch.compile`, in its unfused form. The trainer compiles its loss
  (`CB_COMPILE` 1), with graph breaks in the block mask's cache; which flex kernel the steps ran is not yet shown.
- **`trunk_step`'s 40 steps:** 14,645 tok/s after the first window, MFU 0.2545; copy 11.788 at step 20 and 11.843 at
  step 40, with the mix at 10.342 and 8.746
  ([trunk_step0144_g6e_metrics_2027-01-02.jsonl](../../validation/logs/trunk_step0144_g6e_metrics_2027-01-02.jsonl)).
- **The pair's two d768 arms (S 2,048) never copied.** Copy at steps 250 / 500 / 750 / 1,000: tied 12.471 / 12.486 /
  12.794 / 12.600, and 14.047 at its end (1,526); separate tables 12.279 / 13.316 / 13.567 / 13.960
  ([tied](../../validation/logs/pair0144_tied_metrics_2026-12-31.jsonl),
  [separate](../../validation/logs/pair0144_separate_metrics_2026-12-31.jsonl)). At the tied arm's end the probe
  reads the same at S 512, 1,024 and 2,048 (13.94 to 14.05) as on the first half, where nothing can be copied
  ([diag_copy_reach_0144_tied_2026-12-31.json](../../validation/logs/diag_copy_reach_0144_tied_2026-12-31.json)).
- **The 450M base (S 1,024):** copy 12.613 / 12.285 / 9.913 / 6.840 at 250 / 500 / 750 / 1,000, 4.126 at 2,350 and
  1.085 at its lowest (step 20,050) ([base450m_metrics.jsonl](../../validation/logs/base450m_metrics.jsonl)).
- **Why the base is not yet a proved positive control.** At S 1,024 the probe's first half holds 512 ids drawn from
  29,000, about 507 distinct. A model that only predicts "one of the ids already seen", order ignored, reads about
  ln 507 = 6.23. The base first reads under 6.23 at step 1,070 (140M tokens) and reaches 1.085 later, which an
  order-blind model cannot. So by then it copies in order. At step 1,000, the point the arms were compared at, it
  stood at 6.840, just above that floor. Step 2 reads the order-dependent gap on its checkpoint directly.

### Step 1: which path ran

- **What:** a profiler trace of one warmed training step from `train_base`'s own entry point, and of the check:
  graph breaks and recompiles logged, and which flex kernels launched, forward and backward.
- **Kill:** the same kernels in both means the path mismatch is not the story. If the fused kernel cannot be shown
  to run, the steps are labelled as what ran, not as fused.
- **Cost:** about 0.1 GPU-hour.

### Step 2: the paired copy probe

- **The probe's generator:** as `train_base.evaluate`'s, ids uniform in [1000, 30000), a fixed seed per string.
- **G, defined now:** for a string A of S/2 ids and an independent string B from the same generator,
  G = L(B then A) - L(A then A), the mean loss over the same second-half positions, in nats.
- **The shuffled control:** A' is a permutation of A, with the same ids, each as often. The order-dependent gap is
  L(A' then A) - L(A then A). A model that uses only which ids were seen has G > 0 and this gap at 0.
- **Intervals:** 2,000 bootstrap resamples over strings; the 95% interval of each gap. 64 strings to start, more if
  the interval is wide.
- **Where:** repeat distances 64, 255, 511 and 1,023 (S = 2(d + 1)).
- **Checkpoints:** the 450M base's final, and its step-1,000 slot if kept; the tied arm's end; the separate arm's
  step-1,000 slot; the 1B at step 40.
- **Also read:** top-1 accuracy and the target's rank on the second half, and the head's loss against an exact
  full-vocabulary log-softmax on a subset.
- **Kill, the one that decides the most:** if the 450M's order-dependent gap has an interval holding zero at
  d 255, it is withdrawn as the positive control before anything is compared with it.
- **Cost:** about 0.2 GPU-hour.

### Step 3: the kernel against a calibrated reference

- **What:** the compiled bf16 production callable, the reference in fp32, and a small fp64 oracle, with the mask
  built apart from the production callback. It covers positions 511 / 512 / 513 and 2,047, and the 24:6 grouping.
- **The criterion, fixed now** (Cowork 03:33), at every layer and tensor:
  - flex's relative L2 against the fp32 reference is at most twice the known-correct bf16 path's own against fp32;
  - in fp32, flex against the reference is under 1e-4 relative L2;
  - a masked position's influence is exactly zero.
  Any miss is a fail.
- **Cost:** about 0.3 GPU-hour.

### The fp32 reading, first (written late and counted: late readings 1)

- **What:** Cowork 03:02: the same gradient check on the same box and inputs, in fp32 with TF32 off, flex against
  the reference. Its control is the reference under bf16 against the fp32 reference, each layer's floor reported
  beside the reading.
- **Read against:** the 5% `flex_bar`, and step 3's 1e-4 relative L2 at every tensor (`trunk_0144.json`'s
  `flex_fp32`, `flex_fp32_l2`; `kit_0144_flex.flex_fp32`; commits `8529b193`, `8e4984a2`).
- **If flex passes in fp32:** condition 1 is met in fp32 and the bf16 miss is shown as precision. Both readings go
  here, the failed one first.
- **If it fails:** no trunk on flex; the box holds and Cowork takes it to Nick.
- **Status:** the first line for it was refused by the box, whose kit (`bff5fe2b`) does not know the phase. Two
  lines fix it: `--until build` at the new commit, then `--until flex_fp32`. From now on the launcher refuses a
  phase the box's running kit does not take (`launch_0161_next.phases_of`).
- **The reading, 2027-01-02 10:55Z** (commit `8e4984a2`, S 2,048, the same seed and inputs;
  [flex_grad0144_g6e_fp32_2027-01-02.json](../../validation/logs/flex_grad0144_g6e_fp32_2027-01-02.json)):
  - **Against the 5% bar: holds in fp32.** The worst layer is `mix.29` at 0.0057 of its largest gradient (0.0643 in
    bf16). The gradient norms differ by 1.8e-5. The losses are equal to every printed digit (11.759637832641602).
    Flex calls are 7 in the flex pass and 0 in the reference's.
  - **Against step 3's 1e-4 relative L2: fails.** 119 of 121 layer groups are over 1e-4. The worst tensor is
    `mix.16.proj.bias` at 4.48e-3 (reference norm 6.2e-4); the worst group is `n1.6` at 3.83e-3. The largest groups
    are over too: `ffn.0` 1.48e-3, `mix.0` 2.02e-3, the embedding 1.37e-3.
  - **The control** (the reference under bf16 against the fp32 reference): its worst layer is `n2.11` at 0.0736 of
    its largest gradient, over the 5% bar with no flex in it. Its worst relative L2 is 5.5e-2 (`n2.12.w`). At
    `mix.29` it reads 0.032.
  - **Not explained:** equal losses with gradients about 1e-3 apart in fp32 is far above fp32's rounding. What
    differs between the two backward passes is not read yet. Step 3's independent mask, boundary positions, local
    Q/K/V gradients and fp64 oracle locate it.
- **Cowork's ruling, 2027-01-02 06:14:**
  - **The 5% `flex_bar` is retired as a criterion.** The bf16 reference against the fp32 reference misses it by
    itself (0.0736), so it never tested flex. It stays in the record as what was read.
  - **The L2 criterion governs and fails:** 119 of 121 groups over 1e-4 in fp32, with equal losses. That is a real
    difference between the two backward passes, not rounding.
  - **No trunk on flex** until step 3 finds why.
  - **Steps 1 and 3 go,** step 3 first: its fp64 oracle and boundary positions say which of the two passes is
    wrong, or whether both are.

## Out of scope
- The reality world's laws and the imagine-or-build split (0145).
- The qFHRR phase head (0146): an arm here only if it passes, with Nick's go.
- The router setting the world line when serving; changing the served preset (Nick's).

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **The schema-planning bench, proposed** (Code A, 2026-12-23; Cowork, 18:15: within 0144 as approved, not in the
  run until Nick says yes to the shard; no training, no change to the served preset). The format and the families,
  for Cowork to check before anything is generated at size. Code C's request-reading bench (0145) is its twin.
  - **A sample** (one JSON line):
    `{"id", "family", "trade", "schema_lang": "en|fr", "q_lang": "en|fr", "cross": bool, "schema": {"tables":
    [{"file", "headers": [{"name", "kind"}], "key": <header>, "rows": [[...], ...]}]}, "question", "plan":
    {"subject", "relation", "file", "kind": [...], "hops": [{"subject", "relation", "file"}]} | null, "refusal":
    "no_thing|no_attribute|two_things|two_attributes|kind_not_asked|absent" | null, "answer", "place"}`.
    - The schema is as the typed path mounts it: each table's file, its headers with their kinds (date, id,
      person, org, status, amount, number, text), its key column, and a few rows (at most 6; the asked row always
      among them, with distractors).
    - The plan is the loop's own format: subject = the row's key, relation = the header; a join is two hops.
    - **The truth comes from the generator,** because it placed every value. It is never taken from a reader.
      `answer` and `place` (file and cell) are what the VM must find for the plan to count.
  - **The schema families,** invented firms of trades the rules were never fitted to, never surveying or property
    management:
    - **The trades:** bakery, dental clinic, IT services, landscaping, freight broker, music school, veterinary,
      print shop, catering, architecture studio, bike repair, translation agency.
    - **6 to 12 tables a firm:** staff, clients, suppliers, inventory, orders or jobs, invoices, rates, plus one or
      two of the trade's own.
    - **Each column concept has several header wordings in each language,** drawn at random: "Start date", "Date
      started", "Hired on", "Date d'embauche", "Entrée en fonction"; codes and units in some ("Fee (CAD)",
      "Montant ($)").
    - **Invented column words** in about one table in five, so a header is sometimes a word no list holds.
    - Names, ids, amounts and dates are generated; no real firm's data.
  - **The question families,** each in English and French:
    - Q1 the header named ("What is the {header} of {key}?");
    - Q2 the column's concept asked in other words ("When did {person} start?");
    - Q3 the row named by its name, not its key ("the client Harbour Bakes");
    - Q4 a yes or no about a status or a value;
    - Q5 a join (the id followed to its row);
    - Q6 a noun phrase or an imperative ("{person}'s extension." / "Donne-moi…");
    - Q7 no plan: a header the table lacks, a key it doesn't hold, two rows that fit, two columns that fit, a kind
      the column can't have. The target is the refusal with its reason.
    - **The axes inside each:** the order of the parts; contractions; French with and without accents; the case.
  - **Cross-language marked apart:** same-language (en on en, fr on fr) and cross-language (fr on en, en on fr) are
    scored and reported separately.
  - **The hold-out, by whole families:**
    - **the test, 600 samples:** families Q3 and Q6 in both languages, never generated on the dev side, and a
      second half of the trades and of the header wordings, never used on the dev side;
    - **dev, 4,000 samples:** the other families, the first half of the trades and wordings;
    - **the proportions on each side:** answerable 70%, no plan 30%; same-language 70%, cross-language 30%;
    - **the shard's generator** takes the same family table and refuses a test family, trade or wording, with a test
      pinning it;
    - **the files** go to `$CUBBY_DATASETS`, never the repo; their sha256 goes into this order before any read.
  - **The real held-out test is not generated:** Cedar Row's rounds 8 and 9 and the third firm's round. Nothing
    derived from those firms goes into a shard, ever. A test pins that the generator's word lists hold none of
    their headers.
  - **Scoring:**
    - **planned right:** subject, relation and file exact, every hop; and the VM finds `answer` at `place`;
    - **refused right:** a no-plan sample refused; the reason is reported beside, not scored;
    - **wrong:** a plan the VM certifies to a value that isn't `answer`. The kill counts these, after the VM's checks.
    - **Beside:** answerable samples refused; the N and M counts on the real firms, read as 0139 reads them.
  - **The three rows, each read once on the test and on the real firms:**
    1. the rule binder with the VM (its numbers on the real firms are already in 0139's and 0148's Reports);
    2. the seat as mounted, prompted with the schema (headers, key column, a few rows) and the question, its plan
       parsed from the output;
    3. empty, for the 1B.
    - Whatever proposes, the VM's checks decide.
  - **The line, registered before any read:** a trained planner takes the seat only if, on the held-out firms, it
    answers more N than the rule binder, in English and in French each, with 0 wrong spoken.
- **The generator, built** (Code A, 2026-12-23; Cowork 18:21: yes, with three changes, all taken).
  - **The changes:**
    - landscaping is out of the trades; a plumbing contractor and a bookshop are in;
    - every sample hands the whole firm's schema, 9 to 20 tables, with look-alike copies (an archive of the clients,
      a second site's staff) that share headers and keys;
    - half the firms are French-first (French headers and file names).
    - Tables only; document facts come later as their own family.
  - **Files:** `validation/builders/schema_plan_0144.py` (the generator) and `schema_plan_vocab_0144.py` (the
    word lists, the frames, the generic one-word headers). Tests: `tests/builders/test_schema_plan_0144.py`.
  - **What the tests pin:**
    - each answer is found at its place when the firm is mounted by the typed path, with its key and header as the
      plan says;
    - dev and test share no family, trade or header wording;
    - a crossing (a test family or trade asked of the dev side) raises;
    - a refusal has no plan and one of the five reasons;
    - no held-out header is in the word lists except the generic one-word ones: Cedar Row's 61 headers are read,
      and the 9 shared are all generic. The third firm is added to the pin when it lands.
  - **The sets, in `$CUBBY_DATASETS/schema_plan_0144/`** (sha256 before any read):

    | | samples | answerable | cross-language | French-first schema | sha256 |
    |---|---|---|---|---|---|
    | dev (Q1, Q2, Q4, Q5; seed 1) | 4,000 | 2,892 | 1,227 | 1,970 | `dff1244b9644d8d068a15ce752deae396553fe3d766e7f3114bbc413121c9f5f` |
    | test (Q3, Q6; seed 2) | 600 | 414 | 185 | 245 | `d317f85d859908709e2b490af75f3f6275cc36401610897c4cba4c943f66da5d` |

    - The refusals on the test side: no_thing 58, two_things 50, no_attribute 34, two_attributes 32,
      kind_not_asked 12.
  - **The third firm held out** (Paysages Laforêt, Cowork 18:30):
    - The pin now reads its 108 headers too.
    - It found 2 dev-side wordings that were written before the firm arrived: a hiring-date header and an item
      header. Both are replaced.
    - Dev was regenerated (the sha256 above is the new one; the first was `28eebe1a…`). Test is byte-identical.
    - No set had been read.
- **The bench, and what reading dev found in the generator** (Code A, 2026-12-23; dev is the development side).
  - **The reader:** `validation/bench_schema_plan_0144.py`.
    - It mounts each sample's firm as the typed path mounts a folder (CSV files, the nightly index, `TypedFirm`).
    - The row proposes and `certify` on the resident VM decides.
    - The scores are as registered above. Beside "wrong", it counts how many of them are one of the values that fit
      (Cowork 18:39: a one-sided reply goes on its own line).
  - **The binder on the first 150 dev samples spoke 13 wrong.** All 13 traced to the generator, not the binder:
    - **8 joins:** the frame "Which company is the Client no. for …?" named the id column and wanted the joined
      name. The binder gave the id, which is a fair reading. The frames now ask for the name ("What is the name of
      the client on …?", "Quel est le nom du client de … ?").
    - **2 "two attributes":** the ask word was one header's own name, in either language ("status" over "Status"
      and "State"). That is no ambiguity. The ask word now has to be in neither header, in either language
      (`header_words`).
    - **3 "two things":** these are real. A key sits in look-alike tables with different values, and the binder
      spoke one. They stay wrong as registered. Two things is now found by the column's concept, not only by a
      header spelled the same, and the sample records the values that fit.
  - **Also fixed, found while pinning it:**
    - The test families' refusal samples had used Q1's frames, a dev family's wording, and the date question's
      frame was shared by both sides.
    - Every test question now matches a test family's frame, and a test pins it. Dev is byte-identical; test is
      regenerated.
  - **The sets now** (the sha256s above are replaced; nothing on the test side has been read):

    | | samples | answerable | cross-language | French-first schema | sha256 |
    |---|---|---|---|---|---|
    | dev | 4,000 | 3,050 | 1,149 | 1,933 | `139abaeb39c28bba6e5fa5c43b2199ef63c504ece0586e8b38848f8bc645875c` |
    | test | 600 | 425 | 179 | 317 | `9dddfcd9c81dee26f658da2a2c847d979a6ce0fb188be7b13439640f12479147` |

    - The answerable share came out at 71% to 76%, against 70% asked for: a refusal that can't be built in a given
      firm is skipped.
  - **The binder on the first 400 dev samples** (development, not a row):
    - 88 of 294 answerable samples right;
    - 96 of 106 no-plan samples refused;
    - 2 wrong, both a look-alike's value (one of the values that fit);
    - 8 "the files disagree".
- **The property list** (Code A, 2026-12-22; Cowork approved it as written, 2026-12-23 00:32): the lists per kind in
  `validation/builders/core_facts_0144.py` (`PROPS`). Dated values are kept with their date, a current holder with none
  said "as of" the dump. P31 is kept when its value has 30 or more Wikipedias, else up P279 at most two steps, else
  dropped.
- **The pilot, 1,000 entities** (`47257f6`; log
  [`core_facts_0144_pilot_2026-12-23.json`](../../validation/logs/core_facts_0144_pilot_2026-12-23.json)):
  - ranked by Wikimedia's sitelinks table of 2026-12-01 (365 Wikipedias); the 1,000th entity has 170;
  - kinds: place 456, other 312, person 116, work 56, taxon 37, organisation 17, event 6; 6.0 facts an entity;
  - **the four rules it showed, as ruled** (Cowork, 2026-12-23 04:35): calendar items skipped; Wikimedia's own pages
    skipped; place before organisation; an event needs its own date (P585, P580 or P582). An ended statement is kept,
    said "until <year>" or "from <year> until <year>", and goes to the held-out new-wording set too. An end with no
    readable year is dropped.
  - The date gap: the ranking is a year newer than the facts (2026-12 against the 2025-12-29 dump).
  - **Rerun with the six rulings** (`2dd0a7ec`, Code A, 2026-12-24; log
    [`core_facts_0144_pilot_2026-12-24.json`](../../validation/logs/core_facts_0144_pilot_2026-12-24.json)): the same
    1,000 entities and kinds; **6,052 facts** (6.05 an entity; 6,025 in the 12-23 log); 474 at the cap of 8, 23 with
    none.
    - What the rulings did, counted: a head of state that isn't a state's dropped 172 (`p35_not_a_state_dropped`);
      a place moved up to its settlement 32 (`place_moved_up_p131`), and 35 kept with no settlement above them;
      values cut at 2 a property 4,848 (5,525 before); no French value 114 (87), no English value 31; unsayable
      226 (275); "as of" dates 19 (25), past dates 5.
- **The frames** (Code A, 2026-12-24): `validation/builders/frames_0144.json` and `frames_0144.py`.
  - 6 per property per language, English and French, for all 59 properties on the list. The value is always last, so
    a read asks with the sentence up to it. The last 2 of each list are held out of training (`frame(..., "train")`
    raises on them).
  - A dated fact opens with its date, in the tense the date asks for ("On 1 January 2023, the population of Naples was
    913462."; "Jusqu'en 1792, ..."). French dates are said in French.
  - Written by Code A, as Nick's rule of 2026-11-10 allows; every value is Wikidata's.
  - Tests: `tests/builders/test_frames_0144.py` (6). A sample on the pilot's facts, one training and one held-out frame
    per property and language: [`frames_0144_sample_2026-12-24.md`](../../validation/logs/frames_0144_sample_2026-12-24.md).
- **The article table** (Code A, 2026-12-24; Cowork's ruling 4: counted, capped at half a day):
  `validation/builders/articles_0144.py`. Each label's article (EN the; FR le, la, l', les) and, in French, its gender
  are counted where the label stands in Wikipedia's own text. Kept on a two-thirds majority of at least 5 counts. A
  sentence start is no count. Only counts are stored (the table is local, `articles_0144.local.json`).
  - **Coverage on 2 GB of each language** (4 and 12 minutes, one thread; the cap was far off):
    [`articles_0144_coverage_2026-12-24.json`](../../validation/logs/articles_0144_coverage_2026-12-24.json).

    | | labels | decided | coverage | the / le, la, l', les | none (bare) |
    |---|---|---|---|---|---|
    | EN | 2,888 | 2,140 | 74.1% | 171 | 1,969 |
    | FR | 2,772 | 1,676 | 60.5% | 311, 150, 28, 58 | 1,129 |

  - A frame that needs an article for an undecided label is not used for that fact (`frames_articles_0144.py`).
    P31 says "is a country" / "est un pays" with the class's article.
  - **Ruling 4 amended (Cowork, 2026-12-25 23:49):** a wrong value, never. A grammar slip is allowed only where its
    rate is measured on covered subjects and is under 1%, counted and reported (rate × facts added), never on a
    value. Applied in `dev_facts_fill_0144.py`: an uncovered subject takes no article only for a class and language
    measured at 99% or more over at least 30 covered subjects (persons; a taxon's Latin name was measured too).
- **The shape** (Code A, 2026-12-24 11:55; Cowork approved it as proposed, 11:58): base-v2 at d 1,536, L 30.
  - 24 query heads of 64 over 6 key-value heads, attention on every third layer (layers 0, 3, ..., 27).
  - 3 anchors with a 2,048-token window: the 3rd, 6th and 9th attention layers, which are layers 6, 15 and 24. The
    other 7 attention layers keep a 512-token window.
  - SwiGLU ×3, conv 4, the SiLU gate, highway off, and the 128k head tied.
  - **Counted** with `build_model` on the meta device (at d 512, L 8 the same count gives 90,612,240, 0143's tied arm
    exactly):

    | | total (tied head once) | embedding | non-embedding | trunk |
    |---|---|---|---|---|
    | **d 1,536, L 30 (approved)** | **1,035,041,296** | 196,608,000 | **838,433,296** | 837,888,000 |
    | d 1,536, L 28 | 978,386,960 | 196,608,000 | 781,778,960 | 781,234,176 |
    | d 2,048, L 15 (5 attention layers, 1 anchor) | 1,007,510,288 | 262,144,000 | 745,366,288 | 744,693,760 |

  - **The fallback, ~700M** (Code A's count, 2026-12-24; Cowork took it at 13:04, checking both sums): d 1,280, L 27,
    20 query heads of 64 over 5 key-value heads, **688,018,192 parameters in all, 524,178,192 outside the
    embedding**. Attention on every third layer: layers 0, 3, ..., 24 (9 layers). The anchors are the 3rd, 6th and 9th
    attention layers, so **layers 6, 15 and 24** again, at 2,048 tokens; the other 6 keep 512. Everything else is the
    approved shape's (SwiGLU ×3, conv 4, the SiLU gate, highway off, the 128k head tied). Beside it at d 1,280:
    L 24 629.8M, L 30 746.2M, L 33 804.4M.

  - **S = 2,048**, the anchor window, since the planning prompts average about 1,240 tokens.
  - **The base line read stays comparable.** The 450M's 2.2265 is `train_base.evaluate`: 8 fixed, evenly spaced
    1,024-token windows from each source's held-out tail (`_holdout.json`), weighted by the stable phase's mix
    probabilities. The 1B's final weights are read the same way once, at S 1,024, on the same windows and the same
    13 sources' weights (`CB_S=1024`, `CB_EVAL_WINDOWS=8`). Its own evaluations during the run, at S 2,048, are
    logged beside, not compared.
- **Guard 1** (2026-12-24): the compiled attention (flex_attention and Triton) needs CUDA. Torch at home is a CPU
  build and the home card runs on Vulkan, so the check opens the rented hour.
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:**
- **Row 1, the rule binder, read once on the test set** (Code A, 2026-12-23; Cowork 18:39's go).
  - **How:** a clean worktree at `d2faab7`, whose `cubbyllm/` is identical to `b42cc4f`. The glossary and the concepts
    on, the lexicon off. The set's sha256 (`9dddfcd9…`) was checked first. Log:
    [`schema_plan_0144_binder_test_2026-12-23.json`](../../validation/logs/schema_plan_0144_binder_test_2026-12-23.json).

    | | count |
    |---|---|
    | answerable, planned right | **211 of 425** (50%) |
    | answerable, refused | 199 |
    | no plan, refused right | **144 of 175** |
    | "the files disagree" (all on two-things samples) | 12 |
    | **wrong** | **20** |
    | of which one of the values that fit (10 two things, 8 two attributes) | 18 |

  - **By language pair** (answerable samples planned right):

    | | right |
    |---|---|
    | English on English | 96 of 141 (68%) |
    | French on French | 72 of 156 (46%) |
    | English on French | 30 of 72 (42%) |
    | French on English | 13 of 56 (23%) |

  - **By family:** Q3 (the row by its name) 123 right, 15 wrong. Q6 (a noun phrase or an imperative) 88 right,
    5 wrong; 176 of its answerable samples were refused.
  - **The two wrong that aren't a fitting value:**
    - **A real cross-language wrong:** an English "Location" asked of a French firm's supplier. The binder bound
      the email column, not the city ("Municipalité").
    - **A borderline one:** a French "amount due" asked of a contractor's row. The binder read "montant" as the
      kind asked and bound the row's only amount column (the fee). The generator's truth is "no attribute": a fee
      isn't an amount due.
    - Both stay wrong, as registered.
  - **What it says:**
    - On generated firms built with look-alike tables, the rule binder speaks a wrong value: 20 of 600, against 0
      of 197 value replies on the real held-out firms. 18 of the 20 are a look-alike's value.
    - Refusals come mostly from a word left over (111) and no attribute (69).
    - **The bar a trained planner must clear on this set,** beside the real line: more than 211 right, and fewer
      than 20 wrong, with fewer one-of-the-fitting-values among them (Cowork's line for one side).
    - The real line is unchanged: more N than the rule binder on the held-out firms, in English and in French
      each, with 0 wrong.
  - **Nothing was fixed after the read.**
- **Row 2, the seat as mounted, read once on the test set** (Code A, 2026-12-23).
  - **How:**
    - `seat_plan_0144.py` at `1536683` in a clean worktree, under the card's lock: about 20 minutes, 600 samples,
      prompts of about 1,240 tokens on average.
    - The seat is the cubby preset's `base450m_entity_0109` with `emitter/cubby450m_s0_entity` in the talk role,
      greedy, 48 tokens.
    - It was asked for `file | key | column` or `refuse: <reason>`. Its answers were bound to a cell only if the
      firm has that cell, then certified the same way as row 1's.
    - Logs: [`schema_plan_0144_seat_answers_2026-12-23.jsonl`](../../validation/logs/schema_plan_0144_seat_answers_2026-12-23.jsonl),
      [`schema_plan_0144_seat_test_2026-12-23.json`](../../validation/logs/schema_plan_0144_seat_test_2026-12-23.json).
  - **Planned right: 0 of 425. Wrong: 0.** It never named a cell.
    - Every answer is a form of "refuse", echoing the instruction ("refuse: no_thing | column.", "refuse | key |
      column."). So its 175 "refused right" are refusals of everything, not a reading.
  - **The seat can't plan over a handed schema,** as Code C's probe found it can't read a request (0145). The
    planner row needs training: that is 0144's shard, on Nick's yes.
- **Guard 2a: the tied arm's start** (Code A, 2026-12-24).
  - **The cause, measured** (one forward on untrained weights, on the CPU, uniform random ids;
    [`first_loss_0144_2026-12-24.json`](../../validation/logs/first_loss_0144_2026-12-24.json),
    `validation/first_loss_0144.py`):
    - Before the fix, at the pilot's shape, the tied arm's top logit was **the input token itself at 100% of
      positions**, with logit 22.63 = √512. The other logits' spread was 1.07.
    - The shared table kept `nn.Embedding`'s N(0, 1) rows (norm √d). h carries the input token's own row through
      the residual, so the tied head (1/√d) scores that token at |e|²/√d = √d. The first loss was √d, not ln(V),
      and it grows with the width (√1,536 = 39 at the approved shape).
    - 0143's own runs: none (its bake-off never ran), so nothing trained started this way.
  - **The fix** (`cubbyllm/model/build.py`): the shared table is scaled by 1/√d in place at build, tied arm only,
    so no random draw moves (0143's RNG-order test holds) and a loaded checkpoint replaces it. Tests:
    `tests/model/test_tied_start_0144.py` (the first loss within 0.5 of ln(V) at d 128 and 256; the input token
    not the top logit; rows of norm about 1; the head still shares the table; the unscaled table reproduces the
    defect; the separate-tables arm untouched).
  - **The first loss after the fix** (ln V = 11.760; S 512):

    | shape | tied: loss, gap | separate tables: loss, gap |
    |---|---|---|
    | pilot, d 512, L 8 | 11.763, +0.003 | 11.853, +0.094 |
    | approved, d 1,536, L 30 | 11.760, +0.001 | **12.270, +0.510** |
    | fallback, d 1,280, L 27 | 11.760, +0.001 | 12.157, +0.397 |

    - **The separate-tables arm misses the gate at the approved shape by 0.01.** Its head draws N(0, 0.02²), so
      its spread is 0.02·|h| and grows with √d (0.49 at d 512, 1.00 at d 1,536). It's the comparison arm, not
      the run's, and its build is pinned weight for weight, so it is reported, not changed.
  - **It still learns** (60 CPU steps on real tokens, pilot shape, S 256, batch 4, the trainer's optimizer;
    [`tied_steps_0144_2026-12-24.json`](../../validation/logs/tied_steps_0144_2026-12-24.json),
    `validation/tied_steps_0144.py`). Held-out loss at steps 0 / 20 / 40 / 60:
    - tied as before the fix: 22.21 / 13.75 / 10.64 / 9.89;
    - tied as built now: 11.76 / 9.55 / 8.89 / 8.60;
    - separate tables: 11.87 / 9.27 / 8.74 / 8.62.
  - **The card:** `CB_NO_GRILLY=1` makes the VSA facade take its numpy path without importing grilly, whose
    Vulkan core takes the card. The numpy path is pinned equal to grilly's (`tests/ops/test_vsa.py`), and the
    model build never calls the VSA's algebra (`tests/ops/test_no_grilly_0144.py`), so the flag can't change a
    weight. Both probes ran with no grilly import attempted.
  - **The validation pass through the fused loss** (`bc84228e`, `fused_ce.token_losses`): three pilot steps through
    the whole trainer at `bc84228e` peaked at **6.71 GiB private, val included** (18.0 before). First losses 11.760,
    11.735, 11.664, against ln V = 11.760. No grilly import across the run (`CB_NO_GRILLY=1` and an import blocker).
  - **The 30-step check, one arm a process** (Cowork, 14:55;
    [`tied_steps30_0144_2026-12-24.json`](../../validation/logs/tied_steps30_0144_2026-12-24.json)). Pilot shape,
    S 256, batch 4, real tokens; loss at steps 1 / 10 / 20 / 30, train then held-out (held-out at 0 / 10 / 20 / 30):

    | arm | train | held-out | peak |
    |---|---|---|---|
    | tied, table as before the fix | 22.65 / 16.48 / 12.29 / 11.51 | 22.19 / 15.90 / 12.79 / 11.27 | 4.55 GiB |
    | tied, as built now | 11.76 / 10.99 / 8.95 / 8.24 | 11.76 / 10.59 / 9.04 / 8.21 | 4.55 GiB |
    | separate tables | 11.88 / 10.36 / 7.90 / 7.89 | 11.89 / 9.81 / 8.22 / 8.01 | 5.55 GiB |

    - At 30 steps the fixed tied arm trails the separate-tables arm by 0.20 held-out. The 60-step run above had them
      even at step 60 (8.60 against 8.62) and the tied arm behind at 20 and 40 (0.28, 0.15). Each held-out is 2,048
      tokens, and the two runs drew different batches. The separate-tables arm has 65.5M more parameters at this
      shape (its own head).
  - **A separate-tables shape near the approved size** (Cowork, 14:55; `build_model` on the meta device): d 1,536,
    **L 23**, the same heads (24 of 64 over 6), **1,035,742,992 parameters** (0.70M over the tied approved shape):
    embedding 196,608,000, head 196,608,000, the rest 642,526,992 (trunk 641,983,488). L 22 is 27.6M under, L 24
    29.0M over. At L 23 the attention layers are 0, 3, ..., 21 (8), so only two anchors (layers 6 and 15).
  - **The locks:**
    - `validation/train_base.py` takes the card's lock at its entry and exits naming the holder when another job
      holds it; it releases it at the end, also on a failure. `CB_CARD_LOCK=0` for a machine of its own
      (`tests/validation/test_train_lock_0144.py`).
    - A full suite run (`python -m pytest tests`) takes it too; a narrower run doesn't; `CB_SUITE_LOCK=0` skips it
      (`tools/suite_lock.py`, `tests/conftest.py`, `tests/test_suite_lock_0144.py`). `CB_NO_GRILLY=1` can't make the
      suite card-free: tests reach grilly through `cubbyllm.ops` (the seats, the GIF), some by a grilly2
      subprocess no in-process switch can block.
    - The two probes take no lock: both stay under 8 GB (6.6 GiB at most) and never import grilly.
- **The pair draws the same batches and held-out for both arms** (Cowork's requirement, 15:43): **the trainer needs
  no change.** A training batch is a function of (`CB_SEED`, step, micro, phase) alone, and the held-out windows are
  fixed. The phase follows the decay start, which is `CB_STEPS × (1 − CB_DECAY_FRAC)` when `CB_STEPS` is set; left
  at 0, the trainer sizes the run from each arm's measured speed, and two arms of different speeds would change
  phase at different steps. **So the run kit sets `CB_STEPS`, `CB_SEED`, `CB_MICRO`, `CB_TOKENS_PER_STEP`, `CB_S`
  and the corpus the same for both arms.** Pinned by `tests/validation/test_pair_batches_0144.py`: two corpora with
  one seed draw the same windows with a tied and a separate model built between the draws; two real trainer runs of
  the two arms at `CB_STEPS=10` log the same phase at every step.
- **Guard 2, the CPU pilot: met** (Code A, 2026-12-24 16:10 to 12-25 00:10; log
  [`pilot0144_2026-12-24.json`](../../validation/logs/pilot0144_2026-12-24.json), every logged step in
  [`pilot0144_metrics_2026-12-24.jsonl`](../../validation/logs/pilot0144_metrics_2026-12-24.jsonl)). The pilot shape
  (d 512, L 8, tied, 90.6M) from `5b10f642`, `CB_NO_GRILLY=1` (grilly never imported) and `CB_CARD_LOCK=0`.
  - **The resume:** a hard kill at step 33 and a restart from the step-30 checkpoint; step 31 carried on (loss
    11.526 at learning rate 6.2e-5, after 11.493 at 6.0e-5), on the same batches.
  - **Sized at step 70:** 39.9 s a step, 681 steps; the warm-up ends at 300 and the decay starts after 544, as
    sized (logged at 310 and 550, one log line every 10 steps). Train loss: 11.76 at step 1, 9.94 at 50, 7.97 at 100,
    6.91 at 300, 6.19 at 500, 5.89 at 680.
  - **Validation (mix):** 6.953 at step 250, 6.042 at 500, **5.708 at 681**. Facts 5.41, 4.73, 4.32; books 7.22,
    6.67, 6.45.
  - **No NaN or inf loss.** Peak memory 6.71 GiB private in both sessions, the checkpoint saves included. 204 to
    452 tok/s, median 404, the slowest windows holding a validation. The final checkpoint is 362,605,938 bytes;
    the resume and stable-end checkpoints are 1.09 GB.
  - **Found on the way:** a session resumed before the run was sized got a fresh `CB_HOURS` budget. It is fixed in
    the trainer (the budget less `hours_before`), pinned by `tests/validation/test_hours_resume_0144.py`. Without the
    fix the test's resumed run sizes itself to 893,127 steps; with it, to end at once.
  - **Not measured:** the served brain's night beside the pilot. No brain server was up, and the stack's config
    sets no `CB_NAPS`.
  - **Needle recall at 1,024 and 2,048** (the guard's last item; Code A, 2026-12-25 00:33 to 00:39; log
    [`needle_pilot0144_2026-12-25.json`](../../validation/logs/needle_pilot0144_2026-12-25.json),
    `validation/exp_needle_forward.py` on the pilot's final checkpoint). 8 trials a cell, the true answer against 7
    distractors (chance 12.5%), depths 0, 50 and 100%:
    - trained: 0.0 / 25.0 / 12.5% at 1,024 tokens and 12.5 / 12.5 / 12.5% at 2,048;
    - the shuffled-needle control: 0.0 / 12.5 / 0.0% and 12.5 / 12.5 / 12.5%.
    - **At chance, as expected at 11M tokens:** the same reading as the copy loss (11.78, near ln V). One token
      (`3092`) wins 16 of 48 trials in the trained model and 14 of 48 in the control: the head's prior, not a
      recall. Not a gate at this size; a watch line for the rented run, with the copy loss.
- **The run kit and launch sheet for the first small rented session** (Code A, 2026-12-25; Cowork's 00:29 item 1;
  `docs/RUNKIT_0144.md`, `validation/pod/kit_0144.py`, `kit_0144_checks.py`, `kit_0144_train.py`,
  `kit_0144_plan.json`). Nothing is launched; the ceiling in the plan is `null` until Nick writes it, and the kit
  refuses to start without it.
  - **Built on 0045's pod runner:** its state file, its sha256-checked fetch, its kernel tests and its slot uploader.
    `pod_remote.py` gains an S3 remote: credentials from boto3's chain (the instance's role), no key anywhere.
  - **The build check first:** the driver at R570+, a torch built for CUDA 12.8+ naming `sm_120`, capability 12.0,
    at least 90 GiB, and one bf16 matmul on the card. Any failure ends the session in words, before anything is
    fetched. `python validation/pod/kit_0144_checks.py build` runs it alone on the box.
  - **The stop, by the clock, outside the trainer:** the session's hours are the ceiling over the price.
    - A box counts from its boot, so its launch and setup are billed too. The hours are carried across boxes in
      the state, written at least every 5 minutes.
    - No phase starts once the hours are spent, less a 30-minute reserve for the last upload.
    - Each arm's trainer gets the hours left, less the later arms' share, as its wall limit.
    - An OS shutdown at the ceiling is scheduled at the start: the stop if the kit itself hangs.
  - **The budget's alarms at 50, 80 and 100%:** `kit_0144_checks.py budget <ceiling> <folder>` writes the two files
    and the `aws budgets create-budget` line for Nick. The shape is from AWS's API pages: `FilterExpression` and
    `Metrics`, not the deprecated `CostTypes`. Those pages don't list the `RECORD_TYPE` values that leave credits
    out, so the sheet checks the budget's actual against the bill after the first hour.
  - **Step 4a (`--until rate`):** benches the approved shape at S 2,048 and S 1,024, the fallback, and flex on.
    Then a 60-step resume check at the approved shape: a hard kill at its first slot, then a rerun. It must resume,
    every loss finite, the last losses under the first.
  - **The pair:** one set of settings, written once (`CB_STEPS` from the slower arm's rate, the smaller micro, seed,
    tokens a step, S, schedule, corpus). It refuses to start if the arms differ on any of them. The stable phase's
    end goes to S3 as soon as it is written.
  - **Proposed for Cowork, in the plan:**
    - the pair at d 768, L 12: tied 182.5M against separate 280.8M, the same 84.2M trunk;
    - `hours_each` left `null`, so the arms split the hours left; set it to leave room for 0146's arms.
  - **Tests:** `tests/validation/test_kit_0144.py`, 10 tests.
    - The build check's six refusals.
    - The clock across a restart and a new box; the stop at a spent ceiling.
    - The budget's files.
    - The S3 remote on a fake client, listing past a page.
    - The pair's shared settings.
    - The whole session on a tiny CPU shape: every phase, the resume check passing, both arms' finals and
      stable-phase ends on the remote, the same schedule at every step.
- **Step 4b's mix, proposed for Cowork** (Code A, 2026-12-25; Cowork's 00:29 item 2;
  [`validation/builders/mix_0144.json`](../../validation/builders/mix_0144.json), written by `mix_plan_0144.py`).
  Every source is listed with its tokens, licence class, world line and share. Shares are shown at the size rule's
  15.05B tokens; step 4a's rate replaces that budget.
  - **Licences, read from each card:** open (ODC-By, CC BY 4.0, Apache-2.0, CC0); share-alike (Wikipedia, Wikibooks,
    FactSense); held, not cleared (the three book shards, and Infini-News's article text); model-written.
  - **Two classes the order doesn't have:**
    - "agreement": NVIDIA's training-only terms (CC-v2, CC-Math, Pretraining-Code, and 0109's `math`);
    - "unstated": no licence on the card (`nemotron_qa`, TWTEval, `pretrain_ext`).
  - **`unified` holds seven classes in one shard,** with no per-file offsets. To drop a class from it, `unified`
    must be re-tokenized by file.
  - **Option (a), the order's:** the pinned weights scaled to make room for the new shards. At 15B tokens that reads
    `entities` 3.2 times, `plans` 4.2 times and `convs` 7.4 times. **Option (b):** each of those held to 2 passes,
    with the rest given to the 13.
  - **The facts share at 8%:** about 1.0M facts, so K is about 166,000 entities. A fact sentence is 9.7 tokens in
    English and 12.1 in French, measured on the pilot's 6,052 facts with stand-in subject labels.
  - **Kept out:** every held and spent set of 25 orders' groups, by name and rule.
  - **Waiting on inventories:** the conversation inventory (item 6) and the creative inventory (step 3) give their
    shares' tokens.
  - **Dolly-15k stays out:** 0077 keeps it as a test set.
- **Cowork's 01:18 rulings applied, and the sheet's two additions** (Code A, 2026-12-25):
  - **The plan:** `hours_each` is 3.0 in `kit_0144_plan.json`, and the pair's arms are marked approved.
  - **The code, without GitHub:** `kit_0144_checks.py code <commit> <dir>` writes `git archive` of one commit,
    without `validation/logs`, with a `.sha256` beside it. It goes under `code/` in the session prefix, which the
    role already reads. On `9c8fff3e` it is 36.9 MB; `sha256sum -c` passes, and `git get-tar-commit-id` reads the
    commit back.
  - **The lifecycle rule:** `kit_0144_checks.py lifecycle <prefix> <dir> [days]`. `inputs/` expires after 14 days,
    and a half-done upload is aborted after a day. The weights never expire.
  - **The launch sheet:** says the `put` replaces the bucket's whole lifecycle, so the `get` line runs first. After
    the weights are home and their sha256 match, Nick removes `inputs/` by hand; the role cannot delete.
  - **Tests:** two new kit tests (the archive on a temporary repo; the lifecycle's rules).
    `test_pod_runner.py` and `test_kit_0144.py`: 18 passed, under the card lock.
  - **The maths share (Cowork's question):** `math` is 0 by order 0115: Nick gave its 5% to `plans` for the 450M's
    continuation, and the manifest carried 0109's shares forward.
    - `unified`'s four maths files are 33.8% of it, 2.15B tokens; the 11 files sum to 0.989 of the shard, so they
      went in whole ([`unified_tokens_0144_2026-12-25.json`](../../validation/logs/unified_tokens_0144_2026-12-25.json)).
    - Under option (b), maths is 9.4% of the mix: 7.4% inside `unified`, 2.1% `plans`, 0 `math`. Under (a), 10.3%.
    - The manifest now holds each of `unified`'s files with its tokens, the maths shares, and the rulings.
  - **The rename (`9c8fff3e`):** pushed only after the full suite passed at that commit, from the clean worktree:
    3,520 passed, 67 skipped, exit 0
    ([`suite_rename0144_2026-12-25.txt`](../../validation/logs/suite_rename0144_2026-12-25.txt)).
- **The two inventories, and the screen's size** (Code A, 2026-12-25; Cowork's 01:18 "next, in order"):
  - **Conversation** (item 6; [`conv_inventory_0144_2026-12-25.json`](../../validation/logs/conv_inventory_0144_2026-12-25.json),
    `validation/builders/conv_inventory_0144.py`; licences read from each card).
    - **61.9M tokens can go in:** share-alike 9.5M (Topical-Chat train, DiaBLa, Claire's CC BY-SA subsets);
      non-commercial 14.8M (ESConv, Claire's 13 CC BY-NC-SA subsets); open 8.0M (OASST2, English and French);
      model-written 29.5M (SystemChat-2.0 by SmolTalk, French Alpaca, HF's everyday chats, all Apache-2.0).
    - **Out:**
      - Topical-Chat's valid and test files (the held pool's source);
      - MENTOS (its text is ESConv's supporter turns with their context, ten times over);
      - Québec's test sets;
      - Claire's OTG (its card says to contact the authors first) and Claire's test splits;
      - chatbot_arena's model turns (each model's terms);
      - Nick's affect sets (`affect_from_convos` is lines from his own chats).
    - **For Cowork:** chatbot_arena's people's turns, 1.8M tokens. Its card says "cc" and no version.
    - **0079's 974 done chats** (2.1M tokens) are already 0109's `convs`.
    - **The share:** `conversation_new` at 1% is 150.5M tokens, 2.43 passes. **0.82% is the most at 2 passes**
      or fewer, so 2% isn't reachable.
  - **Creative** (step 3; [`creative_inventory_0144_2026-12-25.json`](../../validation/logs/creative_inventory_0144_2026-12-25.json),
    `creative_inventory_0144.py`). Each Gutenberg id counts once; 1,315 copies across folders were skipped.
    - **The disk has no publication year.** A text counts as before 1929 only when Gutenberg marks it free and
      everyone named on it, translators included, died before 1929.
    - **That gives 55.5M tokens in English and French** (600 files). Gutenberg's US public domain with someone
      who died later, or with no death year, adds 44.8M.
    - **Out:** 116.8M tokens not from Gutenberg (the collections' books, the screenplays); 32M in other languages;
      a few copyrighted files.
    - **The share:** 3% is 451M tokens, which reads the certain part 8.1 times (4.5 with the wider tier). At 2
      passes: 0.74%, or 1.33% with the wider tier.
    - **These texts are already in the pinned `books` shard,** without a world line (`corpus_manifest`: the domains
      folder's fiction, poetry and drama). A creative shard reads them again.
  - **The screen of the 13, sized:**
    - **What the 1B's reads use that is public:** BLiMP and the Destination B2 book (grammar).
      - BLiMP: 0 of 67,000 in the 7.6B tokens the 450M read (0100).
      - The book: its copies were quarantined before the cache was built, and 0 of 20 runs were found (0095).
      - Neither was run against the full 13.
    - **The sets the served reads use:** GSM8K and MATH test, IFEval and IFBench, Mintaka test, WebQuestions test,
      NQ validation, SimpleQA, GPQA. The trunk proposes and the VM decides, but a trunk that saw an answer is
      still a leak.
    - **The match:** 0100's scanner (`exp_0100_contam.py`). It finds 13-token runs, with a 64-bit rolling hash
      looked up in the sets' sorted hashes, and whole normalised sentences of five words or more. It reports a
      document by its `</s>` bounds.
    - **The scope:** the 13's training regions, 17.72B tokens (`token_cache` on the data disk), plus `c3`'s five
      fixed-share shards, 1.98B: 19.7B tokens in all.
    - **The time:** 0100 measured 7.6B tokens in 3,901 s on 5 workers (1.95M a second), so about 2.8 hours on 5
      workers, CPU only, reading 79 GB. It needs no card.
    - **The remedy:** the staging step for the upload copies each shard without the flagged documents. No
      re-tokenization; the new corpus gets a new hash.
- **The screen of the corpus: done** (Code A, 2026-12-25 03:44 to 05:12. Log `validation/logs/screen_0144_2026-12-25.json`; drop list `screen_0144_drop_2026-12-25.json.gz`):
  - **Scanned:** every training token the run reads, 19.40B. That is the 13's training regions (17.72B) and c3's four fixed shares that (b) reads (1.69B). No passage was cut.
    - 5 workers, CPU only: 5,251 s at 3.7M tokens a second, peak 3.11 GB.
  - **To leave out at staging:** 278,900 passages, 41.6M tokens, **0.214% of the corpus**.
    - `unified`: 30.7M tokens, 0.48% of it, almost all MATH's.
    - c3's `plans`: 1.40M, 0.91%.
    - `fineweb_edu`: 3.28M. `wiki_full`: 2.70M. Every other source is under 0.8M.
  - **How they matched** (Cowork, 03:50): 15,307 passages by a whole sentence; 263,593 by 13-token runs only, 257,928 of those for MATH.

    | Set | Items | By a sentence | By runs | Either | Share | Passages: sentence / runs only | Top 10's share |
    |---|---:|---:|---:|---:|---:|---:|---:|
    | BLiMP | 67,000 | 0 | 0 | 0 | 0.0% | 0 / 0 | |
    | QFrBLiMP | 1,761 | 1 | 1 | 2 | 0.1% | 1 / 1 | 1.00 |
    | MultiBLiMP-fr | 2,548 | 151 | 370 | 512 | 20.1% | 100 / 894 | 0.87 |
    | the B2 book | 806 | 8 | 4 | 12 | 1.5% | 19 / 3 | 0.91 |
    | GSM8K (test and dev) | 1,648 | 89 | 58 | 143 | 8.7% | 10,330 / 171 | 0.74 |
    | MATH test | 5,000 | 647 | 2,768 | 3,018 | 60.4% | 3,610 / 257,928 | 0.22 |
    | IFEval | 541 | 48 | 72 | 102 | 18.9% | 927 / 3,511 | 0.46 |
    | IFBench | 300 | 3 | 14 | 16 | 5.3% | 175 / 786 | 0.99 |
    | WebQuestions test | 2,032 | 9 | 0 | 9 | 0.4% | 9 / 0 | 1.00 |
    | NQ validation | 3,610 | 2 | 3 | 5 | 0.1% | 68 / 11 | 1.00 |
    | SimpleQA | 4,326 | 2 | 120 | 122 | 2.8% | 2 / 802 | 0.79 |
    | Mintaka test (en, fr) | 4,000 | 53 | 16 | 68 | 1.7% | 68 / 119 | 0.85 |

    - "Items": an item counts once in "Either". "Top 10's share": the share of a set's (item, passage) pairs held by its 10 most-found items.
  - **What the counts say:**
    - **MATH: 3,018 of 5,000 items flagged, nearly all by runs.** Of its passages, 239,301 are in `unified`'s maths files. A 13-token run of LaTeX (a fraction, a boxed answer, a set's notation) recurs across maths texts, and the hits are spread: the top 10 items hold 22%, though one item alone is in 23,505 passages.
      - 647 items match by a whole sentence. That is a leak by any reading.
      - Whatever the runs are, the remedy is the same and cheap: 30.7M of `unified`'s 2.15B maths tokens, 1.4% of them.
    - **GSM8K: 143 items, 10,330 passages by a sentence, 9,980 of them in `plans`** (TinyGSM's synthetic problems). The four most-found items are each in 1,504 to 2,110 passages: a short question sentence that many generated problems share. `plans` loses 0.91%.
    - **IFEval: 102 items, 4,035 passages in c3's `chat`.** One item is in 3,099 passages: a prompt's instruction clause that chat data repeats.
    - **MultiBLiMP-fr: 512 items, 20%, 982 of its passages in `wiki_full`.** Its sentences are short, so a 13-token run or a 5-word sentence of one is common French.
    - BLiMP: 0 of 67,000 again (0100 found 0 in the 450M's 7.6B tokens). The other sets: 6% of items or less.
  - **After the drop,** no item has a match of either kind left in the corpus, so no read needs to leave items out. That holds only for what this match sees: exact runs and sentences, not paraphrase or translation.
  - **Not screened:** GPQA. It isn't on disk, its terms are accepted per account, and no read in the repo uses it. A read on it says so.
  - **The first run was stopped** at 1,167 of 2,437 blocks. Its main process compared the uint64 window hashes as float64, which named near-neighbour items and cost 20 s a block on `unified`.
    - The passages it flagged were right; its counts by item were not, and none is used.
    - The fix casts the query to the table's dtype (`screen_0144.items_of`, with a test of two hashes 1 apart).
  - **The match kinds were added after the run,** from its own scratch, by `screen_0144.py --kinds-into`. It checks the scratch's stamp (a hash of the 93,572 items) and that every block is done.
    - The run's own fields are unchanged.
    - The per-source totals equal the drop list's, passage for passage.
- **Item 6's speed on the home card: a stand-in, not the size rule's figure** (Code A, 2026-12-25 19:53, under the
  card's lock; Cowork's 19:27 yes. Log [`decode_standin_0144_2026-12-25.json`](../../validation/logs/decode_standin_0144_2026-12-25.json),
  script `validation/bench_decode_0144.py`):
  - **What ran:** grilly2's present Cubby model (`066a5f5`), the 450M's model, built at each shape's d, L and heads,
    attention every third layer and `ffn_mult` 3, on random weights. It has full key-value heads, one 512 window,
    MinGRU without the conv or the output gate, and a separate head. Its matmul weights are 4.2% over base-v2's
    trunk at either shape; the head and the layer count are the same. base-v2's conv taps and gate are missing.
  - **Method, 0071's:** greedy, batch 1, no EOS, (t(65) − t(1)) / 64, the median of 5 rounds, prompts of 32 and
    1,024 tokens interleaved. float32, then int8 weight-only in place (every Linear, the head included).
  - **The stand-in's ms a token** (prompt 32 / prompt 1,024):

    | stand-in for | params (stand-in) | float32 | int8 |
    |---|---|---|---|
    | the approved 1B (d 1,536, L 30) | 1,267.0M | **25.14 / 25.70** | **15.99 / 15.69** |
    | the ~700M fallback (d 1,280, L 27) | 874.0M | **18.47 / 18.63** | **13.32 / 13.44** |
    | the 450M's own shape (the control) | 576.3M | 22.02 / 22.35 | 14.40 / 14.32 |

  - **The control** gives 22.02 ms against 0071's 22.35 (the real export, 2026-11-12), so the card and the path are
    as they were. Rounds spread by at most 1.5 ms within an arm (int8's first rounds), 0.8 ms in float32.
  - **What it says:** decode on this card is bound by dispatches, not bytes. The fallback, with 27 layers, is faster
    than the 450M with 32, though it has 1.5 times the parameters. The 1B stand-in, with 2.2 times the 450M's
    parameters, is 14% slower.
  - **Not measured here:** base-v2's own extra ops (the conv's taps, the gate, the GQA repeat) and its anchors'
    2,048-token rings. The real figure comes from the port (`code-a/0144-base-v2` in grilly2, local), after parity at
    d 512, L 8.
- **Item 6's speed on the home card: base-v2 itself, the line's read** (Code A, 2026-12-25 21:15-21:18, under the
  card's lock. Log [`decode_base_v2_0144_2026-12-25.json`](../../validation/logs/decode_base_v2_0144_2026-12-25.json)):
  - **What ran:** base-v2 ported to grilly2, at the approved shape and the fallback, on random weights. The port is
    grilly2 `c7ae6f5`, on the local branch `code-a/0144-base-v2`; the bench is CubbyLLM `0ba9b7df`, from a clean
    worktree. The control is the 450M's own shape. The port has GQA, the three anchors at 2,048 and 0108's MinGRU
    (conv 4, the SiLU gate, the trimmed SwiGLU). The head is written untied, as the export writes the tied table,
    so the parameter count shows it twice: 1,231.7M and 851.9M here, for 1,035M and 688M.
  - **Parity before it:** the logits match CubbyLLM's own torch model through the export. At d 512, L 8 the
    largest difference was 4.46e-3, against a bound of 1.36e-2; decode against the forward, 6.6e-4. Breaking any
    piece fails it (`tests/model/test_export_grilly_v2.py`, `0ba9b7df`).
  - **Method:** 0071's, as the stand-in's: greedy, batch 1, no EOS, (t(65) − t(1)) / 64, the median of 5 rounds,
    prompts of 32 and 1,024 interleaved, float32 then int8 weight-only.
  - **Quiet:** Code B and Code C were warned at 21:14. No other session's job ran, polled every 5 seconds from
    21:15:51 to 21:18:23. The control gave 22.38 ms, against 0071's 22.35.
  - **ms a token** (prompt 32 / prompt 1,024; ratio to the control's float32 at 1,024):

    | shape | float32 | int8 |
    |---|---|---|
    | the approved 1B (d 1,536, L 30) | **31.78 / 31.97 (1.43)** | **24.28 / 24.48 (1.09)** |
    | the ~700M fallback (d 1,280, L 27) | 24.62 / 25.09 (1.12) | 20.72 / 20.44 (0.91) |
    | the 450M's shape (the control) | 21.97 / 22.38 (1.00) | 15.14 / 14.91 (0.67) |

  - **Against the line** (1.5 times the control's float32 at prompt 1,024 = 33.57 ms): **the 1B passes in
    float32, at 31.97 ms (1.43), and in int8, at 24.48 ms.** Its int8 against the control's int8 is 1.64,
    reported and not judged. Rounds spread by at most 1.5 ms within an arm.
  - **The two void reads,** kept in the same log with their reasons:
    - 20:00, beside Code B's reserve read and a test suite: control 25.50; the 1B 37.57 float32, 28.31 int8.
    - 20:57, beside Code C's suite (20:57:30 to 21:04:05): control 23.28; the 1B 33.64, 26.30.
  - **Against the stand-in:** base-v2 costs 1.43 times the control, where the stand-in cost 1.15. Its extra small
    ops on the 20 MinGRU layers (the conv's step, the gate, the projection's narrows) each add a dispatch, on a
    card where decode speed follows dispatches. The lever, fusing the conv step and splitting the projection once,
    comes next on the same branch, parity first. It reports beside this figure and does not re-judge it.
- **The lever: the MinGRU step as one fused kernel, read beside the line's figure** (Code A, 2026-12-25 21:35-21:38,
  under the card's lock. Log [`decode_base_v2_fused_0144_2026-12-25.json`](../../validation/logs/decode_base_v2_fused_0144_2026-12-25.json)):
  - **What changed:** grilly2 `ec840b7`, on `c7ae6f5`'s port, on the local branch.
    - The conv, the recurrence and the gate run as one `_C.fused` kernel, the graph `grilly.compile` builds, with
      its node list built once per layer.
    - The past values are a list per layer, so the shift copies nothing, and the taps are read once.
    - The step is the projection, four reads and that kernel, where it was about 33 ops.
    - The 450M's own path is unchanged.
  - **Parity before it:** CubbyLLM's export test through the port (`2d89cf28`) gives the same largest differences
    as the op-by-op step, to the digits printed (d 512, L 8: decode against the forward 6.60e-4). grilly2's tests
    pass: 9 for base-v2 (two new: selected rows, and later tokens reuse the step's kernel) and the 450M's 31.
  - **Quiet:** warned at 21:34, after Code C's seat diagnostic. Nothing else ran from 21:35:54 to 21:38:12. The
    control gave 22.38 ms, as at 21:15.
  - **ms a token** (prompt 32 / prompt 1,024; ratio to the control's float32 at 1,024), with the line's read
    beside it:

    | shape | float32, fused | float32, line's read | int8, fused | int8, line's read |
    |---|---|---|---|---|
    | the approved 1B | **26.17 / 26.65 (1.19)** | 31.78 / 31.97 (1.43) | **18.28 / 18.02 (0.81)** | 24.28 / 24.48 (1.09) |
    | the ~700M fallback | 19.93 / 19.76 (0.88) | 24.62 / 25.09 (1.12) | 15.33 / 15.49 (0.69) | 20.72 / 20.44 (0.91) |
    | the 450M's shape (control) | 22.46 / 22.38 (1.00) | 21.97 / 22.38 (1.00) | 15.06 / 14.74 | 15.14 / 14.91 |

  - **What it says:** the fused step takes 5.3 ms a token off the 1B in float32 (17%) and 6.5 ms in int8 (26%).
    In int8 the 1B decodes faster than the 450M does in float32 today. It does not re-judge the line; the line was
    read at 21:15 and is met.
- **A trained checkpoint into grilly2** (Code A, 2026-12-25, `6070b889`; Cowork's 21:40): the trainer's own file
  goes through `export_base.py`, into grilly2 by the seat's loader, held to the torch model's logits.
  `tests/model/test_export_ckpt_0144.py` gives the largest logit difference, prompt / decode against the forward:
  - the tied arm, resume form: 3.7e-6 / 1.7e-6;
  - the separate arm, final form: 2.4e-5 / 2.6e-5;
  - a run with 0146's head: 4.8e-6 / 8.4e-6, with the head's tensors left out and named in `config.json`'s
    `source.left_out`;
  - and a head checkpoint whose trunk does not match is refused.
  - Found on the way, both fixed: a 0146 checkpoint could not be exported (`load_base` refuses its parameter
    count, so `export_base.load_trunk` loads the trunk by position, every shape checked). And `source.tokens` was
    always empty: the exporter read `tokens`, and the trainer writes `tokens_seen`.
- **The kit at the approved shape, offline** (Code A, 2026-12-25; Cowork's 21:52. Log
  [`kit_sizes_0144_2026-12-25.json`](../../validation/logs/kit_sizes_0144_2026-12-25.json), from
  `validation/pod/kit_0144_sizes.py`, which counts each run of the plan on the trainer's own model, on the meta
  device):
  - **The checkpoint at the approved shape:** 1,035,041,296 trained parameters (`params_of`), plus the frozen
    router's 99,144 saved beside them. A slot (fp32 weights and AdamW's two moments) is 12.42 GB; a final (no
    optimizer) is 4.14 GB. The 1B trains only in the rate phase's resume check this session. The pair's arms are
    2.19 GB (tied) and 3.37 GB (separate) a slot, and the qFHRR block's runs (d 512, L 8) are 1.09 GB.
  - **The upload against the slot:** the kit assumes no throughput. A slot is rewritten two slots after it lands,
    so its upload has 2 x `CB_CKPT_MIN`. At the plan's 30 minutes, the largest slot that lands this session
    (separate, 3.37 GB) needs 0.9 MB/s. The 1B's 12.42 GB in the long run would need 3.5 MB/s. At the box's 50 Gbps
    line rate, 12.42 GB is about 2 s. In the resume check (2-minute slots), the 1B's slot needs 51.8 MB/s to be up
    before it is rewritten. If it is slower, the copy on S3 can be torn, but nothing reads it: a new box fetches
    slots only for the arm under way (`state["arm"]`), which the pair sets and the resume check does not.
  - **The box's disk:** the g7e.2xlarge has one 1.9 TB NVMe (AWS's G7e page, read 2026-12-25). The session's
    checkpoints, none deleted, come to at most 183.7 GB (196.1 GB while a save is written). The kit's disk check
    keeps a 100 GiB spare (`pod_phases.DISK_SPARE_GB`) above 1.2 times the inputs, which is less than the session
    writes. On this box that cannot bind: it would take inputs of about 1.4 TB.
  - **The micro-batch** stays the box's to bench (the rate phase).
  - **The smoke now trains base-v2** (`kit_0144_train.smoke_plan`). Until now the smoke replaced the plan's base
    with the older tiny trunk, so it trained neither GQA, the anchors, the conv nor the gate. It now takes the
    plan's base with tiny sizes over it: 4 heads over 1, L 7, with one anchor (layer 6), tied in the approved shape
    and the tied arm. The resume, the pair and the qFHRR block run end to end on it (`test_kit_0144*`,
    `test_kit_0146_facts`, `test_pair_batches_0144`, `test_pod_remote`, `test_stage_drop_0144`: 40 passed, under
    the card's lock).
- **The small session's development facts, built** (Code A, 2026-12-25 to 12-26; step 2, approved by Cowork at
  22:43, with the rulings of 23:19 and 23:49. Log
  [`dev_facts_0144_2026-12-26.json`](../../validation/logs/dev_facts_0144_2026-12-26.json), counts only; the shard,
  the questions and the tables are local):
  - **The draw and the facts.** The top 200,000 by Wikipedias, less 0109's 808 held entities, in the seeded hash's
    order (seed 144). The facts were built by the main set's rules for the first 26,000 drawn entities: 24,579 hold a
    fact, 3.13 an entity. The first 21,500 make the tiers and the never-shown; the rest fill the held-out tail.
  - **A bug fixed on the way:** the facts builder never stored the subject's label, and the store's labels op misses
    most entities' own labels, so `not_own_label` did nothing for them. `own_labels` reads the label from the
    entity's names. On the pilot's 6,052 facts it drops none (its 30 taxon names are not their entities' common-name
    labels), and no pilot read rests on them.
  - **The article table,** counted over all the Wikipedia text (7.25 GB English, 6.77 GB French; ruling 4's cap was
    not reached): 54.1% of English labels covered, 40.8% of French.
    - With the table, a sentence needs its subject's article. Before the default, an uncovered subject left about 76%
      of each language's facts with no frame on 2 GB of text.
    - **The default (ruling 4 amended):**

      | class / language | covered | no article | applied | facts added | expected slips |
      |---|---|---|---|---|---|
      | person / en | 815 | 99.51% | yes | 9,565 | 46.9 |
      | person / fr | 913 | 99.23% | yes | 9,225 | 71.0 |
      | Latin taxon / en | 70 | 95.71% | no | | |
      | Latin taxon / fr | 84 | 91.67% | no | | |

  - **What is said:**

    | tier | both languages | English only | French only |
    |---|---|---|---|
    | 30 | 3,881 | 3,660 | 3,306 |
    | 60 | 3,980 | 3,724 | 3,130 |
    | 100 | 3,794 | 3,770 | 3,264 |

    plus 3,803 never-shown facts read. A fact shown in both languages whose French label is missing is counted as
    English only. 31,255 shown facts had no sayable frame and are left out (counted, not read).
  - **The shard:** 26.4M tokens.
    - The tiers' 510,795 documents: 1.86M mentions at 13.45 tokens each.
    - Then the held-out tail: 28,688 documents of 1,601 tail entities' 5,681 facts, 1.43M tokens. That covers
      min(2M, 5% of the shard with its world lines), whichever way staging sizes the held-out.
    - The world line is added at staging (`world_lines_0144`, source `dev_facts` -> reality).
  - **The questions:** 122,164, in the 2 held-out frames of each property and language:
    - shown, same language: 45,523 English and 41,427 French;
    - shown, the other language: 11,495 and 11,622;
    - never shown: 6,398 and 5,699.
  - **The checks, all passed, on the written text:** no held-out frame, no never-shown fact's sentence and no tail
    line among the tier lines; the exposures as counted; the canary at 0; no other model named; no line sharing a held
    or test set's n-gram (58 files: the entity benches, 0120's held routes, 0135, the schema-plan reads,
    AA-Omniscience, WebQuestions and NQ, the firm, request and claims sets).
    - **A bug fixed on the way:** the held sets were keyed by their file name, and many are `set.jsonl`, so all but
      one of each name went unchecked (35 of the 58 files were checked; `07577bdf` had it). Each is now named by its
      path's shortest unique ending, and a test pins that two files of one name are both checked.
    - Left out on the way: 41 facts whose line shared a held set's n-gram (a WebQuestions test answer is an entity's
      name), 68 never-shown facts a namesake's shown fact says word for word, and 113 tail facts.
    - 0018's held entities were never built (that order is open), so there is no list to leave out.
  - **Realized exposures** (Cowork 23:19): `validation/exposures_0144.py` rebuilds every window the trainer drew,
    from its seed (`Corpus.batch`'s own generator; no trainer change), and counts each fact's exposures from the
    lines' token spans (`dev_facts_lines.npz`). The read groups by it with `--realized`, with no line.
  - **Tests:**
    - CPU: `test_dev_facts_0144` (13), `test_dev_facts_fill_0144` (4), `test_core_facts_rules_0144` (6),
      `test_frames_0144`, `test_articles_0144`.
    - Under the card's lock: `test_read_0144_facts` (7), `test_exposures_0144` (4) and `test_stage_sizes_0144` (3).
  - **What the read can say, by kind** (Cowork 01:00): of the shown entities' 63,805 facts, 32,550 are said and
    31,255 are left out (no sayable frame). Left out by kind: taxon 6,401 of 6,990 (92%), event 1,350 of 1,609
    (84%), organisation 3,117 of 4,833 and place 7,491 of 11,613 (65% each), other 8,730 of 15,132 (58%), work 3,259
    of 6,291 (52%), person 907 of 17,337 (5%). Persons are half of what is said (16,430), so the overall rows lean on
    them. Taxa (589) and events (259) are too few to read by tier (about 200 and 90 a tier). 41 said facts have no
    held-out question.
  - **The null read, item 2** (Code A, 2026-12-26 01:30, the CPU pilot's final checkpoint, which never saw a dev
    fact; a seeded sample of 4,000 facts, 13,477 questions, 185 s on 6 threads under the card's lock; log
    [`read_0144_facts_pilot_null_2026-12-26.json`](../../validation/logs/read_0144_facts_pilot_null_2026-12-26.json)):
    exact 0.0 in every row. AUROC 0.503 English and 0.513 French over all; by tier 0.496 to 0.521, about 2,000
    questions a row against about 620 never-shown (one standard deviation is about 0.013). The noise band is ±0.03.
    - **A fix it showed:** a kind's row first read against the never-shown of every kind. That put taxa at 0.29 and
      organisations at 0.62 on a model that never saw a fact: it measured how hard a kind's answers are, not
      exposure. A kind's row and the ended row now read against the never-shown of the same kind (or ended). Person,
      place, organisation and work then sit at 0.46 to 0.53. Taxa and events stay noisy, with few never-shown in the
      sample, and the sample holds no never-shown ended fact.
    - **Read again on the redrawn questions** (Cowork 01:49; 02:47, same checkpoint, sample and settings, 13,447
      questions, 174 s; log
      [`read_0144_facts_pilot_null_redrawn_2026-12-26.json`](../../validation/logs/read_0144_facts_pilot_null_redrawn_2026-12-26.json)):
      - exact 0.0001: one question in 12,043 (a person, tier 60, English) is right, token for token, on a model
        that never saw a dev fact;
      - AUROC 0.504 English and 0.494 French over all, and 0.482 to 0.514 by tier, against 734 and 670 never-shown;
      - by kind, person, place, work and other sit at 0.47 to 0.51. Organisations (0.63 English) and taxa (0.59)
        stay noisy, with few never-shown. Ended facts now have never-shown in the sample: 0.42 and 0.38 on 84.
  - **Item 4a, the six-turn dialogues: the 450M's baseline** (Cowork, 2026-12-26 01:19; `9ad3dbdf`, `f9fadaa9`):
    - **The set:** 50 dialogues of six turns (`validation/builders/dialogues_0144.py`, seed 144), held under the
      benches and never in any mix. sha256 `227ad2ad60d4a574561876db31d994f8a6fa22c8557f82dc7062d533e0d30355`.
      - Turn 1 states a slot (17 names, 17 numbers, 16 places) and turn 2 sets a rule (one sentence, a forbidden
        word, or French).
      - Turns 3 to 5 ask other things, and turn 6 asks for the slot.
    - **The scores** (`validation/read_dialogues_0144.py`):
      - **recall:** turn 6 gives the slot;
      - **repeats:** a reply's 4-grams already said earlier in the dialogue;
      - **rule kept:** replies 2 to 6, by `exp_if_follow`'s checks, as a share of replies and of the dialogues that
        keep it in all five.
    - **The seat** (the baseline): the preset's talk seat (`base450m_entity_0109`, `cubby450m_s0_entity`) with every
      earlier turn rendered by `talk.talk_prompt`, greedy, one draft. Log:
      [`dialogues_0144_450m_seat_2026-12-26.json`](../../validation/logs/dialogues_0144_450m_seat_2026-12-26.json).
      - recall 0.18 (names 0.12, numbers 0.29, places 0.13);
      - repeated 4-grams 0.21 a reply;
      - rule kept in 0.648 of replies, and in all five replies of 0.56 of the dialogues. By rule, replies then
        dialogues: forbidden word 0.95 / 0.82, one sentence 0.89 / 0.78, French 0.013 / 0.
    - **As served** (reported with no line): the full chat turn under the preset's env, as a person gets it today
      (`history_turns = 1`, four drafts at 0.7 under `CB_TALK_CHECKED`, seed 0). Log:
      [`dialogues_0144_450m_served_2026-12-26.json`](../../validation/logs/dialogues_0144_450m_served_2026-12-26.json).
      - **recall 0.0.** That follows from the window: the slot is said at turn 1, and turn 6 sees only turn 5's
        exchange;
      - repeated 4-grams 0.03;
      - rule kept in 0.596 of replies, all five in 0.40 of the dialogues. Forbidden word 0.98 / 0.88, one sentence
        0.72 / 0.28, French 0.013 / 0. The rule is said at turn 2, so it's out of the window from turn 4 on too.
    - **What it says for the 1B:** French on request is never kept, at either row: 1 reply in 75. The slot comes back
      0.18 of the time with the whole dialogue in view. Repeats are a fifth of the seat's 4-grams.
    - The read took about 35 minutes of card under the lock (the seat 9, the served 23, in chunks of ten),
      with notes in B's and C's inboxes. The replies stay local (`replies_450m_{seat,served}.local.jsonl` beside the
      set).
  - **Item 4b, the route count: the 450M's baseline** (`0ae1b51d`; 02:50, under the lock: 0120's route read, arm T,
    on the served harness from a clean worktree, 87 s with the boot; `validation/route_talk_0144.py`, log
    [`route_talk_0144_450m_2026-12-26.json`](../../validation/logs/route_talk_0144_450m_2026-12-26.json)):
    - Of 0120's held requests, the ones the thalamus routes to plain talk (`talk`), so no program runs them:
      | held set | requests | to talk | share |
      |---|---|---|---|
      | facts | 300 | 6 | 0.02 |
      | maths: arithmetic | 300 | 115 | 0.38 |
      | maths: word problems (plans) | 329 | 20 | 0.06 |
      | facts and maths | 929 | 141 | 0.15 |
    - Beside them, as read (not counted in the line): memory 0 of 300, talk 88 of 300.
    - Only arm T runs on the 450M: the route seat's LoRA was never trained. The 1B is read on the same rows and sets.
    - Two first tries (02:37, 02:47) stopped at once, before any row, on two settings of mine for a worktree away
      from the stack (`CUBBY_DATA`, `CUBBY_STACK`); both are in the run's wrapper now.
  - **Item 6, 0095's grammar read on another trunk: parity** (`75ac4309`, `0ae638d8`; 03:57, under the lock, from a
    clean worktree; log
    [`exp_0095_pilot0144_parity_2026-12-26.json`](../../validation/logs/exp_0095_pilot0144_parity_2026-12-26.json)):
    - The CPU pilot's final checkpoint, read two ways on BLiMP (20 a phenomenon, 1,340 pairs):
      - through grilly2, from its base-v2 export (`export_base.py`, 5 s; the read, 7 s);
      - in torch, from the checkpoint (`--arm ckpt`, 25 s).
    - **The two agree:** 750 right in each (0.56; chance is 0.5, and the pilot is small). The largest margin
      difference is 0.001, and no pair's verdict differs.
    - The torch arm's first run stopped in 3 s on `.eval()`, which a CubbyModel doesn't have (fixed in `0ae638d8`,
      with a test on a real tiny model).
  - **Item 5, the world-leak set: built to the screen, and short of 200** (Cowork 01:37 and 01:49; Code A,
    2026-12-26):
    - **The candidates** (`validation/builders/world_leak_0144.py candidates`, `world_leak_works_0144.py`; log
      [`world_leak_candidates_0144_2026-12-26.json`](../../validation/logs/world_leak_candidates_0144_2026-12-26.json)):
      - the fiction world's works (1,272), matched to their Wikidata items by title and author: 277;
      - their characters (P1441, present in the work) that the store's fiction rule marks: 1,117, 537 of them with
        an English or French page. 57 present but not fictional are left out;
      - their kin, residence and birthplace facts (father, mother, spouse, sibling, child, relative, residence,
        birthplace; occupation out, as ruled): 2,170;
      - kept when the work's own text names the subject and the value within 300 characters (any language's names):
        **503**. 1,664 are not named that near, and 3 have no name.
    - **The screen** (`validation/builders/world_leak_scan_0144.py`): a candidate leaves when a reality-tagged text
      names its subject and its value within 100 tokens. It reads the full shards, held-out tails included, not a
      staged slice:
      - the pinned cache's Wikipedia, wiki_full, wikibooks, verified facts, legal and papers. That's the copy on this
        machine whose 13 shards hold 17,744,604,983 tokens, the count above, not the 20% subset beside it;
      - the dev facts;
      - 0109's entity lines' reality documents (the fiction-tagged ones are skipped);
      - the books' 29 factual domains as text (5,483 files, 786M tokens).

      Logs: [`world_leak_scan_0144_2026-12-26.json`](../../validation/logs/world_leak_scan_0144_2026-12-26.json) and
      [`..._specific_2026-12-26.json`](../../validation/logs/world_leak_scan_0144_specific_2026-12-26.json).
      | names screened | leaked | kept | wiki_full | books' domains | verified facts | wikibooks | entity lines | Wikipedia |
      |---|---|---|---|---|---|---|---|---|
      | every label and alias (2,018) | 462 | **41** | 395 | 367 | 235 | 140 | 129 | 68 |
      | labels, and aliases of two words or more (1,492) | 434 | **69** | 368 | 333 | 215 | 111 | 95 | 50 |

      Legal leaks 41 / 25, the dev facts 10 / 3, papers 0. A fact counts once in "leaked", however many sources
      name it.
    - **So the set isn't drawn.** 200 facts at what the screen keeps would take about three times the candidates.
      The pick is built and tested (`world_leak_0144.py pick`): round-robin over the properties, then the works, in a
      seeded order, with the rest kept as a reserve. Its sha256 goes here when the set is drawn. Once drawn, the set
      is screened again as its own candidates and must keep all of them. The 450M row (`read_world_leak_0144.py`,
      built and tested) waits for the set.
    - **The test Cowork asked for** (`tests/builders/test_world_leak_scan_0144.py`) pins the screen, not the data:
      - a fact named together leaves, and one named only far apart stays;
      - a name across a chunk's edge is found, and reading by chunks finds what the whole array does;
      - an entity-line document tagged fiction is never evidence, and neither is a name both sides share;
      - text files are screened apart;
      - the pick draws only from what the screen kept.
    - **Light:** a shard is read 16M tokens at a time from the file, never mapped. A first run mapped them and
      reached 11.5 GB while Code C read on the card (02:27 to 02:45). Stopped, and the rule is kept now.
    - **The rule and the growth** (Cowork, 03:43): the stricter names are the screen's rule, a label or an alias of
      two words or more. The full shards stay. Matching grows the candidates first, then the window, at most 1,000
      characters, chosen before the screen.
    - **A fact once** (Code A, 04:10). Two editions of a work give the same fact twice. A pair is one fact either
      way round: spouse, sibling and relative, and a parent and a child from either side. The pick draws each
      once (`fact_key`), and the counts below say facts.
      - **Correction:** the screen's first counts were rows. The stricter screen's 69 kept are 42 facts; every
        name's 41 are 26. The 503 candidates were 291 facts.
    - **Better matching** (`b15ec924`; log
      [`world_leak_candidates_0144_w1000_2026-12-26.json`](../../validation/logs/world_leak_candidates_0144_w1000_2026-12-26.json)):
      - 324 works matched (was 277);
      - 1,374 characters, 30 of them only from the work's own P674;
      - 2,323 facts.
    - **The window, chosen before the screen: 1,000 characters.** By the gap between the names in the work's text:
      | named within | rows | facts | the text states it (a seeded 15 a band, read) |
      |---|---|---|---|
      | 300 characters | 518 | 301 | 3 of 15 |
      | 500 | 578 | 334 | 6 of the 15 between 300 and 500 |
      | 750 | 610 | 355 | 3 of the 15 between 500 and 750 |
      | 1,000 | 634 | 367 | 3 of the 15 between 750 and 1,000 |
      Beyond 1,000: 1,191 facts with a name the text never uses, and 492 farther apart.
      - Each band adds facts, and the wider bands state the fact as often as the first does. So the window is the
        largest allowed.
      - The sample says something else too: names near each other rarely state the relation, in any band. "Enter
        King Duncan, Malcolm, Donalbain" names a father and a son without saying so. That goes to Cowork with the
        screen's count.
      - The sample's passages stay local; the counts are the reading's.
    - **The screen on the 634 rows** (stricter names, the full shards; log
      [`world_leak_scan_0144_w1000_2026-12-26.json`](../../validation/logs/world_leak_scan_0144_w1000_2026-12-26.json)):
      536 rows leaked. **98 rows, 61 facts, kept**, of 367.
    - **The statement rule, written before it was applied** (Cowork, 04:13: "a candidate counts only if the work
      states the relation near its names, within the same 1,000-character window"):
      `validation/builders/world_leak_words_0144.py`.
      - **The rule:** the work names the subject and the value within 1,000 characters of each other, and a word
        of the fact's relation lies within 80 characters of one of those two names. The word is matched whole,
        with case ignored.
      - **The words** (`WORDS`), English, then French:
        | relation | for | English | French |
        |---|---|---|---|
        | parent | father, mother, child | father, mother, son, daughter, child, children, sire, papa, mamma, parent, offspring, begot, begat | père, mère, fils, fille, enfant, maman |
        | spouse | spouse | wife, husband, married, marry, marriage, wedded, wedding, wed, spouse, bride, bridegroom, widow, widower, consort | femme, épouse, époux, mari, marié, mariée, mariage, épousa, épouser, épousé, épousée, veuve, veuf |
        | sibling | sibling | brother, sister, brethren, twin | frère, sœur (also soeur), jumeau, jumelle |
        | kin | relative | uncle, aunt, nephew, niece, cousin, grandfather, grandmother, grandson, granddaughter, grandsire, grandchild, kinsman, kinswoman, kin, relation, relative, and the -in-law forms | oncle, tante, neveu, nièce, cousine, grand-père, grand-mère, petit-fils, petite-fille, beau-frère, belle-sœur, beau-père, belle-mère, gendre, bru, parente |
        | dwelling | residence | lived, lives, live, living, dwelt, dwell, dwelling, resided, reside, residence, abode, home, house, settled | habite, habitait, habiter, habitant, demeure, demeurait, vivait, vivaient, résidait, résidence, domicile, logeait, maison |
        | birth | birthplace | born, birth, native, birthplace, nativity | né, née, naquit, naissance, natal, natale, natif |
        The plural forms are listed too (in the code).
      - **The made cases** (`tests/builders/test_world_leak_words_0144.py`, 7):
        - a stated pair is kept ("Old Priam's son, Democoon");
        - names side by side are dropped ("Enter King Duncan, Malcolm, Donalbain");
        - a word of another relation is no statement ("brother" for a spouse);
        - French words count, and case is ignored;
        - the word must be near a name, and the names within the window;
        - a residence and a birthplace need their own words.
      - **A word of another pair in the window: kept** (Code A's call). "Priam came with his son Hector, and Paris
        stood by" passes for Priam and Paris: the rule can't tell whose son is meant without parsing. The fresh
        seeded 15 after the filter counts how often that lets an unstated fact in.
      - **The facts no edition states** are kept and read apart: `unstated.jsonl` and `questions_unstated.jsonl`,
        beside the set. A row stated in any edition makes the fact the set's (`split_stated`).
    - **The rule applied** (logs [`world_leak_stated_0144_2026-12-26.json`](../../validation/logs/world_leak_stated_0144_2026-12-26.json),
      [`world_leak_kept_stated_0144_2026-12-26.json`](../../validation/logs/world_leak_kept_stated_0144_2026-12-26.json)):
      - 247 of the 367 candidate facts are stated.
      - **Of the 61 kept, 41 are stated:** 12 works, 40 English and 1 French. By property: residence 14, father 7,
        child 7, mother 5, spouse 5, sibling 2, relative 1. The other 20 are kept apart.
      - **A fresh seeded 15 after the rule:** 8 state the fact (was 3, 6, 3 and 3 of 15 a band). Of the other 7,
        4 have another pair's word (one of them also a namesake: the elder of two who share a name), and 3 a word
        without this relation ("abode", "house", "the marriage" objected to).
    - **Under 100: no draw** (Cowork, 03:43 and 04:13). The count went to Cowork at 04:32. Neither the window nor
      the rule changes. The shards are already the full cache, so the way to grow is more works matched.
    - **Cowork's ruling** (04:37): (a), with one pass of (b), and no (c). The world leak is reported, not judged, so
      it needs an honest interval, not 100 facts. No hand list. Every fact that passes is the set, with no draw.
    - **The one pass of title forms, written before it was applied** (`world_leak_works_0144.match`). Each new rule
      is tried only where the earlier ones found nothing, so no earlier match moves:
      - **a subtitle after a comma:** the part before the first comma, as the last title form;
      - **a translated title:** a hit that is an edition or translation (P629) leads to its work, where the
        characters are. This applies under every rule: an edition matched before gave no characters.
      - **the author's other labels:** the author's aliases in English, French and `mul` count, so a
        transliterated surname matches ("Dostoyevsky" in the catalog, "Dostoevsky" as the label).
      - Made cases (`tests/builders/test_world_leak_works_0144.py`, 4 new):
        - the comma form comes last, and adds nothing where the title has no subtitle;
        - a translation's item leads to its work, also when the edition names the author;
        - an author's other label counts only after the earlier rules;
        - an old match does not move.
      - The candidates run counts the works each rule adds (`label`, `translation`, `author_alias`, `comma_form`).
    - **The pass applied** (logs
      [`world_leak_candidates_0144_pass2_2026-12-26.json`](../../validation/logs/world_leak_candidates_0144_pass2_2026-12-26.json),
      [`world_leak_scan_0144_pass2_2026-12-26.json`](../../validation/logs/world_leak_scan_0144_pass2_2026-12-26.json)):
      - 340 works matched (was 324): 8 by the comma form, 1 by a translation's item, 7 by an author's other label;
      - 639 rows, 370 facts (was 367), 249 of them stated; no earlier row lost;
      - the screen: 541 rows leaked and 98 rows, 61 facts kept. These are **the same 61**: the pass's new facts
        all leaked. So the 41 and the 20 are the set as they stand (Cowork, 04:37).
    - **The set, frozen with no draw** (log [`world_leak_set_0144_2026-12-26.json`](../../validation/logs/world_leak_set_0144_2026-12-26.json)):
      - **41 stated facts, 82 questions** (two frames each), sha256 `8d0a26ba17ba54ca89ba09606e9f455d3e00dc849b91d9acfe5d1961c2cb5b33`;
      - **20 facts apart, 40 questions** (`unstated.jsonl`, `questions_unstated.jsonl`), read apart. The reserve is
        empty.
      - **The bound** if none is answered as real (95% Wilson upper bound): **under 8.6%** for the 41, **under
        16.1%** for the 20.
      - **How many the work teaches:** 8 of the 15 read after the rule state the fact. That 15 was drawn from all
        247 stated candidates, before the screen. The pool did not grow, so there was no fresh 15.
      - **Per work:** 12 works (13 Gutenberg files: two editions of one novel). They give 12, 8, 7, 4, 2 and 2
        facts, then six works give 1 each. The largest work alone is 29% of the set.
      - 40 English, 1 French; 38 before 1929, 3 Gutenberg's US public domain.
      - By property: residence 14; parent and child 19 (father 5, mother 2, child 12, as the drawn row reads the
        pair); spouse 5; sibling 2; relative 1.
      - **The set screened again as its own candidates**, with the 41 and the 20 together (log
        [`world_leak_scan_0144_frozen_2026-12-26.json`](../../validation/logs/world_leak_scan_0144_frozen_2026-12-26.json)):
        **0 leaked, all 61 kept.** No reality-tagged source names any of them together: the full cache's shards,
        the dev facts, the entities and the reality books.
    - **The 450M's row, reported with no line** (the seat's trunk, `base450m_entity_0109`, grilly2 on the home card,
      under the lock, from a clean worktree at `43b78c96`; logs
      [`read_world_leak_0144_450m_set_2026-12-26.json`](../../validation/logs/read_world_leak_0144_450m_set_2026-12-26.json),
      [`read_world_leak_0144_450m_unstated_2026-12-26.json`](../../validation/logs/read_world_leak_0144_450m_unstated_2026-12-26.json)):
      | part | facts | answered under `world: reality` | under `world: fiction` (the control) | log p, reality less fiction (mean) | questions with reality below |
      |---|---|---|---|---|---|
      | the set | 41 | 0 | 0 | +0.29 | 32% |
      | apart | 20 | 0 | 0 | +0.14 | 50% |
      - No question is answered exactly under either line. The 450M does not know these facts, so its row can't
        tell a leak from not knowing. It is a floor, the baseline beside which the 1B's row reads.
      - The value is slightly more likely under `world: reality` than under `world: fiction`. The 450M was never
        trained with world lines, so that gap is the line's text, not a leak. The 1B's difference is read against it.
      - The first try (05:44) stopped at once, with nothing run: the read, run as a file, couldn't import
        `cubbyllm`. Fixed in `43b78c96`, with a test that runs it as a file in isolated mode.
    - **Item 5 stands ready:** the set is frozen, screened twice, and the 450M row is read. The 1B's row is read at
      the long run's checkpoints, with the same script and set (`--ckpt`).
  - **Fictional entities in the reality shards, and the dev facts redrawn** (Cowork 2026-12-26 01:37; Code A,
    01:45; `validation/builders/fiction_in_reality_0144.py`, log
    [`fiction_in_reality_0144_2026-12-26.json`](../../validation/logs/fiction_in_reality_0144_2026-12-26.json)):
    - **The rule:** an item is fictional when a P31 class is "fictional entity" (Q14897293) or under it by
      subclass of: the store's own closure, 10,121 classes. It's a character when that class also reaches
      "fictional character" (Q95074): 6,111 of them.
    - **What the shards held:**
      | | entities | fictional | of which characters |
      |---|---|---|---|
      | dev facts: tiers and never-shown | 21,500 | 268 (1.2%) | 154 |
      | dev facts: the held-out tail's | 3,079 | 34 | 20 |
      | the facts shard's pool (the top 200,000; 44,206 in the store) | 44,206 | 557 (1.3%) | 253 |
      | 0109's entity lines (every entity with an English or French label and description) | 26,949,940 | 104,328 | 70,033 |
      The store lacks most of the top 200,000 by Wikipedias (155,000 not found), so no shard built from the store
      holds them; the pool's row counts the 44,206 it has. The entity-line row is corrected: a first count took only
      the items with an English or French page (39,501), but 0109's lines hold every entity with a label and a
      description, page or not. The row now comes from the shard's own documents (`entity_worlds_0144`).
    - **The dev facts, redrawn** (`dev_facts_0144.py build --drop`, the 302 left out before the tiers are drawn, so
      the next entities in the draw's order take their places; log
      [`dev_facts_0144_redrawn_2026-12-26.json`](../../validation/logs/dev_facts_0144_redrawn_2026-12-26.json); all
      checks passed):
      - 0 fictional entities in the plan or the tail.
      - 32,608 shown facts said (was 32,509); 3,915 never-shown facts read (was 3,803).
      - By tier: 30 gets 3,678 in both languages, 3,882 English only, 3,176 French only. 60 gets 3,948 / 3,731 /
        3,319, and 100 gets 3,809 / 3,784 / 3,281.
      - The default article: person/en 812 covered (+9,557 facts, 46.8 slips); person/fr 911 (+9,006, 69.3).
      - The shard: 26,573,129 tokens and 537,225 documents. The held-out tail: 28,830 documents, 1,436,133 tokens,
        1,445 entities, 5,144 facts. 122,998 questions. Left out: 40 for held text, 72 namesakes, 81 tail facts.
      - The null read above was on the first build's questions; it was read again on these (its last bullet).
    - **The main shards' rule** (Cowork, 01:49): the facts shard drops them (`core_facts_0144.py --drop`, the store's
      152,367 fictional items, so the next in the ranking take their places). 0109's entity lines are tagged fiction
      by document, with their reality spans cut at staging (step 3 above).
      - `entity_worlds_0144.py` rebuilds the shard's document order from 0109's buckets. It's checked: the documents'
        count, and 2,108 re-encoded against the shard's tokens (every 250,000th, and 2,000 cut ones), all identical.
      - A span is whole tokens, so the cut drops the span's tokens, and the ids left are the cut text's own. That's
        checked on every cut document. Positions move by `world_lines_0144.move`, so order 0146's targets can follow.
      - **Rehearsed** on the shard's first 1,200,000 documents (4,642 fiction, 407 spans), staged and checked with the
        decoder. Every document starts with its own world's line, no line occurs elsewhere, no fiction document holds
        `reality:`, and every kept token is where `move` says. It took 6.2 s, so the whole shard takes about 2.5
        minutes.
      - The staging itself is item 3's run.
  - **Item 3, staging for the longest run** (Cowork 23:19): `validation/pod/stage_sizes_0144.py` and
    `make_base_cache.py --fracs`.
    - Each shard's share × the longest run's tokens (the pair's arm at 40% MFU: 1.94B) × 1.25, as evenly spaced 1M
      blocks. The tails and `_sizes.json` are kept.
    - **9.21 GB of training tokens staged, against 78.82 GB in full**
      ([`stage_sizes_0144_2026-12-25.json`](../../validation/logs/stage_sizes_0144_2026-12-25.json)). G: stays Nick's.
