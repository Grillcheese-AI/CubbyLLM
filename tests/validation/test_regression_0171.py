"""Order 0171's regression names a talk change by its rule: a turn that dropped a draft is the guard's, any other
talk change is the seed's; every other cause is 0170's, unchanged."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
X = pytest.importorskip("regression_0171")


def test_a_talk_change_is_named_by_the_guard_or_the_seed(tmp_path):
    new = tmp_path / "new.jsonl"
    rows = [{"id": "r0", "rec": {"kind": "chat", "talk_dropped": [{"draft": "[date],", "why": "slot"}]}},
            {"id": "r1", "rec": {"kind": "chat", "talk_dropped": []}}, {"id": "r2", "rec": {"kind": "ask"}}]
    new.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    res = {"moved rows": [{"id": "r2", "cause": "a refusal renamed"}],
           "other words": [{"id": "r0", "cause": X.TALK}, {"id": "r1", "cause": X.TALK}]}
    out = X.relabel(res, str(new))
    assert [o["cause"] for o in out["other words"]] == ["the guard", "the seed"]
    assert out["moved by cause"] == {"a refusal renamed": 1}
    assert out["other words by cause"] == {"the guard": 1, "the seed": 1}
