"""chat_write_0079 -- Nick writes Cubby's replies himself, one card at a time, in a terminal (order 0079, "Nick writes
some of Cubby's replies", 2026-12-03: "I could write some ...", "yes thats what I meant").

A card shows the conversation's language, the user's message (and the turns before it, if any), and the Mood, Shade,
They seem and Facts lines as the seat will see them. Nick types Cubby's reply; the drafting run's checks run on it
(`chat_gate_0079.gate`, with the late checks and check d's denial, as the merge reads a drafted reply). A refused
reply shows the reason: Nick writes it again, or keeps it with `/keep` (`kept over a check`, listed by `report` for
Cowork: each is a check to fix or a sheet question, never a silent pass). After a reply, Enter goes to the next card,
or the user's next message, typed, takes the card a turn further. Saved after every reply (the deck, and the rows in
`nick_rows.jsonl`); a session resumes where the last one stopped.

    python validation/sft/chat_write_0079.py cards [--host http://127.0.0.1:8775] [--scale 1] [--never FILE ...]
    python validation/sft/chat_write_0079.py write [--host http://127.0.0.1:8775]
    python validation/sft/chat_write_0079.py status | report
    python validation/sft/chat_write_0079.py again --ids 0015,0017 --host http://127.0.0.1:8775   (new cards, with facts)

In a card: type the reply, or `/skip`, `/edit <the user's message>`, `/seems <GoEmotions label>`, `/keep` (after a
refusal), `/help`, `/quit`. The cards and rows stay in the work folder (`--work`, default the data root's
``chat_0079_nick/``), off the repo; the deck is built by `chat_cards_0079` (which sources, which kinds, never drawn);
the rows, the merge's weight and the driver's examples are `chat_nick_0079`'s.

Wired: STANDALONE (a data builder, run by Nick).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from validation.sft import chat_cards_0079 as K  # noqa: E402
from validation.sft import chat_gate_0079 as G  # noqa: E402
from validation.sft import chat_nick_0079 as N  # noqa: E402
from validation.sft import chat_step_0079 as S  # noqa: E402
from validation.sft.chat_conv_0079 import about_cubby, needs_fact  # noqa: E402
from validation.sft.chat_rows_0079 import Stop, _read, _write  # noqa: E402

__wiring__ = "STANDALONE"

LANG = {"en": "English", "fr": "French"}
HELP = """Type Cubby's reply and press Enter. Or:
  /skip                 leave this card (it is not written)
  /edit <message>       change the user's message (the lines are read again)
  /seems <label>        how the user seems (a GoEmotions label: joy, sadness, curiosity, gratitude, neutral, ...)
  /keep                 after a refusal: keep the refused reply as it is (listed for Cowork)
  /quit                 stop here; the next session starts where this one stopped"""


def checks(c: dict, reply: str) -> tuple[str | None, list[str]]:
    """The drafting run's checks on a reply to the card's waiting turn, with the late ones and check d's denial."""
    from cubbyllm.speech import fact_kinds
    t, prior = {**c["pending"], "cubby": reply}, c["turns"]
    context = t["facts"] + [x for u in prior for x in (u["user"], u["cubby"])]
    why, ran = G.gate(reply, t["user"], context, t["mood"], about_cubby(t["user"]), c["lang"], (),
                      tuple(u["user"] for u in prior), None, tuple(u["cubby"] for u in prior), t["facts"], needs_fact(t))
    if not why:
        ran.append("denial")
        why = fact_kinds.denies(reply, t["facts"])
    return why, ran


def counts(deck: list[dict]) -> dict:
    written = [t for c in deck for t in c["turns"] if t.get("writer") == "nick"]
    return {"cards": len(deck), "cards_done": sum(c["done"] for c in deck), "skipped": sum(c["skipped"] for c in deck),
            "replies": len(written), "kept_over_a_check": sum(bool(t.get("kept_over")) for t in written),
            "held_replies": sum(c["held"] for c in deck for t in c["turns"] if t.get("writer") == "nick")}


