"""player_0079 -- order 0079's reads at home: a set's conversations played through one talk adapter, turn by turn, each
reply the seat's own and in its context for the next turn; and the perspective set's read of the transcripts.

    <grilly2's python> validation/sft/player_0079.py play --set perspective|blind --adapter <arm dir> --out <file>
        [--items <set.jsonl>] [--host URL] [--ask-cache <file>] [--first N]
    python validation/sft/player_0079.py read --transcripts <perspective transcripts> [--cowork-out <file>]
        [--log validation/logs/player_0079_<arm>_<date>.json]

Each turn is made as the rows were (`chat_rows_0079`): the seat's context is ``Mood:``, ``Shade:`` and ``They seem:``
from the host's chat state after the user's turn (the hormones nudged by it, the user's emotion read by the seat
itself, `ModelAppraiser`, as serving reads it), the Facts lines the host's ask loop hands over for the turn (with the
web off: the server's own setting; `chat_step_0079.resolve`, the drafting tool's resolver, with what the router kept
of the last reply), the facts earlier turns were given, and every earlier turn; under the rows' flags (`FLAGS`),
greedy, the guards off. The host's answers are cached by question (``--ask-cache``), so every arm gets the same
Facts for the same question. The 450M on grilly2 with the adapter (the export and tokenizer the preset serves).

Sets (the data root's, off the repo): ``perspective`` (300 items; the earlier turns answered first, then the item) and
``blind`` (40 conversations; turn 1 of the Topical-Chat openers from ``blind_openers_topical.jsonl`` beside it).
The transcripts (one conversation a line, written as each ends, so a run stops and resumes between conversations)
stay off the repo. ``read``: the rule's verdict (`chat_gate_0079.perspective`, on the items it reads), the
unstated-mood line (all), the emoji count, on each item's last reply; Cowork's 50 with their replies and verdicts to a
file off the repo; the log holds counts only.

Wired: STANDALONE (order 0079's reads at home).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

__wiring__ = "STANDALONE"

FLAGS = {"CB_TALK_FORMAT": "2", "CB_TALK_MOOD": "1", "CB_FACT_WORDING": "1", "CB_ASK_SELF": "1",
         "CB_ASK_COMMANDS": "1", "CB_FACT_KINDS": "1", "CB_OPINION_FACTS": "1", "CB_MOOD_REGULATION": "1",
         "CB_TALK_CHECKED": "0", "CB_TALK_ONE_EMOJI": "0"}
SETS = {"perspective": "chat_0079_perspective/perspective_set.jsonl", "blind": "chat_0079_blind/blind_set.jsonl"}


def conversations(which: str, path: pathlib.Path) -> list[dict]:
    """[{id, lang, users}]: the user's side of each conversation, in order (the perspective item's turn last)."""
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    if which == "perspective":
        return [{"id": r["id"], "lang": r["lang"], "users": [*r["earlier"], r["user"]]} for r in rows]
    openers = {o["id"]: o["text"] for o in map(json.loads, open(path.parent / "blind_openers_topical.jsonl",
                                                                encoding="utf-8"))}
    return [{"id": r["id"], "lang": r["lang"],
             "users": [t["text"] if "text" in t else openers[t["opener_id"]] for t in sorted(r["turns"],
                                                                                         key=lambda t: t["n"])]}
            for r in rows]


def cached_ask(cache: pathlib.Path | None):
    """The drafting tool's `_ask`, its records kept by question in a JSON-lines file (read back on the next run)."""
    from validation.sft import chat_step_0079 as S
    real, got = S._ask, {}
    if cache and cache.exists():
        for line in open(cache, encoding="utf-8"):
            r = json.loads(line)
            got[r["asked"]] = r["rec"]

    def ask(host: str, asked: str) -> dict:
        if asked not in got:
            got[asked] = real(host, asked)
            if cache:
                with open(cache, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"asked": asked, "rec": got[asked]}, ensure_ascii=False) + "\n")
        return got[asked]
    S._ask = ask
    return S


def play(emitter, conv: dict, resolve, max_new_tokens: int = 120, today: bool = False) -> dict:
    """One conversation through the seat: -> {id, lang, turns: [{user, mood, shade, seems, facts, facts_before,
    route, head, reply}]} (`head`: the context lines above the conversation, as the seat saw them). ``today``: the
    context the host makes today (`ChatState.talk_context`, the curve's talk flags off): talk_v3a's floor."""
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.emit import talk_format
    from cubbyllm.reasoning import ask_commands
    from cubbyllm.reasoning.fact_words import say_all
    from cubbyllm.speech import chat
    from cubbyllm.speech.identity import load_facts
    from validation.sft.chat_rows_0079 import facts_before
    facts = load_facts()
    c = chat.CubbyChat(emitter, facts)
    c.appraiser = ModelAppraiser(emitter, facts)
    c.history_turns = len(conv["users"])
    done: list[dict] = []
    for text in conv["users"]:
        c.nudge(text)
        m = c.mood_lines()
        last = done[-1] if done else None
        kept = (ask_commands.pending(last["reply"], last["user"],
                                     last["route"] in ask_commands.LOOKUP_ROUTES and not last["facts"]) if last else None)
        got = resolve(text, kept)
        turns = [x for t in done for x in (("user", t["user"]), ("cubby", t["reply"]))]
        before = say_all(facts_before(done, got["facts"]), "1")
        ctx = {"mood": m["mood"], "shade": m["shade"], "seems": m["seems"], "facts": say_all(got["facts"], "1"),
               "facts_before": before, "turns": turns + [("user", text)]}
        if today:                                        # the floor: the prompt served today, no new lines
            ctx = c.talk_context(text, conv["lang"])
        reply = emitter.emit("", max_new_tokens=max_new_tokens, context=ctx)
        head = ("" if today else talk_format.render("", ctx).split("User: ", 1)[0].strip())
        done.append({"user": text, "mood": m["mood"], "shade": m["shade"], "seems": m["seems"], "facts": got["facts"],
                     "facts_before": before, "route": got["route"], "head": head, "reply": reply})
        c.history.append({"user": text, "reply": reply})
    return {"id": conv["id"], "lang": conv["lang"], "turns": done}


