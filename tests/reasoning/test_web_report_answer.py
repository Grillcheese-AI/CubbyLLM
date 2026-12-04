"""Order 0093 through the ask loop (CB_WEB_REPORT=1): a routed question gets one search and at most five pages; two
independent sites' claim is said "As of <day>, reports say ..." by the talk seat; the seat's reply is refused for a
number no claim holds, an outlet named or 8 words copied from a page, and the claim is then said in Cubby's frame; one
site's claim is never spoken ("could not confirm"); nothing reaches the store; the sleep cycle skips the record; an
evergreen question and the flag off keep today's path."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.reasoning.sleep import load_day  # noqa: E402
from cubbyllm.sources.web import WebSource  # noqa: E402
from cubbyllm.sources.web_search import Hit  # noqa: E402
from cubbyllm.worlds.base import FactStore  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource  # noqa: E402

Q = "tell me about the million satellites elon musk wants to launch"
A = "SpaceX has asked the FCC for permission to launch up to one million satellites, Elon Musk said."
B = "In a filing with the FCC, SpaceX sought approval for 1,000,000 satellites to launch over the next decade."


class Backend:
    name, license = "fake", None

    def __init__(self, urls):
        self.urls, self.asked = urls, []

    def search(self, q, n=20, recent=False):
        self.asked.append((q, recent))
        return [Hit(u, "", "") for u in self.urls]


class Emitter:
    def __init__(self, talk=""):
        self.talk, self.contexts = talk, []

    def emit(self, prompt, max_new_tokens=300, context=None, **kw):
        if isinstance(context, dict) and context.get("role") == "talk":
            self.contexts.append(context)
            return self.talk
        if prompt == "What is the capital of France?":
            return ('function plan(): str {\n    bind frame, SEED, "france";\n    bind frame, HOP1, "capital";\n'
                    '    return recover(frame, SEED);\n}\n')
        return "no plan\n"


def loop(tmp_path, pages: dict, talk="", history=None):
    def http(url, headers=None, timeout_s=10, limit=None):
        if url.endswith("/robots.txt"):
            return None
        body = pages.get(url)
        return None if body is None else ("text/html", f"<html><body><p>{body}</p></body></html>".encode())
    web = WebSource(Backend(list(pages)), http=http, cache_dir=tmp_path / "web")
    world = FactStore(["paris is the capital of france"], name="wiki")
    lp = AskLoop(Emitter(talk), world=world, source=DictSource({}), lexicon=False, history_path=history,
                 run_fn=lambda s, fn: dict(faithful_vm([])(s, fn), similarity=1.0), web=web)
    return lp, web, world


TWO = {"https://www.example-news.com/a": A, "https://spacefacts.org/b": B}


@pytest.fixture(autouse=True)
def flag(monkeypatch):
    monkeypatch.setenv("CB_WEB_REPORT", "1")


def test_two_sites_are_said_as_reported_as_of_the_day_and_nothing_is_learned(tmp_path):
    lp, web, world = loop(tmp_path, TWO, talk="SpaceX has asked the FCC to put up to 1,000,000 satellites in orbit.")
    before = len(world.index._seen)
    rec = lp.ask(Q)
    assert rec["kind"] == "web_report" and rec["tier"] == "reported" and rec["reply"].startswith("As of ")
    assert "reports say SpaceX has asked the FCC" in rec["reply"] and rec["web_report"]["how"] == "talk seat"
    wr = rec["web_report"]
    assert wr["calls"] == {"search": 1, "page": 2} and wr["kept_n"] == 1 and "told about" in rec["web_route"]["why"]
    assert web.backend.asked == [("million satellites elon musk launch", False)]
    assert rec["learned"] == [] and len(world.index._seen) == before


@pytest.mark.parametrize("talk,why", [
    ("SpaceX has asked the FCC to put up to 2,000,000 satellites in orbit.", "2,000,000"),
    ("Reuters says SpaceX has asked the FCC for 1,000,000 satellites.", "names reuters"),
    ("In a filing with the FCC, SpaceX sought approval for 1,000,000 satellites to launch over the decade.", "a run of 8 words")])
def test_the_seats_reply_is_refused_for_a_number_an_outlet_or_a_copy(tmp_path, talk, why):
    pages = dict(TWO, **{"https://www.reuters.com/c": "Officials met in Lima."})
    lp, _, _ = loop(tmp_path, pages, talk=talk)
    rec = lp.ask(Q)
    wr = rec["web_report"]
    assert wr["how"] == "own words" and why in wr["seat_refused"]
    assert rec["reply"].startswith("As of ") and "SpaceX" in rec["reply"] and "FCC" in rec["reply"]
    assert "1,000,000" in rec["reply"] and "2,000,000" not in rec["reply"] and "Reuters" not in rec["reply"]


def test_one_sites_claim_is_never_spoken(tmp_path):
    lp, _, _ = loop(tmp_path, {"https://www.example-news.com/a": A}, talk="SpaceX wants 1,000,000 satellites.")
    rec = lp.ask(Q)
    assert rec["reason"] == "not_confirmed" and "couldn't confirm" in rec["reply"]
    assert "SpaceX" not in rec["reply"] and rec["web_report"]["held_n"] == 1


def test_an_evergreen_question_and_the_flag_off_keep_todays_path(tmp_path, monkeypatch):
    lp, web, _ = loop(tmp_path, TWO)
    rec = lp.ask("What is the capital of France?")
    assert rec.get("kind") != "web_report" and "web_route" not in rec and web.backend.asked == []
    monkeypatch.setenv("CB_WEB_REPORT", "0")
    lp, web, _ = loop(tmp_path, TWO)
    rec = lp.ask(Q)
    assert rec.get("kind") != "web_report" and "web_report" not in rec and web.backend.asked == []


def test_a_recency_cue_asks_for_recent_results_and_the_sleep_cycle_skips_the_record(tmp_path):
    hist = tmp_path / "ask_history.jsonl"
    lp, web, _ = loop(tmp_path, TWO, talk="", history=str(hist))
    rec = lp.ask("What is the latest news about SpaceX satellites?")
    assert web.backend.asked[0][1] is True and rec["kind"] == "web_report"
    assert rec["web_report"]["how"] == "own words"                     # no seat reply: Cubby's frame
    rows = [json.loads(x) for x in hist.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert rows and all(r.get("kind") == "web_report" for r in rows) and load_day(hist) == []


def test_the_users_view_carries_no_page_no_site_and_the_seat_is_told_the_day(tmp_path):
    from cubbyllm.speech.audience import for_user
    lp, _, _ = loop(tmp_path, TWO, talk="SpaceX has asked the FCC to put up to 1,000,000 satellites in orbit.")
    rec = lp.ask(Q)
    user = json.dumps(for_user(rec))
    assert "example-news" not in user and "spacefacts" not in user and "permission to launch" not in user
    assert "web_report" not in for_user(rec) and "web_route" not in for_user(rec) and rec["web_report"]["pages"]
    assert lp.emitter.contexts[-1]["facts"][-1].startswith("These are reports read on ")
