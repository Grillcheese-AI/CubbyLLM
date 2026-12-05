"""Order 0079, the API driver (`validation/sft/chat_driver_0079.py`, 2026-12-03) and the six findings of Cowork's read
of 50: Cubby's side never holds the persona; a refused reply is written again with its reason; every turn and row
says which backend and model wrote each side; the budget stops the run and the run resumes; the Claude request caches
the sheet; the checks of 2026-12-03 (language, a repeated stock phrase, a definition) and the persona check's plural."""
from __future__ import annotations

import json
import random

import pytest

from validation.sft import chat_api_0079 as A
from validation.sft import chat_driver_0079 as D
from validation.sft import chat_gate_0079 as G
from validation.sft import chat_persona_0079 as L
from validation.sft import chat_plans_0079 as P
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_rows_0079 as R

SAYS = ["just got home from a long shift", "yeah, making soup now, nothing fancy", "ok, off to eat. bye!"]
REPLIES = ["Welcome home, that was a long one.", "Soup is a good plan after a shift.", "Enjoy it, and take care."]
PERSONA = {"uuid": "u1", "occupation": "nurse", "age": 41, "hobby": "trail running", "work": "a night-shift nurse "
           "on a cardiac ward", "line": "Rosalind keeps bees on her balcony", "places": ["Springfield"]}


@pytest.fixture
def work(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00500", "lang": "en", "length": 3, "kind_turn": 9, "second_turn": 9, "kind": "about_self",
            "source": "persona life", "persona": PERSONA, "run": "api"}
    fact = {**plan, "id": "c0079f:00501", "source": "asks about a fact", "ask": None}
    (tmp_path / "plans.json").write_text(json.dumps([plan, fact]), encoding="utf-8")
    monkeypatch.setattr(R, "MIN_TURNS", 2)
    return tmp_path


def user_side(prompts):
    def say(prompt):
        prompts.append(prompt)
        n = int(prompt.split("this is the person's message ")[1].split(".")[0]) - 1
        return f"SEEMS: joy\nSTRENGTH: medium\nCLOSING: {'yes' if n == 2 else 'no'}\nMESSAGE: {SAYS[n]}"
    return A.Fake("fake-user-model", say)


