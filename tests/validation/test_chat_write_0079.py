"""Order 0079, "Nick writes some of Cubby's replies" (2026-12-03): the writing session (a card, the checks, a refusal
rewritten or kept over the check, a turn further, skip, quit and resume), his rows (the serving format, `writer: nick`,
no model, one card in five held), the merge's weight, the driver's examples (his language and kind, never a held one)
and the copy check; the cards' sources never drawn. The drafting server is faked (no network)."""
from __future__ import annotations

import json

import pytest

from validation.sft import chat_api_0079 as A
from validation.sft import chat_cards_0079 as K
from validation.sft import chat_conv_0079 as C
from validation.sft import chat_driver_0079 as D
from validation.sft import chat_nick_0079 as N
from validation.sft import chat_prompts_0079 as Q
from validation.sft import chat_rows_0079 as R
from validation.sft import chat_step_0079 as S
from validation.sft import chat_write_0079 as W

FACT = "1896-08-11 is the birth date of Louis Marx"


def fake_resolve(text, host, kept=None):
    if "Louis Marx" in text:
        return {"route": "a question about the world", "needs_facts": True, "facts": [FACT],
                "ask": {"asked": text, "verified": True, "record": "verified"}}
    return {"route": "casual chat", "needs_facts": False, "facts": [], "ask": None}


@pytest.fixture
def deck(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "resolve", fake_resolve)
    cards = [K.card(f"n0079:{i:04d}", kind, lang, "rule-written", text, seems, None, None) for i, (kind, lang, text, seems)
             in enumerate([("thanks or praise", "en", "you're great", "admiration"),
                           ("a fact handed over", "en", "When was Louis Marx born?", "curiosity"),
                           ("a feeling", "fr", "je suis bloqué", "annoyance")], 1)]
    (tmp_path / "cards.json").write_text(json.dumps(cards), encoding="utf-8")
    return tmp_path


def session(work, lines):
    said, it = [], iter(lines)
    s = W.Session(work, None, ask=lambda prompt: next(it), say=said.append)
    return s.run(), "\n".join(said)


def test_a_card_shows_the_seats_lines(deck):
    c = json.loads((deck / "cards.json").read_text(encoding="utf-8"))[1]
    text = W.card_text(c, 2, 3, [c])
    assert "User: When was Louis Marx born?" in text and f"- {FACT}" in text and "Mood:" in text and "They seem: curiosity" in text


