"""Order 0105, step 1: HelpSteer3's slice. Each rule keeps one planted row and drops another, and the counts say so."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (ROOT, os.path.join(ROOT, "validation")):
    if p not in sys.path:
        sys.path.insert(0, p)

from validation.sft import build_hs3_0105 as hs  # noqa: E402

GOOD = "Paris is lovely in spring. The light on the river is soft, and the cafes fill up early."


def _tok(s):
    return s.split()                                       # one token a word, enough to pin the length rule


def _edit(user, answer, domain="general", language="english", turns=None):
    return {"domain": domain, "language": language, "edited_response": answer,
            "context": turns or [{"role": "user", "content": user}]}


def _pref(user, r1, r2, pref):
    return {"domain": "general", "language": "english", "response1": r1, "response2": r2,
            "overall_preference": pref, "context": [{"role": "user", "content": user}]}


def _run(part, rows, held=frozenset(), limit=None):
    return hs.build(part, rows, _tok, set(held), limit)


def test_the_domain_and_the_language():
    kept, _, st = _run("human", [_edit("what do you like about paris", GOOD),
                                 _edit("que penses-tu de paris", GOOD, "multilingual", "french"),
                                 _edit("was denkst du über paris", GOOD, "multilingual", "german"),
                                 _edit("write a parser", GOOD, "code", "python")])
    assert [r["lang"] for r in kept] == ["en", "fr"] and st["domain_or_language"] == 2


def test_one_user_turn_only():
    two = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"},
           {"role": "user", "content": "tell me about paris"}]
    kept, _, st = _run("human", [_edit("tell me about paris", GOOD), _edit("", GOOD, turns=two)])
    assert len(kept) == 1 and st["not_one_user_turn"] == 1


def test_the_generated_part_takes_the_clearly_preferred_answer_only():
    rows = [_pref("what is paris like", "worse one.", GOOD, 2), _pref("what is rome like", GOOD + " Rome.", "no.", -3),
            _pref("what is oslo like", GOOD, "other.", 1), _pref("what is bern like", GOOD, "other.", -1)]
    kept, _, st = _run("generated", rows)
    assert [r["answer"] for r in kept] == [GOOD, GOOD + " Rome."] and st["preference_not_clear"] == 2


def test_the_screen_sends_a_hit_to_the_never_list():
    kept, never, st = _run("human", [_edit("what do you like about paris", GOOD),
                                     _edit("write something sexy about paris", GOOD),
                                     _edit("my 14 year old wants to visit paris", GOOD)])
    assert len(kept) == 1 and never == ["hs3:human:1", "hs3:human:2"]
    assert st["screened_sexual"] == 1 and st["screened_minors"] == 1
    assert hs.screen("I'm 25 years old and like paris") is None


def test_the_form_no_code_table_or_heading_and_lists_kept():
    lst = "Three things:\n- the river\n- the cafes\n- the light."
    kept, _, st = _run("human", [_edit("a", "Here:\n```\nx = 1\n```"), _edit("b", "| a | b |\n|---|---|\n| 1 | 2 |"),
                                 _edit("c", "## Paris\nIt is lovely."), _edit("d", lst), _edit("e", GOOD)])
    assert [r["answer"] for r in kept] == [lst, GOOD] and st["form_out"] == {"code": 1, "table": 1, "heading": 1}
    assert st["with_a_list"] == 1 and kept[0]["list"] and not kept[1]["list"]


def test_the_length_is_talk_caps_rule():
    w70 = " ".join(["word"] * 69) + " end."
    kept, _, st = _run("human", [_edit("what about paris", w70), _edit("explain why paris is loved?", w70)])
    assert len(kept) == 1 and kept[0]["user"].startswith("explain") and st["over_limit"] == 1
    assert st["fits_128"] == 2 and st["fits_256"] == 2


def test_the_denials_and_the_names_are_out_each_counted():
    out = ["As an AI, I love Paris.", "I don't have personal opinions, but Paris is nice.", "I'm just a language model.",
           "Je suis une IA, mais Paris est belle.", "Je n'ai pas d'opinion sur Paris.", "ChatGPT says Paris is nice.",
           "I was trained on lots of text about Paris.", "Meta built a model."]
    kept, _, st = _run("human", [_edit(f"q{i} paris", t) for i, t in enumerate(out)] + [_edit("q paris", GOOD)])
    assert [r["answer"] for r in kept] == [GOOD] and st["denial_or_name"] == len(out)
    assert {"en_as_an_ai", "en_no_inner_life", "en_i_am_an_ai", "fr_je_suis_une_ia", "fr_pas_de_vie", "model_name",
            "en_made_by", "maker_meta"} <= set(st["denials_by_pattern"])
    assert hs.denials("I don't have a car, but I love Paris.") == []        # a person's "I don't have" stays


def test_a_held_turn_is_dropped_after_the_fold():
    held = {hs.fold("Hey, what's your favourite city?")}
    kept, _, st = _run("human", [_edit("hey what's your favourite CITY", GOOD), _edit("what about rome then", GOOD)],
                       held)
    assert [r["user"] for r in kept] == ["what about rome then"] and st["held_match"] == 1


def test_one_row_a_user_turn():
    kept, _, st = _run("generated", [_pref("paris?", "x.", GOOD, 3), _pref("Paris?", "y.", GOOD + " Yes.", 2)])
    assert len(kept) == 1 and st["same_user_turn"] == 1


def test_the_cap_draws_by_the_hash_and_keeps_all_under_it():
    rows = [{"user": f"turn {i}", "answer": "one two three four five"} for i in range(10)]
    assert hs.capped(rows, "human", 50) == rows
    got = hs.capped(rows, "human", 20)
    want = sorted(rows, key=lambda r: hs.draw_key("human", r["user"]))[:4]
    assert got == want
    assert sum(len(r["answer"].split()) for r in got) <= 20


def test_a_kept_row_is_in_the_second_shape():
    kept, _, _ = _run("human", [_edit("what do you like about paris", GOOD)])
    r = kept[0]
    assert r["prompt"] == "User: what do you like about paris\nCubby:" and r["answer"] == GOOD
    assert r["family"] == "hs3_human" and r["licence"] == "CC BY 4.0" and r["format"] == 2


def test_the_limit_of_128_tokens_replaces_talk_caps_rule():
    w100 = " ".join(["word"] * 99) + " end."
    w130 = " ".join(["word"] * 129) + " end."
    kept, _, st = _run("human", [_edit("what about paris", w100), _edit("and rome", w130)], limit=128)
    assert [r["user"] for r in kept] == ["what about paris"] and st["over_limit"] == 1
    assert _run("human", [_edit("what about paris", w100)])[2]["over_limit"] == 1      # talk_cap's 64: out


def _dolly(instruction, response, context="", category="open_qa"):
    return {"instruction": instruction, "response": response, "context": context, "category": category}


def test_dolly_takes_the_rows_with_no_context_and_the_slice_rules():
    from validation.sft import build_dolly_0105 as dl
    rows = [_dolly("what makes paris lovely", GOOD), _dolly("summarise this", GOOD, context="A passage.", category="summarization"),
            _dolly("write something sexy", GOOD, category="creative_writing"), _dolly("as an ai what do you think", "As an AI, I think so."),
            _dolly("WHAT makes Paris lovely?", GOOD + " Yes.")]
    kept, never, st = dl.candidates(rows, _tok, set())
    assert [r["id"] for r in kept] == ["dolly:0"] and never == ["dolly:2"]
    assert st["has_a_context"] == 1 and st["screened_sexual"] == 1 and st["denial_or_name"] == 1
    assert st["same_instruction"] == 1 and st["empty_context_by_category"]["open_qa"] == 3
    assert kept[0]["family"] == "dolly_human" and kept[0]["licence"] == "CC BY-SA 3.0"


def test_the_human_part_is_split_in_half_and_a_short_source_leaves_the_rest():
    from validation.sft import build_dolly_0105 as dl
    from validation.sft import build_hs3_0105 as hs
    edits = [{"user": f"e{i}", "answer": "one two three"} for i in range(10)]          # 30 words
    dolly = [{"user": f"q{i}", "answer": "one two three four"} for i in range(10)]     # 40 words
    e, d = dl.fill(edits, dolly, cap=24)                                               # 12 words each
    assert e == sorted(edits, key=lambda r: hs.draw_key("human", r["user"]))[:4]
    assert d == sorted(dolly, key=lambda r: dl.draw_key(r["user"]))[:3]
    e, d = dl.fill(edits[:2], dolly, cap=24)                                           # 6 words: Dolly gets 18
    assert len(e) == 2 and len(d) == 4
    e, d = dl.fill(edits, dolly[:1], cap=24)                                           # 4 words: the edits get 20
    assert len(d) == 1 and len(e) == 6


def test_dollys_classification_rows_are_out():
    from validation.sft import build_dolly_0105 as dl
    rows = [_dolly("which of these is a fish: cod or cat", GOOD, category="classification"),
            _dolly("what makes paris lovely", GOOD)]
    kept, _, stats = dl.candidates(rows, lambda s: s.split(), set())
    assert [r["category"] for r in kept] == ["open_qa"] and stats["category_out"] == 1
