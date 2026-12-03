"""Order 0092, step 1: each stage's time on the ask record (CB_STAGE_TIMES=1). Off, nothing is wrapped and the record
carries no `times`; on, the same answer, with the emit, the walk and the VM timed, and the Wikidata transport split
into the calls that went out and the network inside them. Per thread."""
from __future__ import annotations

import json
import pathlib
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import stage_times as S  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

Q = "What is the capital of the country of citizenship of Marie?"
STORE = ["paris is the capital of france", "france is the country of citizenship of jean"]
FACTS = {"marie": ["canada is the country of citizenship of marie"], "canada": ["ottawa is the capital of canada"]}


class Emitter:
    def emit(self, prompt, max_new_tokens=300, **kw):
        if prompt != Q:
            return "no plan\n"
        return ('function plan(): str {\n    bind frame, SEED, "marie";\n    bind frame, HOP1, "country of citizenship";\n'
                '    bind frame, HOP2, "capital";\n    return recover(frame, SEED);\n}\n')


def loop():
    return AskLoop(Emitter(), world=LookupStore(list(STORE)), source=DictSource(dict(FACTS)), lexicon=False,
                   run_fn=faithful_vm([]))


def same(rec):
    return {k: rec.get(k) for k in ("answer", "verified", "reason", "plan", "seed", "trace")}


def test_off_the_record_has_no_times_and_nothing_is_wrapped(monkeypatch):
    monkeypatch.delenv("CB_STAGE_TIMES", raising=False)
    lp = loop()
    emit = lp.emitter.emit
    rec = lp.ask(Q)
    assert rec["verified"] and "times" not in rec
    assert not getattr(lp, "_stage_times", False) and lp.emitter.emit == emit and not hasattr(lp.emitter.emit, "__stage__")


def test_on_the_answer_is_the_same_and_each_stage_is_timed(monkeypatch):
    monkeypatch.delenv("CB_STAGE_TIMES", raising=False)
    off = loop().ask(Q)
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    lp = loop()
    on = lp.ask(Q)
    assert same(on) == same(off) and on["verified"]
    t = on["times"]
    assert t["emit"]["n"] == 1 and t["walk"]["n"] == 1 and t["vm"]["n"] >= 1
    assert all(v["s"] >= 0 for k, v in t.items() if k != "unaccounted")
    top = sum(t[k]["s"] for k in S.TOP if k in t)       # no top stage ran inside another here
    assert abs(top + t["unaccounted"]["s"] - t["total"]["s"]) < 0.003 and t["unaccounted"]["s"] >= 0
    assert t["total"]["s"] >= on["wall_s"]               # wall_s stops before the namesakes and the checks
    again = lp.ask(Q)                                    # wrapped once: a second ask has its own clock
    assert again["times"]["emit"]["n"] == 1


def test_the_wikidata_transport_splits_calls_out_from_the_cache_and_the_network(monkeypatch, tmp_path):
    from cubbyllm.sources.wikidata import WikidataSource
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    S._wikidata_class()
    sent = []
    src = WikidataSource(cache_dir=tmp_path, sleep_s=0.0, fetch=lambda url: sent.append(url) or json.dumps({"ok": 1}).encode())
    with S.clock(None) as t:
        assert src._get({"action": "wbgetentities", "ids": "Q1"}) == {"ok": 1}
        assert src._get({"action": "wbgetentities", "ids": "Q1"}) == {"ok": 1}     # the cache
    assert len(sent) == 1
    assert t["wikidata"]["n"] == 2 and t["wikidata"]["fetched"] == 1 and t["wikidata net"]["n"] == 1


def test_another_threads_work_is_not_on_this_clock(monkeypatch):
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    with S.clock(None) as t:
        th = threading.Thread(target=lambda: S.add("elsewhere", 1.0))
        th.start(); th.join()
        S.add("here", 0.5, tokens=3)
    assert "elsewhere" not in t and t["here"] == {"s": 0.5, "n": 1, "tokens": 3}


def test_a_top_stage_inside_another_is_timed_but_not_summed_twice(monkeypatch):
    monkeypatch.setenv("CB_STAGE_TIMES", "1")
    import time as _t
    inner = S.timed("walk", lambda: _t.sleep(0.05))
    outer = S.timed("checks", lambda: inner())
    with S.clock(None) as t:
        outer()
        r = S.rounded(t)
    assert r["walk"]["n"] == 1 and r["checks"]["n"] == 1 and not any(k.startswith("_") for k in r)
    assert r["walk"]["s"] >= 0.05 and 0.0 <= r["unaccounted"]["s"] < 0.01      # checks counted once, the walk in it
