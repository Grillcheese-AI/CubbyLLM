"""Order 0144, step 3: every document of a shard starts with exactly one line naming its world, fixed by source; the
check finds a missing, doubled or foreign line; the cache's offsets move with the lines; a source with no world stops
the build; chunked reads give the same shard as one read."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import world_lines_0144 as W  # noqa: E402

EOS = 2
LINES = {"reality": np.array([90, 91, 92], np.uint32), "fiction": np.array([90, 93, 92], np.uint32),
         "web": np.array([90, 94, 92], np.uint32)}
DOCS = [[5, 6, 7], [8], [9, 10, 11, 12]]


def _shard(path, docs=DOCS):
    np.concatenate([np.array(d + [EOS], np.uint32) for d in docs]).tofile(path)
    return path


@pytest.mark.parametrize("chunk", [W.CHUNK, 3, 5])
def test_every_document_gets_one_line_and_the_check_passes(tmp_path, chunk):
    src, dst = _shard(tmp_path / "a.u32"), tmp_path / "b.u32"
    starts = W.insert(src, dst, LINES["fiction"], EOS, chunk=chunk)
    got = np.fromfile(dst, np.uint32)
    want = np.concatenate([np.concatenate([LINES["fiction"], np.array(d + [EOS], np.uint32)]) for d in DOCS])
    assert got.tolist() == want.tolist() and starts.tolist() == [0, 4, 6]
    rep = W.verify(dst, "fiction", EOS, LINES, chunk=chunk)
    assert rep == {"docs": 3, "right": 3, "other": 0, "ok": True}


def test_the_check_finds_a_missing_a_doubled_and_a_foreign_line(tmp_path):
    f, r = LINES["fiction"].tolist(), LINES["reality"].tolist()
    for docs in ([f + [5], [8]],                    # the second has none
                 [f + [5], f + f + [8]],            # the second has two
                 [f + [5], f + r + [8]]):           # another world's line inside
        p = tmp_path / "x.u32"
        _shard(p, docs)
        assert not W.verify(p, "fiction", EOS, LINES, chunk=4)["ok"], docs


def test_offsets_move_with_the_lines(tmp_path):
    src, dst = _shard(tmp_path / "a.u32"), tmp_path / "b.u32"
    starts = W.insert(src, dst, LINES["web"], EOS)
    old, new = np.fromfile(src, np.uint32), np.fromfile(dst, np.uint32)
    for off in range(len(old)):
        assert new[W.shift(off, starts, 3)] == old[off]


def test_a_source_with_no_world_stops_the_build():
    assert W.world_of("wiki_full") == "reality" and W.world_of("unified") == "web"
    with pytest.raises(KeyError):
        W.world_of("a_new_shard")


@pytest.mark.parametrize("chunk", [W.CHUNK, 2, 3, 5])
def test_a_world_a_document_with_a_span_cut(tmp_path, chunk):
    """0109's entity lines (Cowork, 2026-12-26 01:49): the fiction documents get the fiction line and lose their
    reality span; every kept token lands where ``move`` says; the check passes, and fails on a foreign line or on a
    reality marker left in a fiction document."""
    docs = [[5, 6, 7], [8, 70, 71, 9], [9, 10, 11, 12], [13, 70, 72, 14, 15]]
    src, dst = _shard(tmp_path / "a.u32", docs), tmp_path / "b.u32"
    worlds = [0, 1, 0, 1]
    drop = np.array([[5, 7], [15, 17]])                    # the [70, 7x] runs of documents 1 and 3
    starts = W.insert_by_doc(src, dst, worlds, LINES, EOS, drop=drop, chunk=chunk)
    got = np.fromfile(dst, np.uint32).tolist()
    want = (LINES["reality"].tolist() + [5, 6, 7, EOS] + LINES["fiction"].tolist() + [8, 9, EOS]
            + LINES["reality"].tolist() + [9, 10, 11, 12, EOS] + LINES["fiction"].tolist() + [13, 14, 15, EOS])
    assert got == want and starts.tolist() == [0, 4, 9, 14]
    old = np.fromfile(src, np.uint32)
    kept = np.array([p for p in range(len(old)) if not any(a <= p < b for a, b in drop)])
    assert np.array_equal(np.asarray(got)[W.move(kept, starts, worlds, LINES, drop)], old[kept])
    decode = lambda ids: "reality:" if 70 in ids else "-"  # noqa: E731
    assert W.verify_by_doc(dst, worlds, EOS, LINES, decode=decode, chunk=chunk)["ok"]
    assert not W.verify_by_doc(dst, [0, 0, 0, 1], EOS, LINES, chunk=chunk)["ok"]          # a line in the wrong world
    W.insert_by_doc(src, tmp_path / "c.u32", worlds, LINES, EOS, chunk=chunk)             # no cut
    r = W.verify_by_doc(tmp_path / "c.u32", worlds, EOS, LINES, decode=decode, chunk=chunk)
    assert r["banned"] == 2 and not r["ok"]
    with pytest.raises(ValueError):
        W.insert_by_doc(src, tmp_path / "d.u32", worlds[:3], LINES, EOS, chunk=chunk)
