"""Order 0162's bench: each arm's flags (0160's arm with CB_FIRST_ASK on, or off for the regression), every other
stage flag unset, and an unpinned set refused unless it is a spent one (--dev)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import bench_0162 as B  # noqa: E402

ALL = ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION", "CB_EVENT_WORDINGS", "CB_FIRST_ASK")


@pytest.fixture
def flags(monkeypatch):
    for f in ALL:                                    # setenv records each, so teardown puts every flag back
        monkeypatch.setenv(f, "stale")
    return monkeypatch


def on():
    return {f: os.environ[f] for f in ALL if f in os.environ}


def test_the_served_arm_is_0160s_with_the_flag(flags):
    assert B.arm_env("served") == {"CB_EVENT_WORDINGS": "1", "CB_FIRST_ASK": "1"} == on()


def test_the_stage_arm_is_every_flag(flags):
    B.arm_env("stage")
    assert on() == {f: "1" for f in ALL}


def test_flag_off_is_the_arm_without_it(flags):
    B.arm_env("stage", flag_off=True)
    assert on() == {f: "1" for f in ALL if f != "CB_FIRST_ASK"}
    B.arm_env("served", flag_off=True)
    assert on() == {"CB_EVENT_WORDINGS": "1"}


def test_an_unpinned_set_is_refused_unless_spent(flags, tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(B, "SET_SHA_PINNED", "")
    with pytest.raises(SystemExit, match="not pinned"):
        B.main(["--arm", "served", "--set", str(s), "--out", str(tmp_path / "r.jsonl")])
    monkeypatch.setattr(B, "SET_SHA_PINNED", "0" * 64)
    with pytest.raises(SystemExit, match="not the pinned one"):
        B.main(["--arm", "served", "--set", str(s), "--out", str(tmp_path / "r.jsonl")])
