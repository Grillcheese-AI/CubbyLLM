# 0191 — The 1B's mix, second version: what Nick opened, and everything since November in the datasets folder
status: in progress (Code C, 2026-12-31: item 0, the list); approved by Cowork 2026-12-31, on Nick's words in 0144; taker: Code C, after 0181's regression and before 0185; then Code A applies what Cowork rules
written: 2026-12-31 by Cowork · follows: 0144 (the mix, `validation/builders/mix_0144.json`) · hypothesis: none

## Why
Nick opened the 1B's mix on 2026-12-31 (0144, "Data for the prototype, opened further"): seven kept-out sources go
in, and "everything since november" in the datasets folder.
- **The gap:** 43 top-level entries were created in that folder since 2026-11-01. Some are in the mix already, some
  are held or test sets, some are new. Nobody has the list with a state beside each.
- **What it brings:** the long run's corpus is decided once, with every source classed, before a token is uploaded
  and the trunk's $800 is spent.
- **In plain words:** a full list of the new data with a yes, a no or a "needs a look" beside each, so that nothing
  enters the big run by accident and nothing useful is left out.

## Build (Code C): read-only, no shard is built
0. **The list.** Every top-level entry of the datasets folder (`$CUBBY_DATASETS`) created since 2026-11-01, and the
   seven sources Nick opened, wherever they are kept: WorldReasoner, EM-DAT, Mitchell's book, MELD,
   `conversations_svc`, Dolly-15k and the conversation sets with no licence found.
   - **And the temporal folder** (Nick, 2026-12-31: "historical data is very important too"): its `historical`
     files and its `nyt_data`.
     - `historical`: a row a file. Who or what wrote it (a book's text, a person's list, a model's output), and
       whether the mix holds it already under another name (`verified_facts`, `books`).
     - `nyt_data`: the months held and the months missing, the fields a record carries (a headline, an abstract,
       a lead paragraph, a full text if any), its tokens on a sample, and its languages. Nick put it in for this
       prototype knowing what its terms are reported to say (0144).
1. **A row for each:**
   - what it is in a line, its files, its bytes, and its rows or documents;
   - **its state against `mix_0144.json`,** one of: in already (which source); a held or test set of an order (which
     one, from `kept_out`); a public benchmark's test or dev split; new;
   - **for a new one:** its licence as its card or README states it, quoted with the file's name; its class by
     0144's classes; its languages; whether anyone other than Nick wrote any of it; its tokens, estimated with the
     trunk's tokenizer on a sample; and the split that may go in;
   - **for a set with a train side and a held side** (the rule rows, the long rows, the route rows, GSM8K, MATH,
     OASST1): which side is which, by the order that split it.
2. **The French share,** which no one has measured: tokens by language for the mix as approved (option b), and with
   the new sources. On a sample of each shard, with the method stated.
3. **A proposal, as numbers only:** the mix's second version. Each new source's share at 2 passes or fewer, and what
   the 13 give up for it. `mix_0144.json` is not edited.
4. **The screens it would need, named and not run:** which new source is screened against which held sets before it
   goes in.

## Acceptance (pre-registered)
- **Every entry has a row and one state.** None is "unknown" without the reason.
- **Every new row has a licence quoted from a file,** or "none found" with where the search looked.
- **No held or test set of any order is proposed for the mix.** The check is the proposal's files against
  `kept_out`, by name, and by hash where an order gives one.
- **The token estimates state their sample and their method.**
- **Nothing changes:** nothing is tokenized into a shard, uploaded or moved, and no file in the datasets folder is
  written.
- **Kill:** a row or a line of a held or test set printed in the report or in a log. Counts only.

## Constraints
- Read-only. For a held or test set: counts, never a sample of its rows.
- **`conversations_svc`:** Nick says they are his, or written by the lab. Report counts and the speakers' labels
  only. If a file names a speaker who is neither, stop on that file and say so: his rule of no client data stands.
- **EM-DAT and Mitchell's book:** nothing of theirs is copied into the repo or a log. Counts and file names only.
- **The New York Times' files:** counts, months and field names only in the report and the logs; no headline or
  text of theirs. The key file beside them is not opened for this order, and nothing is downloaded.
- The prototype's weights stay internal (0144). No account, key or address in any file.

## Out of scope
- Building or tokenizing a shard, and editing `mix_0144.json`: Code A's, after Cowork's ruling.
- The screen of the 13 (0144's own job).
- The first session on AWS: it runs on the mix as it stands.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:** <against each acceptance line>
- **Not verified here:**
- **Found on the way:**
- **Questions:**
