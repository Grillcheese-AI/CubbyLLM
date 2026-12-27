"""validation/seat_programs_0165.py -- 0165 probe (b): the seat's program for each question that ended in a slot.

The served programs seat (``SlotEmitter(Cubby450mEmitter(trunk))``: ``base450m_entity_0109`` and the
``cubby450m_s0_entity`` adapter on grilly2) over the served slot index (``slot_tables_0165.index_as_served``), each
question asked as the loop asks it (``strip_as_of``, ``max_new_tokens`` 300, greedy), with the span flags off and with
``CB_FIRST_ASK=1``. A refused program is read off ``SlotEmitter.last`` (its ``raw``). Not a read of a set: no ask
loop, no disposer, no reply. Under the card's lock; stopped between questions by ``PAUSE-CARD`` at master's root.

For each: the annotated prompt, the raw program, the check's reason, and the program's lines that name the missing
slot; the summary counts the programs' family (arithmetic, lookup, other) by the number of E spans. ``--from``
rebuilds the summary from ``--out``, off the card. ``--questions``: the local file of ``slot_rows_0165.py --texts``; the output holds the questions (a local
file); ``--summary`` writes the counts alone.

    python validation/seat_programs_0165.py --questions <slot_rows.local.json> --out <programs.local.json> \
        --summary <log> [--code <a clean worktree>] [--from]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"
FLAGS = {"off": {}, "first_ask": {"CB_FIRST_ASK": "1"}}
SLOT_RX = re.compile(r"\$[ENRKS]\d+")


def _pause(root: pathlib.Path) -> pathlib.Path:
    """``card_lock.pause_path``, or its rule when ``--code`` is a checkout from before it (the frozen tier branch)."""
    try:
        from cubbyllm.card_lock import pause_path
        return pause_path(root)
    except ImportError:
        git = root / ".git"
        text = git.read_text(encoding="utf-8").strip() if git.is_file() else ""
        gd = pathlib.Path(text.split(":", 1)[1].strip()) if text.startswith("gitdir:") else None
        return (gd.parent.parent.parent if gd and gd.parent.name == "worktrees" else root) / "PAUSE-CARD"


def lines_naming(program: str, slots: list) -> list:
    return [ln.strip() for ln in program.splitlines() if any(s in SLOT_RX.findall(ln) for s in slots)]


def one(seat, question: str, env: dict, max_new: int = 300) -> dict:
    """The seat's program for ``question`` under ``env``'s flags (set for the call, then restored)."""
    from cubbyllm.reasoning.ask_words import strip_as_of
    from cubbyllm.reasoning.slots import SlotRefused
    keep = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        asked, _year = strip_as_of(question)
        try:
            seat.emit(asked, max_new_tokens=max_new)
        except SlotRefused:
            pass
        last = seat.last
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    v, raw = last["verdict"], last["raw"]
    missing = [s for s in sorted(set(SLOT_RX.findall(raw))) if last["table"].get(s) is None]
    return {"annotated": last["table"].annotate(), "raw": raw, "ok": v.ok, "reason": v.reason, "missing": missing,
            "lines_naming_missing": lines_naming(raw, missing)}


def family(raw: str) -> str:
    """``arithmetic`` (``create s0 : quantity; assign s0 = ...``), ``lookup`` (``use program ...``) or ``other``."""
    ops = [ln.split()[0] for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return "arithmetic" if ops[:2] == ["create", "assign"] else "lookup" if ops[:1] == ["use"] else "other"


def e_spans(annotated: str) -> int:
    return len(re.findall(r"\[E\d+: ", annotated))


def summary(rows: list, of: int, flags=tuple(FLAGS), what="the questions that ended in 'unknown slot'") -> dict:
    summ = {"what": f"order 0165: the seat's program for {what}", "questions": len(rows), "of": of, "flags": list(flags)}
    for k in ("numbered", "plain"):
        rs = [r for r in rows if r["kind"] == k]
        summ[k] = {"questions": len(rs), **{f: {
            "refused": sum(not r[f]["ok"] for r in rs),
            "family": dict(collections.Counter(family(r[f]["raw"]) for r in rs)),
            "family_by_e_spans": {f"{n} E": dict(collections.Counter(family(r[f]["raw"]) for r in rs
                                                                     if e_spans(r[f]["annotated"]) == n))
                                  for n in sorted({e_spans(r[f]["annotated"]) for r in rs})},
            "missing": dict(collections.Counter(", ".join(r[f]["missing"]) or "none" for r in rs)),
            "reasons": dict(collections.Counter(r[f]["reason"] or "ok" for r in rs).most_common(6)),
            "lines_naming_missing": dict(collections.Counter(re.sub(r'"[^"]*"', '"…"', ln)
                                                             for r in rs for ln in r[f]["lines_naming_missing"]).most_common(8))}
            for f in flags}}
    return summ


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--code")
    ap.add_argument("--export", default="$CUBBY_MODELS/base450m_entity_0109")
    ap.add_argument("--adapter", default="$CUBBY_MODELS/emitter/cubby450m_s0_entity")
    ap.add_argument("--flags", default=",".join(FLAGS), help="which of FLAGS to ask under (comma-separated)")
    ap.add_argument("--what", default="the questions that ended in 'unknown slot'")
    ap.add_argument("--from", dest="from_out", action="store_true", help="rebuild --summary from --out (no card)")
    a = ap.parse_args(argv)
    flags = [f for f in a.flags.split(",") if f]
    if not flags or set(flags) - set(FLAGS):
        raise SystemExit(f"--flags: some of {sorted(FLAGS)}")
    if a.from_out:
        rows = json.load(open(a.out, encoding="utf-8"))["rows"]
        summ = summary(rows, len(rows), flags, a.what)
        pathlib.Path(a.summary).write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(summ, ensure_ascii=False, indent=1))
        return 0
    if a.code:
        sys.path.insert(0, os.path.abspath(a.code))
    from cubbyllm.card_lock import hold
    from cubbyllm.local_paths import expand
    from cubbyllm.emit.seats_450m import Cubby450mEmitter, Cubby450mTrunk
    from cubbyllm.reasoning.slots import SlotEmitter
    from slot_tables_0165 import index_as_served, kind
    qs = sorted(json.load(open(a.questions, encoding="utf-8"))["by_question"])
    pause = _pause(pathlib.Path(__file__).resolve().parents[1])         # master's, from a worktree too
    export, adapter = expand(a.export), expand(a.adapter)
    rows = []
    with hold("code-a: 0165 probe (b), the seat's programs"):   # taken before the index: no job slips in between
        index = index_as_served()
        trunk = Cubby450mTrunk(export, os.path.join(export, "tokenizer.json"), {"programs": adapter})
        seat = SlotEmitter(Cubby450mEmitter(trunk), index=index)
        for q in qs:
            if pause.exists():
                print("PAUSE-CARD: stopped", flush=True)
                break
            rows.append({"question": q, "kind": kind(q), **{f: one(seat, q, FLAGS[f]) for f in flags}})
            print(len(rows), str(rows[-1][flags[0]]["reason"])[:60], flush=True)
    pathlib.Path(a.out).write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    summ = summary(rows, len(qs), flags, a.what)
    pathlib.Path(a.summary).write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
