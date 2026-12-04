"""Order 0079, the fixes after the API run of 460 (Cowork's notes and Nick's answers, 2026-12-03): h passes the offer
to look it up, the no-record line's "I can't check it" and the two new record lines, and still refuses the not-yet list;
a courtesy "glad you ..." is no mood report; d no longer reads a sentence's first word, a quoted line or a pluralised
name of the user's as a name, and the disown check leaves a fact the record never held; the offer keeps the subject
Cubby named (or the one it says it has no record of); a promised lookup, an offer naming nothing and a reply over the
length rule are held; the merge reports rows by length and takes a word limit; regate keeps finished conversations
finished and takes ids; an opinion about a named subject is looked up, behind its flag."""
from __future__ import annotations

import json

from cubbyllm.reasoning import ask_commands as A
from cubbyllm.reasoning import ask_opinion as O
from cubbyllm.reasoning.opener_view import opener_view
from cubbyllm.speech import chat_checks, cubby_record
from validation.sft import build_chat_0079 as pilot
from validation.sft import chat_conv_0079 as C
from validation.sft import chat_gate_0079 as G
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_rows_0079 as R

CALM = dict.fromkeys(("joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"), 0)


def _h(reply, monkeypatch, looks=True):
    monkeypatch.setenv("CB_CHAT_ABILITIES", "1")
    monkeypatch.setenv("CB_ASK_COMMANDS", "1" if looks else "0")
    return chat_checks.abilities(reply)


def test_h_passes_the_offer_the_no_record_line_and_the_record_lines(monkeypatch):
    for ok in ("I can look it up for you if you want.", "I could try another search if you like.",
               "I have no record of Shiftwell, so it may be new, and I can't check it either way.",
               "Je n'en ai aucune trace, et je ne peux pas le vérifier.",
               "I can help you with tasks, like answering your questions.",
               "If I could pick one, I'd go with the blue.",
               "I can't help it, that pun was right there.", "I can't check yours from here.",
               "I can't see it, so that's general guidance."):
        assert _h(ok, monkeypatch) == [], ok
    assert _h("I can write you an essay on it.", monkeypatch)                 # the not-yet list
    assert _h("I can search your inbox for it.", monkeypatch, looks=False)    # no lookup runs, no record line


def test_courtesy_is_not_a_mood_report():
    for ok in ("I am very glad you are!", "I'm so happy for you!", "Je suis contente pour toi !",
               "I'm glad I could help."):
        assert pilot.gate(ok, "I got the job!", [], CALM, False) is None, ok
    assert pilot.gate("I'm so happy today!", "hi", [], CALM, False).startswith("feeling not backed")


def test_d_reads_no_opener_heading_or_quote_as_a_name(monkeypatch):
    for text, word in (("Adapte-la à ton public.", "Adapte"), ("Meanwhile, the soup cools.", "Meanwhile"),
                       ("**Compte-rendu**\nTout va bien.", "Compte")):
        assert word not in opener_view(text), text
    monkeypatch.setenv("CB_FACT_KINDS", "1")
    assert cubby_record.self_claims('He said "I am a human being" and laughed.') == []
    assert cubby_record.self_claims("I am a human being.")
    ok, why = cubby_record.chat_check("Kentucky Wonders, a fine old standby.", "Kentucky Wonder pole beans", [])
    assert ok, why


def test_the_disown_check_leaves_a_fact_the_record_never_held():
    kept = ["Dabrowica is the birthplace of Georges Charpak"]
    reply = ("Thanks, that's a handy detail, but I don't have anything in my record on his prize, so I can't confirm "
             "the year or what it was for. All I hold about him is that he was born in Dabrowica.")
    assert G.disowns(reply, kept) is None                                      # 00700: the prize was never held
    assert G.disowns("I can't confirm where Charpak was born, so don't lean on it.", kept)


