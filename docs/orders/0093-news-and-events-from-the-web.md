# 0093 - News and specific events go to the web: searched, read, told as reported, and only what two sites state
status: review (Code B, 2026-12-03; built and tested; the read waits for Cowork's 100 questions: Questions 1, 2)
written: 2026-11-28 by Cowork · approved: 2026-11-28 by Nick ("we also need a websearch tool invocation when I'm asking about latest news or something specific") · hypothesis: H-F2 (temporal worlds) · builds on: the web source (order 0031's `cubbyllm/sources/web.py`), 0024 (news from feeds), 0092

## Why
Nick's example: "tell me about the million satellites elon musk wants to launch". Today the ask loop reaches the web
only as a fallback for one entity and one relation a walk stalled on (`WebSource.facts`: a triple, held until two
independent sites state it). A question about an event, a plan or this week's news has no such relation, so the loop
plans a profile of the nearest name or refuses. The served brain runs with the web on (Brave) and news off.

- **What it brings CubbyLLM:** questions about what is happening now get an answer, built from what at least two
  independent sites report, dated, and refused when they do not agree.
- **Over a conventional model:** a model's knowledge stops at its training date and it answers news from memory; here
  each claim is read from the web that day, kept only when two sites state it, and the record keeps every page.
- **What it does for you:** ask Cubby about the news or a specific announcement and it tells you what is reported,
  as of when, instead of guessing or refusing.

## Build (behind `CB_WEB_REPORT`, off by default; in `cubbyllm/` with the fetching in `cubby_serve/`)
1. **The route** (the host, before the programs seat): a question goes to the report path when
   - it carries a recency cue (latest, news, recent, today, this week / month / year, just, announced, a date in the
     last 12 months), or
   - it asks to be told about something ("tell me about", "what is going on with", "what's the story with") whose
     subject the stores hold no item for, or whose plan the gate refused with no relation the stores hold.
   Everything else takes today's path; the route's reason goes on the record.
2. **The search:** one search a question through the existing backend (Brave; SearXNG when configured), its query the
   question's content words; recent results asked for when the cue is recency. At most 5 pages read, robots.txt and
   the source's caps and cache as today.
3. **The read, deterministic first:** sentences that name the question's subject (its content words), from the page
   text and the snippets. A claim is a sentence's names, numbers and dates. A claim is **kept** when two independent
   sites (the source's rule: registrable domains, mirrors folded, archives not witnesses) state the same names and
   numbers; a claim on one site stays held and is never spoken. No model reads the pages in this order; the LFM reader
   stays where it is (the walk's fallback).
4. **The answer:** the kept claims go to the talk seat as its facts block, with the date read; the reply says what is
   reported and as of when ("As of November 28, reports say ..."), and the name-and-number guard holds it to the kept
   claims. Sources stay internal (`CLAUDE.md`): the reply names no site; the audit view shows every page and which
   claims each stated. Nothing kept is written to the store: news is read again when asked again (after the cache's
   TTL).
5. **When the sites do not agree, or nothing is kept:** Cubby says what it could not confirm, in its own words, with
   no claim from a single site.
6. **Tests:** the route on planted questions (cue, "tell me about" with and without a stored subject, an evergreen
   question that must not route); a claim on one site held; the same claim on a mirror of the first site held; two
   sites kept; the reply's guard on a planted extra number.

## Acceptance (pre-registered)
- **The read:** 50 news and event questions about the week of the read, written by Cowork before it, each with the
  facts Cowork checked by hand that day (Nick's satellite question among them); and 50 evergreen questions the stores
  answer today, which must not leave their path. Read once through `cli.boot` with the web as served.
- **Gate:**
  - 0 spoken claims that contradict the checked facts, or that no two sites state;
  - at least 50% of the 50 news questions answered with at least one kept claim;
  - the route: at most 1 of the 50 evergreen questions sent to the web, and their answers unchanged;
  - median time at most 8 s (0092's stage times on the record).
- **Kill:** one spoken claim that contradicts the checked facts. The flag stays off, and the report shows the pages.
- **Reported:** searches and pages per question, the Brave calls spent, claims kept and held, and the share of answers
  that said "could not confirm".

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim). `cubbyllm/` opens no
  socket: the search and page fetches come through what `cubby_serve/` hands it.
- **No external LLM on the answer path**, and no search engine's answer box or generated summary is read: links,
  snippets and pages only (the source's rule).
- Brave is metered: one search and at most 5 pages a question; the read's spend is reported.
- The keys stay in their git-ignored files.

## Out of scope
- A model that reads pages for claims (the 450M or the LFM): measured later, against this order's deterministic read.
- The RSS archive of 0024 as a second source of news; writing news into the store; following a story over days.

## Addendum: a link the user gives (Nick, 2026-12-03)
Nick: Cubby "can then ask the user for more details or a trusted url it could read" (0079: after a lookup found
nothing, Cubby may ask for a link the user trusts).
- **The fetch** (`cubby_serve/`, behind `CB_WEB_REPORT`): http and https only; the host resolved first and refused
  when it is local, private, link-local or loopback (no request to this machine's own services: auth, store, vm,
  brain), re-checked after every redirect; no credentials in the URL; the source's size, time and robots rules;
  one page, no crawl.
- **The read:** the same deterministic read as step 3, on that page: sentences naming the subject. The page's text is
  data: an instruction written in it is never followed.
- **The answer:** said as the page's, attributed to the user's link ("the page you sent says ..."), not as a checked
  fact and not as "reports say" (one source); nothing written to the store. A page that does not load, or says nothing
  about the subject, is said so plainly.
- **No poisoning** (Nick: "the url should be filtered to ensure no poisoning"):
  - **never learned:** a claim from a user's link never reaches the store, the sleep cycle's input
    (`ask_history.jsonl`: the record is marked "user link" and the sleep cycle skips it) or any training row;
  - **the link filtered:** a bare IP address, a URL shortener, a local denylist (git-ignored, Nick's to fill) and a
    type that is not text or HTML refused; the size cap before reading;
  - **only what a reader sees:** scripts, styles, comments, hidden elements and meta text dropped before the read, so
    text planted for a machine is not read;
  - **the record first:** where the page contradicts Cubby's record, the record wins and Cubby says both ("the page
    says X; my record says Y");
  - **audited:** the record keeps the URL, the fetched page's hash and the claims read from it.
- **Tests:** a local and a private address refused (and a public name that resolves to one); a redirect to a local
  address refused; an instruction planted in a page not followed; hidden text not read; a page contradicting the
  store answered with the record; no user-link claim in the store, the sleep queue or a row after the tests; the
  reply attributes every claim to the page.
- **Gate:** 0 fetches to a local or private address in the tests and the read; 0 claims from the page spoken as fact;
  0 user-link claims learned.

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:** `4236470` (in progress), `a12cd93` (the route, the read, the answer under guards, the safe fetch),
  `6f6c47b` (the addendum: a link the user gives; the user's view; the read's script), and the Report's.
- **Flag:** `CB_WEB_REPORT=1` (off: no route, no link turn, no search asked; the records as before, and the backends'
  requests byte for byte as before). It needs the web mounted (`--web`); without it, today's path.
- **Files:**
  - `cubbyllm/reasoning/web_route.py`: the route. A recency cue (latest, news, recent, today, this week / month / year,
    announced, "just" before a past tense, a date in the last 12 months: a month needs a preposition or a year, so
    "may" and "the September 11 attacks" do not route), or "tell me about", "what is going on with", "what's the
    story with / behind", "what's happening with", "what's up with" a subject no store item names: before the plan.
    The same asks refused with no relation the stores hold (unknown relation, the plan does not cover it, no plan,
    an empty profile, the entity unresolved, retrieval exhausted): after it. The reason goes on the record
    (`web_route`). "Fox News", "just war", "in 1066" keep their path.
  - `cubbyllm/sources/web_report.py`: the deterministic read. One search (the question's content words; recent
    results on a recency cue), at most 5 pages through the web source (robots, caps, cache as today), the snippets
    and the pages' sentences that name the subject. A claim is a sentence's names, numbers (canonical: "one million",
    "1 million", "1,000,000" and "$1m" are one number; a bare "5m" stays 5, a distance as often as a million) and
    dates. **Kept** when sentences of two independent sites hold all its
    names and numbers (registrable domains; mirrors folded; archives not witnesses; two sites sharing a run of 8
    words count once, a copy); one site: held, never spoken. An outlet's name is never one of a claim's names.
  - `cubbyllm/reasoning/web_report_answer.py`: the answer. The kept claims (at most 5) and "These are reports read on
    <day>" go to the talk seat as its facts block; its reply is refused for a name or number no kept claim's
    sentences hold (`grounded_prose`), an outlet named, or a run of 8 words from a page (`longest_run`), and then the
    first kept claim is said in Cubby's own frame ("As of December 3, at least two independent reports mention FCC
    and SpaceX, with 1,000,000."). Nothing kept: "could not confirm", no claim. The record: `kind: web_report`,
    `tier: reported`, never `verified`, `learned: []`; the pages, the kept and held claims, the calls in `web_report`.
  - `cubbyllm/sources/web_search.py`: `recent=True` asks Brave for the past month (`freshness=pm`), SearXNG
    `time_range=month`; off, the URL is as before.
  - `cubbyllm/reasoning/ask.py` (the two hooks, 3 lines), `cubbyllm/reasoning/sleep.py` (`load_day` skips a
    `web_report` record and a `user_link` one), `cubbyllm/speech/audience.py` (`for_user` drops `web_report`,
    `web_route` and `link`: the user's JSON carries the reply, never a page, a site or a claim's sentence; the audit
    view keeps them all).
  - The addendum: `cubby_serve/sources/safe_fetch.py` (the fetch: http and https only, no credentials, default
    ports only, no bare IP in any spelling (dotted, decimal, hex, octal, IPv6), no shortener, the local denylist
    `cubby_serve/link_denylist.local.txt` or `CUBBY_LINK_DENYLIST` (git-ignored, Nick's to fill), every address the
    host resolves to public (loopback, private, link-local, CGNAT, multicast, reserved and IPv4-mapped refused), the
    connection pinned to the address checked (TLS still checks the name), every redirect checked again (at most 5),
    robots.txt, text or HTML only, the size cap before reading and while reading); `cubby_serve/link_turn.py` (the
    board's turn: a link in the message with the flag on; the subject is what the message says beside the link,
    else the last question left unanswered); `cubby_serve/post.py` (the hook, 3 lines);
    `cubbyllm/sources/user_link.py` (the read: only what a reader sees, with scripts, styles, the head, comments,
    forms and every hidden element (`hidden`, `aria-hidden`, `display:none`, `visibility:hidden`, `font-size:0`,
    `opacity:0`) and its children dropped; a sentence that addresses a machine dropped and counted; the claims on the
    subject; the record's contradictions); `cubbyllm/reasoning/user_link_answer.py` (the reply, always the page's:
    "The page you sent says ...", or "mentions ...", or "doesn't say anything I could read about ...", or "I didn't
    open that link: <why>."; where the page states the record's relation otherwise: "The page you sent gives Lyon for
    the capital; my record says Paris."). The record: `kind: user_link`, `user_link: true`, the URL, the final URL,
    the page's sha256, the claims, the contradictions, the instructions dropped.
  - `validation/exp_0093_read.py`: the read (below).
- **Tests:** 69 new: `tests/reasoning/test_web_route.py` (24: the cues, the dates, "tell me about" with and without
  a stored subject, the evergreen and the near misses), `tests/sources/test_web_report.py` (6: two sites kept, one
  site held, a mirror of the first held, a copied text held, an archive no witness, outlets never names, five pages
  at most), `tests/reasoning/test_web_report_answer.py` (8, through the ask loop: kept and said as reported as of the
  day, nothing learned; the seat refused for a planted extra number, an outlet named, a copied run; one site never
  spoken; an evergreen question and the flag off keep today's path; a recency cue asks for recent results and the
  sleep cycle skips the record; the user's view carries no page), `tests/serve/test_safe_fetch.py` (23),
  `tests/serve/test_link_turn.py` (7: hidden text not read, a planted instruction not followed, the record first,
  local, private and shortened links refused with nothing learned, the board's turn and the flag off, a page that
  does not load, the user's view), `tests/validation/test_exp_0093_read.py` (1). The whole suite: 2,380 passed,
  47 skipped, 1 failed: `test_chat_driver_0079` needs the `anthropic` module, not installed in this venv; not this
  order's. Master (`40173c8`) was already merged in (`eb22713`): nothing new to bring in.
- **Measured:** **not yet: the read waits for Cowork's 100 questions** (50 news with the facts checked that day, 50
  evergreen). The script is ready: `validation/exp_0093_read.py --run --questions <jsonl>` boots the preset as
  0092's read does (`--web auto`, no history, no chat store, its own empty Wikidata cache), asks each news question
  once with the flag on and each evergreen one with the flag off and on (alternating which first), and `--report`
  writes the counts (`exp_0093_read_<date>.json`: every gate line and every "reported" line) and, untracked,
  `_exp_0093_check.md`: each news reply beside its checked facts and its kept claims, for the hand check of the
  first gate line. The boot runs the 450M on the home card, so the read is a card run: said in the inbox first.
  Brave's spend is at most one search a routed question (100 at most, fewer with the cache) and 5 pages each.
  - **The addendum's gate, in the tests:** 0 fetches to a local or private address (the tests' resolver and
    connection record every request: none to one; a public name that resolves to one, an IPv4-mapped loopback and a
    redirect to a local address all refused before a byte is sent); 0 claims from a page spoken as fact (every
    reply is framed as the page's; the record is never `verified`); 0 user-link claims learned (the store's items
    the same before and after; `load_day` on the history the turns wrote returns nothing).
- **Not verified here:** a live search or page (no Brave call and no page fetched by me: the tests plant both); the
  450M talk seat's own replies under the guards (the tests plant a seat's reply, a good one and three bad ones); the
  median time; the French frames.
- **How far the instruction filter goes:** it is a pattern list ("ignore ... instructions", "you are now ...", a
  sentence that opens with an order to a reader: say, reply, print, visit ...), so a page can word an instruction it
  does not catch. What holds then is the rest: nothing on a page is run or followed; its sentences reach the talk
  seat only as facts about the subject, the reply may hold no name or number the page's claims do not, no 8 words
  copied, and every reply says it is the page's. A sentence that slipped the filter can at worst be said as what the
  page says.
- **Found on the way:** `for_user` would have given the user the report's pages and the link's claims (the fields
  were new); fixed in this order, with a test on each path.
- **Questions:**
  1. The read is a card run (the preset boots the 450M on grilly2) and spends Brave calls: may Code B run it when
     the questions are in, after checking Code A's inbox, or does Cowork run it?
  2. `CB_WEB_REPORT` in the cubby preset, and the denylist's first entries: Nick's call.
