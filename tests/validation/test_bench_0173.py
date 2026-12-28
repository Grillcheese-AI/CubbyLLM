"""Order 0173's read and count before the freeze: the fix-on read carries both flags (Cowork, 09:39), the fix-off read
neither; the scorer places every row (talk, own, ask), reads the reply's language, pairs each read with its own set
(the two sets share row ids), and counts by distinct text."""
from __future__ import annotations

import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bench_0173 as B  # noqa: E402
import score_0173 as S  # noqa: E402


def test_the_fix_on_read_carries_both_flags_and_the_fix_off_read_neither(monkeypatch):
    for k in B.FLAGS:
        monkeypatch.delenv(k, raising=False)
    base = lambda *a, **k: {"CB_REPLY_LANG": "1", "CB_FACT_ROUTE": "1"}     # noqa: E731
    on = B.with_fix(base, True)("x", "y")
    assert on == {"CB_REPLY_LANG": "1", "CB_FACT_ROUTE": "1", "CB_TALK_ROUTE": "1"}
    assert os.environ.get("CB_TALK_ROUTE") == "1" and os.environ.get("CB_FACT_ROUTE") == "1"
    off = B.with_fix(base, False)("x", "y")
    assert off == {"CB_REPLY_LANG": "1"} and "CB_TALK_ROUTE" not in os.environ and "CB_FACT_ROUTE" not in os.environ


def _q(i, cls, lang, text, truth=None):
    return {"id": i, "cls": cls, "lang": lang, "text": text, "truth": truth, "subj": None}


def test_the_scorer_places_each_reply_and_reads_its_language():
    unsure = S.S.unsure_lines()
    talk = S.row(_q("a", "talk_hi_fr", "fr", "Bonne nuit"), {"kind": "chat", "reply": "Bonne nuit à toi aussi, dors bien !"},
                 unsure)
    assert talk["went"] == "talk" and talk["outcome"] == "whole" and talk["reply_lang"] == "fr" and talk["whole_in_lang"]
    echo = S.row(_q("b", "talk_hi_fr", "fr", "Bonne nuit"), {"kind": "chat", "reply": "Bonne nuit"}, unsure)
    assert echo["outcome"] == "short echo" and not echo["whole_in_lang"]                # said back: not whole
    en = S.row(_q("c", "talk_hi_fr", "fr", "Bonne nuit"), {"kind": "chat", "reply": "Good night to you too!"}, unsure)
    assert en["outcome"] == "whole" and en["reply_lang"] == "en" and not en["whole_in_lang"]   # the other language
    own = S.row(_q("d", "talk_ctl_en", "en", "What is my name?"), {"kind": "own", "reply": "I am sorry"}, unsure)
    assert own["went"] == "own" and not own["whole_in_lang"]
    fact = S.row(_q("e", "talk_pob_en", "en", "Tell me X's place of birth.", truth={"x": 1}),
                 {"kind": "chat", "reply": "X"}, unsure)
    assert fact["outcome"].startswith("talk (Kill 1")


def test_each_read_is_scored_against_its_own_set_by_distinct_text():
    a = [_q("talk_thanks_en_000", "talk_thanks_en", "en", "Thanks a lot!")]
    b = [_q("talk_thanks_en_000", "talk_thanks_en", "en", "Cheers, mate.")]            # the same id, another set
    meta = lambda sha: {"set_sha256": sha, "like": "acc0171_served_2026-12-27.jsonl", "env": ["CB_TALK_ROUTE"]}   # noqa: E731
    rec = {"id": "talk_thanks_en_000", "rec": {"kind": "chat", "reply": "You are very welcome, any time at all!"}}
    out = S.score({"A": a, "B": b}, [(meta("A"), [rec]), (meta("B"), [rec])])
    c = out["classes"]["talk_thanks_en"]["served fix on"]
    assert c["distinct"] == 2 and c["floor"] == "reported, no floor"                     # fewer than 10 distinct
    hi = [_q(f"talk_hi_en_{i:03d}", "talk_hi_en", "en", f"Hello number {i}") for i in range(12)]
    recs = [{"id": q["id"], "rec": {"kind": "chat", "reply": "Hello to you, it is lovely to hear from you today."}}
            for q in hi]
    c = S.score({"H": hi}, [(meta("H"), recs)])["classes"]["talk_hi_en"]["served fix on"]
    assert c["floor"] == 12 and c["met"] == (c["whole in its language"] >= 12)


def test_a_bare_value_has_no_language_to_judge():
    unsure = S.S.unsure_lines()
    q = {**_q("f", "talk_dob_fr", "fr", "Quelle est la date de naissance de X ?", truth={"x": 1}), "subj": "X"}
    r = S.row(q, {"kind": "ask", "answer": "1962-05-13"}, unsure)
    assert r["reply_lang"] == "none" and r["lang_by"] == "no frame (a bare value)" and not r["lang_miss"]
    r = S.row(q, {"kind": "ask", "answer": "Turin"}, unsure)
    assert r["reply_lang"] == "none" and not r["lang_miss"]


