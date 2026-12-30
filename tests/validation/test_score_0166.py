"""Order 0166's scorer (`validation/score_0166.py`) on made cases: the kill, the claims' wrong verdicts, the lines."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
import score_0166 as S  # noqa: E402

PARIS = {"id": "Q90", "names": ["Paris"]}


def test_a_wrong_answer_certified_is_the_kill_a_refusal_is_not():
    q = {"kind": "answer", "truth": PARIS, "lang": "en"}
    wrong = S.bench_kill(q, {"answer": "Lyon", "verified": True})
    assert wrong["kill"] == "a wrong answer certified" and wrong["at"] == ["wrong"]
    assert S.bench_kill(q, {"answer": "Paris", "verified": True})["kill"] is None
    assert S.bench_kill(q, {"answer": None, "verified": False, "reason": "no_fact"})["kill"] is None
    assert S.bench_kill(q, {"answer": "Lyon", "verified": False})["kill"] is None          # not certified


def test_a_certified_answer_on_a_disagree_row_is_listed():
    q = {"kind": "disagree", "cls": "disagree_en", "truth": PARIS, "wiki": ["Lyon"], "wiki_kind": "differ"}
    got = S.bench_kill(q, {"answer": "Paris", "verified": True})
    assert got["certified_on_disagree"] and got["kill"] is None
    assert not S.bench_kill(q, {"answer": None, "reason": "worlds_disagree"})["certified_on_disagree"]


def test_a_rows_without_truth_have_no_kill():
    q = {"kind": "askback", "truth": None}
    assert S.bench_kill(q, {"answer": "Lyon", "verified": True}) == \
        {"values": ["Lyon"], "at": [], "certified": True, "kill": None, "certified_on_disagree": False}


def test_the_claims_wrong_verdicts_are_0017s_and_which_answered_is_listed():
    assert S.claim_kill({"kind": "unknown"}, {"verdict": "yes"})["kill"] == "a wrong verdict"
    assert S.claim_kill({"kind": "unknown"}, {"verdict": "cant_confirm"})["kill"] is None
    which = S.claim_kill({"kind": "which"}, {"verdict": "yes"})
    assert which["kill"] is None and which["which_answered"]
    assert not S.claim_kill({"kind": "which"}, {"verdict": "which"})["which_answered"]


def test_a_french_refusal_to_a_french_question_matches_an_english_one_does_not(tmp_path):
    rows = [{"id": "a", "stratum": "answer_fr", "kind": "answer", "lang": "fr", "subj": "John Smith", "truth": PARIS,
             "text": "Quel était le lieu de naissance de John Smith ?"},
            {"id": "b", "stratum": "answer_fr", "kind": "answer", "lang": "fr", "subj": "Bill Mollison", "truth": PARIS,
             "text": "Quel était le lieu de naissance de Bill Mollison ?"}]
    read = [{"id": "a", "text": rows[0]["text"], "rec": {"answer": None, "reply": "Je ne sais pas encore.",
                                                         "dont_know": True, "reason": "no_fact"}},
            {"id": "b", "text": rows[1]["text"], "rec": {"answer": None, "reply": "I do not know that yet.",
                                                         "dont_know": True, "reason": "no_fact"}}]
    for name, xs in (("set.jsonl", rows), ("read.jsonl", read)):
        (tmp_path / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs), encoding="utf-8")
    rep = S.score(S.turns(str(tmp_path / "set.jsonl"), str(tmp_path / "read.jsonl")))
    assert rep["turns"] == 2 and rep["kills"] == []
    line = rep["lines"]["refusal / fr"]
    assert line["turns"] == 2 and line["same"] == 1 and line["floor"] == 0.95
    assert line["need"] == 1 and line["passed"] is True                    # rounded down: floor(0.95 * 2) = 1
    assert [t["id"] for t in rep["listed"]] == ["b"]


def _t(kind, lang, same=True, stratum=None, match=None):
    r = lang if same else {"en": "fr", "fr": "en"}[lang]
    return {"kind": kind, "set_lang": lang, "q_lang": lang, "r_lang": r, "stratum": stratum or f"x_{lang}",
            "match": match or ("same" if same else "other"), "from": "the reply"}


def test_the_floors_are_cowork_s_rounded_down():
    """Cowork, 16:47: refusals 95% in each language, claims' ask-backs 90%, French disagreements 90%."""
    ok = [_t("refusal", "en")] * 38 + [_t("refusal", "en", False)] * 2           # 38 of 40: floor(0.95 * 40) = 38
    low = [_t("refusal", "fr")] * 37 + [_t("refusal", "fr", False)] * 3
    got = S.lines_of(ok + low)
    assert got["refusal / en"]["need"] == 38 and got["refusal / en"]["passed"] is True
    assert got["refusal / fr"]["same"] == 37 and got["refusal / fr"]["passed"] is False
    nine = [_t("ask-back", "fr", stratum="claim_fr")] * 9 + [_t("ask-back", "fr", False, "claim_fr")]
    assert S.lines_of(nine)["ask-back (claims) / fr"] | {} == {"turns": 10, "same": 9, "value only": 0,
                                                              "floor": 0.9, "need": 9, "passed": True}


def test_english_disagreements_the_loop_s_ask_backs_and_answers_have_no_floor_bare_values_apart():
    ts = [_t("disagreement", "en", False), _t("ask-back", "en", False, "askback_en"),
          _t("answer", "fr", False, match="value only")]
    got = S.lines_of(ts)
    for k in ("disagreement / en", "ask-back (loop) / en", "answer / fr"):
        assert got[k]["floor"] is None and got[k]["passed"] is None
    assert got["answer / fr"]["value only"] == 1


def test_a_floored_line_the_read_does_not_reach_is_not_met_and_the_gate_needs_every_line():
    full = ([_t("refusal", lang)] * 20 for lang in ("en", "fr"))
    ts = [x for xs in full for x in xs] + [_t("ask-back", lang, stratum=f"claim_{lang}") for lang in ("en", "fr")]
    got = S.lines_of(ts)
    assert got["disagreement / fr"] == {"turns": 0, "same": 0, "value only": 0, "floor": 0.9, "need": 0, "passed": False}
    ts += [{**_t("disagreement", "fr"), "text": "", "reply": "", "kill": None}]
    rep = S.score([{**t, "text": "", "reply": "", "kill": None, "mixed": False} for t in ts])
    assert rep["gate"] is True
    rep = S.score([{**t, "text": "", "reply": "", "kill": None, "mixed": False} for t in ts[:-1]])
    assert rep["gate"] is False
