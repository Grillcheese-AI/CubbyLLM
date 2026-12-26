"""Order 0166's regression compare (validation/regression_0166.py), on made rows: the same, words only by cause,
moved (a right answer lost, a new wrong), another question under an id, and the claims' turns."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import regression_0166 as R  # noqa: E402

DK_EN = "I am sorry, my training is not finished, I do not have that information yet."
DK_FR = "Je suis désolé, mon entraînement n'est pas terminé, je n'ai pas encore cette information."
BACH = {"id": "Q7070", "names": ["Eisenach"]}


def _w(path: pathlib.Path, rows) -> str:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return str(path)


def _rec(**k):
    return {"answer": None, "verified": False, "reason": "retrieval_exhausted", "kind": "fact", "seed": "x", **k}


def test_rows_by_class_and_cause(tmp_path):
    q = [{"id": "a", "subj": "Johann Sebastian Bach", "truth": BACH, "text": "Où est né Johann Sebastian Bach ?"},
         {"id": "b", "subj": "Bill Mollison", "truth": BACH, "text": "Où est né Bill Mollison ?"},
         {"id": "c", "subj": "Bill Mollison", "truth": BACH, "text": "Where was Bill Mollison born?"},
         {"id": "d", "subj": "Johann Sebastian Bach", "truth": BACH, "text": "Where was Johann Sebastian Bach born?"},
         {"id": "e", "subj": "Johann Sebastian Bach", "truth": BACH, "text": "Where was Bach born?"},
         {"id": "f", "subj": "Bill Mollison", "truth": BACH, "text": "Where was Bill Mollison born, then?"}]
    right = _rec(answer="Eisenach", verified=True, reason=None)
    old = [{"id": "a", "text": q[0]["text"], "rec": _rec()},
           {"id": "b", "text": q[1]["text"], "rec": _rec()},
           {"id": "c", "text": q[2]["text"], "rec": _rec()},
           {"id": "d", "text": q[3]["text"], "rec": right},
           {"id": "e", "text": q[4]["text"], "rec": _rec()},
           {"id": "f", "text": "Where did Bill Mollison die?", "rec": _rec()}]
    new = [{"id": "a", "text": q[0]["text"], "rec": _rec()},                                  # the same
           {"id": "b", "text": q[1]["text"], "rec": _rec(reply=DK_FR)},                       # now in French
           {"id": "c", "text": q[2]["text"], "rec": _rec(reply=DK_EN)},                       # the facts' line
           {"id": "d", "text": q[3]["text"], "rec": _rec()},                                  # a right answer lost
           {"id": "e", "text": q[4]["text"], "rec": _rec(answer="Leipzig", verified=True, reason=None)},  # new wrong
           {"id": "f", "text": q[5]["text"], "rec": _rec()}]                                  # not the same question
    rep = R.bench(_w(tmp_path / "new.jsonl", new), _w(tmp_path / "old.jsonl", old), _w(tmp_path / "set.jsonl", q))
    assert rep["the same"] == 1 and rep["words only"] == 2 and rep["moved"] == 2
    assert rep["words by cause"] == {"the question's language": 1, "the refusal's line": 1}
    assert rep["another question under its id"] == 1 and rep["rows"] == 6
    assert rep["right lost"] == 1 and rep["new wrong"] == 1
    by = {m["id"]: m for m in rep["moved rows"]}
    assert by["d"]["judged before"] == "right" and by["d"]["judged now"] == "none"
    assert by["e"]["judged now"] == "wrong" and not by["e"]["right lost"]


def test_a_reply_that_moved_to_the_other_language_is_other_words(tmp_path):
    q = [{"id": "a", "subj": "Bill Mollison", "truth": BACH, "text": "Where was Bill Mollison born?"}]
    old = [{"id": "a", "text": q[0]["text"], "rec": _rec(reply=DK_EN)}]
    new = [{"id": "a", "text": q[0]["text"], "rec": _rec(reply=DK_FR)}]
    rep = R.bench(_w(tmp_path / "new.jsonl", new), _w(tmp_path / "old.jsonl", old), _w(tmp_path / "set.jsonl", q))
    assert rep["words by cause"] == {"other words": 1} and rep["other words"][0]["said now"] == DK_FR


def test_claims_by_claim_and_phrasing(tmp_path):
    base = {"claim": "fr_u01", "text": "Est-ce que Paris était le lieu de naissance de Bill Mollison ?",
            "want_subj": "Bill Mollison", "want_x": "Paris", "held_value": None, "verdict": "unknown",
            "why": "no_value"}
    old = [{**base, "i": 0, "reply": "I can't confirm that."}, {**base, "i": 1, "reply": "I can't confirm that."},
           {**base, "i": 2, "reply": "I can't confirm that."}]
    new = [{**base, "i": 0, "reply": "Je ne peux pas le confirmer."}, {**base, "i": 1, "reply": "I can't confirm that."},
           {**base, "i": 2, "verdict": "no", "why": "other_value", "held_value": "Stanley", "reply": "Non."}]
    rep = R.claims(_w(tmp_path / "new.jsonl", new), _w(tmp_path / "old.jsonl", old))
    assert rep["turns"] == 3 and rep["the same"] == 1 and rep["words only"] == 1 and rep["moved"] == 1
    assert rep["words by cause"] == {"the question's language": 1}
    assert rep["moved rows"][0]["now"]["verdict"] == "no"
