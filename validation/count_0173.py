"""validation/count_0173.py -- order 0173's item 0: the count from the logs (no read, no card).

Over every committed read since 0158 (`validation/logs/*.jsonl` whose name carries an order from 0158 to 0179;
the two-session reads, the plain arms and the counts' reads included), every turn sent to ask is placed:

- **a fact question** (0173's Kill 1): the turn names a subject other than Cubby and a property the store knows.
  It is one when the ask path's own forms parse it (`Forms`, then `EverydayForms`: an entity and a relation) with an
  entity that is not the speaker or Cubby, or when 0170's `fact_route.asks` finds "X's P" or "the P of X".
- **not a fact question:** anything else, the order's target. Its rows are split by what the turn is about:
  - the person or Cubby: the forms' entity, or the turn's words, are "my", "your" or "Cubby";
  - a capitalised name the forms don't read: a capitalised word other than the first, so a fact question the forms
    miss can't hide in the target;
  - the rest.
- **Why it went to ask:**
  - the route's own `why`, where the read kept it;
  - else `BrainRoute.needs_facts`, run again on the text under the read's own `CB_` flags (its meta's ``flags``).
    A "small talk" verdict on a turn that went to ask was sent there by the retrieval rule (``_route``: residual
    small talk whose world score reaches ``tau_eff``), so it is counted as "retrieval (by elimination)".
- **What it got,** as the board shows it (`lang_0166.board_said`; a two-session row keeps it as ``said``):
  - the don't-know line (``dont_know_line``, en or fr);
  - the board's own line ("I don't know that one yet.", `dashboard/board/chat.js`, English only), shown when a
    record has no reply and no value;
  - a bare value, the ask-back's question, or another reply;
  - the line's language against the turn's. The turn's language is the set's where its row id says it (``_fr_`` /
    ``_en_``), else as `reply_lang.read` reads it.

**Two what-ifs, over every turn sent to ask, fact questions included** (rules written after the rows were seen, for
Cowork's ruling; they change nothing):
- **retrieval off:** the turns that reached ask only by the retrieval rule (the route's ``why`` "retrieval", or
  "retrieval (by elimination)"). They would go to talk.
- **``CB_FACT_KINDS=1``** (0079's `fact_kinds.asks_fact`, off in every read here): the turns that `needs_facts`
  would then call "chat with a question in it" and send to talk.
Each is counted by class: a fact question lost to talk is 0173's Kill 1.
**The property words alone:** for each distinct small-talk turn, the store's property labels and aliases its words
hold (one to three words) are listed. That shows whether a property can be found outside a frame.

Counts by arm (the read's file name less its date), wording (the row id less its number), and language. Each
group gives rows and distinct texts, since many reads repeat one set. Then 20 rows, one per wording in turn.

    python validation/count_0173.py --out validation/logs/count_0173_<date>.json

Wired: STANDALONE (validation; reads committed logs, writes one JSON).
"""
from __future__ import annotations

import argparse
import collections
import functools
import json
import os
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

__wiring__ = "STANDALONE"

ORDERS = re.compile(r"01(5[89]|6\d|7\d)")
SKIP = re.compile(r"vault|history|booted|prompts|rejected")
POSSESSIVE = {"my", "your", "mon", "ma", "mes", "ton", "ta", "tes", "votre", "vos", "notre", "nos"}
PRONOUN = {"I", "me", "you", "cubby", "Cubby", "moi", "toi", "vous", "tu", "je"}
OWN = re.compile(r"\b(?:[Mm]y|[Mm]ine|[Yy]our|[Yy]ours|Cubby|I|[Mm]on|[Mm]es|[Tt]on|[Tt]es|[Vv]otre|[Jj]e)\b|\b[Jj]'")


def own(entity: str) -> bool:
    """The forms' entity is the speaker or Cubby: it opens with a lower-case possessive ("my name") or is a pronoun
    or Cubby itself; a name holding "I" or "Vos" ("Murad I", "Lidewij de Vos") is not."""
    words = entity.split()
    return bool(words) and (words[0] in POSSESSIVE or entity in PRONOUN)
_FORMS = None
CAPS = "a capitalised name the forms don't read"


