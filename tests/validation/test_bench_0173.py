"""Order 0173's read and count before the freeze: the fix-on read carries both flags (Cowork, 09:39), the fix-off read
neither; the scorer places every row (talk, own, ask), reads the reply's language, pairs each read with its own set
(the two sets share row ids), and counts by distinct text."""
from __future__ import annotations

import os
import pathlib
import sys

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
    a = [_q("talk_hi_en_000", "talk_hi_en", "en", "Morning!")]
    b = [_q("talk_hi_en_000", "talk_hi_en", "en", "See you!")]                         # the same id, another set
    meta = lambda sha: {"set_sha256": sha, "like": "acc0171_served_2026-12-27.jsonl", "env": ["CB_TALK_ROUTE"]}   # noqa: E731
    rec = {"id": "talk_hi_en_000", "rec": {"kind": "chat", "reply": "Good morning to you, how are you today?"}}
    out = S.score({"A": a, "B": b}, [(meta("A"), [rec]), (meta("B"), [rec])])
    c = out["classes"]["talk_hi_en"]["served fix on"]
    assert c["distinct"] == 2 and c["floor"] == "reported, no floor"                     # fewer than 10 distinct


def test_a_bare_value_has_no_language_to_judge():
    unsure = S.S.unsure_lines()
    q = {**_q("f", "talk_dob_fr", "fr", "Quelle est la date de naissance de X ?", truth={"x": 1}), "subj": "X"}
    r = S.row(q, {"kind": "ask", "answer": "1962-05-13"}, unsure)
    assert r["reply_lang"] == "none" and r["lang_by"] == "no frame (a bare value)" and not r["lang_miss"]
    r = S.row(q, {"kind": "ask", "answer": "Turin"}, unsure)
    assert r["reply_lang"] == "none" and not r["lang_miss"]
