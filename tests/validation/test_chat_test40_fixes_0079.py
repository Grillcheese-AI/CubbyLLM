"""Order 0079, the three fixes after the second API test (Cowork, 2026-12-03, test40): facts stay for the conversation
(earlier turns' Facts lines in Cubby's prompt and in the rows, a reply disowning one refused, a profile lookup hands
its facts over); "I'm calm" at joy 0 is backed and a scale spoken is refused; a style check never cuts (only a fact,
a self claim or a body or past does); a sung refrain is not a loop."""
from __future__ import annotations

import json

import pytest

from cubbyllm.emit import talk_format
from cubbyllm.speech import chat_checks, fact_kinds
from validation.sft import build_chat_0079 as pilot
from validation.sft import chat_conv_0079 as C
from validation.sft import chat_gate_0079 as G
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_rows_0079 as R
from validation.sft import chat_step_0079 as S

CALM = dict.fromkeys(("joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"), 0)
ARAKI = "Nobuyoshi Araki is the author of Winter Journey"


def test_facts_so_far_render_only_when_given():
    ctx = {"mood": CALM, "facts": ["Y"], "turns": [("user", "a"), ("cubby", "b"), ("user", "c")]}
    assert talk_format.render("", ctx) == talk_format.render("", {**ctx, "facts_before": []})
    got = talk_format.render("", {**ctx, "facts_before": [ARAKI]})
    assert f"Facts so far:\n- {ARAKI}\nFacts:\n- Y\n" in got and got.endswith("User: c\nCubby:")


def test_the_prompt_and_the_rows_keep_earlier_facts():
    turn = {"user": "who wrote Winter Journey?", "cubby": "Nobuyoshi Araki wrote it.", "facts": [ARAKI]}
    c = {"plan": {"lang": "en"}, "turns": [turn], "pending": {"user": "isn't Araki a photographer?", "facts": []}}
    p = Q.cubby_prompt(c, ["Facts: none for this turn"])
    assert f"Facts so far in this conversation (still true; stand by them if doubted):\n- {ARAKI}" in p
    assert "Facts so far" not in Q.cubby_prompt({**c, "turns": [{**turn, "facts": []}]}, ["Facts: none"])
    assert R.facts_before([turn, {**turn, "facts": [ARAKI, "X"]}], ["X"]) == [ARAKI]


def test_a_reply_disowning_a_checked_fact_is_refused():
    bad = "I have nothing in front of me that backs up that author, so please don't lean on it."
    assert G.disowns(bad, [ARAKI]).startswith("d: disowns a checked fact")
    assert G.disowns("Hmm, I may be wrong about Araki there.", [ARAKI])
    assert G.disowns("Je me suis trompé sur Nobuyoshi Araki.", [ARAKI])
    assert G.disowns(bad, []) is None                                          # nothing checked earlier
    assert G.disowns("My record has Nobuyoshi Araki as its author; there may be another book with that title.",
                     [ARAKI]) is None
    assert G.disowns("I have no record of him painting, I can't check it.", [ARAKI]) is None   # a new claim, not the fact