def reads() -> list[pathlib.Path]:
    names = subprocess.run(["git", "ls-files", "validation/logs"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return [ROOT / f for f in names if f.endswith(".jsonl") and ORDERS.search(f) and not SKIP.search(f)
            and not pathlib.Path(f).name.startswith("_")]


def flags_of(path: pathlib.Path) -> dict:
    meta = path.with_name(path.name[: -len(".jsonl")] + ".meta.json")
    try:
        return {k: v for k, v in (json.loads(meta.read_text(encoding="utf-8")).get("flags") or {}).items()
                if k.startswith("CB_")}
    except (OSError, ValueError):
        return {}


def rows(path: pathlib.Path):
    """(id, text, kind, route, reply) of each turn; a two-session read's row keeps its board record in ``sent``."""
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or "text" not in r:
            continue
        rec = r.get("rec") if isinstance(r.get("rec"), dict) else r.get("sent") if isinstance(r.get("sent"), dict) else r
        route = rec.get("route") if isinstance(rec.get("route"), dict) else {}
        if "said" in r:
            shown = (r.get("said") or "", r.get("said_from") or "")
        else:
            from lang_0166 import board_said
            shown = board_said(rec)
        yield str(r.get("id") or f"two-session turn {r.get('i', '')}"), r["text"], rec.get("kind") or r.get("kind"), route, shown


def forms():
    global _FORMS
    if _FORMS is None:
        from cubbyllm.reasoning.everyday import EverydayForms
        from cubbyllm.reasoning.question_forms import Forms
        _FORMS = (Forms(), EverydayForms())
    return _FORMS


@functools.lru_cache(maxsize=None)
def place(text: str) -> dict:
    from cubbyllm.reasoning import fact_route
    form = next((p for f in forms() for p in [f.parse(text)] if p), None)
    asks = fact_route.asks(text)
    entity, prop = (form[0], form[1]) if form else (asks or (None, None))
    if entity and not own(entity):
        return {"class": "a fact question", "subject": entity, "property": prop}
    if entity:                                       # the forms read it, of the speaker or Cubby ("my name")
        about = "the person or Cubby"
    elif any(m.start() > 0 and text[:m.start()].rstrip()[-1:] not in ".!?¿¡" and m[0] not in ("I", "Cubby")
             for m in re.finditer(r"[A-ZÀ-ÖØ-Þ][\w'-]*", text)):
        about = CAPS
    elif OWN.search(text):
        about = "the person or Cubby"
    else:
        about = "the rest"
    return {"class": "not a fact question", "about": about}


def why_again(text: str, flags: dict) -> str:
    return _why(text, tuple(sorted(flags.items())))


@functools.lru_cache(maxsize=None)
def _why(text: str, flags: tuple) -> str:
    flags = dict(flags)
    import types

    from cubbyllm.brain_route import BrainRoute
    keep = {k: os.environ.get(k) for k in flags}
    os.environ.update({k: str(v) for k, v in flags.items()})
    try:
        b = BrainRoute.__new__(BrainRoute)
        b.chat = types.SimpleNamespace(lookup_offer=None)    # no offer kept: each read's row is a first turn
        facts, why = BrainRoute.needs_facts(b, text)
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return why if facts else ("retrieval (by elimination)" if why == "small talk" else f"talk by the rule ({why}), yet ask")


def lang_of(rid: str, text: str) -> tuple[str, str]:
    m = re.search(r"(?:^|_)(en|fr)(?:_|$)", rid)
    if m:
        return m[1], "the set's"
    from cubbyllm.speech.reply_lang import read
    return read(text, []), "as read"


def got(shown: tuple[str, str]) -> tuple[str, str | None]:
    from cubbyllm.speech.identity import load_facts
    said, source = shown
    line = load_facts()["dont_know_line"]
    for lang in ("en", "fr"):
        if said == line[lang]:
            return "the don't-know line", lang
    if "board" in source:
        return "the board's own line (English only)", "en"
    if "bare value" in source:
        return "a bare value", None
    if "ask-back" in source:
        return "the ask-back's question", None
    return ("nothing shown" if not said else "another reply"), None


def property_words(text: str) -> list[str]:
    from cubbyllm.reasoning import fact_route
    known, w = fact_route.properties(), re.findall(r"[\w'-]+", text.lower())
    return sorted({" ".join(w[i:i + n]) for n in (1, 2, 3) for i in range(len(w) - n + 1)} & known)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    t0 = time.perf_counter()
    groups = collections.defaultdict(lambda: {"rows": 0, "texts": set()})
    by = collections.defaultdict(collections.Counter)                 # "<what>" or "<what> | <about>"
    seen_wordings, sample, n_reads, n_ask, margins, distinct = collections.Counter(), [], 0, 0, [], set()
    for path in reads():
        flags, arm = flags_of(path), re.sub(r"_20\d\d-\d\d-\d\d.*$", "", path.name)
        n_reads += 1
        for rid, text, kind, route, reply in rows(path):
            if kind != "ask":
                continue
            n_ask += 1
            p = place(text)
            by["class"][p["class"]] += 1
            cls = p["class"] if p["class"] == "a fact question" else p["about"]
            if (route.get("why") or why_again(text, flags)).startswith("retrieval"):
                by["what if | retrieval off: to talk"][cls] += 1
            if why_again(text, {**flags, "CB_FACT_KINDS": "1"}) == "talk by the rule (chat with a question in it), yet ask":
                by["what if | CB_FACT_KINDS=1: to talk"][cls] += 1
            if p["class"] != "not a fact question":
                continue
            why = route.get("why") or why_again(text, flags)
            wording = re.sub(r"_?\s?\d+$", "", rid) or "(no id)"
            lang, lang_from = lang_of(rid, text)
            kind_got, line_lang = got(reply)
            by["about"][p["about"]] += 1
            if p["about"] != CAPS:
                by["arm | not a fact question, no name"][arm] += 1
                distinct.add(text)
                if route.get("why") == "retrieval" and route.get("tau_eff") is not None:
                    margins.append(round(float(route["score"]) - float(route["tau_eff"]), 3))
            for k, v in (("why", why if route.get("why") else f"{why} [recomputed]"), ("got", kind_got),
                         ("lang", f"{lang} ({lang_from})"),
                         ("line_lang_vs_turn", f"turn {lang}, line {line_lang}" if line_lang else None)):
                if v is not None:
                    by[f"{k} | {p['about']}"][v] += 1
            g = groups[(p["about"], arm, wording, lang)]
            g["rows"] += 1
            g["texts"].add(text)
            if seen_wordings[(p["about"], wording)] < 2:
                sample.append({"n": seen_wordings[(p["about"], wording)], "read": arm, "id": rid, "text": text, "about": p["about"], "why": why,
                               "why_kept": bool(route.get("why")), "score": route.get("score"),
                               "tau_eff": route.get("tau_eff"), "got": kind_got, "line_lang": line_lang, "lang": lang})
                seen_wordings[(p["about"], wording)] += 1
    small = [s for s in sample if s["about"] != CAPS]                 # the target first: one per wording, then a second
    picked = ([s for s in small if s["n"] == 0] + [s for s in small if s["n"] == 1])[:14]
    picked += [s for s in sample if s["about"] == CAPS and s["n"] == 0][:20 - len(picked)]
    out = {"reads": n_reads, "turns_sent_to_ask": n_ask,
           **{f"by_{k}": dict(v.most_common()) for k, v in by.items()},
           "groups": [{"about": k[0], "arm": k[1], "wording": k[2], "lang": k[3], "rows": g["rows"], "texts": len(g["texts"])}
                      for k, g in sorted(groups.items(), key=lambda kv: -kv[1]["rows"])],
           "distinct_texts | not a fact question, no name": len(distinct),
           "property_words | not a fact question, no name": {
               "texts_holding_one": sum(bool(property_words(t)) for t in distinct),
               "words": sorted({w for t in distinct for w in property_words(t)})},
           "retrieval_margin | not a fact question, no name": (
               {"rows": len(margins), "min": min(margins), "median": sorted(margins)[len(margins) // 2],
                "max": max(margins)} if margins else {}),
           "rows_20": picked, "seconds": round(time.perf_counter() - t0, 1), "when": time.strftime("%Y-%m-%d %H:%M")}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("groups", "rows_20")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
