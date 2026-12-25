"""Order 0144's staging (``stage_drop_0144``): the screen's drop list leaves each shard, and order 0146's item 3
targets move with it. The claims:
- The staged shard and its sidecars are the source without the listed spans, and nothing else.
- A changed token is caught.
- A kept mention's tokens are the same tokens at its staged position.
- A mention in a dropped span is left out, and an item seen only there is no longer seen.
- A span in the held-out tail stops the stage."""
import gzip
import json
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT / "validation", ROOT / "validation" / "pod"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import stage_drop_0144 as S  # noqa: E402
from read_0146 import FILES as READ_FILES  # noqa: E402

FILES = READ_FILES + (("lab", "u64", "uint64"),)   # the builder writes lab too


def _spans(rng, n, k):
    return np.sort(rng.choice(np.arange(1, n), size=2 * k, replace=False)).reshape(-1, 2).astype(np.int64)


def test_the_staged_file_is_the_source_without_its_spans_and_a_changed_token_is_caught(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "CHUNK", 7)                              # many chunks a range
    rng = np.random.default_rng(0)
    n, sp = 500, _spans(rng, 500, 9)
    gone = np.concatenate([np.arange(s, e) for s, e in sp])
    for dt, w in ((np.uint32, 1), (np.int16, 3)):
        a = rng.integers(0, 30000, size=(n, w)).astype(dt)
        a.tofile(tmp_path / "src")
        assert S.copy_without(tmp_path / "src", tmp_path / "dst", sp, n, dt, w) == n - len(gone)
        got = np.fromfile(tmp_path / "dst", dtype=dt).reshape(-1, w)
        assert np.array_equal(got, np.delete(a, gone, axis=0))
        assert S.same_without(tmp_path / "src", tmp_path / "dst", sp, n, dt, w)
        got[len(got) // 2, 0] += 1
        got.tofile(tmp_path / "dst")
        assert not S.same_without(tmp_path / "src", tmp_path / "dst", sp, n, dt, w)


def test_shift_and_touches_match_a_brute_force():
    rng = np.random.default_rng(1)
    n, sp = 400, _spans(rng, 400, 12)
    dropped = np.zeros(n, bool)
    for s, e in sp:
        dropped[s:e] = True
    pos, ln = rng.integers(0, n - 6, 300), rng.integers(1, 5, 300)
    want_t = np.array([dropped[p:p + q + 1].any() for p, q in zip(pos, ln)])
    assert np.array_equal(S.touches(pos, ln, sp), want_t)
    kept = pos[~want_t]
    assert np.array_equal(S.shift(kept, sp), np.array([(~dropped[:p]).sum() for p in kept]))


def _caches(tmp_path, rng):
    """the13 with one shard and both sidecars; c3 with entities; their tails; a screen report; a drop list."""
    a_n, a_hold, e_n, e_hold = 300, 40, 600, 80
    the13, c3 = tmp_path / "the13", tmp_path / "c3"
    the13.mkdir(), c3.mkdir()
    rng.integers(0, 1000, a_n).astype(np.uint32).tofile(the13 / "a.u32")
    rng.integers(0, 9, (a_n, 3)).astype(np.int16).tofile(the13 / "a.pos.i16")
    rng.integers(0, 2, a_n).astype(np.uint8).tofile(the13 / "a.role.u8")
    (the13 / "a.sig").write_text("spm:x\n", encoding="utf-8")
    ent = rng.integers(0, 1000, e_n).astype(np.uint32)
    ent.tofile(c3 / "entities.u32")
    (tmp_path / "hold13.json").write_text(json.dumps({"a": a_hold}), encoding="utf-8")
    (c3 / "_holdout.json").write_text(json.dumps({"entities": e_hold}), encoding="utf-8")
    report = {"shards": {"the13/a": {"training": a_n - a_hold}, "c3/entities": {"training": e_n - e_hold}}}
    (tmp_path / "report.json").write_text(json.dumps(report), encoding="utf-8")
    drop = {"passages": [["the13", "a", 10, 30, ["math"]], ["c3", "entities", 100, 150, ["math"]],
                         ["c3", "entities", 300, 310, ["mintaka"]]]}
    with gzip.open(tmp_path / "drop.json.gz", "wt", encoding="utf-8") as f:
        f.write(json.dumps(drop))
    return the13, c3, ent, e_n - e_hold


def _targets(tmp_path, train_end):
    """Item 3's rows: train mentions before and inside a span, dev and held-out ones in the tail."""
    rows = [(5, 0, 0, 2, 0), (120, 1, 1, 2, 0), (148, 2, 0, 3, 0), (200, 2, 0, 2, 0), (305, 3, 1, 1, 0),
            (train_end + 3, 0, 0, 2, 1), (train_end + 20, 2, 1, 2, 2), (train_end + 40, 3, 0, 1, 2)]
    t = tmp_path / "item3"
    t.mkdir()
    cols = {"pos": [r[0] for r in rows], "item": [r[1] for r in rows], "kind": [r[2] for r in rows],
            "len": [r[3] for r in rows], "split": [r[4] for r in rows], "lab": list(range(len(rows))),
            "shared": [0] * len(rows)}
    for k, ext, dt in FILES:
        np.asarray(cols[k], dtype=dt).tofile(t / f"entities.qfhrr.{k}.{ext}")
    np.arange(4, dtype=np.uint32).tofile(t / "pool.qid.u32")
    np.zeros((4, 80), np.uint8).tofile(t / "pool.codes.u8")
    np.array([1, 1, 1, 1], np.uint8).tofile(t / "pool.seen.u8")
    (t / "meta.json").write_text(json.dumps({"line_mentions": {"dev/en": 1}}), encoding="utf-8")
    return t, rows


def test_a_whole_stage_drops_the_listed_spans_and_moves_item_3_with_them(tmp_path):
    rng = np.random.default_rng(2)
    the13, c3, ent, train_end = _caches(tmp_path, rng)
    t, rows = _targets(tmp_path, train_end)
    out, staged_t = tmp_path / "out", tmp_path / "item3_staged"
    assert S.main([str(tmp_path / "drop.json.gz"), str(tmp_path / "report.json"), str(out),
                   "--cache", f"the13={the13}@{tmp_path / 'hold13.json'}", "--cache", f"c3={c3}",
                   "--targets", str(t), str(staged_t)]) == 0
    assert json.loads((out / "_sizes.json").read_text()) == {"a": 240, "entities": 460}
    assert json.loads((out / "_holdout.json").read_text()) == {"a": 40, "entities": 80}
    assert len(np.fromfile(out / "a.pos.i16", np.int16)) == 280 * 3 and (out / "a.sig").exists()
    rec = json.loads((out / "drop_0144.json").read_text())
    assert rec["passages"] == 3 and rec["tokens"] == 80 and rec["by_source"]["c3/entities"]["tokens"] == 60
    new = np.fromfile(out / "entities.u32", np.uint32)
    got = {k: np.fromfile(staged_t / f"entities.qfhrr.{k}.{ext}", dtype=dt) for k, ext, dt in FILES}
    kept = [r for r in rows if r[0] not in (120, 148, 305)]          # inside a span, or reaching into one
    assert got["lab"].tolist() == [rows.index(r) for r in kept]
    for (p, _i, _k, ln, _s), q in zip(kept, got["pos"].tolist()):   # the same tokens at the staged place
        assert np.array_equal(new[q:q + ln + 1], ent[p:p + ln + 1])
    assert got["pos"][-3:].tolist() == [r[0] - 60 for r in rows[-3:]]
    assert np.fromfile(staged_t / "pool.seen.u8", np.uint8).tolist() == [1, 0, 1, 0]   # 1 and 3: only dropped
    meta = json.loads((staged_t / "meta.json").read_text())
    assert meta["staged_0144"]["items_no_longer_seen"] == 2 and meta["staged_0144"]["tail_shift"] == -60
    assert meta["line_mentions"] == {"dev/en": 1, "dev/fr": 0, "held/en": 0, "held/fr": 1}


def test_a_span_in_the_held_out_tail_stops_the_stage(tmp_path):
    rng = np.random.default_rng(3)
    the13, c3, _ent, train_end = _caches(tmp_path, rng)
    with gzip.open(tmp_path / "drop.json.gz", "wt", encoding="utf-8") as f:
        f.write(json.dumps({"passages": [["c3", "entities", train_end - 5, train_end + 5, ["nq"]]]}))
    with pytest.raises(SystemExit, match="held-out tail"):
        S.main([str(tmp_path / "drop.json.gz"), str(tmp_path / "report.json"), str(tmp_path / "out"),
                "--cache", f"the13={the13}@{tmp_path / 'hold13.json'}", "--cache", f"c3={c3}"])
