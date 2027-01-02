"""Order 0181's bench: 0169's three arms without 0169's CB_DATE_PRECISION (Cowork, 2026-12-30 15:32, Q2), with this
order's CB_DATE_ASK_WORDINGS (``--flag-off`` drops it only); ``--like`` repeats a read's flags; no read before the
freeze pins the set's hash."""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("bench_0181")
FLAG, PRECISION = "CB_DATE_ASK_WORDINGS", "CB_DATE_PRECISION"


@pytest.fixture(autouse=True)
def _env():
    saved = dict(os.environ)
    os.environ[PRECISION] = "1"                          # set in the shell: never carried into a read
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_the_served_arm_is_0169s_without_its_flag_and_with_this_one(tmp_path):
    env = X.arm_env("served", str(tmp_path / "r.jsonl"))
    assert env["CB_REPLY_LANG"] == env["CB_EVENT_WORDINGS"] == env["CB_FIRST_ASK"] == env[FLAG] == "1"
    assert PRECISION not in env and PRECISION not in os.environ and "CB_WORLDS_AGREE" not in env


def test_the_stage_arm_has_the_placement_and_the_worlds_and_off_drops_this_flag_only(tmp_path):
    on = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"))
    for k in ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION", "CB_WORLDS_AGREE", "CB_WIKI_LOOSE_DATES",
              "CB_REPLY_LANG", "CB_EVENT_WORDINGS", FLAG):
        assert on[k] == "1", k
    assert on["CB_WIKI_DATES"].endswith("r.wiki_rejected.jsonl") and PRECISION not in os.environ
    off = X.arm_env("stage_agree", str(tmp_path / "r.jsonl"), flag_off=True)
    assert FLAG not in off and FLAG not in os.environ and {k: v for k, v in on.items() if k != FLAG} == off


def test_the_plain_arm_has_this_flag_alone(tmp_path):
    assert X.arm_env("plain", str(tmp_path / "r.jsonl")) == {FLAG: "1"}
    assert not [k for k in os.environ if k.startswith("CB_") and k != FLAG]
    assert X.arm_env("plain", str(tmp_path / "r.jsonl"), flag_off=True) == {}


def test_like_repeats_a_reads_flags_without_0169s_and_adds_this_one(tmp_path):
    read = tmp_path / "old.jsonl"
    meta = {"flags": {"CB_EVENT_WORDINGS": "1", PRECISION: "1", "CB_WIKI_DATES": "x.wiki_rejected.jsonl"}}
    read.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
    env = X.like_env(str(read), str(tmp_path / "new.jsonl"))
    assert env["CB_EVENT_WORDINGS"] == env[FLAG] == "1" and PRECISION not in env and PRECISION not in os.environ
    assert env["CB_WIKI_DATES"].endswith("new.wiki_rejected.jsonl")
    assert FLAG not in X.like_env(str(read), str(tmp_path / "new.jsonl"), flag_off=True)


def test_only_the_two_sealed_sets_are_read_without_dev(tmp_path, monkeypatch):
    """Cowork's hashes (the order, 16:04): the count set and the held set; any other set needs ``--dev``."""
    assert X.COUNT_SHA == "e1264662ba6cdbdbda7b41a073741fb69ec7fc9a416a38240837ff794f0b23a1"
    assert X.SET_SHA_PINNED == "37fe48be3195a9d0d4481bfdb8fa9526124da701b338e8375459ed3a80a7078c"
    s = tmp_path / "set.jsonl"
    s.write_text('{"id": "a"}\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        X.pinned(str(s), dev=False, like=None)
    got = X.pinned(str(s), dev=True, like=None)
    assert len(got) == 64
    for name in ("COUNT_SHA", "SET_SHA_PINNED"):                # either sealed hash is read without --dev
        with monkeypatch.context() as m:                          # this patch only: an undo() of all took the
            m.setattr(X, name, got)                               # conftest's card lock path too (2027-01-02)
            assert X.pinned(str(s), dev=False, like=None) == got


def test_the_card_lock_names_code_c_and_this_order():
    a = type("A", (), {"like": None, "arm": "stage_agree", "set": "x/date_ask_0181/held/set.jsonl", "flag_off": False})
    assert X.holder(a).startswith("code-c: 0181 (stage_agree") and f"{FLAG} on" in X.holder(a)
