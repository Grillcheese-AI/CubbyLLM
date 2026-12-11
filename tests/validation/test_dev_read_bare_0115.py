"""Order 0115: the dev read's torch emitter reads the base alone (no adapter) through the same loop."""
from __future__ import annotations

import sys
import types

import pytest

pytest.importorskip("torch")


@pytest.fixture
def stubs(monkeypatch):
    loaded = []
    monkeypatch.setitem(sys.modules, "train_base", types.SimpleNamespace(load_base=lambda ckpt, dev: object()))
    monkeypatch.setitem(sys.modules, "train_talk_torch",
                        types.SimpleNamespace(load_adapter=lambda m, a, n: loaded.append((a, n))))
    tk = types.SimpleNamespace(token_to_id=lambda t: 2)
    import tokenizers
    monkeypatch.setattr(tokenizers.Tokenizer, "from_file", staticmethod(lambda p: tk))
    monkeypatch.setenv("CB_DEV_READ_GRAPHS", "0")
    sys.path.insert(0, "validation")
    from dev_read_torch import TorchStepEmitter
    return TorchStepEmitter, loaded


def test_no_adapter_reads_the_base_alone(stubs):
    E, loaded = stubs
    e = E("base.pt", "", "tok.json")
    assert loaded == [] and e.name == "torch:base"


def test_an_adapter_is_loaded_as_before(stubs):
    E, loaded = stubs
    e = E("base.pt", "adapters/s1", "tok.json")
    assert loaded == [("adapters/s1", "emitter_lora")] and e.name == "torch:s1"
