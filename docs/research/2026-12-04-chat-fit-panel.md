# CubbyConsul boards on making a chat reply fit the context (2026-12-04): their results, and Cowork's reading

Nick, 2026-12-04, after the learning curve's board turns (0079) and after setting aside a control on an outside model: "Lets see how we can use cubby's architecture or improve it", then "we can ask our openrouter panel via cubbyconsul". The question, the two boards and what they returned are below. Nothing here is built or measured; the measurements in the brief are 0079's of the same day.

## The two boards
Both in plan mode, on the same brief (at the end of this file), with no code access: the held-out chat sets sit inside the checkout, and these models may write chat rows later. The examples in the brief are invented, not test items.

| | seats | rounds | spent |
|---|---|---|---|
| First board | librarian DeepSeek V4.1 Flash; proposers DeepSeek V4 Pro and GLM-5.3; prover Gemini 3.8 Flash; skeptics GPT-5.6 Terra and Grok 4.7; scribe Claude Sonnet 5.5 | 4 of 4; stopped by its owner at the end, with its result written | $1.57 of a $3 cap |
| Second board (Nick: "latest glm, kimy, gpt 6 pro, and grok latest", $5, 5 rounds) | librarian DeepSeek V4.1 Flash; proposers GLM-5.4 and Kimi K3.1 Pro; prover GPT-6.2 Sol Pro; skeptic Grok 4.7; scribe Claude Sonnet 5.5 | 5 of 5 | $2.60 of a $5 cap |

## Cowork's reading

