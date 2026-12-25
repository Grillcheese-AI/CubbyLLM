# 0146 — A qFHRR phase head on the trunk (JEPA-style): predict the concept's code, with its own confidence
status: in progress (Code A, 2026-12-25: items 2 to 4; Nick, 2026-12-22: "something I would like to test too"; 2026-12-24: "we needed to test this too"); taker: Code A; small runs on the g7e, in its first session and before the 1B, on Nick's go
written: 2026-12-22 by Cowork · approved: 2026-12-22 by Nick · hypothesis: none yet (qFHRR, "Semantic Block Codes")

## Why
Nick pasted a reference head and loss (the appendix): from the trunk's hidden state, predict the qFHRR phase vector of
a target as unit (cos, sin) pairs, trained with a wrap-safe cosine loss; the magnitude before normalizing becomes a
per-dimension confidence, calibrated against how well the phase matched; phases snap to the store's discrete bins
only at inference, for the tables, the SDM and the VM.
- **The idea:** besides the next token, the trunk predicts *which concept* comes next, in the same code the store and
  the VM use (predicting in representation space, as JEPA does), and says how sure it is.
- **What it brings:** a confidence that comes from the trunk itself and is trained to match reality, so the VM can
  trust a confident proposal and refuse a doubtful one before any lookup; and proposals already in the store's code.
- **Over a conventional model:** conventional models guess the next word with no calibrated sense of whether they
  know the thing; this head names the concept in the store's own code and how sure it is.
- **In plain words:** Cubby doesn't only predict the next word, it points at the idea it means, and says how sure it is.

