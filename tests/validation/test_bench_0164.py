"""Order 0164's bench (`validation/bench_0164.py`): with ``--worlds-agree`` each row keeps the check's note
(``worlds_agree``), as `bench_0163` keeps it; without, the record's keys are 0150's as before; the flag names the
read's rejected log, and ``--flag-off`` leaves it out."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
X = pytest.importorskip("bench_0164")


@pytest.fixture
def ran(monkeypatch):
    got = {}
    monkeypatch.setattr(X.B, "KEEP", X.B.KEEP)
    monkeypatch.setattr(X, "pinned", lambda path, dev: "sha")
    monkeypatch.setattr(X.R, "record_time_reads", lambda: None)
    monkeypatch.setattr(X.B, "check_set", lambda path: [{"id": "r"}])
    monkeypatch.setattr(X.B, "run", lambda *a, **k: got.update(keep=X.B.KEEP, meta=k.get("meta_extra"),
                                                                holder=k.get("holder")))
    for k in (X.FLAG, X.AGREE):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(X, "arm_env", lambda arm, out, off, agree: got.update(env=(arm, off, agree)))
    return got


def test_worlds_agree_keeps_the_checks_note(ran):
    before = X.B.KEEP
    X.main(["--arm", "served", "--set", "benches/worlds_0163/acceptance/set.jsonl", "--out", "o.jsonl", "--dev", "--worlds-agree"])
    assert ran["keep"] == (*before, "worlds_agree") and ran["meta"]["worlds_agree"] is True


def test_without_it_the_records_keys_are_as_before(ran):
    before = X.B.KEEP
    X.main(["--arm", "stage", "--set", "benches/worlds_0163/acceptance/set.jsonl", "--out", "o.jsonl", "--dev", "--flag-off"])
    assert ran["keep"] == before and "worlds_agree" not in ran["keep"]
    assert ran["env"] == ("stage", True, False) and ran["meta"]["flag_on"] is False


def test_the_lock_names_this_read(ran):
    X.main(["--arm", "stage", "--set", "benches/dates_0164/acceptance/set.jsonl", "--out", "o.jsonl"])
    assert ran["holder"] == "code-c: 0164 (stage, dates_0164/acceptance, CB_WIKI_DATES on)"
    X.main(["--arm", "served", "--set", "benches/worlds_0163/acceptance/set.jsonl", "--out", "o.jsonl", "--dev",
            "--flag-off", "--worlds-agree"])
    assert ran["holder"] == "code-c: 0164 (served, worlds_0163/acceptance, CB_WIKI_DATES off, agree)"
