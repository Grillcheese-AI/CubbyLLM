"""Order 0109: `CB_SHARE_JSON` -- off, the draw and the held-out mix are today's bit for bit; on, each shared shard
gets its share, the rest keep their proportions, and `_mix` is the unshared shards' mix at their own weights."""
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import mix_shares as M  # noqa: E402

NAMES = ["books", "entities", "fineweb_edu", "math"]
P = np.array([0.2, 0.1, 0.6, 0.1])


def test_off_is_unchanged():
    assert M.parse("") == {} and M.apply(P, NAMES, {}) is P


def test_shares_and_the_rest_in_proportion():
    s = M.parse('{"entities": 0.03, "math": 0.05}')
    q = M.apply(P, NAMES, s)
    assert np.isclose(q.sum(), 1.0) and q[1] == 0.03 and q[3] == 0.05
    assert np.isclose(q[2] / q[0], 3.0) and np.isclose(q[0] + q[2], 0.92)


def test_mix_reads_the_shared_shards_apart():
    s = {"entities": 0.03, "math": 0.05}
    q = M.apply(P, NAMES, s)
    losses = {"books": 2.0, "entities": 9.0, "fineweb_edu": 3.0, "math": 9.0}
    today = (0.2 * 2.0 + 0.6 * 3.0) / 0.8                     # the two sources at their own weights
    assert np.isclose(M.mix(losses, NAMES, q, s), today)


def test_bad_shares_stop_the_run():
    import pytest
    with pytest.raises(SystemExit):
        M.parse('{"math": 1.0}')
    with pytest.raises(SystemExit):
        M.apply(P, NAMES, {"nowhere": 0.1})
