"""Order 0165's regression on made worlds (Cowork, 2026-12-26 16:18): item 2 has no flag, so a record must differ from
before only in ``reason``, and only where the old reason named a slot.

"Before" is the old reason put back (`slot_refusal.reason` -> ``emit_error: <the error>``; `task_answer`'s ``slot
refused: <the error>``). Each made case is asked of two fresh loops, before and after, and the records compared
key by key, timings left out."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import slot_refusal as R  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex, SlotEmitter, SlotRefused  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

SUM = "create s0 : quantity;\nassign s0 = $E1;\nsub s0, $N1;\n"


def lookup(seed, rel):
    return f'function plan(): str {{\n    bind frame, SEED, "{seed}";\n    bind frame, HOP1, "{rel}";\n' \
           '    return recover(frame, SEED);\n}\n'


CASES = {   # question -> what the seat writes (None: it fails outright)
    "What is Ada Lovelace's date of death?": SUM,                                   # the 69's case: no number
    "Quelle est la date de décès de Ada Lovelace ?": lookup("ada lovelace", "date of death"),   # a written-out name
    "What is the date of death of Ada Lovelace?": lookup("$E1", "date of death"),   # a lookup the store holds
    "What is the date of birth of Grace Hopper?": lookup("$E1", "date of birth"),   # one it does not
    "What is the capital of Atlantis?": "no plan\n",                                  # no plan
    "What is the anthem of Ada Lovelace?": None,                                      # the seat fails
}
STORE = ["1852-11-27 is the date of death of ada lovelace"]
SLOTTED = {"What is Ada Lovelace's date of death?", "Quelle est la date de décès de Ada Lovelace ?"}


class Seat:
    def emit(self, prompt, max_new_tokens=300, **kw):
        plain = normalize(re.sub(r"\[E\d+: ([^\]]+)\]", r"\1", prompt))
        out = {normalize(q): v for q, v in CASES.items()}[plain]
        if out is None:
            raise RuntimeError("seat down")
        return out


def loop():
    lp = AskLoop(SlotEmitter(Seat(), index=NameIndex(["ada lovelace", "grace hopper"])), world=LookupStore(STORE),
                 source=DictSource({}), lexicon=False, run_fn=faithful_vm([]))
    vm = faithful_vm([])
    lp._vm = lambda src, fn: (lambda out: {**out, "similarity": 1.0} if out.get("similarity") else out)(vm(src, fn))
    return lp


def bare(rec):
    """The record as compared: its clock, id and seal out (``hash`` seals the whole record, so it moves with any
    byte); the thought graph's node ids renumbered in order (a process counter); and every copy of the reason in the
    graph and the trace written ``<reason>``, so that the reason itself is compared once, at ``reason``."""
    r = {k: v for k, v in rec.items() if k not in ("wall_s", "ts", "id", "hash")}
    g = r.get("graph") or {}
    ids = {n["id"]: i for i, n in enumerate(g.get("nodes", []))}
    for n in g.get("nodes", []):
        n["id"] = ids[n["id"]]
    for e in g.get("edges", []):
        e["src"], e["dst"] = ids.get(e["src"], e["src"]), ids.get(e["dst"], e["dst"])
    if "roots" in g:
        g["roots"] = [ids.get(x, x) for x in g["roots"]]
    why = r.get("reason")
    rest = json.dumps({k: v for k, v in r.items() if k != "reason"}, default=str, sort_keys=True)
    rest = rest.replace(json.dumps(why)[1:-1], "<reason>") if why else rest
    return {**json.loads(rest), "reason": why}


def test_a_record_differs_only_in_reason_and_only_where_it_named_a_slot(monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(R, "reason", lambda e: f"emit_error: {str(e)[:120]}")
        before = {q: bare(loop().ask(q)) for q in CASES}
    after = {q: bare(loop().ask(q)) for q in CASES}
    answered = [q for q in CASES if after[q].get("verified")]
    assert answered == ["What is the date of death of Ada Lovelace?"]   # the made worlds answer one, as before
    for q in CASES:
        changed = {k for k in before[q].keys() | after[q].keys() if before[q].get(k) != after[q].get(k)}
        if q in SLOTTED:
            assert changed == {"reason"} and re.search(r"unknown slot \$|instead of a slot", before[q]["reason"]), q
            assert after[q]["reason"] in R.WORDS and "$" not in after[q]["reason"], q
        else:
            assert changed == set(), (q, changed)


def test_the_brains_reasoning_path_differs_only_in_its_error(monkeypatch):
    from cubbyllm.brain_reasoning import ReasoningCortex
    from cubbyllm.bridges import cubelang_client as cc

    class Refusing:
        def emit(self, prompt, **kw):
            raise SlotRefused("unknown slot $N1")
    monkeypatch.setattr(cc, "run_program_proto", lambda *a, **k: (_ for _ in ()).throw(AssertionError("VM ran")))

    def task():
        return ReasoningCortex(Refusing()).task_answer("What is Ada Lovelace's date of death?", lambda q, k: [],
                                                       allow_flat=False)
    with monkeypatch.context() as m:
        m.setattr(R, "word", lambda msg: f"slot refused: {msg}")
        before = task()
    after = task()
    changed = {k for k in before if before[k] != after.get(k) and k not in ("wall_s", "latency_s", "elapsed_s")}
    assert changed == {"vm_error"} and after["vm_error"] == R.NUMBER and "$N1" in before["vm_error"]
