"""Order 0166's counts builder (`validation/builders/lang_set_0166.py`): what it leaves out, which names it keeps,
and the claims' one phrasing."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))
import lang_set_0166 as S  # noqa: E402


def _jsonl(p: pathlib.Path, rows: list) -> str:
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return str(p)


def test_every_subject_of_a_spent_set_is_left_out_its_item_and_its_label(tmp_path):
    a = _jsonl(tmp_path / "a.jsonl", [{"qid": "Q1", "subj": "Désiré Dihau"}, {"base_qid": "Q2", "subj": "x"}])
    b = _jsonl(tmp_path / "b.jsonl", [{"subj_id": "Q3", "subj": "Bill Mollison", "x_id": "Q9"},
                                      {"subject": "Elsie De Wolfe"}])
    items, labels = S.spent_of([a, b])
    assert items == {"Q1", "Q2", "Q3"}                   # a claim's value (x_id) is no subject
    assert labels == {"désiré dihau", "x", "bill mollison", "elsie de wolfe"}


def test_the_pools_keep_names_the_hosts_reader_takes_for_the_other_language(monkeypatch):
    scan = {("two_word", "en"): [("Q1", "René Descartes"), ("Q2", "John Smith"), ("Q4", "Gustave Le Bon")],
            ("particle", "fr"): [("Q3", "Jean de La Fontaine"), ("Q5", "Alan Turing")]}
    monkeypatch.setattr(S.R, "scan", lambda src, frame: scan)
    got = S.pools("unused", items={"Q5"}, labels={"gustave le bon"})
    assert got["en"] == [("Q1", "René Descartes"), ("Q3", "Jean de La Fontaine")]   # read fr: the English questions'
    assert got["fr"] == [("Q2", "John Smith")]                                   # read en; Q5 and Q4 are spent


def test_shared_names_are_the_labels_two_people_of_the_pool_share():
    assert S.shared([("Q1", "José García"), ("Q2", "José García"), ("Q3", "René Descartes")]) == \
        {"José García": ["Q1", "Q2"]}


def test_a_claim_keeps_one_of_its_three_phrasings_by_the_salt():
    c = {"id": "claim_en_000", "kind": "unknown", "lang": "en", "rel": "father", "subj": "René Descartes",
         "subj_id": "Q1", "x": "Joachim Descartes", "x_id": "Q2", "time": "past"}
    one = S._claim(c, "salt-a")
    assert one["phrasings"][0] in S.C.frames(c) and len(one["phrasings"]) == 1
    assert S._claim(c, "salt-a") == one                  # the same salt, the same phrasing
    picks = {S._claim({**c, "id": f"claim_en_{k:03d}"}, "salt-a")["phrasing"] for k in range(12)}
    assert picks == {"neutral", "tag", "leading"}


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_disagreements_are_0163s_rows_in_the_strata_s_language(monkeypatch, lang):
    replay = [{"pid": "P19", "subject": "Beatriz De La Cueva", "qid": "Q1", "decided": "worlds_disagree"},
              {"pid": "P19", "subject": "Elsie De Wolfe", "qid": "Q2", "decided": "worlds_disagree"},
              {"pid": "P19", "subject": "Le Loi", "qid": "Q3", "decided": "certified"},
              {"pid": "P106", "subject": "Gustave Le Bon", "qid": "Q4", "decided": "worlds_disagree"}]
    seen = {}

    def draw(st, rows, cls, n, salt, spent, used, words, truth):
        seen.update(rows=[r["subject"] for r in rows], words={w[1] for w in words("P19")}, truth=truth)
        return [{"subj": r["subject"]} for r in rows]

    monkeypatch.setattr(S.W, "draw", draw)
    rows, got = S.disagreements(None, replay, lang, "s", items=set(), labels=set(), used=set())
    assert seen["rows"] == (["Beatriz De La Cueva"] if lang == "en" else ["Elsie De Wolfe"])
    assert seen["words"] == {lang} and seen["truth"] is True
    assert all(r["kind"] == "disagree" and r["stratum"] == f"disagree_{lang}" for r in got)