def card_text(c: dict, n: int, total: int, deck: list[dict]) -> str:
    k = counts(deck)
    head = (f"\n=== card {n} of {total} | {c['id']} | {LANG[c['lang']]} | {c['kind']}"
            + (" | held: the yardstick" if c["held"] else "") + " ===")
    talk = [x for t in c["turns"] for x in (f"User: {t['user']}", f"Cubby: {t['cubby']}"
                                              + (" (the sheet's line)" if t.get("cubby_from") else ""))]
    return "\n".join([head, *talk, f"User: {c['pending']['user']}", *S.lines(c["pending"]),
                      f"({k['replies']} written, {k['kept_over_a_check']} kept over a check, {k['skipped']} skipped)"])


def again(deck: list[dict], ids: str, host: str | None) -> list[str]:
    """Cards asked again as new cards (Cowork, 2026-12-03: Nick's 0015 and 0017, opinions he answered with facts from
    memory, go back to him with the Facts lines the opinion lookup now hands over, `ask_opinion`): the card's first
    message, its label, kind and held flag (the same message is never in both splits), a new id; his kept replies stay
    as they are. Once each: a card already asked again is skipped."""
    if not host:
        raise Stop("again needs the drafting server (--host): the new cards carry its Facts lines")
    n, made = max(int(c["id"].split(":")[-1]) for c in deck), []
    for want in (x.strip().zfill(4) for x in ids.split(",") if x.strip()):
        src = next((c for c in deck if c["id"].endswith(":" + want)), None)
        if src is None or not src["turns"] or any(c.get("again_of") == src["id"] for c in deck):
            continue
        first, n = src["turns"][0], n + 1
        c = {"id": f"n0079:{n:04d}", "lang": src["lang"], "kind": src["kind"], "source": src["source"],
             "held": src["held"], "turns": [], "pending": None, "done": False, "skipped": False, "again_of": src["id"]}
        c["pending"] = K.pending(c, first["user"], first.get("seems", "neutral"), S.resolve(first["user"], host))
        deck.append(c)
        made.append(f"{c['id']} (again of {src['id']}: {len(c['pending']['facts'])} facts)")
    return made


def reread(c: dict, text: str, seems: str, host: str | None) -> None:
    """The waiting turn's lines read again for a new message or label (the facts from the server when it needs them)."""
    before = c["pending"]
    c["pending"] = None
    try:
        c["pending"] = K.pending(c, text, seems, S.resolve(text, host, S.kept_after(c)))
    finally:
        c["pending"] = c["pending"] or before