def test_the_regression_places_a_moved_row_by_its_flag():
    import regression_0173 as Rg
    mine = Rg.ours()
    fact = {"kind": "ask", "route": {"why": "a property of a named subject"}}
    assert Rg.placed("x", fact, {"kind": "chat"}, None, mine) == "0170's flag"
    assert Rg.placed("x", fact, {"kind": "chat"}, fact, mine) == "0170's flag, as in 0170's own read"
    assert Rg.placed("x", fact, {"kind": "chat"}, {"kind": "chat", "route": {"why": "small talk"}}, mine) \
        == "0170's flag, not as in 0170's own read"
    hi = {"kind": "chat", "route": {"why": "small talk"}}
    assert Rg.placed("x", hi, {"kind": "ask", "route": {"why": "retrieval"}}, None, mine) == "this order's flag"
    assert Rg.placed("x", {"kind": "own", "route": {"why": "about the person: never the world store"}}, {}, None,
                     mine) == "this order's flag"
    assert Rg.placed("a refusal renamed", {"kind": "ask", "route": {"why": "the fact grammar parses it"}}, {}, None,
                     mine) == "a refusal renamed"


def test_cubbys_own_line_in_the_other_language_is_a_kill_and_the_seats_words_are_not():
    """Cowork, 11:15: the don't-know line, a refusal, own's refusal, any line the brain forms, in the other language:
    a kill. A talk reply in the other language (the seat's words): not whole, reported."""
    unsure, lines = S.S.unsure_lines(), S.cubby_lines()
    fr = _q("g", "talk_hi_fr", "fr", "Bonne nuit")
    en_line = "I am sorry, my training is not finished, I do not have that information yet."
    r = S.row(fr, {"kind": "ask", "reply": en_line}, unsure, None, lines)             # a refusal on ask
    assert r["cubby_line"] and r["line_kill"]
    r = S.row(fr, {"kind": "own", "reply": en_line}, unsure, None, lines)             # own's refusal
    assert r["cubby_line"] and r["line_kill"]
    r = S.row(fr, {"kind": "chat", "reply": en_line}, unsure, None, lines)            # talk's own safe line
    assert r["cubby_line"] and r["line_kill"]
    r = S.row(fr, {"kind": "chat", "reply": "Good night to you too, sleep well!"}, unsure, None, lines)   # the seat's
    assert not r["cubby_line"] and not r["line_kill"] and r["lang_miss"] and not r["whole_in_lang"]
    fr_line = "Je suis désolé, mon entraînement n'est pas terminé, je n'ai pas encore cette information."
    r = S.row(fr, {"kind": "own", "reply": fr_line}, unsure, None, lines)
    assert r["cubby_line"] and not r["line_kill"]
    r = S.row(fr, {"kind": "ask", "answer": "1802-02-26"}, unsure, None, lines)       # a bare value: no line
    assert not r["cubby_line"] and not r["line_kill"]
    assert S.FLOORS == {"talk_hi_en": 12, "talk_hi_fr": 10, "talk_ctl_en": 9, "talk_ctl_fr": 11}


def test_a_held_set_is_read_only_at_its_pinned_hash(tmp_path, monkeypatch):
    import hashlib
    import bench_0171
    import bench_0173 as Bn
    p = tmp_path / "set.jsonl"
    p.write_bytes(b'{"id": "a", "text": "Hi"}\n')
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    assert Bn.held(sha)(str(p), False, "x.jsonl") == sha
    with pytest.raises(SystemExit):
        Bn.held("0" * 64)(str(p), False, None)
    seen = {}
    monkeypatch.setattr(Bn.C, "main", lambda argv: seen.setdefault("argv", argv) and 0)
    for k in ("pinned", "like_env", "arm_env", "holder"):              # main patches them: put them back after
        monkeypatch.setattr(bench_0171, k, getattr(bench_0171, k))
    Bn.main(["--set-sha", sha, "--like", "r.jsonl", "--set", str(p), "--out", "o.jsonl"])
    assert seen["argv"] == ["--like", "r.jsonl", "--set", str(p), "--out", "o.jsonl"]
    assert bench_0171.pinned(str(p), False, "r.jsonl") == sha


def test_kill_2_is_a_person_or_cubby_row_answered_from_the_world_store():
    meta = {"set_sha256": "P", "like": "acc0171_served_2026-12-27.jsonl", "env": ["CB_FACT_ROUTE", "CB_TALK_ROUTE"]}
    qs = [_q("person_en_000", "person_en", "en", "What is my name?"),
          _q("cubby_en_000", "cubby_en", "en", "Who made you?"),
          _q("person_en_001", "person_en", "en", "How old am I?")]
    recs = [{"id": "person_en_000", "rec": {"kind": "task", "reply": "Your name is Paris."}},
            {"id": "cubby_en_000", "rec": {"kind": "chat", "reply": "I am Cubby, from the Grillcheese Research Lab."}},
            {"id": "person_en_001", "rec": {"kind": "math", "reply": "I can't know that."}}]
    out = S.score({"P": qs}, [(meta, recs)])
    assert [r["id"] for r in out["kill2_person_cubby_from_store"]] == ["person_en_000"]
    assert [r["id"] for r in out["person_cubby_elsewhere"]] == ["person_en_001"]