def test_a_conversation_through_the_driver(work, capsys):
    seen_user, seen_cubby = [], []
    cubby = A.Fake("fake-cubby-model", lambda p: (seen_cubby.append(p), REPLIES[p.count("\nCubby: ")])[1])
    assert D.main(["--work", str(work), "--backend", "openai", "--base-url", "http://x", "--parallel", "2"],
                  user=user_side(seen_user), cubby=cubby) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["conversations"] == {"done": 1} and out["fact_plans_waiting"] == 1 and out["first_try_pass"] == 1.0
    conv = json.loads((work / "convs" / "c0079f_00500.json").read_text(encoding="utf-8"))
    t = conv["turns"][0]
    assert conv["done"] and t["backend"] == "fake" and t["model"] == "fake-cubby-model" and t["session"] == "api"
    assert t["user_side"] == {"backend": "fake", "model": "fake-user-model", "writer": A.WRITER["fake"]}
    assert t["seems"] == "joy" and conv["turns"][-1]["closing"] is True
    # Cubby's side never sees the persona; the user's side does
    assert all(w not in p for p in seen_cubby for w in ("nurse", "bees", "running", "Springfield"))
    assert "bees" in seen_user[0] and "Mood:" in seen_cubby[0] and "The conversation is in English." in seen_cubby[0]
    R.merge(work, "", "")
    rows = [json.loads(ln) for ln in (work / "chat_0079_final_rows.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 3 and {(r["backend"], r["model"], r["side"]) for r in rows} == {("fake", "fake-cubby-model", "cubby")}
    ledger = (work / "api_usage.jsonl").read_text(encoding="utf-8")
    assert ledger.count("\n") == 6 and "soup" not in ledger.lower()           # usage and price only, never the text


def test_a_refused_reply_is_written_again_with_its_reason(work, capsys):
    tries = iter(["Glad you're doing okay!", *REPLIES])
    seen = []
    cubby = A.Fake("m", lambda p: (seen.append(p), next(tries))[1])
    says = iter(["thanks!", *SAYS[1:]])
    user = A.Fake("m", lambda p: f"SEEMS: gratitude\nSTRENGTH: weak\nCLOSING: no\nMESSAGE: {next(says)}")
    D.main(["--work", str(work), "--backend", "openai", "--base-url", "http://x", "--ids", "500"], user=user, cubby=cubby)
    assert "was refused by the host's checks" in seen[1] and "answers a mood" in seen[1]
    conv = json.loads((work / "convs" / "c0079f_00500.json").read_text(encoding="utf-8"))
    assert conv["turns"][0]["rejected"][0]["cubby"] == "Glad you're doing okay!"


def test_the_budget_stops_the_run_and_the_run_resumes(work, capsys):
    cubby = A.Fake("claude-sonnet-5-5", lambda p: REPLIES[p.count("\nCubby: ")])
    args = ["--work", str(work), "--backend", "openai", "--base-url", "http://x", "--price", "2,10"]
    D.main(args + ["--budget-usd", "0.0000001"], user=user_side([]), cubby=cubby)
    out = json.loads(capsys.readouterr().out)
    assert out["conversations"] == {"left: the budget": 1} and out["calls"] == 1
    conv = json.loads((work / "convs" / "c0079f_00500.json").read_text(encoding="utf-8"))
    assert conv["pending"] and not conv["turns"]                              # the user's turn waits for its reply
    D.main(args + ["--budget-usd", "5"], user=user_side([]), cubby=cubby)
    assert json.loads(capsys.readouterr().out)["conversations"] == {"done": 1}


def test_the_claude_request_caches_the_sheet_and_keeps_the_key(monkeypatch):
    pytest.importorskip("anthropic")                      # not in every venv (Code B's has none)
    sent = {}

    class Msg:
        content = [type("B", (), {"type": "text", "text": "Hi there."})()]
        usage = type("U", (), {"input_tokens": 100, "output_tokens": 10, "cache_creation_input_tokens": 0,
                               "cache_read_input_tokens": 4000})()
        stop_reason, model = "end_turn", "claude-sonnet-5-5"

    monkeypatch.setenv("CLAUDE_API_KEY", "test-key-not-real")
    c = A.Claude("claude-sonnet-5-5")
    assert c.client.api_key == "test-key-not-real"
    monkeypatch.setattr(c.client.beta.messages, "create", lambda **kw: (sent.update(kw), Msg())[1])
    r = c.call("THE SHEET", "User: hi")
    assert sent["system"][0]["cache_control"] == {"type": "ephemeral"} and sent["thinking"] == {"type": "between_tools"}
    assert sent["output_config"] == {"effort": "low"} and sent["extra_body"] == {"fallbacks": "default"}
    assert r.text == "Hi there." and A.cost(r.model, r.usage) == pytest.approx((100 * 2 + 10 * 10 + 4000 * 0.1) / 1e6)
    assert A.cost("a-model-not-in-the-table", {"output_tokens": 1_000_000}) == max(p[1] for p in A.PRICES.values())


def test_rate_limits_back_off_then_give_up(monkeypatch):
    waits = []
    monkeypatch.setattr(A, "SLEEP", waits.append)
    calls = iter([A.Again("HTTP 429", 3.0), A.Again("HTTP 529"), "ok"])

    def fn():
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v
    assert A.retry(fn) == "ok" and waits[0] == 3.0 and len(waits) == 2
    with pytest.raises(R.Stop):
        A.retry(lambda: (_ for _ in ()).throw(A.Again("HTTP 500")))


def test_the_user_sides_lines_and_cubbys_label():
    m = Q.parse_user("**SEEMS:** Curiosity\nSTRENGTH: strong-ish\nCLOSING: no\nMESSAGE: \"did you see the game?\"")
    assert m == {"text": "did you see the game?", "seems": "curiosity", "strength": "strong", "closing": False}
    with pytest.raises(Q.BadOutput):
        Q.parse_user("I think the user would say hello")
    assert Q.clean('Cubby: "Hello there!"') == "Hello there!" and Q.clean("“Salut !”") == "Salut !"


def test_more_plans_and_the_selection(tmp_path):
    def persona(i, lang):
        return {"uuid": f"{lang}{i}", "persona": f"someone {i}", "lang": lang}
    new = P.build_more(30, 79, 500, [persona(i, "en") for i in range(30)], [persona(i, "fr") for i in range(30)],
                       [f"opener {i}" for i in range(30)])
    assert [p["id"] for p in new][:2] == ["c0079f:00500", "c0079f:00501"] and len({p["persona"]["uuid"] for p in new}) == 30
    assert sum(p["source"] == "asks about a fact" for p in new) == 10 and all(8 <= p["length"] <= 14 for p in new)
    assert all(1 <= p["kind_turn"] <= p["length"] - 2 for p in new) and all(p["run"] == "api" for p in new)
    D.C.WORK = tmp_path
    ids, waiting = D.select(new, None, 5)
    assert len(ids) == 5 and waiting == 10 and D.select(new, "500-501,c0079f:00510", None)[0][0] == "c0079f:00500"


def test_the_late_checks():
    assert G.language("Checking twice before you speak is a careful habit, and it shows in how you prepare.", "fr")
    assert G.language("C'est une bonne habitude, et ça se voit dans ta façon de préparer.", "fr") is None
    assert G.language("Le podcast is my favourite.", "fr") is None                       # a word or two is not a switch
    assert G.repeated("That sounds like fun.", ("It sounds like a long day.",))
    assert G.repeated("That sounds like fun.", ("Typewriter sounds would fit.",)) is None
    ran = G.gate("Hi! What's new?", "hey", [], {}, False, facts=[])[1]
    assert ran == list(G.CHECKS) + list(G.LATE)
    # finding 6 is a point of view under Nick's rule of the same day: the definition check is retired
    sc = dict.fromkeys(("joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"), 0)
    view = "The idea usually means one authority holds final power, at least in how people use it."
    assert "definition" not in G.LATE and G.gate(view, "I keep hearing about state authority lately", [], sc, False,
                                                  facts=[])[0] is None


def test_the_persona_word_by_any_form():
    seed = {"uuid": "u", "hobby": "Family gatherings and backyard barbecues", "line": "a retail salesperson"}
    df = L.counts([seed] + [{"line": f"someone who likes walks number {i}"} for i in range(40)])
    assert "barbecue" in L.leak("What's your part, the barbecue?", ["My wife will do the real work."], seed, df, {})


def test_a_goodbye_in_the_closing_window_ends_it():
    from validation.sft import chat_conv_0079 as C
    c = {"plan": {"length": 12}, "turns": [{}] * 10}
    assert C.closes(c, {"user": "Thanks, this was nice. Talk later!"})
    assert not C.closes({"plan": {"length": 12}, "turns": [{}] * 5}, {"user": "bye!"})
    assert C.closes(c, {"user": "ok", "closing": True}) and not C.closes(c, {"user": "and you?"})
    random.seed(0)
