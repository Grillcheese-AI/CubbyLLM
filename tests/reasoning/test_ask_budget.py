"""Order 0092, step 8 (CB_ASK_BUDGET=<s>): the slow tail is opt-in. Off, the web behind Wikidata runs as before and
there is no deadline; on, the web is not asked without the user's yes (the record says it was held), it is with one,
and a Wikidata call that would start past the ask's budget is a miss (the cache still answers)."""
from __future__ import annotations

import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import ask_budget as B  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.sources.wikidata import WikidataSource  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

Q = "What is the capital of the country of citizenship of Marie?"
STORE = ["ottawa is the capital of canada"]


class Emitter:
    def emit(self, prompt, max_new_tokens=300, **kw):
        return ('function plan(): str {\n    bind frame, SEED, "marie";\n    bind frame, HOP1, "country of citizenship";\n'
                '    bind frame, HOP2, "capital";\n    return recover(frame, SEED);\n}\n') if prompt == Q else "no plan\n"


class Web(DictSource):
    name = "web"

    def __init__(self, facts):
        super().__init__(facts); self.asked = 0

    def facts(self, entity, *a, **k):
        self.asked += 1
        return super().facts(entity, *a, **k)


def loop(web):
    return AskLoop(Emitter(), world=LookupStore(list(STORE)), source=DictSource({}), lexicon=False,
                   run_fn=faithful_vm([]), web=web)


FACTS = {"marie": ["canada is the country of citizenship of marie"]}


def test_off_the_web_runs_and_no_deadline(monkeypatch):
    monkeypatch.delenv("CB_ASK_BUDGET", raising=False)
    w = Web(FACTS)
    rec = loop(w).ask(Q)
    assert w.asked >= 1 and "budget" not in rec and not B.over() and B.fallbacks([w]) == [w]


def test_on_the_web_waits_for_a_yes(monkeypatch):
    monkeypatch.setenv("CB_ASK_BUDGET", "6")
    w = Web(FACTS)
    rec = loop(w).ask(Q)
    assert w.asked == 0 and not rec["verified"] and rec["budget"] == {"over": False, "web_held": True, "s": 6.0}
    w2 = Web(FACTS)
    with B.yes():
        rec2 = loop(w2).ask(Q)
    assert w2.asked >= 1 and rec2["budget"]["web_held"] is False


def test_a_wikidata_call_past_the_budget_is_a_miss_and_the_cache_still_answers(monkeypatch, tmp_path):
    monkeypatch.setenv("CB_ASK_BUDGET", "0.05")
    sent = []
    src = WikidataSource(cache_dir=tmp_path, sleep_s=0.0, fetch=lambda u: sent.append(u) or json.dumps({"ok": 1}).encode())
    with B.clock() as state:
        assert src._get({"action": "a"}) == {"ok": 1}
        time.sleep(0.06)
        assert src._get({"action": "b"}) is None and state["over"]
        assert src._get({"action": "a"}) == {"ok": 1}       # cached before the deadline
    assert len(sent) == 1 and not B.over()               # outside an ask: no deadline
    monkeypatch.setenv("CB_ASK_BUDGET", "bad")
    assert B.budget_s() is None