class Session:
    def __init__(self, work: pathlib.Path, host: str | None, ask=input, say=print):
        self.deck_path, self.rows_path = work / "cards.json", work / "nick_rows.jsonl"
        self.deck = _read(self.deck_path)
        if not self.deck:
            raise Stop(f"no cards in {work}: build them first (cards)")
        self.host, self.ask, self.say = host, ask, say

    def save(self) -> None:
        _write(self.deck_path, self.deck)
        N.write_rows(self.deck, self.rows_path)

    def run(self) -> dict:
        todo = [c for c in self.deck if not (c["done"] or c["skipped"])]
        for n, c in enumerate(todo, 1):
            if not self.card(c, n, len(todo)):
                break
        self.save()
        return counts(self.deck)

    def card(self, c: dict, n: int, total: int) -> bool:
        """One card to its end; False when Nick stops the session."""
        while True:
            if c["pending"] is None:                       # a reply saved, the next message not yet typed
                nxt = self.ask("User> (Enter: the next card; or type the user's next message) ").strip()
                if not nxt or nxt == "/quit":
                    c["done"] = True
                    self.save()
                    return nxt != "/quit"
                try:
                    reread(c, nxt, "neutral", self.host)
                except Stop as e:
                    self.say(f"STOP: {e}")
                    continue
            self.say(card_text(c, n, total, self.deck))
            got = self.reply(c)
            if got in ("quit", "skip"):
                c["skipped"] = got == "skip"
                self.save()
                return got == "skip"
            self.save()
            k = counts(self.deck)
            self.say(f"saved ({k['replies']} written, {k['kept_over_a_check']} kept over a check)")

    def reply(self, c: dict) -> str:
        refused: list[dict] = []
        while True:
            line = self.ask("Cubby> ").strip()
            if not line:
                continue
            cmd, _, arg = line[1:].partition(" ") if line.startswith("/") else ("", "", "")
            if cmd in ("quit", "skip"):
                return cmd
            if cmd == "seems" and arg.strip().lower() not in S.LABELS:
                self.say("not a GoEmotions label: " + ", ".join(sorted(S.LABELS)))
                continue
            if cmd in ("edit", "seems"):
                p = c["pending"]
                try:
                    reread(c, arg.strip() if cmd == "edit" else p["user"],
                           arg.strip().lower() if cmd == "seems" else p["seems"], self.host)
                except Stop as e:
                    self.say(f"STOP: {e}")
                self.say("\n".join([f"User: {c['pending']['user']}", *S.lines(c["pending"])]))
                continue
            if cmd == "keep" and refused:
                return self.keep(c, refused[-1]["cubby"], refused[-1]["why"], refused[-1]["checks"], refused[:-1])
            if cmd:
                self.say(HELP)
                continue
            why, ran = checks(c, line)
            if not why:
                return self.keep(c, line, None, ran, refused)
            refused.append({"cubby": line, "why": why, "checks": ran})
            self.say(f"REFUSED: {why}\n  Write it again, or /keep to keep it as it is (listed for Cowork).")

    def keep(self, c: dict, text: str, over: str | None, ran: list[str], tries: list[dict]) -> str:
        c["turns"].append({**c["pending"], "cubby": text, "gate": "ok", "kept_over": over, "checks": ran,
                           "tries": tries, "writer": "nick", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        c["pending"] = None
        return "kept"


def main(argv=None, ask=input, say=print) -> int:
    from cubbyllm.local_paths import data_dir
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["cards", "write", "status", "report", "again"])
    ap.add_argument("--ids", help="again: the cards to ask again as new cards (as 0015,0017)")
    ap.add_argument("--work", default=os.environ.get("CUBBY_CHAT_0079_NICK") or str(data_dir("chat_0079_nick")))
    ap.add_argument("--host", default=os.environ.get("CUBBY_HOST"))
    ap.add_argument("--scale", type=float, default=1.0, help="cards: each kind's quota times this")
    ap.add_argument("--seed", type=int, default=79)
    ap.add_argument("--max-asks", type=int, default=400, help="cards: at most this many cards read in one build")
    ap.add_argument("--never", action="append", help="cards: a file of messages never drawn (the perspective set)")
    ap.add_argument("--topical", default=str(data_dir("talk_lines") / "user_lines_topical_chat.jsonl"))
    ap.add_argument("--goemotions", default=str(ROOT / "standin" / "data" / "hf" / "goemotions_train.parquet"))
    ap.add_argument("--ground", default=str(data_dir("ground_sft.jsonl")), help="E6's items: its held split")
    ap.add_argument("--gen3", default=str(data_dir("gen3_free_text.jsonl")), help="the gen-3 held split's names")
    a = ap.parse_args(argv)
    work = pathlib.Path(a.work)
    try:
        if a.cmd == "cards":
            work.mkdir(parents=True, exist_ok=True)
            out = K.build(work / "cards.json", a, K.never_from(a.never, a.ground, a.gen3), say)
        elif a.cmd == "write":
            out = Session(work, a.host, ask, say).run()
        elif a.cmd == "again":
            s = Session(work, a.host, ask, say)
            out = {"new cards": again(s.deck, a.ids or "", a.host)}
            s.save()
        else:
            deck = _read(work / "cards.json", [])
            out = {**K.tally(deck), **counts(deck)}
            if a.cmd == "report":
                out = {**out, "kept_over_a_check": N.kept_over(deck)}
    except Stop as e:
        say(f"STOP: {e}")
        return 2
    except (KeyboardInterrupt, EOFError):
        say("\nstopped; every reply typed before is saved")
        return 0
    say(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
