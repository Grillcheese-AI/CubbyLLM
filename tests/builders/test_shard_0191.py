"""Order 0191's shard writer: the held-out tail is whole documents after the training ones; a screen whose drops
differ from the screens log leaves no shard; the disk line stops the build and leaves no partial file; the
documents' formats (a reply's verdict, a day of headlines, a record's date)."""
import json
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import screens_0191_a as A  # noqa: E402
import shard_0191 as S  # noqa: E402
import shard_0191_docs as D1  # noqa: E402
import shard_0191_docs_b as D2  # noqa: E402


def tok():
    from tokenizers import Tokenizer, models, pre_tokenizers
    tk = Tokenizer(models.WordLevel({"</s>": 0, "[UNK]": 1, "a": 2, "b": 3}, unk_token="[UNK]"))
    tk.pre_tokenizer = pre_tokenizers.Whitespace()
    return tk


def fake(dropped):
    def gen(n):
        D1._n(n, "test")
        n["drops"]["1"] = set(dropped)
        for i in range(2000):
            n["rows_in"] += 1
            if i in dropped:
                n["out"]["screen 1"] += 1
                continue
            yield i, "b" if S.held("fake", i) else "a a"
    return gen


@pytest.fixture
def fake_shard(monkeypatch):
    monkeypatch.setitem(S.DOCS, "fake", fake({3, 5}))
    monkeypatch.setitem(S.SOURCE, "fake", "dolly15k")
    monkeypatch.setitem(S.CHECKS, "fake", [("hash", "1", ["1", "x", "drop_sha256"])])
    return {"screens": {"1": {"x": {"drop_sha256": A.drop_hash({3, 5})}}}}


def test_the_tail_is_whole_documents_after_the_training_ones(tmp_path, fake_shard):
    meta = S.write("fake", tmp_path, tok(), fake_shard, stop_gb=0.0)
    kept = [i for i in range(2000) if i not in (3, 5)]
    n_held = sum(S.held("fake", i) for i in kept)
    assert n_held > 0 and meta["held_out_docs"] == n_held and meta["held_out_tokens"] == 2 * n_held
    assert meta["train_docs"] == len(kept) - n_held and meta["train_tokens"] == 3 * meta["train_docs"]
    ids = np.fromfile(tmp_path / "fake.u32", dtype=np.uint32)
    assert ids[: meta["train_tokens"]].tolist() == [2, 2, 0] * meta["train_docs"]   # training docs: "a a </s>"
    assert ids[meta["train_tokens"]:].tolist() == [3, 0] * n_held                  # then the tail: "b </s>"
    assert meta["rows_in"] == 2000 and meta["rows_out"] == {"screen 1": 2} and all(c["ok"] for c in meta["checks"])
    assert json.loads((tmp_path / "fake_meta.json").read_text())["sha256"] == S.sha256(tmp_path / "fake.u32")


def test_a_screen_that_differs_from_the_log_leaves_no_shard(tmp_path, fake_shard, monkeypatch):
    monkeypatch.setitem(S.DOCS, "fake", fake({3}))
    with pytest.raises(S.Stopped, match="differ"):
        S.write("fake", tmp_path, tok(), fake_shard, stop_gb=0.0)
    assert not list(tmp_path.iterdir())


def test_the_disk_line_stops_and_leaves_no_partial_file(tmp_path, fake_shard):
    with pytest.raises(S.Stopped, match="GB free"):
        S.write("fake", tmp_path, tok(), fake_shard, stop_gb=10.0 ** 12)
    assert not list(tmp_path.iterdir())


def test_every_shard_has_its_source_and_its_checks_name_a_shard():
    assert set(S.DOCS) == set(S.SOURCE) and len(S.DOCS) == 15
    assert set(S.CHECKS) <= set(S.DOCS)


def test_a_reply_carries_the_vms_verdict():
    t = D1._replies("Do X.", [{"text": "x", "held": True}, {"text": "y", "held": False}], "Passes")
    assert t == "Do X.\nReply: x\nPasses: yes\nReply: y\nPasses: no"


def test_a_day_of_headlines_is_one_document_in_date_order():
    month = [("2001-05-02", "2001-05-02: B."), ("2001-05-01", "2001-05-01: A."), ("2001-05-02", "2001-05-02: C.")]
    assert list(D2._days(month)) == [("2001-05-01", "2001-05-01: A."), ("2001-05-02", "2001-05-02: B.\n2001-05-02: C.")]


def test_a_records_date():
    assert D2._date({"cleaned_dates": ["1914", "1918"]}) == "1914, 1918"
    assert D2._date({"earliest_date_year": 1914, "latest_date_year": 1918}) == "1914 to 1918"
    assert D2._date({"earliest_date_year": "1914", "latest_date_year": None}) == "1914"
    assert D2._date({"dates": "[]"}) == ""