def test_the_conversation_check_refuses_disowning(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00700", "lang": "en", "length": 6, "persona": {"uuid": "u", "places": []}, "run": "api"}
    first = {"user": "who wrote Winter Journey?", "cubby": "Nobuyoshi Araki wrote it.", "facts": [ARAKI]}
    t = {"user": "really? I thought Araki was a photographer", "facts": [], "mood": CALM, "route": "casual chat",
         "cubby": "I have nothing in front of me that backs up that author, so please don't lean on it."}
    why, ran = C.check(t, [first], plan)
    assert why.startswith("d: disowns a checked fact") and "disowns" in ran
    ok = {**t, "cubby": "My record has Nobuyoshi Araki as its author; there may be another book with that title."}
    assert C.check(ok, [first], plan)[0] is None


def test_a_profile_lookup_hands_its_facts_over():
    rec = {"verified": False, "reason": "profile", "trace": [ARAKI], "profile": [{"relation": "author"}]}
    assert fact_kinds.record_kind(rec) == "profile"
    assert S.handed(rec) == ([ARAKI], "profile")
    assert S.handed({"verified": False, "reason": "entity_unresolved", "trace": []}) == ([], "none")
    assert S.handed({"verified": True, "trace": [ARAKI]}) == ([ARAKI], "verified")
    assert S.handed({"verified": True, "clarify": [1, 2], "trace": [ARAKI]}) == ([], "clarify")


def test_calm_at_rest_is_backed_and_a_scale_spoken_is_refused():
    assert pilot.gate("I'm calm today, just taking it easy.", "how are you?", [], CALM, True) is None
    assert pilot.gate("I'm happy today!", "how are you?", [], CALM, True).startswith("feeling not backed")
    assert G.late("Joy is at zero for me right now.", "en", ())[0].startswith("a scale spoken")
    assert G.late("My trust sits at +2 today.", "en", ())[0].startswith("a scale spoken")
    assert G.late("Ma joie est à zéro en ce moment.", "fr", ())[0].startswith("a scale spoken")
    assert G.late("I'm calm, a quiet and steady sort of day.", "en", ())[0] is None
    assert G.late("No joy in that game at all, zero goals!", "en", ())[0] is None


@pytest.mark.parametrize("why,held", [("feeling not backed: I'm happy (joy +0)", True), ("an emoji the user did not use", True),
                                      ("2 emoji in one reply", True), ("perspective: x", True), ("g: loop", True),
                                      ("a scale spoken: 'Joy is at zero'", True), ("repeated phrase: x", True),
                                      ("d: ungrounded: Paris", False), ("h: ability", False), ("d: self claim", False),
                                      ("claims a body, family or past", False), ("speaks of a past it cannot see: 'x'", False),
                                      ("d: disowns a checked fact: x", False), ("names a place: 'Lyon'", False),
                                      ("empty", False), ("answers a mood the user did not state: x", True)])
def test_only_a_fact_a_self_claim_or_a_body_or_past_cuts(why, held):
    assert C.soft(why) is held


def test_a_style_refusal_holds_the_row_and_the_conversation_goes_on(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00700", "lang": "en", "length": 6, "kind_turn": 9, "second_turn": 9, "kind": "about_self",
            "source": "persona life", "run": "api", "persona": {"uuid": "u", "line": "x", "hobby": None, "places": []}}
    (tmp_path / "plans.json").write_text(json.dumps([plan]), encoding="utf-8")
    monkeypatch.setattr(C, "WORK", tmp_path)
    c = C.load(plan["id"])
    c["pending"] = {"user": "how are you today?", "seems": "neutral", "strength": "medium", "mood": CALM, "named": [],
                    "shade": [], "facts": [], "route": "casual chat", "ask": None, "kind": None, "model": "m",
                    "session": "api", "batch": "api"}
    C._write(C.conv_path(plan["id"]), c)
    for _ in range(2):
        assert C.cmd_reply(plan["id"], "I'm thrilled, truly thrilled today!").startswith("REFUSED: feeling not backed")
    assert C.cmd_reply(plan["id"], "I'm thrilled, truly thrilled today!").startswith("HELD")
    assert not C.load(plan["id"])["cut"]


def test_a_sung_refrain_is_not_a_loop(monkeypatch):
    monkeypatch.setenv("CB_CHAT_REFRAIN", "1")
    assert chat_checks.loops("The wipers on the bus go swish, swish, swish, all through the town.") is None
    assert chat_checks.loops('She hummed "la la la, la la la, la la la" all the way home.') is None
    assert chat_checks.loops("No, no, no, that's fine!") is None
    assert chat_checks.loops("swish swish swish swish") == "loop: three times in a row: swish"
    assert chat_checks.loops("a little moon, a little moon, a little moon").startswith("loop: three times in a row")
    assert chat_checks.loops("I'll write about it. I'll write about it.").startswith("loop: said twice")


def test_serving_keeps_spoken_facts_under_the_second_shape(monkeypatch):
    import types
    from cubbyllm.brain import CubbyBrain
    from cubbyllm.speech import chat, identity as idn

    class Fake:
        def emit(self, prompt, *a, **k):
            return "x"

    c = chat.CubbyChat(Fake(), idn.load_facts())
    me = types.SimpleNamespace(chat=c)
    task = {"speak_ok": True, "vm_answer": "Nobuyoshi Araki", "facts": [ARAKI, "Tokyo is the birthplace of Araki"]}
    monkeypatch.delenv("CB_TALK_FORMAT", raising=False)
    CubbyBrain._keep_facts(me, task, {"reply": "Nobuyoshi Araki"})
    assert "facts_kept" not in c.__dict__                                     # off: nothing kept
    assert c.talk_context("really?", "en") == {"turns": [("user", "really?")]}
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    CubbyBrain._keep_facts(me, {**task, "speak_ok": False}, {"reply": "Nobuyoshi Araki"})
    CubbyBrain._keep_facts(me, task, {"reply": "I don't know."})             # the don't-know line spoke: none kept
    assert not c.__dict__.get("facts_kept")
    CubbyBrain._keep_facts(me, task, {"reply": "Nobuyoshi Araki"})
    CubbyBrain._keep_facts(me, task, {"reply": "Nobuyoshi Araki"})
    assert c.facts_kept == [ARAKI]                                           # the grounding fact, once
    assert c.talk_context("really?", "en")["facts_before"] == [ARAKI]
    assert f"Facts so far:\n- {ARAKI}\n" in talk_format.render("", {**c.talk_context("really?", "en"), "facts": []})


def test_the_refrain_rule_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_CHAT_REFRAIN", raising=False)
    assert chat_checks.loops("go swish, swish, swish, all day").startswith("loop: three times in a row")
    assert pilot.gate("The wipers go swish, swish, swish!", "sing me something", [], CALM, False) is None   # drafting: on
    monkeypatch.setenv("CB_CHAT_REFRAIN", "1")
    assert chat_checks.loops("go swish, swish, swish, all day") is None


def test_a_title_s_small_words_do_not_name_the_fact():
    kept = ["Yukio Mishima is the author of The Temple Of The Golden Pavilion"]
    assert G.disowns("I can't vouch for it the way a reader could, but it has a strong reputation.", kept) is None  # 00526
    assert G.disowns("I can't vouch for Mishima there, sorry.", kept)
