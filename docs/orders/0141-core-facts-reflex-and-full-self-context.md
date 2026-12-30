# 0141 — Core-facts reflex, full self-record context, and chooser grounding
status: review (2026-12-19; local CPU implementation and unit tests green; practice-150 card read pending)
written: 2026-12-19 by Antigravity · approved: 2026-12-19 by Nick · hypothesis: none (serving wiring & grounding fix)

## Why
Casual chat turns miss basic facts and self-questions lose mood/history context for three concrete reasons on today's trunk:
1. `ChatState.talk_context` returned early on `about_cubby` questions with a truncated 7-key block (`block(lang)`), stripping `turns` history and `Mood:`/`Shade:`/`They seem:` lines even under `CB_TALK_FORMAT=2` and omitting `mood`, `feelings_answer`, `can_do_answer`, `not_yet`, `architecture`, `runs_on`, `mission`, `boundaries`, and `visual_brain`.
2. `ask_opinion.py` (`CB_OPINION_FACTS`) only triggered on opinion phrasing ("do you like X?"), so ordinary chat turns mentioning named entities or concepts got zero `Facts:` lines.
3. `saying.rank` penalized drafts that reused names/numbers from the user's message or `Facts:` lines when `casual_fallback` was off, and unconditionally added `+0.25` for `"?"` even when the previous reply already ended in `"?"`.

All three fixes are flag-gated and off by default, keeping existing behaviour bit-identical when unset.

## Build
- `cubbyllm/reasoning/core_facts.py` (new, `< 220` lines, `__wiring__ = "WIRED"`):
  - Flags (all off by default): `CB_CORE_FACTS=1` (implies both below), `CB_FULL_RECORD_CTX=1`, `CB_NO_QUESTION_BIAS=1`.
  - `subjects(user_text, max_n=2)`: extracts opinion subjects, capitalized entity spans from `opener_view`, and non-common content words while skipping greetings/thanks and self-questions.
  - `populate(brain, user_text, max_facts=6)`: local-only lookup (`ask_loop` with `fallbacks=[]` — zero network/web — or `FactStore` skipping `"(latent)"` rows) into `brain.chat.turn_facts`.
  - `turn_grounded(chat, user_text)`: backs `saying.specifics` from `user_text`, `turn_facts`, `facts_kept`, and (on self-questions) `cubby_record.lines()`.
- `cubbyllm/speech/cubby_record.py`: added `_FULL_ABOUT` EN/FR patterns and `full_block(lang)` under `CB_FULL_RECORD_CTX=1` / `CB_CORE_FACTS=1`.
- `cubbyllm/speech/chat_state.py`: under `CB_FULL_RECORD_CTX=1` + `CB_TALK_FORMAT=2`, self-questions keep `turns` history, `facts_before`, `watch`, `mood`/`shade`/`seems`, and `full_block(lang)`.
- `cubbyllm/speech/chat.py`, `cubbyllm/affect/saying.py`, `cubbyllm/brain.py`: minimal hooks for `core_facts.populate`, `core_facts.turn_grounded`, and `suppress_q_bonus` when `history[-1]` ends with `"?"`.
- `tests/speech/test_core_facts_0141.py`: pins off-by-default bit-identity, full self-record context (EN/FR), `ask_loop` no-web fallback isolation + restoration, `FactStore` latent exclusion, `turn_grounded` scoring, and question-bias damping.

## Acceptance (pre-registered)
- Flags off: `talk_context`, `saying.rank`, `cubby_record.is_about_cubby`, and `CubbyBrain._opinion_facts` remain identical to before.
- `tests/speech/test_core_facts_0141.py` passes cleanly.
- Practice-150 card read (pending): compare served reply quality with `CB_CORE_FACTS=1` vs off, keeping 0 wrong answers spoken (kill: any wrong fact spoken or any web fallback invoked from chat).

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, `< 300` lines a file, `__wiring__`, zero local paths, 0 wrong answers spoken).
- Local-only lookup: `loop.fallbacks` is always cleared during chat lookup and restored in `finally`.

## Out of scope
- Retraining the talk seat (order `0105`).
- Changing the default served preset (Nick's call after practice-150 read).

## Report
- **Commits:** uncommitted (working tree only)
- **Files:** `cubbyllm/reasoning/core_facts.py`, `cubbyllm/speech/cubby_record.py`, `cubbyllm/speech/chat_state.py`, `cubbyllm/speech/chat.py`, `cubbyllm/affect/saying.py`, `cubbyllm/brain.py`, `tests/speech/test_core_facts_0141.py`
- **Tests:** `tests/speech/test_core_facts_0141.py` and `tests/validation/test_bench_0141.py` passed.
- **Measured** (`validation/logs/bench_0141_2026-12-19.json`, `today` reproduces `0104`'s `47, 89, 79, 70` exactly; counts only):

  | pool | today (good/safe/W/R/q) | 0141 | 0106 | 0141+0106 |
  |---|---|---|---|---|
  | `v3a_s0` | 47 / 3 / 20 / 5 / 22 | 47 / 3 / 20 / 5 / 21 (ch 1) | 52 / 3 / 17 / 5 / 20 (ch 31) | 52 / 3 / 17 / 5 / 19 (ch 32) |
  | `curve_A_s0` | 89 / 0 / 16 / 7 / 125 | 89 / 0 / 16 / 6 / 123 (ch 11) | 96 / 0 / 16 / 6 / 116 (ch 45) | 95 / 0 / 17 / 6 / 113 (ch 49) |
  | `curve_A2_s0` | 79 / 1 / 19 / 9 / 111 | 78 / 1 / 20 / 9 / 109 (ch 5) | 84 / 1 / 19 / 9 / 108 (ch 41) | 85 / 1 / 19 / 9 / 106 (ch 42) |
  | `curve_A_s1` | 70 / 4 / 19 / 12 / 117 | 69 / 4 / 22 / 12 / 114 (ch 14) | 79 / 4 / 18 / 10 / 117 (ch 32) | 80 / 4 / 20 / 10 / 116 (ch 38) |

  - **Reflex & self-record coverage:**
    - `practice_150`: `ask_opinion.subject` matched **0 / 150**, `core_facts.subjects` matched **31 / 150** (9 with 2 subjects); `about_cubby` **6 → 7**, self-record tuples **12 → 25** (EN & FR) + `turns` history + mood lines.
    - `short_150`: `ask_opinion.subject` matched **0 / 150**, `core_facts.subjects` matched **25 / 150** (6 with 2 subjects); `about_cubby` **11** turns gaining **12 → 25** tuples + history + mood.
  - Note: re-picking alone shows `0141` trims question endings on every pool, while unbacked grounding relief without `0106`'s perspective-zero guard slightly raises `W` on `curve_A_s1` (`19 → 22`; `18 → 20` with `0106`). Pair `CB_CORE_FACTS=1` with `CB_TALK_PICK=1` for live card reads.
- **Not verified here:** live grilly2 generation with `CB_CORE_FACTS=1` / `CB_FULL_RECORD_CTX=1` (flag columns added to `validation/sft/served_0104.py`); live VM-mediated `test_chat.py` tests hit sandbox `[WinError 5]` spawning `cubelang.exe`.
- **Found on the way:** `cubbyllm/brain.py` stays strictly `< 300` lines; `FactStore` exact-subject lookup uses `planner.parse_fact`'s `"OBJ is the REL of SUBJ"` template.
- **Questions:** none.
