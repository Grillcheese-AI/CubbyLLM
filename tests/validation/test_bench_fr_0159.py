"""Order 0159's bench: it reads with the stage's three flags only, refuses the fresh set until its hash is pinned, and
keeps on each turn's record what the time check read (`time_read`), per turn, nothing else changed."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import bench_fr_0159 as F  # noqa: E402


@pytest.fixture
def fresh(monkeypatch):
    from cubby_serve import post
    from cubbyllm.reasoning import question_forms as Q
    monkeypatch.setattr(Q, "time_check", Q.time_check)          # restored after the test, wrapped or not
    monkeypatch.setattr(post, "_board_turn", post._board_turn)
    monkeypatch.setattr(F.B, "KEEP", F.B.KEEP)


def test_the_stage_flags_only_and_the_record_kept(tmp_path, monkeypatch, fresh):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("CB_STATEMENT_TIME", "0")
    seen = {}

    def run(*_a, **_k):
        seen["on"] = {f for f in F.FLAGS if F.os.environ.get(f) == "1"}
    monkeypatch.setattr(F.B, "run", run)
    F.main(["--set", str(s), "--out", str(tmp_path / "out.jsonl"), "--dev"])
    assert seen["on"] == set(F.FLAGS) and "time_read" in F.B.KEEP


def test_the_fresh_set_is_refused_until_pinned(tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(F, "SET_SHA_PINNED", "")
    with pytest.raises(SystemExit, match="not pinned"):
        F.main(["--set", str(s), "--out", str(tmp_path / "out.jsonl")])


def test_each_turn_keeps_its_own_time_reads(monkeypatch, fresh):
    from cubby_serve import post
    from cubbyllm.reasoning import question_forms as Q

    def turn(_h, _brain, text, _req):                            # a made turn: the check run once, or never
        if "born" in text:
            Q.time_check("event", "present", None, {}, "Paris", 2026)
        return {"answer": None, "reason": "time_mismatch" if "born" in text else "no_plan"}
    monkeypatch.setattr(post, "_board_turn", turn)
    F.record_time_reads()
    F.record_time_reads()                                        # once only, however often it is called
    a = post._board_turn(None, None, "Where is X born?", {})
    b = post._board_turn(None, None, "Où X ?", {})
    assert a["time_read"] == [{"kind": "event", "tense": "present", "why": "asked in the present, the event carries no date"}]
    assert b["time_read"] == [] and b["reason"] == "no_plan"