**What both boards put first, independently:** measure the served path before changing anything. Draw the four drafts at temperature 0.7 on development turns and sort every failed turn by where it failed: no good draft in the pool (the seat's fault: data, a plan, or the base), a good draft the gate refused or a bad one it passed (the gate's), or a good draft that survived and was not chosen (the chooser's). Every number in the brief was greedy, so none of them says which of these it is. Both boards also keep the read-once sets out of this: it runs on development turns.

**Where they agree after that:**
- **Host gates on the drafts:** a draft that denies what the record states is refused (the second board: a "denial lookup against record lines"), and who is who is checked by typed bindings (each thing the user names is tagged as the user's or Cubby's, and the reply is checked against the tags) in place of the surface rule on "your X". The second board accepted its skeptic's counterexample against the surface rule.
- **A reply plan (a dialogue act) before the words,** tested first with the weights as they are and with host rules choosing the act; the programs seat stays off the chat path for latency. A plan-following adapter is trained only if that replay shows a difference.
- **Mine against theirs:** the prompt's two emotion channels kept apart or merged, crossed with the coupling as it is or damped, read by running the hormone model again on recorded conversations.
- **Repetition:** a host ledger of what was said (order 0103 is this), compared with unlikelihood training scoped to closers; the training is the later, riskier arm (it can punish a warranted restatement, a user's words or a record line).
- **The narrow rows are a data hole, not an architecture question** (bare thanks, praise, questions about Cubby's mood): rows are drafted for them.
- **The base grows only on a measured residual,** after the per-kind held loss is read.
- **Act-conditional judgments in place of global ceilings:** whether a reply may end on a question depends on the act, so "at most 40% of replies end on a question" is the wrong kind of line. This corrects Cowork's own proposal of the same evening.

**What was checked against its source (the citation rule):**
- Chernyavskiy and Ilvovsky, "Transformer-based Multi-Party Conversation Generation using Dialogue Discourse Acts Planning", SIGDIAL 2023 (pp. 519-529), read in full. The second board's numbers are in its Table 1 (BART, the CDSC set, ROUGE-1 F1): 9.34 with the acts in the input and in the target, 7.39 with the acts in the input only, 7.44 with no acts. So on that set an act given only in the input did not help, and an act the model itself writes before the reply did. On the paper's other set (Movie Reddit) the input-only setting is above the baseline (7.76 against 7.45). For Cubby this argues for the seat writing the act as the first part of its answer, which is "program first, words second" (H-E18), over a plan line the host only shows it.
- Welleck et al., "Neural Text Generation with Unlikelihood Training" (arXiv 1908.04319): the paper and its claim as its abstract states it (token-level and sequence-level unlikelihood give less repetitive text at about the same perplexity). The boards' line-level readings were not checked.
- Zhan et al., "Discourse Diversity in Multi-Turn Empathic Dialogue" (arXiv 2604.11742), from its abstract: language models reuse a tactic in the next supporting turn at 0.50 to 0.56 against 0.27 for people, and a reward for a new tactic across turns lowers that repetition by 26.3% on a 4B model. It is the same defect one level up: the move repeats, not only the sentence.
- Cohen et al., "Dynamic Planning in Open-Ended Dialogue using Reinforcement Learning" (arXiv 2208.02294): the paper exists as cited. **Not checked:** the first board's figures from it (20% more turns ending in questions, cooperation on them down 9.5%). They are not to be quoted before they are.
- **Not checked:** the TinyStories line the second board disputes, the two taxonomy references (ISO 24617-2, SWBD-DAMSL), and the two December 2026 papers in the second board's collected list, which its plan does not use.
- **Wrong:** the first board's list holds an unrelated mathematics paper (arXiv 2002.02790, on links and signatures), a retrieval error of its librarian.

**What the boards caught in the brief:**
- The row counts given (5,183 + 38,134 + 35,777) sum to 79,094, not 79,250. The 156 missing rows are Nick's own 52 rows, each three times; the brief left them out of the breakdown.
- The gates' numbers in both plans are the seats' own conventions, with no outside source; both boards say so.

**What neither board settled:** the act taxonomy (about eight host-chosen acts, or a published scheme); how a rule act tagger is validated without reading held data; the French line; whether a planner's latency fits the first answer's three seconds.

**What Cowork would order, in this sequence:**
1. The replay of the served path on development turns, with each failure sorted as above, and with three gates replayed on the same pools: the repeat ledger (0103), the denial lookup against the record, and typed who-is-who bindings. No training; the home card for under an hour.
2. From its result: if good drafts are in the pools, the gates and the chooser are built and served. If they are not, the reply plan is tested, the seat writing the act first.
3. Beside either: the drafting plan for the narrow kinds of turns, and the mood channels test.

## The second board's result, as returned

### Plan
Replay the 4-draft, temp-0.7 pools on development data, with turn 1 split, to find which stage fails. Then fix the gates and the denial lookups, and add typed bindings. Test plans and defect-5 coupling on development data only. Use scoped unlikelihood and base changes only on measured residuals. [turn:5/prover] [turn:5/proposer] [turn:5/proposer-2]

### Steps
1. Replay the pools and classify each failure as generation, gate, chooser or coverage. [turn:5/prover]
2. Replay the recorded false self-denials through the gates, and build the denial lookup against record lines. [turn:5/prover] [turn:5/proposer]
3. Add typed bindings, with turn 1 reported separately. [turn:5/proposer-2] [turn:5/proposer]
4. Compare prompt-only, host-rule, human-labelled and trained plans, with a matched control. [turn:5/prover] [turn:5/proposer-2]
5. Cross separated or merged prompt channels with native or attenuated coupling, using a counterfactual ODE rerun. [turn:5/proposer-2] [turn:5/prover] [turn:5/proposer3]
6. Audit the prefixes for earlier closers, then compare the ledger with scoped token-level unlikelihood. [turn:5/proposer] [turn:5/proposer3] [turn:5/prover]
7. Run French and latency as separate gates. [turn:5/prover] [turn:5/proposer-2]
8. Grow the base only on a controlled residual. [turn:5/proposer-2] [turn:5/proposer3]

### Risks
The seat ignores the plan. Gates expose an empty candidate pool. Numeric bars are weak. Unlikelihood suppresses legitimate reuse. French or latency fails. [turn:5/proposer-2] [turn:5/skeptic]

### Open questions
Disputes 1–7 above.
- Token-level unlikelihood against cross-turn reuse: whether it should be scoped to a closer inventory plus content n-grams, or demoted to an extension tested last. The prefix-coverage audit of earlier closers in the rows is still owed.
- Plan trigger and rank: whether a prompt-only plan is the tied cell (SIGDIAL D1 7.39 vs D2 7.44; D 9.34 only with the act in the target), and whether a plan-following LoRA is trained only after a development-replay difference or only if temp-0 fails.
- Act-conditional bars: the numbers are unsettled. Proposer3 sets unwarranted moves ≤2% on the fresh slice. Proposer gives none. Prover proposes a paired-interval margin that is not yet measured.
- Defect-5 targets: proposer's ≤6% thanks-back and ≤5% "I'm curious" with kills above 12% and 8%, against the skeptic's objection that those kills pass a system above today's rates and the prover's view that the rates are diagnostics.
- French kill line: a miss ≤ English miss + 3 points, or 95% per language (binder-side accuracy for proposer3). The first can pass far under 95%, and the second kills the current system rather than the change.
- Reading of TinyStories L143: a hint to locate the miss before growing the base, or a qualitative note on synthetic stories that does not separate depth from an unbound side.
- Taxonomy source: a host-chosen set of about eight acts, ISO 24617-2 as reference only, SWBD-DAMSL distinctions, or none (the librarian found no taxonomy paper).
- Whether the appraisal is additive (to verify in code first), the cost of token-level unlikelihood, and the latency of any planner.

### Provenance
Merged from the round 5 answers. Gate numbers are the seats' own and are contested in disputes 3–5.
- Agreed in round 5: replay first, development-only plan test with the read-once slice kept for final confirmation, typed bindings in place of the "your X" surface rule (the skeptic's counterexample accepted), act-conditional judgments in place of global ceilings, a counterfactual ODE rerun for defect 5, and base growth only on a controlled residual.
- Rejected: the ~300 ms plan decode, as unsourced [turn:5/proposer] [turn:5/proposer-2]. Sequence-level unlikelihood, because it decodes inside the loop [turn:5/proposer3] [turn:5/skeptic] [turn:5/librarian] [paper:1908.04319 L61-L66].
- Sources cited in the disputes: SIGDIAL [web:https://aclanthology.org/2023.sigdial-1.48.pdf], unlikelihood [paper:1908.04319 L51-L53], TinyStories [paper:2305.07759 L143], ISO 24617-2 [page:https://aclanthology.org/L12-1296/], SWBD-DAMSL [page:https://aclanthology.org/J00-3003/].

### Sources (collected)

- [paper:2612.06319] Learning to Learn Experiential Knowledge, 2026-12-03
- [paper:2612.06322] Agentic Geometric Perception, 2026-12-03
- [paper:2612.06316] LoopDrive: Compact End-to-End Autonomous Driving with Selectively Looped Transformers, 2026-12-03
- [paper:2612.05963] Tracepiler: Reasoning Traces as Programs: A Language and Checked Verdicts for Natural-Language Reasoning, 2026-12-03 L1-L2, L134-L171, L240-L246, L159, L162
- [paper:2611.28298] Language Model Harnesses can be Compositional Generalizers, 2026-11-20 L7-L9, L35-L39
- [paper:1908.04319] Neural Text deGeneration with L44-L68, L40-L43, L61-L68, L51-L53, L53, L63-L65, L44-L90, L61-L66, L77, L68, L72-L74, L55-L58, L82-L89, L61, L66, L47-L53, L59-L68, L60-L68, L51-L52, L67-L68, L72, L76-L77, L52, L64, L56-L58
- [paper:2604.11742] Discourse Diversity in Multi-Turn Empathic Dialogue L21, L36, L38, L40, L48, L54, L197-L299, L310, L40-L48, L38-L48, L36-L45, L36-L68
- [paper:2305.07759] TinyStories: How Small Can Language Models Be and Still Speak Coherent English? L133, L450, L143, L130-L131, L142, L136-L143, L143-L143, L157-L159

## The first board's result, as returned

### Plan
Measure the four-draft serving path first and audit whether the self-record was in the prompt on the 18 failures. Then test host rule acts, a bilingual blocklist as a diagnostic, narrow slots with a denial gate, token-level unlikelihood for repetition, and an emotion-prompt comparison. Base changes wait for per-class held loss. [turn:4/proposer] [turn:4/proposer-2] [turn:4/prover]

### Steps
1. Step 0: baseline at 0.7 with the chooser (per-draft, survivor, selected and all-fail rates, p95 timing), the record audit on the 18 failures, and the extractor error counter. Skeptic and skeptic-2 call this a precondition, not a result. [turn:4/proposer-2] [turn:4/skeptic-2]
2. Bilingual blocklist replay, graded on substitution and on human-labelled answerhood. [turn:4/proposer-2] [turn:4/skeptic]
3. Validate the rule act tagger. The protocol is disputed (open question 1). [turn:4/proposer] [turn:4/proposer-2]
4. Act-prefix replay with existing weights. Rules choose the acts first and the programs seat stays off the chat path. The README reports 0.07 s for rule-planned questions against a 2.74 s median on the same bench. [page:https://github.com/Grillcheese-AI/CubbyLLM] [turn:4/librarian] [turn:4/proposer]
5. Emotion prompt arms with a mirror check, scored on ownership and hormone fidelity. [turn:4/proposer-2] [turn:4/skeptic]
6. Token-level unlikelihood LoRA, measuring closing-sentence repetition. If repetition stays above 5%, fall back to sequence level. [paper:1908.04319 L53] [turn:4/proposer]
7. Slots plus denial gate on the 18 known failures, reporting all-fail. Slots cannot catch surface denials. [turn:4/proposer] [turn:4/proposer-2]
8. Tail rows for bare thanks, praise and mood questions. Defect 6 is a data hole, and the skeptic holds it is not architecture-fixable. [turn:4/proposer-2] [turn:4/skeptic]
9. Delayed-reference state test, then the MinGRU state probe. [turn:4/proposer]
10. Per-class held loss before any base change. [turn:4/proposer-2]

### Risks
- The blocklist moves the attractor to a paraphrase. [paper:1908.04319 L17] [turn:4/skeptic]
- Gate numbers are conventions with no source. Proposer, proposer-2, prover and the skeptics concede this. A gate can also be met by suppressing warranted restatement or clarifying questions. [paper:1908.04319 L16] [turn:4/librarian] [turn:4/skeptic]
- Act validation is circular or collides with read-once. [turn:4/skeptic] [turn:4/skeptic-2]
- Unlikelihood may penalise user words and record lines. The rows show 0 of 3,360 repeats, so there is no offline test, and the paper has no French result. [paper:1908.04319 L51-L53, L74] [turn:4/skeptic-2]
- The emotion arms may change the specified mood pathway. [turn:4/skeptic] [turn:4/skeptic-2]
- A rule-chosen question-ending policy may repeat the paper's result: the best policy ends 20% more turns in questions, and cooperation on those questions falls 9.5%. [paper:2208.02294 L127] [turn:4/librarian] [turn:4/skeptic-2]

### Open questions
1. Act validation: 100 of the 5,183 training rows (gate ≥90%, kill <80%) [turn:4/proposer]; a fresh hand-labelled gold set of ~150 held turns [turn:4/proposer-2]; or synthetic dialogues plus a one-time scripted pass over the 300 [turn:4/prover]. Skeptic and skeptic-2 say all of these are circular or collide with read-once.
2. Latency: the librarian says the 2.74 s figure is in the README and the withdrawal should be reversed. Proposer, prover and skeptic still treat it as withdrawn. Prover repairs L10 as a conditional inequality.
3. Capacity vs attractor: proposer and proposer-2 hold "no capacity change yet indicated". Prover argues the falling loss shows capacity is sufficient. Skeptic-2 rejects that wording, since the paper's more-data claim concerns repetition in GPT-2-style generation only. [paper:1908.04319 L8, L9, L10]
4. Unlikelihood budget: prover estimates under 5% extra compute, about 63 min. Skeptic says this is inference, not measurement.
5. Use of 2208.02294: proposer and proposer-2 cite it as structure only, and proposer-2 reads it as a warning. Skeptic-2 calls it a precedent against the objective.
6. Gate numbers: proposer-2 proposes question-ending ≤35%, stock ≤25%, repetition ≤2%, all-fail ≤10% (kill >8%), defect 5 ≤10%. Prover derives the ≤35% and ≤5% lines from training frequency. None has an outside source.
7. Emotion arms: three arms plus a mirror check and a separately logged contagion cap (proposer-2), or four arms with prover's Stance line as arm B (prover, proposer). Skeptic wants owner, cause, acknowledgement and hormone-fidelity scored separately. Skeptic-2 says an untested prompt edit changes the spec.
8. Self-record authorisation: act plus record query plus denial gate (proposer, proposer-2), or an identity-query intent (prover). Skeptic says the stale-line class is unobservable in the 18 failures. Skeptic-2 says an act that authorises record speech and a loss that penalises prompt tokens pull opposite ways.
9. Blocklist: kept as a diagnostic (proposer-2, prover). Skeptic says it cannot show answerhood, so human-labelled uptake is needed.
10. State replacement: proposer deprioritises it pending a delayed-reference test. Skeptic says it is an untested lossy transform.
11. Trunk facts: the README shows base450m and truncates at "It has 57", so 576M is neither confirmed nor refuted. [page:https://github.com/Grillcheese-AI/CubbyLLM] The row addends sum to 79,094, not 79,250, and a hormone count of 5 was found but unread. [turn:4/skeptic-2]
12. Defects no architecture fixes: proposer-2 adds wrong-fact-store failures and the spec part of defect 5. Skeptic and skeptic-2 name none.

### Provenance
Plan from proposer, proposer-2 and prover. Objections from skeptic and skeptic-2. Sources from the librarian. Proposer withdrew the 50-turn held spot-check and adopted token-level unlikelihood. Prover conceded the 2.74 s derivation and the sourceless gates. Skeptic-2 withdrew the claim that unlikelihood is post-hoc.

### Sources (collected)

- [paper:2208.02294] Dynamic Planning in Open-Ended Dialogue using Reinforcement Learning L1-L94, L1, L6, L16, L24, L28, L29-L41, L18, L19, L20, L43, L56, L58, L63, L66, L68, L64, L81, L82, L84, L87-L88, L89-L94, L63-L68, L80-L82, L28-L41, L56-L58, L84-L88, L18-L20, L81-L82, L64-L66, L12, L51, L27, L108, L127, L121, L124, L123, L119, L110
- [paper:2002.02790] Slopes of links and signature formulasThanks: The first author was partially supported by the TÜBİTAK grant 118F413. The L2
- [paper:1908.04319] Neural Text deGeneration with L2, L35, L44, L46, L59, L91, L16, L17, L38, L64, L68, L52, L6, L8, L9, L41, L43, L53, L16-L17, L10, L47-L50, L72, L74, L51-L53, L61-L64, L66-L68, L76-L77, L11

## The brief, as sent to both boards

**How should Cubby's architecture be used or changed so that a chat reply fits the context, and how is each change tested offline before it is built?**
### What Cubby is
CubbyLLM is a neurosymbolic stack (the architecture is called SERA) in which the language model is the smallest, most replaceable layer. For a question of fact, a small "programs seat" proposes a program, the host places every name and number through slots (the seat writes `$E1`, never a name), a VM (CubeLang, Rust) checks every step against stored facts, and Cubby speaks only a verified answer or refuses with a reason. The rule everywhere: the model proposes, the host disposes.
- **The base:** Cubby's own, 576M parameters, 32 layers (11 windowed-attention layers and 21 MinGRU layers), a 128k vocabulary, English and French. It has read 7.57B tokens. At equal text its grammar is level with Pythia-410M's (BLiMP 80.3% against 79.1%).
- **Seats** are LoRA adapters (rank 16) on that base: a programs seat and a talk seat. Served on one consumer card (12 GB), about 30 ms a token.
- **Mood:** a hormone model (an ODE) gives Cubby eight Plutchik scales from -10 to +10. The user's emotion, read each turn, is appraised into the hormones.

### How a chat turn is made today
1. The host builds a prompt: `Mood:` (Cubby's eight scales), `Shade:`, `They seem:` (the user's emotion, one of 27 labels, read by the same talk seat), `Facts:` when the host's fact loop verified some, then the conversation as `User:` and `Cubby:` lines, then `Cubby:`.
2. The talk seat writes the reply. Served: four drafts at temperature 0.7. In the measurements below: greedy.
3. The host refuses a draft with a loop inside it, a feeling word the mood does not back, a body or a past, an unasked emoji, or a claim against Cubby's record; a chooser then orders the survivors by value, risk, novelty (against the last 8 replies) and social weight, modulated by the mood.
4. **Not checked at serving:** who is who (I / you), a sentence already said in an earlier reply, whether the reply takes up anything the user said.
Chat has no plan step: the talk seat decides what to say and says it, in one pass. The record vocabulary knows one dialogue act for all of it, "small talk".

### The training
One epoch of LoRA from the previous talk adapter, 79,250 rows: 5,183 rows from 906 drafted conversations (18% of the graded words), 38,134 emotion-read rows (17%), and 35,777 rows replayed from the previous adapter's families, templated voice and fact wording (65%). A learning curve trains on 250, 500 and 1,000 conversations at equal presentations; the first two are read, the third is training now.

### What goes wrong (measured 2026-12-04; the arms with 250 and 500 conversations; greedy)
1. **Stock replies.** "What's on your mind?" closes 12% of replies; it is in 0.05% of the training answers. 16% to 25% of replies use the mould "I don't have X, so I can't say what you ..." (5% of chat rows have "I don't have"). 71% to 84% of replies end on a question (55% in the rows).
2. **It repeats itself.** In 40 held conversations, 11% of later turns reuse a closing sentence Cubby already used in that conversation (14 of 127). In the rows: 0 of 3,360.
3. **Who is who.** By a hand read of 300 held turns, 87.0% and 84.3% of replies keep it (the line is 95%). The user's "your X" comes back as "your X"; what was asked of Cubby is said of the user; a thanks is answered with the same thanks; Cubby speaks of itself as some other thing.
4. **False of its own record.** It says it has no name or no creator (6 of 300 replies at 500 conversations); the record states both. It says "I don't have feelings" (12 of 558); the design gives it a mood, and no training row says so.
5. **It takes the user's emotion for its own.** When the user seems grateful it thanks the user back in 22% of replies (4% otherwise); when the user seems curious it says "I'm curious" in 13% (3% otherwise). The rows do the same, less (8% against 2%; 6% against 1%). By design the hormones move Cubby's mood with the user's: a curious user leaves Cubby's anticipation at +1.8 on average, a grateful one its joy at +4.2.
6. **The rows are narrow.** User turns of three words or fewer: 2.2% (the median turn has 17 words). A bare "thanks": 0 rows. Praise of Cubby: 0.2%. A question about Cubby's own mood: 0.3%.
7. **More conversations lower the loss, not the defects.** Held chat loss: 3.19 at the start, 2.92 at 250 conversations, 2.49 at 500. Defects 2 to 5 did not improve from 250 to 500.
Three illustrations, invented for this brief (not test items):
- User: "Thanks, your explanation was clear." Cubby: "Thanks! Your explanation is clear. What's on your mind?"
- User: "Who made you?" Cubby: "I don't have a maker, so I can't say who made you. What's on your mind?"
- User: "thanks" / Cubby: "I'm glad you're enjoying it. What are you curious about?" / User: "ok thanks again" / Cubby: the same reply.

### Parts of the architecture chat does not use yet
- **Slots:** the host extracts spans (names, numbers, referents) with their positions, the seat writes slot ids, the host fills them. Used for programs only.
- **Program first, words second:** a proposed plan is checked by the host before anything is said. Chat has no plan.
- **State written back:** in the arithmetic loop the seat never sees its own earlier text; after each step the host writes the state and the seat sees that.
- **A gate that makes each step stand on words of the question** (being built for fact plans).
- **Worlds:** stores the VM can query. Cubby's record about itself is a list of lines, not a world the chat turn queries.
- **The chooser:** value, risk, novelty, cost and social weights set by the mood; it orders drafts today.
- **A spiking input layer** that every input is to pass through and that routes the turn (planned, not built).
- **Recurrent state:** the MinGRU layers' state can be kept per conversation and forked.

### Constraints
- The base stays Cubby's own. No outside model takes part in serving. Outside models are for research, as here.
- Growing the base to about 1 to 1.5B, or more pretraining text, is allowed if the evidence asks for it; the last 4.8B tokens took 21 hours on one A100. A LoRA run of about an hour is cheap.
- Chat rows may be written by open models; facts never are.
- Everything new sits behind a flag, with a gate and a kill line written before it is measured, and held-out data read once.
- English and French; serving on the consumer card; the first answer in about 3 seconds today.

### The question
Rank the ways to make a reply fit the context: answer what was said, keep who is who, not repeat, speak of itself from its record and its own mood. For each option give: the mechanism; which of defects 1 to 7 it addresses; what the host does; what is trained, if anything, and from what data; how to test it offline first on the transcripts and rows we already have; a gate and a kill line; what would make it fail. Consider at least:
a. a dialogue act or reply plan chosen before the talk seat words it, by host rules, by the programs seat, or by the chooser;
b. slots for perspective (the user's things, Cubby's things) and for what Cubby may say of itself (record lines, the feeling words its mood backs);
c. a host-written conversation state in place of raw history;
d. host gates on drafts (who is who, repeats, standing on the user's words), and more drafts when all fail;
e. the coupling between the user's emotion and Cubby's mood: how much contagion, and how the prompt keeps "theirs" apart from "mine";
f. changes inside the base: attention window, memory, recurrent state per conversation, size, more text;
g. the training mix and the kinds of turns drafted.
Add options we did not list. Say plainly which defects no architectural change will fix, and what evidence would tell a data problem from a base that is too small or has read too little. Cite prior work where it exists (plan-then-realize dialogue, dialogue acts, small-model chat, empathy against emotional contagion, repetition control), with sources.