## Amended 2026-12-24 (the quota is open; Nick: "we needed to test this too")
Nick pasted the reference again today. It is the appendix's code with one change: `uniformity_weight` now defaults to
0.0, with the note "set uniformity_weight=0.0 for fixed wdstore/fast_words.py codebooks". That is change 1 of the
build, already in his own code.
- **Where it runs:** on the g7e, in its first session, after 0144's CUDA check and before the 1B's long run. The
  home card can't train it: torch at home is a CPU build.
  - Why before the 1B: if it passes, it becomes an arm of the 1B run (Nick's go), so the read has to exist first.
- **The backbone is base-v2,** the shape 0144 approved, at d 512, L 8 (0143's tied arm).
  - **Its control arm (λ = 0, seeds 0 and 1) is also the GPU pilot of the new backbone:** the first real training
    of base-v2 on CUDA. It reports no NaN, the loss curve and the needle at 1,024 and 2,048 tokens, as 0144's guard 2
    asks. The CPU pilot at home stays as the first check.
- **Arm F, added: the head alone on a frozen trunk.** From the control's final checkpoint, train only the head
  (the trunk frozen), seeds 0 and 1, and read it the same way. It says whether the head can be added after a trunk
  is trained, which decides whether the 1B has to carry it from the start. Reported; the lines below stay on the
  joint arms.
- **The concept gate is written for 8 bins and is registered again before any run.** "Mean exact-bin agreement,
  gate 0.5" assumes chance at 1 in 8. Code A first reports the store's codebook: which one, its bins, its dimension
  and how an entity's code is made. Cowork then writes the gate for that bin count, here, before the first run.
  - **Done the same day:** the block "Amended 2026-12-24, second" below.
- **The runs' length and the money:** Code A proposes the steps a run from the rate measured in the session's first
  minutes. The session's dollar cap is Nick's.

## Amended 2026-12-24, second: the codebook is 80 blocks of 128 bins, and its bins are categories
Code A reported the codebook (inbox, 13:00). It is the fast-word table (`cubbyllm/worlds/fast_words.py`): k = 80
blocks of l = 128. A text's code is a real-valued (80, 128) array; its compact reading is the argmax of each block,
80 integers in 0..127. Binding is addition mod 128 a block. No store keeps an entity's code.
- **`num_bins` = 128, 80 phasors a target.** Chance agreement on a block is 1/128 (0.0078), not 1/8.
- **The bins are categories, not points on a circle.** Checked by Cowork in the code and in H-M1's log:
  - The table projects the teacher's vector with a seeded random orthonormal map, and the compact reading compares
    by equality.
  - At the stored blend (0.5), two words' phases agree on 0.0082 of blocks for paraphrases, 0.0076 for semantic
    neighbours and 0.0083 for random pairs (`validation/logs/exp_hm1_ngram_hv_v4.json`). All three are chance. So a
    word's compact code is its seeded hash: a neighbouring bin means nothing, and a near code is no near word.
  - The paste's loss is a cosine on a phasor. At 128 bins it counts a neighbouring bin as 0.9988 right, and between
    two likely entities it settles on an angle between their bins, which is a third bin.
- **Arm C, added: a one-of-128 head beside the paste's head.** The same read position, targets and hidden width.
  - It gives 128 logits a block. Its loss is the mean cross-entropy over the 80 blocks, divided by ln 128 so that it
    starts at 1.0, as the cosine loss does at a random angle. A block's confidence is its top probability.
  - Runs: jointly at λ = 0.3, seeds 0 and 1; and on the frozen trunk beside arm F (both heads on the same frozen
    checkpoint).
  - **Arm P is the paste's head,** unchanged but for `num_bins`. The lines below read both arms the same way.
  - **Arm B stays on the paste's head:** a sum of three bound codes isn't one bin a block. Code A states here, before
    building it, how the bundle becomes a target and how a slot is cleaned up after unbinding at 128 bins.
- **The target is ruled after a count** (CPU, at home, no rented hour).
  - **My reading of the code, to be confirmed by the count:** a word's signal code enters a block at 0.5/√80 = 0.056,
    and the teacher half's entries are near 0.005. So a label's phases are the hash of its heaviest (highest-IDF)
    word. Labels that share that word would share most of their phases, and a name outside the table's 60,151 words
    is a hash alone.
  - **Code A counts,** on the pool (every entity that would get a target: say which set and its size), from the
    production table and the English labels:
    1. entities, distinct labels, distinct codes;
    2. the share of labels whose heaviest word is in the table;
    3. the share of blocks whose phase is the heaviest word's signal bin;
    4. on 2,000 entities drawn with a stated seed: the largest block agreement with any pool entity of another
       label; the share at 40 or more of 80, and at 80 of 80.
  - **Two targets are on the table:**
    - T1, the English label through the table, as Code A proposes and Nick's note names;
    - T2, a seeded code an item: the signal code of its QID (`"e:<QID>"`), which no two items share. The head then
      names an item, which is what the VM works on. A shared name gets one code under T1 and two under T2.
  - Cowork rules on the target with the count in hand, here, before anything is built.
  - **Ruled the same day: T2.** The block "The target is T2" below has the count and the reasons.
  - Approved now, for either target: one code an entity for both languages; a mention in French text reads the same
    target and is reported apart.
- **The concept lines** (they replace "mean exact-bin agreement, gate 0.5"; the same for arms P and C and for either
  target):
  - **The pool** is every entity with a target in the build; its size is reported. **Cleanup** picks the pool entity
    whose 80 phases equal the predicted bins on the most blocks; a tie is wrong.
  - **The line reads** held-out mentions of entities whose code agrees with no other pool entity's on 40 or more
    blocks. The others, a shared label among them, are counted apart with no line.
  - **Gate:** on the mentions where the same run's token head writes the label right (greedy, from the same
    position), top-1 by cleanup is right on at least 0.8. **Kill:** under 0.5. With fewer than 200 such mentions the
    line isn't read, and Cowork rules.
    - Why on those mentions: at d 512, L 8 the trunk knows few entities. The line asks whether the head reads out
      what the trunk knows; a state that already fixes the label should name the entity nearly every time.
  - **Reported beside:** top-1 on all the line's mentions (chance is 1 over the pool), the token head's rate on them,
    and the mean block agreement (chance 1/128), each by the mention's language.
- **Arm U's line** ("mean phase agreement within 0.02") reads the mean block agreement.

## The target is T2, a seeded code an item (Cowork, 2026-12-24, on Code A's count at `fc51af4`)
- **The count** (`validation/logs/codes_0146_2026-12-24.json`; items by Wikipedia count, 2,000 draws, seed 146):

  | | 100,000 items | 1,000,000 items |
  |---|---|---|
  | distinct labels | 95,861 | 918,079 |
  | distinct T1 codes | 85,438 | 711,062 |
  | heaviest word in the table | 47.5% | 38.7% |
  | blocks on the heaviest word's signal bin | 92.2% | 88.3% |
  | T1: another label agrees on 40 or more of 80 | 46.6% | 67.0% |
  | T1: another label agrees on all 80 | 20.0% | 34.6% |
  | T2: the largest agreement with another item | 10 (mean 6.3) | 10 (mean 7.2) |

- **Why T2:**
  - Under T1 a third of the items in a pool of a million share their whole code with another label (Lannoy and
    Lys-lez-Lannoy, Rocha and Rocha Department). A code that can't tell them apart can't name an item.
  - T1 keeps no meaning to lose: a label's phases are its heaviest word's hash, as the count confirms.
  - Nothing that serves reads the compact form (Code A checked `cubbyllm/` and `cubby_serve/`): the worlds lookup
    reads the real-valued code by cosine. So no store has to stay in step with the head's code.
  - The VM works on items. A head that names the item says which of two things of one name the trunk means, which
    is where this week's three wrong answers came from.
- **The target, then:** the signal code of `"e:<QID>"`, 80 bins of 128, the same for both languages. Fixed targets,
  so the uniformity term stays at 0, as Nick's note says.
- **Not taken:** Code A's split (40 blocks from the label, 40 from the QID). The label half is one word's hash and
  halves the margin.
- **What changes in the concept lines** (dated here, before any run):
  - Every pool entity is in the line: no two items agree on more than 10 blocks, so the "40 or more" class is empty.
  - **Read apart, with no line:**
    - mentions whose label several pool items share. There the head has to pick the item from the context; this is
      the count to watch.
    - entities never seen in training. A seeded code can't be guessed, so chance is expected there; it is reported
      so that nobody reads it as a failure.
  - The gate, the kill and the 200-mention floor stay as written.
- **Later, its own order if this one passes:** a real-valued target read by cosine, as the worlds lookup reads it.

## Amended 2026-12-25: the first session's run list, how the lines are read, and arm B's target
Code A proposed the run list (the block `qfhrr_0146` of `validation/pod/kit_0144_plan.json`) and stated arm B's
target, as this order asks (inbox, 02:36). Nothing has run. Ruled by Cowork the same night.
- **The run list is approved, with four changes.** 14 runs on 0143's tied shape (d 512, L 8), uncompiled, on the
  pair's corpus at S 2,048. The first control sizes the steps in 9 minutes and every run takes those steps.
  1. **The order of the runs:** seed 0 of the control and of the three joint runs (P at 0.1, P at 0.3, C at 0.3),
     then seed 1 of the four, then arm F, then arm U. A session cut short then keeps one whole seed. Arm F comes
     before arm U because it decides whether the 1B carries the head from its start.
  2. **Two runs added, arm F on the pair's tied trunk:** the P head and the C head alone, seed 0, on the frozen
     final checkpoint of the pair's tied arm (d 768, L 12). Reported, as arm F is.
     - Why: a 0146 run is expected to read 160M to 270M tokens, and the pair's arm reads the same corpus for 3
       hours. Arm F's question is asked best on the best-trained trunk the session has.
     - The control's read (the token head alone) is also made on that checkpoint.
  3. **The reads' time is counted.** Code A times one read at home and states it. With the two added runs the block
     may take up to 2 h 20 min. Past that, arm U's seed 1 is dropped first, then its seed 0, and the report says so.
     - Every final checkpoint comes home. A read not made on the box is made at home with the same script on the
       same checkpoint, and says so.
     - **Timed (Code A, `f77fd7a4`, inbox 06:22), and ruled the same morning: the block may take up to 2 h 30
       min, and the read keeps 20,000 mentions a split.**
       - Measured at home on one CPU thread, at a pool of 27M random codes: the cleanup by brute force takes 7.2 s
         a mention; an index of the pool by block and bin takes 0.36 s, and gives the same pick, ties included.
       - Code A's estimate for the box, not measured: about 1.8 min of reads a run, so 112 min of runs, 8 for the
         two frozen heads on the pair's trunk and 27 for 15 reads, about 147 min.
       - Halving the mentions would save about 15 min. It is not taken: the concept line needs 200 mentions where
         the token head writes the label right, and at this scale that rate is the unknown. Half the mentions is
         half the chance the line is read at all.
       - Ten more minutes cost less than a dollar. Past 2 h 30 min the drop rule above holds.
  4. **Every run reads the same mentions** of the dev split and of the held-out split.
     - **Amended 07:20, on item 3's build (Code A, inbox 07:07; `qfhrr_targets_0146_2026-12-25.json`):**
       - **"Seen" is the run's own.** The line reads the items the run trained on, from a bitmap the hook writes.
         The build's seen (its whole train split) is reported beside. A run reads about 3% of the shard, so a
         quarter to a third of the build-seen line is items the run never trained on.
         - A control has no head. It reads by its seed's first joint run's bitmap. The kit records each run's
           bitmap hash and says so if two arms of a seed differ.
         - The control's read on the pair's tied trunk reads by the bitmap of the P head trained on that trunk.
       - **The read draws from the line, not from every mention.** A split's mentions are put in one seeded
         order (seed 146). A run reads the first 20,000 on its line, the first 1,000 on shared texts and the
         first 1,000 on items it never saw. Of all held-out mentions only 28% are on the line, so 20,000 drawn
         from every mention would leave about 5,600 for it.
       - So the arms of a seed read the same mentions, and two seeds mostly the same.
- **How the lines are read** (written before any run; the gates and the kills stay as registered):
  - **By seed.** An arm meets a line when both seeds meet its gate. It is killed on a line when both seeds are
    under its kill. Anything else is between, and Cowork rules with the numbers.
  - **The token loss** is read seed against seed: a run against the control of its seed, which read the same
    tokens. The two controls' difference is reported beside it, as the spread between seeds.
  - **The confidence gets a floor,** as the concept has one: with fewer than 200 right or fewer than 200 wrong
    top-1 picks among the line's mentions, the AUROC isn't read, and Cowork rules.
  - **Nothing is chosen on the held-out split.** Arm U's λ is the better of 0.1 and 0.3 by the mean of the two
    seeds' block agreement on dev; a tie takes 0.3. The arm proposed for the 1B is named from the dev numbers.
  - **An arm passes** when it meets the token loss, the concept and the confidence lines. The order passes when a
    joint arm (P or C) does.
- **Open before any run: which mentions the concept line reads (07:20).** Item 3 has three kinds of mention, and
  they are not the same task.
  - **Head** (26% of the held-out mentions): the label that opens an entity's line. Nothing before it says which
    entity comes, in English at least.
  - **Alias** (7%): a name after "aka"; the entity itself again.
  - **Fact** (67%): a fact's value, which is another item ("occupation: physicist").
  - A seeded code can only be memorised, item by item. An entity's own code is met once or twice in a pass of the
    shard; a common value's code is met many times. And a label several items share is set apart, which may
    take the common values out of the line and leave it the rare ones.
  - **Counted first (Code A, CPU, from item 3's files):** on the held-out split, for the line, the shared texts
    and the unseen, by kind: the mentions, and how many times their item is a target in the train split (1, 2 to
    3, 4 to 7, 8 to 31, 32 to 255, 256 and more).
  - Cowork then rules on the line's mentions, here, before the first run. The gate and the kill don't move.
  - **Counted (Code A, `count_0146_held_2026-12-25.json`, `9bf97c31`; Cowork read the file) and ruled, 07:30.**
    The run's line is estimated at `entities`' 16.3% of 160M tokens: 2.48M marks on 481,000 items.
    - **The line is 98.5% fact values:** 58,851 of its 59,778 held-out mentions. Their 10 most frequent items hold
      12% of them, the 100 most frequent 35%, the 1,000 most frequent 61%. 47% are values the run met 256 times
      or more.
    - The entity's own code (head and alias) is on the line 927 times. A held-out line's entity is trained only
      where it is a value in a train line, and a run reads about 3% of the shard.
    - The shared texts are common values too. Setting them apart takes nothing out of the line.
    - A run trains on every kind but the English head, as built: nothing says which entity opens a line.
  - **Ruled: the gate and the kill read the whole line, as registered.** What that reads is said here, before
    the run: whether the head writes the codes of common values from context where the trunk writes their label.
    That is closer to a classifier of values than to a memory of items.
  - **Read beside it, with no line:** the same share by how often the run trained on the item (1, 2 to 3, 4 to
    7, 8 to 31, 32 to 255, 256 and more), by kind, and with the 1,000 most frequent items' mentions apart. The
    count rides in the run's checkpoints.
    - The mentions whose item the run met 1 to 7 times are the one read of item-by-item memory: about 9,300
      fact mentions and most of the 927 others.
    - No gate reads them: nothing measured says what a seeded code needs to be learned.
  - **So a pass says less than it sounds.** The verdict gives both reads. If the head is proposed as an arm of
    the 1B, Nick sees both before his go.
- **Expected at this scale, said before the run:** the token head of a d 512, L 8 trunk after 160M to 270M tokens
  may write fewer than 200 held-out labels right. The concept line is then not read, by its own floor. That is no
  pass and no kill; Cowork rules on a longer run with the counts in hand.
- **Arm B's target is approved as Code A states it:** the angle, in each block, of the sum of the three bound
  phasors (the subject, the relation and the object, each bound to its role by adding bins mod 128), under the
  paste's loss unchanged.
  - **Cleanup:** unbind by subtracting the role's angle. The slot's item is the pool item with the largest sum of
    cosines over its 80 bins.
  - **The pools:** for the subject and the object, the items that appear in a fact of the build; for the relation,
    the 35 properties. Their sizes are reported.
  - **A perfect head's ceiling** (`validation/logs/exp_0146_bundle_2026-12-25.json`: 200 facts, seed 146, exact
    bundles; Cowork checked the file): top-1 at a pool of 100,000 is 0.99 for the subject, 1.0 for the relation
    and 1.0 for the object. Estimated from the normal tail at 27,000,000 items, it is 0.8895 for the subject and
    0.9206 for the object. The right item scores about 42, against a spread of 6.3 among the others.
- **Arm B-D is added beside it: a distribution a block,** on arm C's head. The target puts 1/3 on each of the
  three bound bins (bins that coincide add). The loss is the cross-entropy against it, divided by ln 128.
  - Cleanup rolls the distribution back by the role and takes the pool item whose bins hold the most mass. That is
    the store's own cleanup.
  - Its perfect head reads 1.0 at every pool size in the same file. The right item scores about 27, against 0.63
    with a spread of 0.45 among the others: 58 spreads of room, where the paste's reading has 6.6. So it should
    lose less to a real head's errors.
  - Why it is added: arm C sits beside arm P for one item because the bins are categories. The same holds for a
    fact. The slots line reads both arms the same way.
- **A slot's confidence is the cleanup's margin,** the first item's score less the second's, for both arms. The
  head's own confidence is one number a block for three slots; it is reported beside.
  - **The threshold's percentile is registered before arm B is built.** `exp_he19_beam.py` takes the 75th
    percentile of the wrong picks' margins. That lets a quarter of the wrong picks through, which holds the 2%
    line only when few picks are wrong.
    - Code A first reports, from exact bundles at the build's pool size, the share handed and the wrong share of
      the handed at the 75th, 90th, 95th and 99th percentiles. Cowork then writes the percentile here.
  - **A floor:** with fewer than 200 slots handed on the held-out set, the slots line isn't read.
  - **Registered 2026-12-25, 06:40, on Code A's count (`exp_0146_margins_2026-12-25.json`, `d1304345`): the 99th
    percentile.** A slot is handed to the VM when its margin is at least the 99th percentile of the wrong top-1
    picks' margins on dev. One threshold a slot kind (subject, relation, object) and an arm. With no wrong pick on
    dev, every slot is handed.
    - **The count, a perfect head at the build's pool of 25,733,951 items** (300 facts, exact bundles, the
      competitors drawn, not searched in full; Cowork read the file). Arm B's top-1: 0.938 for the subject, 0.932
      for the object, 1.0 for the relation.

      | percentile | subject: handed, wrong of the handed | object: handed, wrong of the handed |
      |---|---|---|
      | 75th | 91.2%, 1.70% | 90.6%, 1.89% |
      | 90th | 87.4%, 0.71% | 85.9%, 0.80% |
      | 95th | 84.8%, 0.37% | 82.0%, 0.42% |
      | 99th | 76.5%, 0.08% | 73.2%, 0.09% |

    - **Why the 99th:** at the 75th a perfect head already sits at 1.7% to 1.9% wrong of the handed, against a
      gate of 2%. A trained head can only do worse, so only the strictest of the four leaves it room. It costs
      about a quarter of the slots, which are refused.
    - Arm B-D's perfect head drew no wrong pick at this pool: top-1 1.0 on every slot.
    - The measured top-1 is above the first estimate from the normal tail (0.8895 and 0.9206 at 27M): a sum of 80
      bounded cosines has lighter tails than a normal.
