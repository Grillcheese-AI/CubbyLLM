"""Order 0144's rate slice (``validation/pod/stage_rate_0144.py``): make_base_cache's blocks taken first, the
screen's drop spans left out inside each, the held-out tail kept, the weights of the full staging, a manifest the kit
fetches by, and a trainer that reads the slice."""
from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT / "validation" / "pod"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import stage_rate_0144 as R  # noqa: E402
from make_base_cache import BLOCK, spread  # noqa: E402


def test_kept_and_the_mask_agree_on_spans_inside_across_and_outside_a_block():
    spans = np.array([[0, 5], [8, 12], [15, 40], [60, 70]], dtype=np.int64)
    assert R.kept(10, 50, spans) == [(12, 15), (40, 50)]
    assert R.kept(40, 60, spans) == [(40, 60)] and R.kept(0, 5, spans) == []
    src = np.arange(100, dtype=np.uint32)
    for lo, hi in ((0, 100), (10, 50), (13, 14), (40, 61)):
        want = np.concatenate([src[a:b] for a, b in R.kept(lo, hi, spans)] or [np.zeros(0, np.uint32)])
        assert np.array_equal(want, R.by_mask(src, lo, hi, spans))


def _setup(tmp):
    rng = np.random.default_rng(0)
    the13, c3 = tmp / "the13", tmp / "c3"
    the13.mkdir(), c3.mkdir()
    books = rng.integers(1, 40, 2 * BLOCK + 600_000, dtype=np.uint32)
    chat = rng.integers(1, 40, 5_000, dtype=np.uint32)
    books.tofile(the13 / "books.u32"), chat.tofile(c3 / "chat.u32")
    (the13 / "books.sig").write_text("spm:made\n")
    holds = {"books": 2_000, "chat": 250}
    (tmp / "hold.json").write_text(json.dumps(holds))
    (c3 / "_holdout.json").write_text(json.dumps(holds))
    tb, tc = len(books) - 2_000, len(chat) - 250
    b0 = spread(tb, 0.5)                                         # the blocks the test's frac gives books
    drop = {"passages": [["the13", "books", 10, 20, ["x"]], ["the13", "books", b0[1] - 5, b0[1] + 7, ["y"]],
                         ["the13", "books", b0[1] + 500_003, b0[1] + 500_009, ["z"]], ["c3", "chat", 100, 160, ["w"]]]}
    (tmp / "drop.json.gz").write_bytes(gzip.compress(json.dumps(drop).encode()))
    (tmp / "report.json").write_text(json.dumps({"shards": {"the13/books": {"training": tb}, "c3/chat": {"training": tc}}}))
    (tmp / "fracs.json").write_text(json.dumps({"staged_train_tokens": 1_000_000,
                                                "fracs": {"books": 0.5, "chat": 1.0, "facts": 1.0, "math": 0.0}}))
    (tmp / "tok.json").write_text("{}")
    return books, chat, tb, tc, b0, drop


def test_the_slice_is_the_blocks_without_their_spans_and_the_manifest_names_it(tmp_path):
    books, chat, tb, tc, b0, drop = _setup(tmp_path)
    out = tmp_path / "out"
    assert R.main(["--out", str(out), "--commit", "a" * 12, "--tokenizer", str(tmp_path / "tok.json"),
                   "--drop", str(tmp_path / "drop.json.gz"), "--report", str(tmp_path / "report.json"),
                   "--fracs", str(tmp_path / "fracs.json"), "--tokens", "1000000",
                   "--cache", f"the13={tmp_path / 'the13'}@{tmp_path / 'hold.json'}",
                   "--cache", f"c3={tmp_path / 'c3'}"]) == 0
    c = out / "corpus"
    gone = set(range(10, 20)) | set(range(b0[1] - 5, b0[1] + 7)) | set(range(b0[1] + 500_003, b0[1] + 500_009))
    want = [int(books[i]) for s in b0 for i in range(s, s + BLOCK) if i not in gone] + books[tb:].tolist()
    assert np.fromfile(c / "books.u32", dtype=np.uint32).tolist() == want
    chat_want = [int(chat[i]) for i in range(tc) if not 100 <= i < 160] + chat[tc:].tolist()
    assert np.fromfile(c / "chat.u32", dtype=np.uint32).tolist() == chat_want      # shorter than a block: whole
    sizes = json.loads((c / "_sizes.json").read_text())
    assert sizes == {"books": tb - 10 - 12 - 6, "chat": tc - 60}                    # the full staging's weights
    assert json.loads((c / "_holdout.json").read_text()) == {"books": 2_000, "chat": 250}
    rec = json.loads((c / "drop_0144.json").read_text())
    assert rec["absent_from_every_cache"] == ["facts"]
    assert rec["slice_tokens_left_out"] == 10 + 7 + 6 + 60      # 5 of the 12 lie before the block
    assert rec["by_source"]["the13/books"]["blocks"] == len(b0) == 2
    assert (c / "books.sig").read_text() == "spm:made\n"
    man = json.loads((out / "pod_inputs.json").read_text())
    assert man["named"] == {"corpus": "corpus", "tokenizer": "tokenizer/tok.json"} and man["commit"] == "a" * 12
    for rel, f in man["files"].items():
        data = (out / rel).read_bytes()
        assert f["bytes"] == len(data) and f["sha256"] == hashlib.sha256(data).hexdigest()
    assert "corpus/books.u32" in man["files"] and "pod_inputs.json" not in man["files"]


def test_a_size_that_is_not_the_screen_s_stops_the_slice(tmp_path):
    _setup(tmp_path)
    (tmp_path / "report.json").write_text(json.dumps({"shards": {"the13/books": {"training": 7}}}))
    try:
        R.main(["--out", str(tmp_path / "o"), "--commit", "a" * 12, "--tokenizer", str(tmp_path / "tok.json"),
                "--drop", str(tmp_path / "drop.json.gz"), "--report", str(tmp_path / "report.json"),
                "--fracs", str(tmp_path / "fracs.json"), "--cache", f"the13={tmp_path / 'the13'}@{tmp_path / 'hold.json'}"])
        raise AssertionError("no stop")
    except SystemExit as e:
        assert "in the screen" in str(e)


def test_the_trainer_reads_the_slice(tmp_path):
    import test_base_hw_0108 as H
    _setup(tmp_path)
    out = tmp_path / "out"
    R.main(["--out", str(out), "--commit", "a" * 12, "--tokenizer", str(tmp_path / "tok.json"),
            "--drop", str(tmp_path / "drop.json.gz"), "--report", str(tmp_path / "report.json"),
            "--fracs", str(tmp_path / "fracs.json"), "--tokens", "1000000",
            "--cache", f"the13={tmp_path / 'the13'}@{tmp_path / 'hold.json'}", "--cache", f"c3={tmp_path / 'c3'}"])
    r = H._run(tmp_path, out / "corpus", CB_STEPS="4")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
