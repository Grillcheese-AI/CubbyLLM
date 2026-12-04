"""chat_nick_0079 -- Nick's replies as rows, as the drafting writer's examples and in the merge (order 0079, "Nick writes
some of Cubby's replies", 2026-12-03).

- **The rows** (`rows`): every reply Nick wrote on a card, in the serving format (`talk_format.render`, as
  `chat_rows_0079` renders the drafted ones), `writer: nick`, no model id; a reply kept over a check carries its
  reason (`kept_over_check`), and `kept_over` lists them for Cowork (each a check to fix or a sheet question). A held
  card's rows are `split: held`: the yardstick, never trained on, never shown.
- **The merge** (`for_merge`): the train rows, each repeated `weight` times (default 3, set at the learning curve),
  tagged by their writer; the held ones never.
- **The driver's examples** (`examples`): a few of Nick's rows in Cubby's prompt, of the turn's language and kind of
  card (`kind_of`), rotating by the conversation and the turn, never a held row or one kept over a check.
- **A drafted reply that copies an example is refused** (`copies`): a run of `COPY_WORDS` words shared with an example
  shown, unless the sheet, Cubby's rules, the user's message or the Facts lines hold the run too (the sheet's own
  lines, "Do you want me to look up ...", are everyone's).

Wired: STANDALONE (`chat_write_0079.py`; `chat_driver_0079.py --nick-rows`; `chat_conv_0079.check`;
`chat_step_0079.py merge --nick-rows`).
"""
from __future__ import annotations

import functools
import hashlib
import json
import pathlib
import re

from cubbyllm.emit import talk_format
from cubbyllm.reasoning.fact_words import say_all

__wiring__ = "STANDALONE"

COPY_WORDS = 6
SHOWN = 3


def turn_row(c: dict, k: int) -> dict:
    t, prior = c["turns"][k], c["turns"][:k]
    turns = [x for u in prior for x in (("user", u["user"]), ("cubby", u["cubby"]))] + [("user", t["user"])]
    prompt = talk_format.render("", {"mood": t["mood"], "shade": t["shade"], "seems": t["seems"], "facts": say_all(t["facts"], "1"),
                                     "turns": turns})
    return {"id": f"nick-{c['id']}:{k}", "family": "chat", "split": "held" if c["held"] else "train", "prompt": prompt,
            "answer": t["cubby"], "format": 2, "source": "chat_0079_nick", "lang": c["lang"], "writer": "nick",
            "kind": c["kind"], "user_source": c["source"], "facts_route": t["route"],
            "kept_over_check": t.get("kept_over"), "user": t["user"], "facts": t["facts"]}


def rows(deck: list[dict]) -> list[dict]:
    """Every reply Nick wrote (the turns before a card's first, the sheet's offer line, are context only)."""
    return [turn_row(c, k) for c in deck for k, t in enumerate(c["turns"]) if t.get("writer") == "nick"]


def write_rows(deck: list[dict], path: pathlib.Path) -> int:
    got = rows(deck)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got), encoding="utf-8")
    tmp.replace(path)
    return len(got)


def kept_over(deck: list[dict]) -> list[dict]:
    return [{"id": r["id"], "kind": r["kind"], "lang": r["lang"], "check": r["kept_over_check"], "user": r["user"],
             "reply": r["answer"]} for r in rows(deck) if r["kept_over_check"]]


def load(path: str | pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


_KEYS = ("id", "family", "split", "prompt", "answer", "format", "source", "lang", "writer", "kind", "user_source",
         "facts_route", "kept_over_check")


def for_merge(path: str | pathlib.Path, weight: int = 3) -> list[dict]:
    """Nick's train rows for the mix, each `weight` times (`copy` 0 .. weight-1); held rows never."""
    return [{**{k: r[k] for k in _KEYS}, "id": f"{r['id']}#{j}", "copy": j, "weight": weight}
            for r in load(path) if r["split"] == "train" for j in range(max(1, int(weight)))]


def kind_of(t: dict) -> str:
    """The kind of card a drafted turn is, for its examples."""
    from cubbyllm.reasoning.ask_commands import LOOKUP_ROUTES
    from validation.sft.chat_cards_0079 import BELIEF, OPINION
    from validation.sft.chat_conv_0079 import about_cubby
    if t.get("needs_facts") or t.get("ask"):
        if t["facts"]:
            return "a fact handed over"
        return "a lookup that found nothing" if t.get("route") in LOOKUP_ROUTES else "no record"
    if t.get("kind") == "thanks_praise":
        return "thanks or praise"
    if OPINION.search(t["user"]):
        return "an opinion asked for"
    if t.get("kind") == "about_cubby" or about_cubby(t["user"]):
        return "about Cubby"
    return "a belief or a tradition" if BELIEF.search(t["user"]) else "a feeling"


def examples(pool: list[dict], lang: str, kind: str, key: str, n: int = SHOWN) -> list[dict]:
    """`n` of Nick's rows for a turn: its language, its kind first (then the language's others), rotating by `key`."""
    ok = sorted((r for r in pool if r["split"] == "train" and not r.get("kept_over_check") and r["lang"] == lang),
                key=lambda r: r["id"])
    same = [r for r in ok if r["kind"] == kind]
    other = [r for r in ok if r["kind"] != kind]
    h = int(hashlib.sha256(f"0079:examples:{key}".encode("utf-8")).hexdigest(), 16)
    out = []
    for group in (same, other):
        if group and len(out) < n:
            start = h % len(group)
            out += [group[(start + i) % len(group)] for i in range(min(n - len(out), len(group)))]
    return [{"id": r["id"], "user": r["user"], "facts": r.get("facts") or [], "cubby": r["answer"]} for r in out]


def show(shown: list[dict]) -> list[str]:
    """The examples as Cubby's prompt shows them."""
    out = ["", "How Cubby has answered other people (for the voice only; never reuse their wording):"]
    for e in shown:
        out += [f"User: {e['user']}"] + ([f"(Facts: {'; '.join(e['facts'])})"] if e["facts"] else []) + [f"Cubby: {e['cubby']}"]
    return out


def _grams(text: str) -> set[tuple]:
    w = re.findall(r"[\w'’]+", (text or "").lower().replace("’", "'"))
    return {tuple(w[i:i + COPY_WORDS]) for i in range(len(w) - COPY_WORDS + 1)}


@functools.lru_cache(maxsize=1)
def _everyones() -> frozenset:
    from validation.sft import chat_prompts_0079 as Q
    from validation.sft.chat_rows_0079 import sheet
    from validation.sft.chat_step_0079 import ORDER
    return frozenset(_grams(sheet(ORDER)) | _grams(Q.CUBBY_RULES))


def copies(reply: str, shown: list[dict], also: list[str] = ()) -> str | None:
    """Why the reply copies an example's wording, or None. A run holding a name from `also` (the user's message, the
    Facts lines) is free: "look up Hessdalen and see what I can find" is the sheet's line with the user's name in it."""
    from cubbyllm.reasoning.ask_commands import _names
    free = _everyones() | {g for s in also for g in _grams(s)}
    named = {w for s in also for n in _names(s) for w in re.findall(r"[\w'’]+", n.lower())}
    mine = {g for g in _grams(reply) - free if not named & set(g)}
    for e in shown or ():
        hit = sorted(mine & _grams(e["cubby"]))
        if hit:
            return f"copies an example: '{' '.join(hit[0])}' (write it in other words)"
    return None
