"""chat_driver_0079 -- the final run's conversations drafted through an API, in one process (order 0079; Nick,
2026-12-03: "what if we use the claude api? we have 100$ in credits there", then "yes"). It replaces the agent
sessions: the step tool runs in process (`chat_step_0079.pend`, `chat_conv_0079.cmd_reply`), and each turn is two
calls (`chat_prompts_0079`):
- **the user's side** gets the persona, the plan and the conversation, and writes the message with its GoEmotions
  label and strength, and whether it says goodbye;
- **Cubby's side** gets the character sheet (cached), the conversation's language, the conversation and the turn's
  Mood, Shade, They seem and Facts lines, never the persona. A refused reply is written again with the refusal's
  reason, up to twice (`chat_conv_0079.MAX_TRIES`); the refused tries stay as preference pairs.

Conversations run in parallel (`--parallel`), each one's turns in order. The host's steps (the mood, the facts, the
checks, the conversation files) run one at a time under `HOST`: they set the host's flags while they run, and the
drafting server is one card. A run resumes from the saved conversations: a pending user turn gets its reply, an open
conversation its next user turn. Every turn records the writer, backend and model id of each side (`writer`,
`backend`, `model`, `user_side`), and the merge puts them on every row. The run stops before a call once its spend
(`api_usage.jsonl` in the work folder: usage fields and price per call, no text, no key; counted across restarts for
the same `--run`) reaches `--budget-usd`; calls already in flight finish, so it may pass the limit by at most
`--parallel` calls (about a cent each on Sonnet 5.5).

    python validation/sft/chat_driver_0079.py --dry                                   (the prompts; no API, no key)
    python validation/sft/chat_driver_0079.py --run test20 --limit 20 --budget-usd 3 --host http://127.0.0.1:8775
    python validation/sft/chat_driver_0079.py --run api --budget-usd 40 --host http://127.0.0.1:8775
    python validation/sft/chat_driver_0079.py --backend openai --base-url http://HOST:8000 --model <id> --price 0,0 ...

By default it drives the plans of `more` (`"run": "api"`), in id order; `--ids` names others (ranges as 500-519),
such as the nine conversations the stopped sessions left open (Nick's call). A fact plan whose question is not seeded
yet (`reseed`) is left for later. `--nick-rows` (Nick's rows, `chat_write_0079`) puts three of them in Cubby's
prompt, of the turn's language and kind, never a held one; a reply that copies one is refused and written again.
Length (Nick, after the run of 460's median of 48 words): Cubby's rules say usually under `--words` (30), longer only
for an explanation, at most `--ceiling` (90); a longer reply is written again (`chat_held_0079.too_long`); `--words 0`
lifts it.

Wired: STANDALONE (a data builder).
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import dataclasses
import json
import os
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from validation.sft import chat_api_0079 as A  # noqa: E402
from validation.sft import chat_conv_0079 as C  # noqa: E402
from validation.sft import chat_nick_0079 as N  # noqa: E402
from validation.sft import chat_prompts_0079 as Q  # noqa: E402
from validation.sft import chat_rows_0079 as R  # noqa: E402
from validation.sft import chat_step_0079 as S  # noqa: E402

__wiring__ = "STANDALONE"

HOST = threading.Lock()


@dataclasses.dataclass
class Ctx:
    user: object
    cubby: object
    budget: A.Budget
    run: str
    host: str | None
    system: str
    price: tuple | None = None
    nick: list | None = None
    words: int | None = None
    ceiling: int | None = None
    stop: threading.Event = dataclasses.field(default_factory=threading.Event)


def _user_turn(cid: str, c: dict, x: Ctx) -> None:
    prompt = Q.user_prompt(c)
    for attempt in range(2):
        x.budget.check()
        r = x.user.call(Q.USER_SYSTEM, prompt, 400)
        x.budget.add(cid, "user", x.user.backend, r, x.price)
        try:
            m = Q.parse_user(r.text)
            break
        except Q.BadOutput:
            if attempt:
                raise R.Stop("the user's side did not answer in the four lines")
            prompt += "\n\nAnswer in exactly the four lines: SEEMS, STRENGTH, CLOSING, MESSAGE."
    meta = {"closing": m["closing"], "writer": A.WRITER[x.cubby.backend], "backend": x.cubby.backend,
            "model": x.cubby.model, "session": x.run, "batch": x.run,
            "user_side": {"backend": x.user.backend, "model": r.model, "writer": A.WRITER[x.user.backend]}}
    with HOST:
        S.pend(cid, m["seems"], m["strength"], m["text"], x.host, meta)


def drive(cid: str, x: Ctx) -> str:
    """One conversation to its end (DONE or CUT), or until the budget, a refusal or a step the tool will not take."""
    try:
        while not x.stop.is_set():
            with HOST:
                c = C.load(cid)
            if c["done"] or c["cut"]:
                return "done" if c["done"] else "cut"
            if not c.get("pending"):
                _user_turn(cid, c, x)
                continue
            if x.nick is not None and "examples" not in c["pending"]:   # chosen once a turn: its tries see the same
                with HOST:
                    c = C.load(cid)
                    c["pending"]["examples"] = N.examples(x.nick, c["plan"]["lang"], N.kind_of(c["pending"]),
                                                          f"{cid}:{len(c['turns'])}")
                    C._write(C.conv_path(cid), c)
            x.budget.check()
            r = x.cubby.call(x.system, Q.cubby_prompt(c, S.lines(c["pending"]), c["pending"].get("examples")), 600)
            x.budget.add(cid, "cubby", x.cubby.backend, r, x.price)
            if not r.text:
                return f"left: Cubby's side gave no reply ({r.stop})"
            with HOST:
                C.cmd_reply(cid, Q.clean(r.text), {"model": r.model,
                                                   **({"budget": x.words, "ceiling": x.ceiling} if x.words else {})})
        return "left: the run stopped"
    except A.OverBudget as e:
        x.stop.set()
        return f"left: {e}"
    except R.Stop as e:
        return f"left: {e}"


def select(plans: list[dict], ids: str | None, limit: int | None) -> tuple[list[str], int]:
    """The ids to drive and how many fact plans wait for their question."""
    if ids:
        want = C.id_range(ids)
        chosen = [p for p in plans if p["id"] in want]
    else:
        chosen = [p for p in plans if p.get("run") == "api"]
    waiting = [p for p in chosen if p["source"] == "asks about a fact" and not p.get("ask_question")
               and not C.conv_path(p["id"]).exists()]
    out = [p["id"] for p in chosen if p not in waiting]
    return (out[:limit] if limit else out), len(waiting)


def summary(ids: list[str], outcomes: dict, x: Ctx, seconds: float) -> dict:
    convs = [C.load(i) for i in ids]
    mine = [t for c in convs for t in c["turns"] if t.get("session") == x.run]
    done = sum(v for k, v in outcomes.items() if k in ("done", "cut"))
    return {"run": x.run, "conversations": dict(outcomes), "minutes": round(seconds / 60, 1),
            "spent_usd_now": round(x.budget.now, 4), "spent_usd_run": round(x.budget.spent, 4),
            "usd_per_finished_conversation": round(x.budget.now / done, 4) if done else None,
            "calls": x.budget.calls, "usage": x.budget.usage, "cubby_turns_written": len(mine),
            "first_try_pass": round(sum(not t.get("rejected") for t in mine) / len(mine), 3) if mine else None,
            "turns_with_facts": sum(bool(t["facts"]) for t in mine)}


def backend(a, side_model: str):
    if a.backend == "claude":
        return A.Claude(side_model, a.effort or None, a.thinking)
    return A.OpenAICompat(a.base_url, side_model, a.key_env)


def main(argv=None, user=None, cubby=None) -> int:
    from cubbyllm.local_paths import data_dir
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--work", default=os.environ.get("CUBBY_CHAT_0079") or str(data_dir("chat_0079_final")))
    ap.add_argument("--run", default="api", help="the run's name: its turns' session and its budget's ledger key")
    ap.add_argument("--backend", default="claude", choices=["claude", "openai"])
    ap.add_argument("--model", default="claude-sonnet-5-5", help="Cubby's side (and the user's, unless --user-model)")
    ap.add_argument("--user-model")
    ap.add_argument("--effort", default="low", help="Claude's effort ('' leaves it to the model)")
    ap.add_argument("--thinking", default="off", choices=["off", "adaptive"])
    ap.add_argument("--base-url", help="the OpenAI-compatible server (vLLM)")
    ap.add_argument("--key-env", help="the environment variable holding that server's key, if it needs one")
    ap.add_argument("--price", help="$ per million tokens: input,output[,cache write,cache read] (else the table)")
    ap.add_argument("--budget-usd", type=float)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--host", default=os.environ.get("CUBBY_HOST"))
    ap.add_argument("--dry", action="store_true", help="print the first conversation's prompts; no API, no key")
    ap.add_argument("--nick-rows", help="Nick's rows (chat_write_0079): a few shown in Cubby's prompt as examples")
    ap.add_argument("--words", type=int, default=30, help="a reply's words, usually (Nick); a longer one is written "
                                                          "again unless the user asks for an explanation; 0: no limit")
    ap.add_argument("--ceiling", type=int, default=90, help="an explanation's words at most")
    a = ap.parse_args(argv)
    C.WORK, C._WORDS = pathlib.Path(a.work), None
    try:
        ids, waiting = select(R._read(C.WORK / "plans.json", []), a.ids, a.limit)
        system = Q.cubby_system(R.sheet(S.ORDER), a.words or None, a.ceiling)
        if a.dry:
            c = C.load(ids[0]) if ids else None
            print(f"ids: {len(ids)}; fact plans waiting for reseed: {waiting}\n\n=== Cubby's system prompt "
                  f"({len(system)} characters)\n{system[-1500:]}\n\n=== the user's side, {ids[0] if ids else '-'}\n"
                  f"{Q.user_prompt(c) if c else ''}")
            return 0
        if a.backend == "claude" and a.budget_usd is None:
            raise R.Stop("a Claude API run needs --budget-usd")
        if a.backend == "openai" and not a.base_url:
            raise R.Stop("--backend openai needs --base-url")
        price = tuple(float(v) for v in a.price.split(",")) if a.price else (None if a.backend == "claude" else (0.0, 0.0))
        x = Ctx(user or backend(a, a.user_model or a.model), cubby or backend(a, a.model),
                A.Budget(C.WORK / "api_usage.jsonl", a.run, a.budget_usd), a.run, a.host, system, price,
                N.load(a.nick_rows) if a.nick_rows else None, a.words or None, a.ceiling)
        x.budget.check()
    except R.Stop as e:
        print(f"STOP: {e}")
        return 2
    if not a.host:
        print("note: no --host: a turn that needs facts stops its conversation", file=sys.stderr)
    t0, outcomes = time.time(), collections.Counter()
    with cf.ThreadPoolExecutor(max_workers=max(1, a.parallel)) as pool:
        futs = {pool.submit(drive, i, x): i for i in ids}
        for f in cf.as_completed(futs):
            out = f.result()
            outcomes["left: the budget" if "has spent" in out else out] += 1
            print(f"{futs[f]} {out} (run ${x.budget.spent:.2f})", file=sys.stderr, flush=True)
    print(json.dumps({**summary(ids, outcomes, x, time.time() - t0), "fact_plans_waiting": waiting}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