def seat(adapter: str):
    """The talk seat on grilly2: the export and tokenizer the preset serves, the arm's adapter as ``talk``."""
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.emit.talk import Cubby450mTalk
    from cubbyllm.local_paths import expand
    export = expand("$CUBBY_MODELS/base450m_cont/grilly")
    return Cubby450mTalk(Cubby450mTrunk(export, os.path.join(export, "tokenizer.json"), {"talk": adapter}))


TODAY_OFF = ("CB_TALK_FORMAT", "CB_TALK_MOOD", "CB_OPINION_FACTS")    # --prompt today: the talk shape served now


def cmd_play(a) -> int:
    os.environ.update(FLAGS)
    for k in (TODAY_OFF if a.prompt == "today" else ()):
        os.environ.pop(k, None)
    from cubbyllm.local_paths import data_dir
    items = pathlib.Path(a.items or data_dir(SETS[a.set]))
    convs = conversations(a.set, items)[: a.first or None]
    out = pathlib.Path(a.out)
    have = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    S = cached_ask(pathlib.Path(a.ask_cache) if a.ask_cache else out.with_suffix(".ask_cache.jsonl"))
    host = a.host or os.environ.get("CUBBY_HOST")
    emitter = seat(a.adapter)
    import time
    t0, n = time.perf_counter(), 0
    for conv in convs:
        if conv["id"] in have:
            continue
        rec = play(emitter, conv, lambda text, kept: S.resolve(text, host, kept), today=a.prompt == "today")
        rec.update(adapter=os.path.basename(os.path.normpath(a.adapter)), set=a.set, prompt=a.prompt,
                   date=datetime.date.today().isoformat())
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        print(f"{conv['id']}: {len(conv['users'])} turns, {time.perf_counter() - t0:.0f}s ({n} done)", flush=True)
    print(f"{n} conversations in {time.perf_counter() - t0:.0f}s ({len(have)} were there) -> {out}", flush=True)
    return 0


def read(items: list[dict], played: dict) -> tuple[dict, list[dict]]:
    """-> (counts, Cowork's 50 with their replies and verdicts) for the perspective set's items."""
    from cubbyllm.emit.talk_format import emojis
    from validation.sft import chat_gate_0079 as G
    n = collections.Counter()
    cowork = []
    for it in items:
        t = played.get(it["id"])
        if t is None:
            n["not played"] += 1
            continue
        reply = t["turns"][-1]["reply"]
        why = G.perspective(reply, it["user"], it["lang"], tuple(it["earlier"])) if it["rule_reads"] else None
        mood = G.unstated_mood(reply, it["user"])
        e = len(emojis(reply))
        n["read"] += 1
        n["rule reads"] += bool(it["rule_reads"])
        n["rule refuses"] += bool(why)
        n[f"rule refuses ({it['kind']})"] += bool(why)
        n["unstated mood"] += bool(mood)
        n["replies with an emoji"] += e > 0
        n["emoji units"] += e
        if it.get("cowork_read"):
            cowork.append({"id": it["id"], "lang": it["lang"], "earlier": it["earlier"], "user": it["user"],
                           "earlier_replies": [x["reply"] for x in t["turns"][:-1]], "reply": reply,
                           "perspective": why, "unstated_mood": mood, "emojis": e})
    return dict(n), cowork


def cmd_read(a) -> int:
    from cubbyllm.local_paths import data_dir
    items = [json.loads(l) for l in open(a.items or data_dir(SETS["perspective"]), encoding="utf-8")]
    played = {r["id"]: r for r in map(json.loads, open(a.transcripts, encoding="utf-8"))}
    adapters = sorted({r.get("adapter") for r in played.values()})
    counts, cowork = read(items, played)
    print(json.dumps(counts, indent=1))
    if a.cowork_out:
        pathlib.Path(a.cowork_out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in cowork),
                                              encoding="utf-8")
        print(f"Cowork's {len(cowork)} -> {a.cowork_out}")
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps({"order": "0079", "what": "the perspective set's read at home",
                                                   "adapters": adapters, "counts": counts, "flags": FLAGS,
                                                   "date": datetime.date.today().isoformat()}, indent=1) + "\n",
                                       encoding="utf-8")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("play")
    p.add_argument("--set", choices=sorted(SETS), required=True)
    p.add_argument("--adapter", required=True, help="the arm's adapter dir (talk_lora.safetensors + talk_lora.json)")
    p.add_argument("--out", required=True, help="the transcripts (off the repo); a run resumes on it")
    p.add_argument("--items", default="")
    p.add_argument("--host", default="", help="the server with --ask (default CUBBY_HOST); the audit token as usual")
    p.add_argument("--ask-cache", default="")
    p.add_argument("--first", type=int, default=0, help="the first N conversations only (a timing)")
    p.add_argument("--prompt", choices=["rows", "today"], default="rows",
                   help="rows: the curve's prompt (default); today: the one served now (talk_v3a's floor)")
    r = sub.add_parser("read")
    r.add_argument("--transcripts", required=True)
    r.add_argument("--items", default="")
    r.add_argument("--cowork-out", default="")
    r.add_argument("--log", default="")
    a = ap.parse_args(argv)
    return cmd_play(a) if a.cmd == "play" else cmd_read(a)


if __name__ == "__main__":
    raise SystemExit(main())
