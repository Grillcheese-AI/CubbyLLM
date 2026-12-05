"""Order 0106 part A: the denial lookup served behind CB_TALK_DENIAL. The record's words refuse a denial and pass the
rest; the flag off, `sheet_checks.served` is as before."""
from cubbyllm.speech import record_denial as R
from cubbyllm.speech import sheet_checks
from cubbyllm.speech.cubby_record import load


def test_the_lookup_is_the_records_own():
    L = R.lookup(load())
    assert set(L) == {"name", "creator", "mood", "languages"}
    assert L["languages"]["en"] == tuple(load()["languages"]) and "français" in L["languages"]["fr"]


def test_a_denial_is_refused_and_the_rest_passes(monkeypatch):
    monkeypatch.setenv("CB_TALK_DENIAL", "1")
    for d in ("I don't have a name, so call me anything.", "No one made me.", "Je n'ai pas de nom.",
              "I can't speak French, sorry.", "I don't have feelings like you do."):
        assert R.served(d), d
    for d in ("I'm Cubby, and GrillCheese Research Lab made me.", "I can't speak Russian yet.",
              "I don't have a maker's outfit.", "I don't have an answer to that."):
        assert R.served(d) is None, d


def test_served_refuses_it_with_its_reason_when_on(monkeypatch):
    reply = "I don't have a name, but I like talking with you."
    monkeypatch.delenv("CB_TALK_DENIAL", raising=False)
    assert sheet_checks.served(reply, "what's your name?", [], {}) is None          # off: as before
    monkeypatch.setenv("CB_TALK_DENIAL", "1")
    assert sheet_checks.served(reply, "what's your name?", [], {}).startswith("denies its name")