- **Arm B's plan, approved before it is built (07:40, on Code A's note of 07:29):**
  - **Where it reads:** each fact mention's predicting token, English and French. There the state has read the
    entity's own line and the property's name, and the value comes next. The target is the whole fact: the line's
    entity as the subject, the mention's property as the relation, the mention's item as the object. Each value
    is its own fact.
  - **The codes:** a relation's is the seeded bins of `p:<pid>`, as an item's are of `e:<QID>`; the three role
    keys are the seeded codes of `role:s`, `role:r` and `role:o`; binding adds bins mod 128.
  - Item 3 is built again with the property and the subject of each fact mention. Every existing file must match
    its recorded sha256.
  - **The slots line reads every handed slot, with no "seen" line.** In use the head can't know whether it met an
    item, and the threshold is what has to refuse the ones it didn't. Expected, said before any run: a held-out
    line's entity is rarely trained as a subject, so the subject slot should mostly be refused.
  - **The line is read a slot kind** (subject, relation, object), each on dev's threshold for that kind. A kind
    with fewer than 200 slots handed on the held-out set isn't read. The arm meets the line when every kind that
    is read is under 2% wrong of the handed, and it is killed when any is over 5%. Read together, the relation
    slot, which is one of 35, would hide the other two.
  - **Reported beside:** the share refused a kind, and the shares by how often the run trained on the slot's item
    in that role.
