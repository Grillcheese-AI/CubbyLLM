"""Order 0159's report beside the frozen scorer: the unseen class by wording, the changed facts, the kills by class,
the network and the times, from made rows (it decides no line)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import report_0159 as R  # noqa: E402


def row(i, cls, pid="P19", wording="w", lang="fr"):
    return {"id": i, "cls": cls, "pid": pid, "lang": lang, "wording": wording, "truth": {"names": ["Paris"]}}


def test_the_unseen_class_by_wording_and_the_rest():
    qs = [row("u0", "unseen"), row("u1", "unseen"), row("u2", "unseen", "P20", "x"), row("p0", "present", "P186")]
    lines = [{"id": "u0", "rec": {"plan": ["place of birth"]}, "net": {"calls": 2, "errors": 1}, "tries": 1, "t_s": 2.0},
             {"id": "u1", "rec": {"plan": None}, "net": {"calls": 0}, "tries": 2, "t_s": 4.0},
             {"id": "u2", "rec": {"plan": ["place of death"]}, "network": "no_answer", "t_s": 3.0},
             {"id": "p0", "rec": {}, "t_s": 1.0}]
    scored = {"u0": {"item": "right", "tenses": ["past"], "outcome": "right", "values": ["Paris"], "at": ["right"]},
              "u1": {"item": "no seed", "tenses": [], "outcome": "refused no_plan", "values": [], "at": []},
              "u2": {"item": "right", "tenses": ["past"], "outcome": "changed", "values": ["Lyon"], "at": ["changed"]},
              "p0": {"item": "right", "tenses": ["past"], "outcome": "right", "values": ["fer"], "at": ["right"]}}
    out = R.report(qs, lines, {"rows": scored, "classes": {}, "kills": [{"id": "p0", "why": "past"}]})
    assert out["unseen by wording"]["fr | w"] == {"rows": 2, "placed on its item": 1, "form matched": 1,
                                                  "tense: past": 1, "tense: not read": 1, "right": 1,
                                                  "refused no_plan": 1}
    assert out["unseen by wording"]["fr | x"]["other: changed"] == 1
    assert [c["id"] for c in out["changed facts"]] == ["u2"]
    assert out["kills by class"] == {"present": 1}
    assert out["network"] == {"calls": 2, "errors": 1, "turns_retried": 1, "network_no_answer": 1}
    assert out["times"] == {"turns": 4, "sum_s": 10.0, "median_s": 2.5, "max_s": 4.0}