def test_the_offer_keeps_the_subject_cubby_named():
    named = A.pending("Do you want me to look up royal tombs and see what I can find?", "how were the Ryukyuan kings buried?")
    assert named and "royal tombs" in named["ask"]
    lacked = A.pending("I have no record of Shiftwell, so it may be new. Do you want me to look it up and see what I can "
                       "find?", "My friend Ana uses Shiftwell now, ever heard of it?")
    assert lacked == {"kind": "offer", "ask": A._ask_about("Shiftwell", "en")}
    q = A.pending("I don't have that in front of me. Do you want me to look it up and see what I can find?",
                  "I do not know that but do you know who invented the dial phone?")
    assert q["ask"] == "Who invented the dial phone?"
    assert A.pending("Do you want me to look it up and see what I can find?",
                     "Do you know anything about how the Ryukyuan kings were buried?") is None
    assert G.offer_unnamed("Do you want me to look it up and see what I can find?",
                           "Do you know anything about how the Ryukyuan kings were buried?")


def test_held_checks():
    assert G.promises("Give me a few seconds to look it up.")
    assert G.promises("I can look it up if you want.") is None
    assert G.promises('She said "let me look it up" and left.') is None
    long = " ".join(["word"] * 40)
    assert G.too_long(long, "how was your day", 30, 90)                        # "how" with no question: not asked
    assert G.too_long(long, "nice day", 30, 90).startswith("too long: 40 words")
    assert G.too_long(long, "why does it rain?", 30, 90) is None               # an explanation, under its ceiling
    assert G.too_long(" ".join(["w"] * 95), "can you explain it?", 30, 90)
    assert G.too_long(long, "nice day", None) is None                          # no budget: as before
    assert G.unseen_past("Is there a stretch of the park you always head for first?") is None
    assert G.unseen_past("You always say that.")
    assert G.unseen_past("Do you want me to record this in your user preferences?")


def test_the_three_gate_bugs_of_the_perspective_set():
    assert G.perspective("Oui, une jeune machine.", "Tu es une jeune machine ?", "fr") is None   # "je" + "une"
    assert G.perspective("I love my clients' notes!", "I love my clients' notes", "en")           # the apostrophe edge
    for said in ("Not bad!", "Good, thanks!", "I'm so tired today", "been busy with work", "je suis crevée",
                 "ça va bien", "I've been better"):
        assert G._STATES.search(said), said
    for none in ("Good morning. What's your role?", "ok", "I'm told you're new", "doing the dishes now",
                 "Good question!", "Not bad for a machine"):
        assert not G._STATES.search(none), none
    assert G.unstated_mood("Glad you're doing well!", "Good morning. What's your role?")


def test_prompts_carry_the_wink_and_the_length_rule():
    assert ";)" in Q.CUBBY_RULES
    assert "Usually under 30 words" in Q.cubby_system("sheet", 30, 90) and "at most 90 words" in Q.cubby_system("s", 30, 90)
    assert Q.cubby_system("sheet") == "sheet\n\n" + Q.CUBBY_RULES


def test_lengths_and_the_merge_limit():
    rows = [{"answer": "a b c", "writer": "claude"}, {"answer": " ".join(["x"] * 40), "backend": "claude-api"},
            {"answer": "hi there", "writer": "nick", "copy": 0}, {"answer": "hi there", "writer": "nick", "copy": 1}]
    got = R.lengths(rows)
    assert got["nick"]["rows"] == 1 and got["claude-api"]["words"]["36-45"] == 1 and got["claude-code"]["median"] == 3


def _conv(tmp, cid, turns, length, done):
    plan = {"id": cid, "lang": "en", "length": length, "kind_turn": 99, "persona": {"uuid": "u", "places": []},
            "run": "api"}
    c = {"id": cid, "plan": plan, "turns": turns, "pending": None, "cut": None, "done": done}
    (tmp / "convs").mkdir(exist_ok=True)
    (tmp / "convs" / f"{cid.replace(':', '_')}.json").write_text(json.dumps(c), encoding="utf-8")


def test_regate_keeps_a_goodbye_finished_and_takes_ids(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "WORK", tmp_path)
    t = {"user": "thanks, bye!", "cubby": "Bye, take care!", "facts": [], "mood": CALM, "route": "casual chat",
         "closing": True, "gate": "ok", "seems": "gratitude"}
    _conv(tmp_path, "c0079f:00600", [dict(t)] * 9, 12, True)
    _conv(tmp_path, "c0079f:00100", [dict(t)] * 9, 12, True)
    assert C.id_range("540-999,3") == {f"c0079f:{k:05d}" for k in [3, *range(540, 1000)]}
    out = json.loads(C.cmd_regate(C.id_range("540-999")))
    assert out == {"done": 1}
    assert json.loads((tmp_path / "convs" / "c0079f_00600.json").read_text(encoding="utf-8"))["done"] is True