def test_the_session_writes_rows_and_resumes(deck):
    got, said = session(deck, ["Thanks, that's kind of you.", "and my dog likes you too", "Your dog has good taste then.",
                               "",                                         # card 1: two replies, then the next card
                               "He was born in 1902, I think.",            # card 2: a number its Facts line does not hold
                               "Louis Marx was born on 11 August 1896.", "",
                               "/quit"])
    assert "REFUSED: d: ungrounded" in said and got["replies"] == 3 and got["cards_done"] == 2
    rows = [json.loads(x) for x in (deck / "nick_rows.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["answer"] for r in rows] == ["Thanks, that's kind of you.", "Your dog has good taste then.",
                                           "Louis Marx was born on 11 August 1896."]
    assert all(r["writer"] == "nick" and "model" not in r and r["format"] == 2 for r in rows)
    assert rows[1]["prompt"].endswith("User: and my dog likes you too\nCubby:") and "Cubby: Thanks, that's kind" in rows[1]["prompt"]
    assert "Facts:\n" in rows[2]["prompt"] and rows[2]["split"] == ("held" if K.held("n0079:0002") else "train")
    deck_now = json.loads((deck / "cards.json").read_text(encoding="utf-8"))
    assert deck_now[1]["turns"][0]["tries"][0]["why"].startswith("d: ungrounded")
    got, said = session(deck, ["Je suis là 😀😀", "/keep", "/quit"])   # resumes on card 3; kept over a check
    assert "REFUSED: an emoji the user did not use" in said and got["kept_over_a_check"] == 1
    report = N.kept_over(json.loads((deck / "cards.json").read_text(encoding="utf-8")))
    assert report == [{"id": "nick-n0079:0003:0", "kind": "a feeling", "lang": "fr", "check": "an emoji the user did not use",
                       "user": "je suis bloqué", "reply": "Je suis là 😀😀"}]


def test_skip_edit_and_seems(deck):
    got, said = session(deck, ["/seems happyish", "/seems joy", "/edit you're the best", "/skip", "/skip", "/skip"])
    assert "not a GoEmotions label" in said and "They seem: joy" in said and "User: you're the best" in said
    assert got["skipped"] == 3 and got["replies"] == 0


def pool():
    return [{"id": f"nick-n0079:{i:04d}:0", "split": split, "lang": lang, "kind": kind, "kept_over_check": over,
             "user": f"message {i}", "facts": [], "answer": f"reply number {i} in the voice of cubby itself today"}
            for i, (split, lang, kind, over) in enumerate([
                ("train", "en", "a feeling", None), ("train", "en", "a feeling", None), ("held", "en", "a feeling", None),
                ("train", "en", "a feeling", "an emoji"), ("train", "en", "about Cubby", None),
                ("train", "fr", "a feeling", None)])]


def test_the_examples_are_his_language_and_kind_never_held():
    got = N.examples(pool(), "en", "a feeling", "c0079f:00500:3")
    assert len(got) == 3 and {e["id"] for e in got} == {"nick-n0079:0000:0", "nick-n0079:0001:0", "nick-n0079:0004:0"}
    assert [e["id"] for e in got][:2] in (["nick-n0079:0000:0", "nick-n0079:0001:0"], ["nick-n0079:0001:0", "nick-n0079:0000:0"])
    assert N.examples(pool(), "en", "a feeling", "k") == N.examples(pool(), "en", "a feeling", "k")
    assert [e["id"] for e in N.examples(pool(), "fr", "a feeling", "k")] == ["nick-n0079:0005:0"]


def test_a_reply_that_copies_an_example_is_refused():
    shown = [{"id": "x", "user": "u", "facts": [], "cubby": "That sounds like a long day, put your feet up tonight."}]
    assert N.copies("Long shift? Put your feet up tonight and rest.", shown) is None          # 5 words shared: fine
    assert N.copies("Rough one. That sounds like a long day, honestly.", shown).startswith("copies an example")
    offer = [{"id": "y", "user": "u", "facts": [], "cubby": "Do you want me to look up Hessdalen and see what I can find?"}]
    assert N.copies("No record yet. Do you want me to look up Hessdalen and see what I can find?", offer,
                    ["have you heard of Hessdalen?"]) is None                                 # the sheet's own line


def test_the_driver_shows_examples_only_when_given(tmp_path, monkeypatch):
    plan = {"id": "c0079f:00500", "lang": "en", "length": 1, "kind_turn": 9, "second_turn": 9, "kind": "about_self",
            "source": "persona life", "run": "api", "persona": {"uuid": "u", "line": "x", "hobby": None, "places": []}}
    (tmp_path / "plans.json").write_text(json.dumps([plan]), encoding="utf-8")
    rows = tmp_path / "nick.jsonl"
    rows.write_text("".join(json.dumps(r) + "\n" for r in pool()), encoding="utf-8")
    seen = []
    user = A.Fake("u", lambda p: "SEEMS: sadness\nSTRENGTH: medium\nCLOSING: no\nMESSAGE: long day, feeling low")
    tries = iter(["reply number 0 in the voice of cubby itself, sorry", "A long one. Rest a little tonight."])
    cubby = A.Fake("m", lambda p: (seen.append(p), next(tries))[1])
    D.main(["--work", str(tmp_path), "--backend", "openai", "--base-url", "http://x", "--nick-rows", str(rows)],
           user=user, cubby=cubby)
    t = json.loads((tmp_path / "convs" / "c0079f_00500.json").read_text(encoding="utf-8"))["turns"][0]
    assert "How Cubby has answered other people" in seen[0] and "reply number 2" not in seen[0]     # the held one, never
    assert t["rejected"][0]["why"].startswith("copies an example") and t["cubby"] == "A long one. Rest a little tonight."
    assert "copies an example" in t["checks"] and [e["id"] for e in t["examples"]] == [e["id"] for e in
                                                                                     N.examples(pool(), "en", "a feeling", "c0079f:00500:0")]
    c = {"plan": plan, "turns": [], "pending": {k: v for k, v in t.items() if k != "examples"}}
    assert Q.cubby_prompt(c, ["Mood: calm"]) == Q.cubby_prompt(c, ["Mood: calm"], None)       # no examples: as before
    assert "How Cubby" not in Q.cubby_prompt(c, ["Mood: calm"])


def test_the_merge_takes_his_train_rows_weighted(tmp_path):
    rows = tmp_path / "nick.jsonl"
    rows.write_text("".join(json.dumps({**r, "prompt": "User: x\nCubby:", "family": "chat", "format": 2,
                                        "source": "chat_0079_nick", "writer": "nick", "user_source": "s",
                                        "facts_route": "casual chat"}) + "\n" for r in pool()), encoding="utf-8")
    got = N.for_merge(rows, 3)
    assert len(got) == 5 * 3 and len({r["id"] for r in got}) == 15 and all(r["split"] == "train" for r in got)
    (tmp_path / "convs").mkdir()
    out = json.loads(R.merge(tmp_path, str(tmp_path / "rows.jsonl"), str(tmp_path / "m.json"), str(rows), 3))
    assert out["rows_kept"] == 0 and json.loads((tmp_path / "m.json").read_text(encoding="utf-8"))["nick_rows"]["rows"] == 5
    assert len((tmp_path / "rows.jsonl").read_text(encoding="utf-8").splitlines()) == 15


def test_never_drawn_and_one_in_five_held(tmp_path):
    never = K.Never(["What do you think of Paris?"], ["Abida Parveen", "Mia"])
    assert never("thanks") and never("Hi there, what is your mood today?") and never("what do you think of paris")
    assert never("Do you know Abida Parveen?") and not never("Do you know Miami?")          # names by whole words, 4+
    share = sum(K.held(f"n0079:{i:04d}") for i in range(1, 1001)) / 1000
    assert 0.17 < share < 0.23
    assert K.fits("a fact handed over", {"facts": [FACT], "needs_facts": True, "ask": {}})
    assert not K.fits("no record", {"facts": [], "needs_facts": True, "ask": {"record": "contested"}})
