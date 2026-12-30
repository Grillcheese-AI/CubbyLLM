"""Order 0166's bench (`validation/bench_0166.py`):
- ``--like`` repeats an earlier read's flags exactly (every ``CB_`` variable its meta records, and no other), adds
  ``CB_REPLY_LANG`` unless ``--flag-off``, names its own rejected log, and checks the set against that read's hash;
- ``--arm`` is 0162's arm and the flag;
- every row keeps the record's ``lang``, ``dont_know``, ``entities`` and ``worlds_agree``.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("bench_0166")


@pytest.fixture(autouse=True)
def _env():
    """`like_env` sets and clears ``CB_`` variables in ``os.environ`` itself: put the whole environment back."""
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


@pytest.fixture
def earlier(tmp_path):
    s = tmp_path / "set.jsonl"
    s.write_text('{"id": "r1", "text": "Où est né Bill Mollison ?"}\n', encoding="utf-8")
    read = tmp_path / "reg0164_on_x_2026-12-26.jsonl"
    read.write_text("", encoding="utf-8")
    meta = {"row": "served", "set_sha256": hashlib.sha256(s.read_bytes()).hexdigest(),
            "flags": {"CB_FIRST_ASK": "1", "CB_PLACE_SUBJECT": "1", "CB_WIKI_DATES": "old.wiki_rejected.jsonl"}}
    read.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return s, read


def test_like_repeats_the_reads_flags_and_no_other(earlier, monkeypatch, tmp_path):
    _s, read = earlier
    monkeypatch.setenv("CB_STRAY", "1")
    monkeypatch.setenv("CB_PLACE_RELATION", "1")
    out = tmp_path / "reg0166_x.jsonl"
    env = X.like_env(str(read), str(out))
    assert env == {"CB_FIRST_ASK": "1", "CB_PLACE_SUBJECT": "1", "CB_WIKI_DATES": str(out.with_suffix(".wiki_rejected.jsonl")),
                   "CB_REPLY_LANG": "1"}
    assert {k: v for k, v in os.environ.items() if k.startswith("CB_")} == env
    off = X.like_env(str(read), str(out), flag_off=True)
    assert "CB_REPLY_LANG" not in off and "CB_REPLY_LANG" not in os.environ


def test_like_checks_the_set_against_that_reads_hash(earlier, tmp_path):
    s, read = earlier
    assert X.pinned(str(s), False, str(read)) == hashlib.sha256(s.read_bytes()).hexdigest()
    other = tmp_path / "other.jsonl"
    other.write_text("{}\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        X.pinned(str(other), True, str(read))                    # --dev does not skip it
    read.write_text('{"id": "r1", "text": "Où est né Bill Mollison ?", "rec": {}}\n'
                    '{"id": "r2", "text": "Où est né Désiré Dihau ?", "rec": {}}\n', encoding="utf-8")
    some = tmp_path / "some.jsonl"
    some.write_text('{"id": "r2", "text": "Où est né Désiré Dihau ?"}\n', encoding="utf-8")
    assert X.pinned(str(some), True, str(read)) == hashlib.sha256(some.read_bytes()).hexdigest()   # rows it read
    with pytest.raises(SystemExit):
        X.pinned(str(some), False, str(read))                    # not without --dev
    some.write_text('{"id": "r2", "text": "Où est née Désiré Dihau ?"}\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        X.pinned(str(some), True, str(read))                     # a row it did not read (its text differs)
    with pytest.raises(SystemExit):
        X.pinned(str(s), False, None)                            # the acceptance's pin is not set yet


@pytest.fixture
def ran(monkeypatch):
    got = {}
    monkeypatch.setattr(X.B, "KEEP", X.B.KEEP)
    monkeypatch.setattr(X, "pinned", lambda path, dev, like: "sha")
    monkeypatch.setattr(X.R, "record_time_reads", lambda: None)
    monkeypatch.setattr(X.B, "check_set", lambda path: [{"id": "r"}])
    monkeypatch.setattr(X.B, "run", lambda *a, **k: got.update(row=a[2], keep=X.B.KEEP, meta=k.get("meta_extra"),
                                                                holder=k.get("holder")))
    monkeypatch.setattr(X, "arm_env", lambda arm, out, off: got.update(env=(arm, off)) or {"CB_REPLY_LANG": "1"})
    return got


def test_each_row_keeps_the_language_and_the_names(ran):
    before = X.B.KEEP
    X.main(["--arm", "served", "--set", "benches/fr_0159/acceptance/set.jsonl", "--out", "o.jsonl", "--dev"])
    assert ran["keep"] == (*before, "lang", "dont_know", "entities") + (() if "worlds_agree" in before else ("worlds_agree",))
    assert ran["env"] == ("served", False) and ran["row"] == "served" and ran["meta"]["flag_on"] is True
    assert ran["holder"] == "code-c: 0166 (served, fr_0159/acceptance, CB_REPLY_LANG on)"


@pytest.mark.parametrize("off", [False, True])
def test_stage_agree_is_the_stage_arm_with_the_check_and_the_read_s_own_dates_log(off):
    env = X.arm_env("stage_agree", "logs/cnt0166_x.jsonl", off)
    assert env == {**X.P.ARMS["stage"], "CB_WORLDS_AGREE": "1",
                   "CB_WIKI_DATES": str(X.pathlib.Path("logs/cnt0166_x.wiki_rejected.jsonl")),
                   **({} if off else {"CB_REPLY_LANG": "1"})}
    assert {k: v for k, v in X.os.environ.items() if k in env} == env and ("CB_REPLY_LANG" in X.os.environ) != off
    assert X.arm_env("stage", "o.jsonl", off).keys().isdisjoint({"CB_WORLDS_AGREE", "CB_WIKI_DATES"})
    assert "CB_WORLDS_AGREE" not in X.os.environ and "CB_WIKI_DATES" not in X.os.environ


def test_like_reads_its_row_and_names_itself(ran, earlier, monkeypatch):
    s, read = earlier
    monkeypatch.setattr(X, "like_env", lambda like, out, off: {"CB_X": "1"})
    X.main(["--like", str(read), "--set", str(s), "--out", "o.jsonl", "--flag-off"])
    assert ran["row"] == "served" and ran["meta"]["like"] == read.name and ran["meta"]["flag_on"] is False
    assert ran["holder"].startswith("code-c: 0166 (like reg0164_on_x_2026-12-26, ") and ran["holder"].endswith("off)")