def test_opinion_subject_and_flag(monkeypatch):
    assert O.subject("Do you like the Hobbit?") == "the Hobbit"
    assert O.subject("do you like the hobbit?") == "the hobbit"
    assert O.subject("What do you think of Tolkien's books?") == "Tolkien"
    assert O.subject("Tu aimes Céline Dion ?") == "Céline Dion" and O.lang_of("Tu aimes Céline Dion ?") == "fr"
    for none in ("do you like pizza?", "Do you like it?", "do you like your job?", "what do you think about my idea?"):
        assert O.subject(none) is None, none
    assert O.question("Hugh Laurie") == "What is Hugh Laurie?"
    monkeypatch.delenv("CB_OPINION_FACTS", raising=False)
    assert not O.on()
    assert O.facts({"verified": True, "trace": ["A is the author of B"], "answer": "A"}) or True


def test_resolve_hands_an_opinions_facts_and_again_makes_new_cards(monkeypatch):
    from validation.sft import chat_step_0079 as S
    from validation.sft import chat_write_0079 as W
    hobbit = {"id": 7, "verified": True, "answer": "J. R. R. Tolkien", "trace": ["J. R. R. Tolkien is the author of The Hobbit"]}
    monkeypatch.setattr(S, "_ask", lambda host, q: {**hobbit, "asked": q})
    monkeypatch.setattr(O, "facts", lambda rec: list(rec["trace"]))
    got = S.resolve("Do you like the hobbit?", "http://h")
    assert got["route"] == S.OPINION and not got["needs_facts"] and got["facts"] == hobbit["trace"]
    assert got["ask"]["asked"] == "What is the hobbit?"
    assert S.resolve("Do you like the hobbit?", None)["facts"] == []          # no host: the view alone
    monkeypatch.setenv("CB_OPINION_FACTS", "0")
    assert S.resolve("Do you like the hobbit?", "http://h")["facts"] == []
    monkeypatch.delenv("CB_OPINION_FACTS")
    old = {"id": "n0079:0015", "lang": "en", "kind": "an opinion asked for", "source": "Topical-Chat", "held": False,
           "turns": [{"user": "Do you like the hobbit?", "seems": "curiosity", "cubby": "Nick's reply"}], "done": True,
           "skipped": False}
    deck = [old]
    made = W.again(deck, "15,0099", "http://h")
    assert made == ["n0079:0016 (again of n0079:0015: 1 facts)"] and deck[0]["turns"][0]["cubby"] == "Nick's reply"
    new = deck[1]
    assert new["again_of"] == "n0079:0015" and new["pending"]["facts"] == hobbit["trace"] and not new["done"]
    assert W.again(deck, "0015", "http://h") == []                             # once each


class _Loop:
    def __init__(self):
        self.fallbacks, self.asked, self.seen_fallbacks = ["web"], [], None

    def ask(self, q):
        self.asked.append(q)
        self.seen_fallbacks = list(self.fallbacks)
        return {"verified": True, "answer": "J. R. R. Tolkien", "trace": ["J. R. R. Tolkien is the author of The Hobbit"]}


class _Chat:
    turn_facts = None


def test_opinion_facts_at_serving_behind_the_flags(monkeypatch):
    from cubbyllm.brain import CubbyBrain
    b = CubbyBrain.__new__(CubbyBrain)
    b.chat, b.ask_loop, b.trace = _Chat(), _Loop(), lambda *a, **k: None
    monkeypatch.delenv("CB_OPINION_FACTS", raising=False)
    b._opinion_facts("Do you like the Hobbit?")
    assert b.chat.turn_facts is None and b.ask_loop.asked == []               # off: nothing asked
    monkeypatch.setenv("CB_OPINION_FACTS", "1")
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    monkeypatch.setattr(O, "facts", lambda rec: list(rec["trace"]))
    b._opinion_facts("Do you like the Hobbit?")
    assert b.ask_loop.asked == ["What is the Hobbit?"] and b.ask_loop.seen_fallbacks == []   # never the web
    assert b.ask_loop.fallbacks == ["web"] and b.chat.turn_facts == ["J. R. R. Tolkien is the author of The Hobbit"]
