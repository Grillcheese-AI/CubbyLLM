"""Order 0162's reported-no-line counts on made rows: the wiki world's answers, the chat route, the elision rows,
changed facts, the source's counts and the times."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import reported_0162 as R  # noqa: E402


def row(i, text, rec, before=None, net=None):
    return {"id": i, "text": text, "rec": rec, "net": net or {"calls": 1, "errors": 0}, "tries": 1, "network": None,
            "t_s": 2.0, **({"before": before} if before else {})}


def test_each_count_from_made_rows():
    qs = {"birthplace_of_000": {"truth": {"names": ["Hagerstown"]}},
          "unseen_03_000": {"truth": {"names": ["Sofia"]}, "wording": "Could you give me {S}'s place of birth?"},
          "unseen_04_000": {"truth": {"names": ["1950-01-01"]}, "text": "Quelle est la date de naissance de Anaïs B ?"},
          "unseen_04_001": {"truth": {"names": ["1950-01-01"]}, "text": "Quelle est la date de naissance de Paul B ?"},
          "f_ville_000": {"truth": {"names": ["Lyon"]}}}
    rows = [row("birthplace_of_000", "What is the birthplace of C W?", {"answer": "Cambridge City", "verified": True},
                before={"mark_s": 12.0}),
            row("unseen_03_000", "Could you give me D R's place of birth?", {"kind": "chat", "reply": "D R"}),
            row("unseen_04_000", qs["unseen_04_000"]["text"], {"answer": None, "reason": "no_plan"},
                before={"undo_s": 1.5}),
            row("unseen_04_001", qs["unseen_04_001"]["text"], {"answer": "1950-01-01", "verified": True},
                net={"calls": 2, "errors": 1}),
            row("f_ville_000", "Dans quelle ville est né X ?", {"answer": "Paris", "verified": True})]
    hist = {"What is the birthplace of C W?": {"trace": ["Cambridge City is the birthplace of C W"]},
            qs["unseen_04_001"]["text"]: {"trace": ["1950-01-01 is the date of birth of Paul B"]}}   # the store's noun
    verdict = {"birthplace_of_000": "wrong", "unseen_03_000": "refused None", "unseen_04_000": "refused no_plan",
               "unseen_04_001": "right", "f_ville_000": "changed"}
    out = R.arm(qs, rows, hist, lambda q, rec: verdict[next(i for i, x in qs.items() if x is q)])
    assert out["wiki_world_answers"] == [{"id": "birthplace_of_000", "answer": "Cambridge City", "outcome": "wrong"}]
    assert out["chat_route"] == {"rows": {"Could you give me {S}'s place of birth?": 1}, "a value in the reply": []}
    assert out["elision"] == {"rows": 1, "outcomes": {"refused no_plan": 1},
                              "the same wordings' other rows": {"right": 1}}
    assert out["changed"] == ["f_ville_000"]
    assert out["source"]["calls"] == 6 and out["source"]["errors"] == 1 and out["source"]["rows_retried"] == 0
    assert out["times"]["mark_s"] == [12.0] and out["times"]["undo"] == {"n": 1, "mean_s": 1.5, "max_s": 1.5}


def test_a_value_in_a_chat_reply_is_named():
    qs = {"unseen_02_000": {"truth": {"names": ["1950-01-01"]}, "wording": "Tell me {S}'s birthday."}}
    rows = [row("unseen_02_000", "Tell me X's birthday.", {"kind": "chat", "reply": "X was born in 1950."})]
    out = R.arm(qs, rows, {}, lambda q, rec: "refused None")
    assert out["chat_route"]["a value in the reply"] == ["unseen_02_000"]


def test_the_resumed_rows_by_arm():
    qs = {i: {} for i in ("a", "b", "c")}
    reads = {"stage": [row(i, i, {"o": o}) for i, o in (("a", "x"), ("b", "right"), ("c", "refused"))],
             "served": [row(i, i, {"o": o}) for i, o in (("a", "x"), ("b", "refused"), ("c", "refused"))]}
    out = R.resumed(qs, reads, "b", lambda q, rec: rec["o"])
    assert out["rows"] == 2 and out["stage"] == {"right": 1, "refused": 1} and out["served"] == {"refused": 2}
    assert out["differ"] == [{"id": "b", "served": "refused", "stage": "right"}]
