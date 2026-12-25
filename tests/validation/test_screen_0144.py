"""Order 0144's screen of the corpus (``validation/screen_0144.py``): the passages tile a shard, a planted run or
sentence is found in its own passage, and the tally counts an item once and lists each passage once."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "validation")]
import screen_0144 as S  # noqa: E402
from exp_0100_contam import window_hashes  # noqa: E402
from screen_0144_report import kinds, tally  # noqa: E402


def _shard(tmp_path, n=5000, seed=0) -> tuple[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    ids = rng.integers(1000, 30000, size=n).astype(np.uint32)
    for p in rng.choice(np.arange(5, n - 5), size=60, replace=False):
        if rng.random() < 0.5:
            ids[p] = S.EOS
        else:
            ids[p:p + 2] = S.NL
    path = tmp_path / "s.u32"
    ids.tofile(path)
    return str(path), ids


def test_the_passages_tile_the_training_region_with_no_gap_and_no_overlap(tmp_path):
    path, ids = _shard(tmp_path)
    arr = np.memmap(path, dtype=np.uint32, mode="r")
    n = 4700                                                              # the held-out tail left out
    got = []
    for a in range(0, n, 300):
        ps, cut = S.passages(arr, a, min(a + 300, n), n)
        assert cut == 0
        got += ps
    assert got[0][0] == 0 and got[-1][1] == n
    assert all(e == s2 for (_, e), (s2, _) in zip(got, got[1:]))         # each ends where the next starts
    for s, _ in got[1:]:
        assert ids[s - 1] == S.EOS or (ids[s - 1] == S.NL and ids[s - 2] == S.NL)


def test_a_passage_longer_than_the_cap_is_cut_and_said(tmp_path, monkeypatch):
    path = tmp_path / "long.u32"
    np.arange(1000, 3000, dtype=np.uint32).tofile(path)                  # no boundary at all
    monkeypatch.setattr(S, "CAP", 100)
    arr = np.memmap(path, dtype=np.uint32, mode="r")
    assert S.passages(arr, 0, 500, 2000) == ([(0, 600)], 1)
    assert S.passages(arr, 500, 1000, 2000) == ([], 0)                   # no passage starts there


def test_a_planted_run_and_a_planted_sentence_are_found_in_their_own_passage(tmp_path):
    path, ids = _shard(tmp_path, seed=1)
    run = np.arange(40000, 40013, dtype=np.uint32)
    ids[2000:2013] = run
    ids.tofile(path)
    keys = np.unique(window_hashes(run.astype(np.int64)))
    words = {40500: "\nThe cat was seen by the dog.\n"}                    # its own line, as in a text
    ids[3000] = 40500
    ids.tofile(path)
    decode = lambda batch: [" ".join(words.get(t, f"w{t}") for t in b) for b in batch]  # noqa: E731
    S._init(None, frozenset({"the cat was seen by the dog."}), keys, decode=decode)
    (_, _, _), hits, scanned, cut = S.scan_block(("c", path, 0, 4700, 4700))
    assert scanned == 4700 and cut == 0
    assert len(hits) == 2
    (s1, e1, h1, f1), (s2, e2, h2, f2) = hits
    assert s1 <= 2000 < e1 and h1 == [int(keys[0])] and f1 == []
    assert s2 <= 3000 < e2 and h2 == [] and f2 == ["the cat was seen by the dog."]


def test_the_tally_counts_an_item_once_and_lists_each_passage_once():
    items = [("gsm8k", "t1"), ("gsm8k", "t2"), ("blimp", "b1")]
    lines = [{"job": ["the13", "unified", 0], "hits": [[10, 50, [0], [1]], [60, 90, [], [0]]]},
             {"job": ["c3", "chat", 0], "hits": [[0, 5, [2], []]]}]
    found, by_source, drop = tally(lines, items)
    assert found["gsm8k"]["sentence"] == {"t1"} and found["gsm8k"]["run13"] == {"t1", "t2"}
    assert by_source["the13/unified"]["gsm8k"] == [2, 70] and by_source["c3/chat"]["blimp"] == [1, 5]
    assert drop == [["c3", "chat", 0, 5, ["blimp"]], ["the13", "unified", 10, 50, ["gsm8k"]],
                    ["the13", "unified", 60, 90, ["gsm8k"]]]
    k = kinds(lines, items)                                         # by a sentence: the first and the last passage
    assert k["passages"] == {"sentence": 2, "run13_only": 1}
    assert {n: (v["sentence"], v["run13_only"]) for n, v in k["sets"].items()} == {"blimp": (1, 0), "gsm8k": (1, 1)}
    assert k["sets"]["gsm8k"]["top10"] == [["t1", 2], ["t2", 1]] and k["sets"]["gsm8k"]["top10_share"] == 1.0
    assert k["by_source"] == {"c3/chat": {"passages": 1, "tokens": 5}, "the13/unified": {"passages": 2, "tokens": 70}}


def test_a_shard_without_a_held_out_tail_is_refused(tmp_path):
    (tmp_path / "x.u32").write_bytes(b"\0" * 400)
    try:
        S.jobs({"c": (tmp_path, {})}, 50)
    except SystemExit as e:
        assert "no held-out tail" in str(e)
    else:
        raise AssertionError("a shard without its tail must be refused")
    assert S.jobs({"c": (tmp_path, {"x": 20})}, 50)[-1] == ("c", str(tmp_path / "x.u32"), 50, 80, 80)


def test_an_items_windows_are_found_by_their_exact_hash_not_a_neighbours():
    H = np.array([5, 2**62, 2**62 + 1, 2**63 + 7, 2**63 + 8], np.uint64)
    I = np.array([0, 1, 2, 3, 4], np.int32)
    assert S.items_of([2**62], H, I) == {1} and S.items_of([2**62 + 1, 2**63 + 8], H, I) == {2, 4}
    assert S.items_of([6], H, I) == set() and S.items_of([], H, I) == set()
