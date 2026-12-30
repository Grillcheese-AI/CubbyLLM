"""Order 0168's probe (`validation/probe_0168.py`): its configurations are 0162's arms and their one-flag steps, the
flags are set clean, and the comparer lists what each flag turns, on made rows."""
from __future__ import annotations

import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("probe_0168")

TRUTH = {"date": "1912-06-23", "said": "23 June 1912"}


def q(i, cls="fr_dob_etait"):
    return {"id": f"{cls}_{i:03d}", "cls": cls, "pid": "P569", "lang": "fr", "subj": f"P{i}", "truth": TRUTH,
            "wiki": [], "wiki_kind": None}


def rec(answer=None, reason=None):
    return {"answer": answer, "verified": bool(answer), "reason": reason, "reply": answer or "Je ne sais pas.",
            "branches": []}


def test_the_arms_are_0162s_and_each_step_adds_one_flag():
    P = pytest.importorskip("bench_0162")
    assert X.CONFIGS["served"] == P.ARMS["served"] and X.CONFIGS["stage"] == P.ARMS["stage"]
    assert X.CONFIGS["plain"] == {}
    for name, (w, b) in X.TURNS.items():
        assert set(X.CONFIGS[b]) < set(X.CONFIGS[w]), name
    for one in ("served_time", "served_subject", "served_relation"):
        assert len(set(X.CONFIGS[one]) - set(X.CONFIGS["served"])) == 1


def test_a_configuration_unsets_every_other_flag(monkeypatch):
    for k in ("CB_WIKI_DATES", "CB_WORLDS_AGREE", "CB_STATEMENT_TIME", "CB_FIRST_ASK"):
        monkeypatch.setenv(k, "1")
    assert X.set_config("plain") == {}
    assert not any(os.environ.get(k) for k in X.UNSET)
    X.set_config("plain_place")
    assert {k for k in X.UNSET if os.environ.get(k)} == {"CB_PLACE_SUBJECT", "CB_PLACE_RELATION"}
    for k in X.UNSET:
        monkeypatch.delenv(k, raising=False)


def test_the_comparer_lists_what_a_flag_turns():
    qs = [q(0), q(1), q(2), q(3)]
    plain = {qs[0]["id"]: {"rec": rec(reason="plan_does_not_cover_question")},
             qs[1]["id"]: {"rec": rec("23 June 1912")},
             qs[2]["id"]: {"rec": rec(reason="no_plan")},
             qs[3]["id"]: {"rec": rec(reason="no_plan")}}
    place = {qs[0]["id"]: {"rec": rec("23 June 1912")},
             qs[1]["id"]: {"rec": rec(reason="no_plan")},
             qs[2]["id"]: {"rec": rec("1 May 1900")},
             qs[3]["id"]: {"rec": rec(reason="no_plan")}}
    out = X.compare(qs, {"plain": plain, "plain_place": place})
    f = out["flags"]["CB_PLACE_SUBJECT + CB_PLACE_RELATION on the plain preset"]
    assert [r["id"] for r in f["refused to right"]] == [qs[0]["id"]]
    assert [r["id"] for r in f["right to refused"]] == [qs[1]["id"]]
    assert [r["id"] for r in f["to wrong"]] == [qs[2]["id"]] and f["to wrong (n)"] == 1
    assert out["kills"]["plain"] == [] and [k["why"] for k in out["kills"]["plain_place"]] == ["a wrong answer certified"]
    assert out["configs"]["plain"]["by wording"]["fr_dob_etait"] == {
        "refused: plan_does_not_cover_question": 1, "right": 1, "refused: no_plan": 2}
    assert len(out["flags"]) == 1 and out["repeat"] == {}


def test_the_probe_reads_only_0165s_set(tmp_path):
    other = tmp_path / "set.jsonl"
    other.write_text("{}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="not the pinned one"):
        X.main(["read", "--config", "plain", "--set", str(other), "--out", str(tmp_path / "o.jsonl")])
