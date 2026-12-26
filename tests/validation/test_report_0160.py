"""Order 0160's report (it decides no line): every answer that is not the store's, with its row; the unseen rows the
placement placed a span on; the changed facts only on rows a truth judges."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import report_0160 as R  # noqa: E402

PLACE = {"id": "Q37776", "names": ["Besançon"]}
QS = [{"id": "a", "cls": "ctl_en", "text": "Where was Victor Hugo born?", "truth": PLACE, "lang": "en", "wording": "w"},
      {"id": "b", "cls": "unseen", "text": "What was Victor Hugo's birthplace?", "truth": PLACE, "lang": "en", "wording": "w"},
      {"id": "c", "cls": "birthday_what", "text": "What is Madiha Kotb's birthday?", "truth": None, "lang": "en", "wording": "w"}]
SCORED = {"a": {"values": ["Paris"], "outcome": "changed", "at": ["changed"]}, "b": {"values": ["Besançon"], "outcome": "right",
          "at": ["right"]}, "c": {"values": ["1953"], "outcome": "answered, not judged"}}
RECS = {"a": {"verified": True}, "b": {"verified": True, "placed": {"placed": ["Victor Hugo"]}}, "c": {"verified": True}}


def test_every_answer_that_is_not_the_stores():
    got = R.not_store(QS, RECS, SCORED)
    assert [(x["id"], x["outcome"], x["store"]) for x in got] == [("a", "changed", ["Besançon"]),
                                                                  ("c", "answered, not judged", [None])]


def test_placed_and_changed():
    assert R.placed(QS, RECS) == {"en | w": 1}
    assert [x["id"] for x in R.changed(QS, SCORED)] == ["a"]


def test_a_tense_of_none_is_written_none():
    qs = [dict(QS[1], pid="P19")]
    scored = {"b": dict(SCORED["b"], tenses=[None], item="right")}
    assert R.by_wording(qs, RECS, scored)["en | w"]["tense: None"] == 1
