"""Order 0169's bench: every arm carries 0166's CB_REPLY_LANG and this order's CB_DATE_PRECISION (``--flag-off`` drops
this order's flag only); ``stage_agree`` adds 0163's, 0164's and 0167's flags; ``--like`` repeats a read's flags and
adds this one; the acceptance set's hash is checked."""
from __future__ import annotations

import hashlib

import json
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("bench_0169")


@pytest.fixture(autouse=True)
def _env():
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_the_served_arm_has_the_reply_language_and_this_flag(tmp_path):
    os.environ["CB_WIKI_LOOSE_DATES"] = "1"
    env = X.arm_env("served", str(tmp_path / "r.jsonl"))
    assert env["CB_REPLY_LANG"] == "1" and env["CB_DATE_PRECISION"] == "1"
    assert "CB_WORLDS_AGREE" not in env and "CB_WIKI_LOOSE_DATES" not in os.environ


def test_the_stage_agree_arm_has_the_worlds_flags_and_off_drops_this_one_only(tmp_path):
    env = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"))
    assert env["CB_WORLDS_AGREE"] == "1" and env["CB_WIKI_LOOSE_DATES"] == "1" and env["CB_REPLY_LANG"] == "1"
    assert env["CB_WIKI_DATES"].endswith("r.wiki_rejected.jsonl") and os.environ["CB_DATE_PRECISION"] == "1"
    off = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"), flag_off=True)
    assert "CB_DATE_PRECISION" not in off and "CB_DATE_PRECISION" not in os.environ
    assert {k: v for k, v in off.items()} == {k: v for k, v in env.items() if k != "CB_DATE_PRECISION"}


def test_like_repeats_a_reads_flags_and_adds_this_one(tmp_path):
    read = tmp_path / "old.jsonl"
    read.write_text("", encoding="utf-8")
    read.with_suffix(".meta.json").write_text(json.dumps({"flags": {"CB_WORLDS_AGREE": "1", "CB_WIKI_DATES": "x"},
                                                          "set_sha256": "abc"}), encoding="utf-8")
    os.environ["CB_STRAY"] = "1"
    env = X.like_env(str(read), str(tmp_path / "new.jsonl"))
    assert env == {"CB_WORLDS_AGREE": "1", "CB_WIKI_DATES": str(tmp_path / "new.wiki_rejected.jsonl"),
                   "CB_DATE_PRECISION": "1"}
    assert "CB_STRAY" not in os.environ
    assert "CB_DATE_PRECISION" not in X.like_env(str(read), str(tmp_path / "new.jsonl"), flag_off=True)
    with pytest.raises(SystemExit):
        X.pinned(str(read), False, str(read))            # the set's hash is not the read's


def test_the_acceptance_set_needs_its_pinned_hash(tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text('{"id": "a"}\n', encoding="utf-8")
    monkeypatch.setattr(X, "SET_SHA_PINNED", None)
    with pytest.raises(SystemExit):
        X.pinned(str(s), False, None)
    assert len(X.pinned(str(s), True, None)) == 64


def test_a_set_written_with_windows_line_ends_is_the_set_pinned(tmp_path, monkeypatch):
    body = '{"id": "a"}\n{"id": "b"}\n'
    s = tmp_path / "set.jsonl"
    s.write_bytes(body.replace("\n", "\r\n").encode("utf-8"))      # what write_text wrote on Windows
    monkeypatch.setattr(X, "SET_SHA_PINNED", hashlib.sha256(body.encode("utf-8")).hexdigest())
    assert X.pinned(str(s), False, None) == hashlib.sha256(s.read_bytes()).hexdigest()   # what 0150 checks
    monkeypatch.setattr(X.B, "SET_SHA", X.pinned(str(s), False, None))
    assert [r["id"] for r in X.B.check_set(str(s))] == ["a", "b"]
    s.write_bytes(body.replace("b", "c").encode("utf-8"))
    with pytest.raises(SystemExit):
        X.pinned(str(s), False, None)                    # another row is not the set


def test_the_plain_arm_has_this_flag_alone(tmp_path):
    os.environ.update({"CB_REPLY_LANG": "1", "CB_EVENT_WORDINGS": "1"})
    assert X.arm_env("plain", str(tmp_path / "r.jsonl")) == {"CB_DATE_PRECISION": "1"}
    assert sorted(k for k in os.environ if k.startswith("CB_")) == ["CB_DATE_PRECISION"]
    assert X.arm_env("plain", str(tmp_path / "r.jsonl"), flag_off=True) == {}
    assert not [k for k in os.environ if k.startswith("CB_")]
