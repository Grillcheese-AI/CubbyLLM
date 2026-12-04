"""Order 0096 with CubeMind's own analyzer (skipped where no checkout is configured): cuts found on clips the test
writes itself (recall and precision >= 0.9 within 0.5 s; a clip with no cut is one scene), the same file twice gives
the same result byte for byte, a file that will not decode gives "could not watch". CPU only; a few seconds a clip."""
import json
import subprocess
from pathlib import Path

import pytest

from cubbyllm.bridges import eye_client
from cubbyllm.eye import record as R

pytestmark = pytest.mark.skipif(eye_client.python() is None, reason="no CubeMind checkout configured (CUBBY_CUBEMIND)")
MAKE = Path(__file__).with_name("make_clip.py")
CLIPS = [  # (seconds, cuts)
    (20, [3.0, 7.5, 12.0, 16.0]), (30, [2.0, 4.5, 9.0, 13.3, 21.7, 26.1]), (15, [5.2, 10.4]),
    (25, [1.5, 3.0, 6.8, 11.1, 14.9, 19.0, 23.5]), (12, [6.0]),
]


def _clip(tmp_path, name, secs, cuts, seed=0):
    out = tmp_path / f"{name}.mp4"
    subprocess.run([str(eye_client.python()), str(MAKE), str(out), json.dumps({"secs": secs, "cuts": cuts,
                                                                               "seed": seed})],
                   check=True, capture_output=True, timeout=120)
    return out


def _cuts(res):
    return [s["start_s"] for s in R.scenes(res["segments"])[1:]]


def test_cuts_found_within_half_a_second(tmp_path):
    hit = found = truth = 0
    for i, (secs, cuts) in enumerate(CLIPS):
        res = eye_client.run(str(_clip(tmp_path, f"c{i}", secs, cuts, seed=i)))
        assert res["ok"], res
        got = _cuts(res)
        truth, found = truth + len(cuts), found + len(got)
        hit += sum(any(abs(g - c) <= 0.5 for g in got) for c in cuts)
    assert hit / truth >= 0.9 and hit / max(found, 1) >= 0.9, (hit, found, truth)


def test_no_cut_is_one_scene(tmp_path):
    res = eye_client.run(str(_clip(tmp_path, "still", 20, [])))
    assert res["ok"] and len(R.scenes(res["segments"])) == 1


def test_the_same_file_twice_byte_for_byte(tmp_path):
    clip = _clip(tmp_path, "twice", 15, [4.0, 9.0])
    a, b = eye_client.run(str(clip)), eye_client.run(str(clip))
    assert a["ok"] and R.dumps(a) == R.dumps(b)


def test_a_file_that_will_not_decode(tmp_path):
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"\x00" * 4096)
    res = eye_client.run(str(bad))
    assert not res["ok"] and res["error"].startswith("could not watch")
