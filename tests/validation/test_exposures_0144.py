"""Order 0144 (Cowork, 2026-12-25 23:19): each development fact's realized exposures rebuild after the run from the
trainer's seed, with no change to the trainer.

Pinned: ``windows`` gives the very starts ``Corpus.batch`` draws from a shard (both phases, several micro-batches);
``count`` is the brute-force count of the windows holding each line whole; ``staged`` moves the build's spans to
where ``world_lines_0144.insert`` puts those tokens. The first test builds the trainer's Corpus: under the card's lock.
"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (os.path.join(ROOT, "validation"), os.path.join(ROOT, "validation", "builders"),
          os.path.dirname(os.path.abspath(__file__))):
    if p not in sys.path:
        sys.path.insert(0, p)

import exposures_0144 as X  # noqa: E402
import world_lines_0144 as WL  # noqa: E402


def test_the_windows_are_the_trainers_draws(tmp_path):
    import test_base_hw_0108 as H
    tb = H._tb()
    c = tb.Corpus(str(H._corpus(tmp_path)), 16, 200, 7)
    seen, orig = [], c._window
    c._window = lambda name, i: (seen.append((name, i)), orig(name, i))[1]
    steps, accum, micro, decay = 9, 3, 4, 5
    for step in range(1, steps + 1):
        for m in range(accum):
            c.batch(step, m, micro, "decay" if step > decay else "stable")
    assert len({n for n, _ in seen}) > 1
    for name in c.names:
        got = X.windows(7, steps, accum, micro, decay, c.names, c.probs, c.train_len, 16, name)
        assert got.tolist() == [i for n, i in seen if n == name]
    other = X.windows(8, steps, accum, micro, decay, c.names, c.probs, c.train_len, 16, c.names[0])
    assert other.tolist() != [i for n, i in seen if n == c.names[0]]


def test_count_is_the_windows_holding_each_line_whole():
    rng = np.random.default_rng(0)
    cuts = np.sort(rng.choice(np.arange(1, 5000), size=600, replace=False))
    s0, s1 = cuts[:-1:2], cuts[1::2]                  # sorted, disjoint, with gaps
    starts = rng.integers(0, 5000, size=400)
    seq = 37
    want = [int(((starts <= a) & (starts + seq + 1 >= b)).sum()) for a, b in zip(s0, s1)]
    assert X.count(starts, s0, s1, seq).tolist() == want
    assert X.count(np.zeros(0, dtype=np.int64), s0, s1, seq).sum() == 0


def test_staged_spans_point_at_the_same_tokens(tmp_path):
    eos, line = 0, np.array([91, 92, 93], dtype=np.uint32)
    docs = [[5, 6, 7, 8], [9, 10], [11, 12, 13]]
    flat = np.array([t for d in docs for t in d + [eos]], dtype=np.uint32)
    src, dst = tmp_path / "a.u32", tmp_path / "b.u32"
    flat.tofile(src)
    WL.insert(str(src), str(dst), line, eos)
    new = np.fromfile(dst, dtype=np.uint32)
    spans = {"start": np.array([0, 2, 5, 8]), "end": np.array([2, 4, 7, 11]), "doc": np.array([0, 0, 1, 2])}
    s0, s1 = X.staged(spans, len(line))
    for a, b, c, d in zip(spans["start"], spans["end"], s0, s1):
        assert new[c:d].tolist() == flat[a:b].tolist()


def test_by_fact_adds_each_language():
    spans = {"fact": np.array([0, 1, 0, 0]), "lang": np.array([0, 0, 1, 0])}
    assert X.by_fact(np.array([2, 5, 3, 1]), spans, ["Q1:0", "Q2:0"]) == {"Q1:0": {"en": 3, "fr": 3},
                                                                          "Q2:0": {"en": 5, "fr": 0}}
