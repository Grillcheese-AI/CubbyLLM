"""Order 0109: the chat shard's text (system line and reasoning dropped, another model named: left out whole) and
the held-out rule (whole documents by hash, never in training)."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation" / "builders")]

import shard_0109 as S  # noqa: E402


def row(answer):
    return {"uuid": "u1", "messages": [{"role": "system", "content": "You are a helpful and harmless assistant."},
                                       {"role": "user", "content": "List two fruits."},
                                       {"role": "assistant", "content": answer, "reasoning_content": "Think: apples."}]}


def test_chat_text():
    assert S.chat_text(row("- apple\n- pear")) == "User: List two fruits.\nAssistant: - apple\n- pear"
    assert S.chat_text(row("As an AI developed by OpenAI, here: apple, pear")) is None
    assert S.chat_text({"messages": [{"role": "user", "content": "hi"}]}) is None


def test_the_held_out_tail_is_whole_documents(tmp_path):
    from tokenizers import Tokenizer, models, pre_tokenizers
    tk = Tokenizer(models.WordLevel({"</s>": 0, "[UNK]": 1, "a": 2}, unk_token="[UNK]"))
    tk.pre_tokenizer = pre_tokenizers.Whitespace()
    keys = [str(i) for i in range(2000)]
    docs = [(k, "a a") for k in keys]
    meta = S.write("chat", iter(docs), tmp_path, 10**9, tk, {"rows": 0, "left_out": 0, "train_docs": 0})
    n_held = sum(S.held("chat", k) for k in keys)
    assert n_held > 0 and meta["held_out_docs"] == n_held and meta["held_out_tokens"] == 3 * n_held
    assert meta["train_tokens"] == 3 * (2000 - n_held) == meta["train_docs"] * 3
    assert json.loads((tmp_path / "chat_meta.json").read_text())["shard"] == "chat"