- **Arm B is not in the first session's 2 hours,** as Code A suggests. The block is full and the facts it reads
  aren't built.
  - It is built at home, after the work the first session waits on. Its four runs (B and B-D at arm U's λ, seeds 0
    and 1) take about 45 minutes on the g7e.
  - They run at the end of the first session when the ceiling Nick writes leaves their 45 minutes after the
    reserve. Otherwise they run in a later session, on his go like any other.

## Build (Code A)
- **The head** (`cubbyllm/model/heads/qfhrr_phase.py`, `CB_QFHRR_HEAD=1`, off by default; `__wiring__` set): the
  appendix's head and loss, with three changes, each tested:
  1. **Frozen targets:** the targets are the store's fixed codebook phases, so `uniformity_weight = 0` (the paste says
     so itself). The paste names `fast_words.py` and the `wdstore` codebooks: Code A confirms which one the store
     uses, and `num_bins` is the store's.
  2. **Calibration target:** exact-bin agreement per dimension (what the VM's lookup needs). The paste's version
     (cosine, clamped) counts a neighbouring bin as about 0.71 right at 8 bins (0.9988 at the store's 128); it is
     reported beside, not used.
  3. **Where it reads:** the hidden state just before an entity mention whose QID is known (0109's entity lines and
     0144's facts shard); the target is that entity's qFHRR code.
- **The runs:** loss = token CE + λ × phase loss (+ the calibration term), λ in {0.1, 0.3}, against a control at
  λ = 0; the same tokens, seeds 0 and 1; 0143's small shape (d 512, L 8), so the six runs cost little.
- **Arm U (Nick's handoff):** the best λ again with the uniformity term on (weight 0.05) beside the frozen targets,
  to show they need none; seeds 0 and 1.
- **The read:** cleanup, the predicted phasor's nearest codebook entity among the held-out set's candidates.
- **Arm B, a fact's slots** (Nick's handoff of 2026-12-22): the target is a whole fact bound by role,
  subject ⊗ role_s + relation ⊗ role_r + object ⊗ role_o, from 0144's facts shard (or 0109's entity lines until it
  exists), with the binding the store already uses (`cubbyllm/model/binding`, `cubbyllm/ops/vsa.py`; Code A confirms
  that qFHRR binding there is phase addition). The read unbinds each role key and cleans up against the codebook;
  the VM is handed only the slots that clean up above their threshold.
- **The speak-or-refuse threshold:** set on a development set only, the way `validation/exp_he19_beam.py` sets its tau
  (a pre-declared percentile of the confidences of the wrong top-1 picks), then read once on the held-out set.
- **At 1B:** `in_dim` is the 1B trunk's width from 0144's step 1; nothing else changes.

## Acceptance (pre-registered)
- **Tests:** flags off byte-identical; finite gradients near θ = ±π; quantize and back round-trips on planted
  phasors; the calibration term cannot move the phase prediction (it reads a detached agreement).
- **Token loss:** held-out bpc within +0.01 of the control. Kill: worse than +0.02.
- **The concept:** the lines in "Amended 2026-12-24, second" (top-1 by cleanup where the token head knows the
  label: gate 0.8, kill under 0.5). They replace the 8-bin line, "mean exact-bin agreement on held-out mentions, gate
  0.5", which no run was read against.
- **The confidence:** AUROC of the confidence, top-1 right against wrong: gate 0.75; kill under 0.6.
- **Arm B, the slots:** per-slot top-1 after unbinding (subject, relation, object), reported; on the held-out set,
  at the development threshold, the share of slots handed to the VM that are wrong: gate under 2%, kill over 5%,
  with the share refused beside it.
- **Arm U:** mean phase agreement within 0.02 of the same λ without the term; the batch's mean phasor norm reported
  on both arms, and an arm whose norm reaches 0.35 is read as collapsed.
- **If it passes:** an arm in 0144's 1B run, with Nick's go.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).

## Out of scope
- The VM gating on the confidence when serving (its own order, after this read).
- Learned or EMA-updated targets (the uniformity term then comes back).

## Appendix: Nick's reference (pasted 2026-12-22; docstrings and its sanity check left out, the code unchanged)

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class QFHRRPredictorHead(nn.Module):
    def __init__(self, in_dim: int, hv_dim: int, hidden_dim: int | None = None, num_bins: int = 8):
        super().__init__()
        self.hv_dim = hv_dim
        self.num_bins = num_bins
        mid = hidden_dim or in_dim
        self.net = nn.Sequential(
            nn.LayerNorm(in_dim),
            nn.Linear(in_dim, mid),
            nn.SiLU(),
            nn.Linear(mid, hv_dim * 2),  # (x, y) for each complex phasor dimension
        )

    def forward(self, h: torch.Tensor):
        raw = self.net(h).view(-1, self.hv_dim, 2)
        dim_mag = torch.linalg.norm(raw, dim=-1).clamp_min(1e-6)  # [B, hv_dim]
        pred_phasor = raw / dim_mag.unsqueeze(-1)                 # unit circle projection
        confidence = dim_mag.mean(dim=-1)                         # [B]
        return pred_phasor, confidence, dim_mag

    @torch.no_grad()
    def quantize_phase(self, pred_phasor: torch.Tensor) -> torch.Tensor:
        angle = torch.atan2(pred_phasor[..., 1], pred_phasor[..., 0])  # [-pi, pi]
        angle_0_2pi = angle % (2.0 * math.pi)
        bin_idx = torch.round(angle_0_2pi / (2.0 * math.pi / self.num_bins)).long() % self.num_bins
        return bin_idx


class QFHRRJEPALoss(nn.Module):
    def __init__(self, uniformity_weight: float = 0.05, conf_weight: float = 0.1):
        super().__init__()
        self.uniformity_weight = uniformity_weight
        self.conf_weight = conf_weight

    def forward(self, pred_phasor, target_angle, dim_mag=None):
        target_phasor = torch.stack([torch.cos(target_angle), torch.sin(target_angle)], dim=-1)
        cos_sim = (pred_phasor * target_phasor).sum(dim=-1)  # [B, D] in [-1, 1]
        phase_loss = (1.0 - cos_sim).mean()

        unif_loss = pred_phasor.new_tensor(0.0)
        if self.uniformity_weight > 0.0 and pred_phasor.size(0) > 1:
            mean_phasor = pred_phasor.mean(dim=0)            # [D, 2]
            unif_loss = (mean_phasor ** 2).sum(dim=-1).mean()

        conf_loss = pred_phasor.new_tensor(0.0)
        if self.conf_weight > 0.0 and dim_mag is not None:
            pred_conf = torch.sigmoid(dim_mag - 1.0)         # ~0.5 when ||raw|| == 1
            target_conf = cos_sim.detach().clamp(0.0, 1.0)
            conf_loss = F.mse_loss(pred_conf, target_conf)

        total = phase_loss + self.uniformity_weight * unif_loss + self.conf_weight * conf_loss
        return total, {"total": total.detach(), "phase": phase_loss.detach(),
                       "uniformity": unif_loss.detach(), "confidence": conf_loss.detach(),
                       "mean_cos": cos_sim.detach().mean()}
```

## Report
<!-- Claude Code fills this in, then sets status: review -->
Items 2 to 4 are built and item 3 is built at home. Nothing here has run on a card; the session's runs are the order's measurements.
- **Commits:**
  - `3d237337`: item 2, the two heads and the loss.
  - `e9ae5223`: items 3 and 4, the trainer's hook, the read and the kit's phase. The full suite at it: `9ce49568`.
  - `9c1d8e05`: the shard item 3 indexes is the pair's (c3's fixed copy and 0109's have the same sha256).
  - `f77fd7a4`: the read's cleanup through an inverted index of the pool.
  - `d1d80c90`: the plan's block up to 2 h 30 min.
  - `d1304345`: arm B's margins at the build's fact pool.
  - `9bf97c31`: item 3 built; the count before any run.
  - `881b43dc`: the run's count of each item in its checkpoints, the read by it (Cowork 07:13 and 07:24), and the kit's seen sources.
  - `bc7ea72a`, `19460362`: arm B and arm B-D (Cowork 07:35), and the fix of an arm B batch with no entities window. The full suite at it: `c58a4f41`.
  - The next commit: item 3 rebuilt for arm B, its log.
- **Files:**
  - **Item 3, the targets:**
    - `validation/builders/qfhrr_spans_0146.py`: each mention's span in 0109's doc, mirroring `entity_lines_0109`.
    - `validation/builders/qfhrr_targets_0146.py`:
      - positions in the shard's own tokens, checked against the shard's ids;
      - the split: 0109's tail only, 1 in 8 dev by a seeded hash, the rest held out;
      - T2's pool, the shared-text flag on the read's mentions;
      - arm B's pool (the items in a stated fact) and the line's mentions by split and language, in `meta.json`.
    - The staging of 0144's drop remaps these files (`validation/pod/stage_drop_0144.py`, 0144's ruling 7): the drop takes 5,066 passages out of `entities`.
  - **The hook:** `validation/qfhrr_train_0146.py`, behind `CB_QFHRR_HEAD` with `CB_QFHRR_TARGETS`, `CB_QFHRR_KINDS`, `CB_QFHRR_FREEZE`.
    - It holds a batch's marks, the joint loss, arm F's freeze and trunk load, and the logged marks.
    - **The run's count of each item** (the line's "seen", Cowork 07:13): how many times a trained micro-batch's marks target the item.
      - It is kept on the main thread, so a micro-batch the prefetch built but no step trained isn't counted.
      - It rides in every checkpoint (key `qfhrr_seen`, the items counted and their counts) and a resume takes it back. So it is exact across a resume, where a file written at log windows would miss the steps between its last write and a checkpoint.
    - `validation/train_base.py` grows by 22 lines for the hook, and by 7 more for the count: `_q_extra`, the two in-loop saves, the restore. It was already over 300 lines. The in-loop `extra` is built every step, so the count is added only where a checkpoint is saved.
    - `cubbyllm/model/assembly.py` yields `model.qfhrr`'s parameters last; absent, nothing changes.
  - **The read:**
    - `validation/read_0146.py`: the concept and confidence picks on dev and held-out.
      - **Seen** is the run's own count, from the checkpoint read. A run with no head takes another run's (`--seen-from`); with neither, the build's, said in the record. The record keeps the seen's source, items, marks and the hash of its bitmap.
      - **The draw** (Cowork 07:13): a split's mentions in one order seeded 146, then the first 20,000 on the run's line, 1,000 on shared texts and 1,000 unseen. Runs with the same seen read the same mentions; their hash is recorded.
      - The cleanup goes through an inverted index of the pool (`PoolIndex`). It gives the brute force's picks, ties included, at 0.36 s a mention on one CPU thread at 27M items, where the brute force takes 7.2 s.
    - `validation/read_0146_lines.py`: the gates and kills, the floors of 200, the token line, and the by-seed reading of "Amended 2026-12-25".
      - The lines by the build's seen are reported beside (`by_build_seen`).
      - So is the line's share by the run's count (`by_count`, Cowork 07:24, no line of its own): the 1,000 most counted items' mentions apart, the rest by count (1, 2-3, 4-7, 8-31, 32-255, 256+), each by kind.
    - `validation/read_0146_bpc.py`: held-out bpc over the trainer's validation windows, total bits over total characters.
  - **Item 4, the kit:**
    - `validation/pod/kit_0146_qfhrr.py`: the `qfhrr` phase, after `pair`.
      - Each run is read once its seen source has trained. A control's source is its seed's first joint run; `q_read_tied`'s is `q_fp_pair` (the plan's `seen_from`). So a control is read after that run.
      - The kit keeps each run's seen hash. When two runs of one seed and shape, each with its own count, differ, it says so (`seen_differs`).
    - The plan's `qfhrr_0146` block: 16 runs and a read of the pair's tied arm, in the approved order, up to 2 h 30 min.
    - `docs/RUNKIT_0144.md`: the inputs name item 3's folder `qfhrr_targets`.
  - **Arm B, before it was built:**
    - `validation/exp_0146_bundle.py`: a perfect head's ceiling.
    - `validation/exp_0146_margins.py`: the margins at the pool's size, from the exact order statistics of the random scores.
  - **Arm B and arm B-D** (Cowork 07:35): the target of each fact mention is the whole fact.
    - **Item 3's two more files** (`qfhrr_spans_0146.doc_spans_props`, `qfhrr_targets_0146`):
      - `entities.qfhrr.prop.u8`: a fact mention's property, as its index in 0109's order (255 off a fact);
      - `entities.qfhrr.subj.i32`: the doc's own entity, as a pool index (-1 when none of its mentions was kept);
      - `meta.json` names the order (`props`). The files the qfhrr block reads are unchanged, checked byte for byte against their logged sha256s.
    - **The codes** (`cubbyllm/model/heads/qfhrr_codes.py`):
      - a relation's code is the seeded bins of `p:P<pid>`, the role keys those of `role:s`, `role:r`, `role:o`;
      - binding adds bins mod 128; `fact_angle` is each block's angle of the sum of the three bound phasors, `fact_bins` the three bound bins;
      - an item's code is unchanged, pinned by a test.
    - **The heads** (`qfhrr_phase.py`): `CB_QFHRR_HEAD=B` is the paste's head, its loss taking the bundle's angle where arm P's takes a bin's (arm P's path is unchanged). `BD` is arm C's head against 1/3 at each bound bin, over ln 128.
    - **The hook:** `validation/qfhrr_facts_0146.py`, called by `qfhrr_train_0146.py` for the fact arms.
      - The marks are the train fact mentions with a property and a subject in the pool; a fact arm refuses other kinds.
      - The count is kept a role: the object's in `qfhrr_seen`, the subject's in `qfhrr_seen_subj`, both in every checkpoint.
    - **The read:** `validation/read_0146_slots.py`, both splits in one call.
      - Each slot is unbound by its role and scored against every candidate: the fact pool (every subject and object of a fact row) or the 35 relations.
      - A candidate's score is the sum over the 80 blocks of a table at its bins: arm B's, the cosine of the unbound angle to each bin; arm B-D's, the probability of each bound bin. It runs as one `embedding_bag` over the candidates' codes on the card, 128 queries at a time.
      - Then dev's 99th percentile of the wrong picks' margins, a slot kind; held-out's wrong share among the handed, a kind with fewer than 200 handed unread; met under 2% on every kind read, killed over 5% on any. Beside it, `by_count` by the run's count of the slot's item in its role.
    - **The kit:** `validation/pod/kit_0146_facts.py`, the `facts` phase after `qfhrr`, and the plan's `qfhrr_0146_b` block (B and B-D at arm U's λ, seeds 0 and 1, 45 min).
      - It runs only on the block's `go`, Nick's for the session; with none it is skipped in words. It needs item 3 rebuilt.
      - It starts when the clock leaves its minutes after the reserve, else a later session runs it. Its steps and λ are the qfhrr phase's; a later session's plan names them.
  - **The count before any run:** `validation/count_0146_lines.py`.
- **Tests:**
  - `tests/builders/test_qfhrr_spans_0146.py` (2) and `test_qfhrr_targets_0146.py` (6).
  - `tests/validation/test_qfhrr_train_0146.py` (8):
    - the marks change no token, and carry their items;
    - the count takes each trained mark's item, a repeat twice, and a resume takes it back;
    - a joint run of 6 steps, resumed to 10, ends with the count of every micro-batch the two legs trained, replayed from the sampler;
    - arm F leaves every trunk tensor as the control left it;
    - the read loads the joint run's head with its trunk, reads every held-out mention, and takes its own count, while the control takes the joint run's;
    - the bpc.
  - `test_read_0146.py` (8):
    - the draw is the first of each group in one seeded order;
    - a read's seen is its own count, else the named run's, else the build's, and is refused when it has two;
    - the line's shares by count and kind partition the line;
    - the pool index gives the cleanup's answer.
  - `test_margins_0146.py` (3: the drawn top-1 meets a full enumeration at a pool of 20,001), `test_count_0146.py` (4).
  - `test_kit_0144.py`: the smoke runs the 0146 block at a tiny shape. The control is read by arm C's count and the tied read by arm F's, with one seen hash for the seed. Then the arm B block: B and B-D trained and read by the slots read.
  - Arm B:
    - `test_qfhrr_spans_0146.py` (+1): each mention carries its fact's property in 0109's order. `test_qfhrr_targets_0146.py`: the property and subject files, and the subject's pool index.
    - `tests/validation/test_qfhrr_facts_0146.py` (7): an item's code is unchanged; a bundle unbinds to each slot by its cosine score against 1,000 other codes; arm B's loss takes the angle and arm P's is unchanged; arm B-D's target is 1/3 at each bound bin; a fact arm's marks and targets, both arms; the loss reaches the head and the count is kept a role across a checkpoint.
    - `test_read_0146_slots.py` (8): the cleanup is the top sum of the table, a tie wrong; from the exact target each slot cleans up to its own item, both arms; the threshold; the line's floor, meet and kill; `by_count`; a run of each arm trains on its facts and reads end to end (the trainer, under the card lock).
    - `test_kit_0146_facts.py` (3): the block waits for its go and for item 3 rebuilt; for its minutes after the reserve; for arm U's λ, unless its plan names one.
- **Measured:**
  - `validation/logs/exp_0146_bundle_2026-12-25.json`: the ceiling Cowork checked.
  - `validation/logs/exp_0146_margins_2026-12-25.json`: arm B's margins at the build's fact pool (25,733,951 items). The 99th percentile was registered from it.
  - `validation/logs/qfhrr_targets_0146_2026-12-25.json`: item 3, built at home on the CPU in 1 h 38 min, peak 5.51 GB.
    - 143,105,004 mentions on 1,229,972,192 tokens; every doc equals 0109's.
    - A pool of 26,941,316 items. Dev and held-out: 281,170 and 281,212 mentions.
  - `validation/logs/qfhrr_targets_0146_b_2026-12-25.json`: item 3 rebuilt for arm B, at home on the CPU in 1 h 54 min, peak 5.46 GB.
    - The ten files the qfhrr block reads are byte-identical to the first build, as is every key of its meta.
    - 95,772,371 fact mentions, each with a property (one of 35), and no subject outside the pool.
    - Arm B's read: 188,391 dev and 188,408 held-out fact mentions, about 50,000 subjects in each split. The fact pool is 25,733,951, the spans pass's count.
  - `validation/logs/suite_0146_armb_2026-12-25.txt`: the full suite before the push, 3,593 passed.
  - `validation/logs/count_0146_held_2026-12-25.json`: the line before any run (held-out, a run estimated at 16.3% of 160M tokens). It is 98.5% fact values, mostly common ones; the order's "what a pass means" rests on it.
  - The read's time, measured at home under the card lock at 27M random codes: the pool index in 53 s and 10.5 GB, then 0.36 s a mention on one CPU thread. About 1 ms a mention is expected on the box.
- **Not verified here:**
  - Every run, the box's speed, and the read's time on the card.
  - The slots read's time on the card: about 2 min a run is my estimate (20,000 mentions a split, two slots against 25.7M candidates), not a measurement.
- **Found on the way:**
  - A window's marks were looked up with a Python list against the 150M positions. numpy copies the whole array for that: 92 ms a lookup at 30M rows. It is now cast to the array's dtype.
  - `CubbyModel` has no `eval()`: the read calls none.
  - **The English head is left out of training,** by `CB_QFHRR_KINDS`' default. At a doc's first token the state has read nothing of the entity.
    - The build's `pool.seen` counted it all the same: 26.8M items, against 14.1M by the trained kinds.
    - A run reads about 3% of the shard. That is why the line's seen is the run's own.
  - **A phase-only bundle doesn't unbind to its slot's exact bins.** The angle of a sum of three phasors, less one role, lands near none of the three bins. So arm B's read scores every candidate by the cosine of each block, as the ceiling did, not by bins that agree. Against 1,000 other codes, each slot's own code wins (a test).
  - The read's fact pool is every subject and object of a kept fact row. Every mention was kept, so it equals the spans pass's 25,733,951.
- **Questions:** none.
