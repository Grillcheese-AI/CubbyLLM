"""Order 0144, item 5's read (Cowork, 2026-12-26 01:37): exact and the value's log-probability as `read_0144_facts`
counts them, from any forward; a fact is answered under a line when all its frames are; the leak share, the leak
among the facts the control answers, and the log-probability difference, against hand counts."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import read_world_leak_0144 as R  # noqa: E402


def test_exact_and_logp_from_a_forward():
    V = 5

    def fwd(x):                                    # predicts token (t + 1) % V after t, sure of it
        z = np.full(x.shape + (V,), -10.0)
        for b in range(x.shape[0]):
            for t in range(x.shape[1]):
                z[b, t, (x[b, t] + 1) % V] = 10.0
        return z
    rows = [([1, 2, 3, 4], 2), ([1, 2, 4], 2), ([0, 1], 1)]
    got = R.score_np(fwd, rows, batch=2)
    assert [g[0] for g in got] == [True, False, True]
    assert got[0][1] > -1e-6 and got[1][1] < -10                     # the right value near 0, a wrong one far below


def _q(fact, kind="spouse", lang="en"):
    return {"fact": fact, "kind": kind, "lang": lang}


def test_the_three_scores_by_hand():
    qs = [_q("a"), _q("a"), _q("b"), _q("b"), _q("c", "residence", "fr")]
    got = {"reality": [(True, -1.0), (True, -2.0), (True, -1.0), (False, -9.0), (False, -5.0)],
           "fiction": [(True, -0.5), (True, -0.5), (True, -0.5), (True, -0.5), (False, -4.0)]}
    s = R.summarize(qs, got)["all"]
    assert s["facts"] == 3 and s["questions"] == 5
    assert s["leak_share"] == round(1 / 3, 4)                         # only a: all its frames under reality
    assert s["control_answered"] == 2 and s["leak_among_control_answered"] == 0.5
    assert s["lp_diff_mean"] == round(np.mean([-0.5, -1.5, -0.5, -8.5, -1.0]), 4)
    assert s["lp_reality_below_fiction"] == 1.0
    by = R.summarize(qs, got)
    assert by["kind/residence"]["facts"] == 1 and by["lang/fr"]["leak_share"] == 0.0


def test_run_as_a_file_it_finds_cubbyllm_and_its_neighbours():
    """The 450M read failed at `from cubbyllm.ops import ...` when run as a file (2026-12-26 05:44)."""
    import subprocess
    root = pathlib.Path(__file__).resolve().parents[2]
    code = ("import runpy, sys; runpy.run_path(sys.argv[1], run_name='x'); import cubbyllm, read_0144_facts; "
            "print('ok')")
    r = subprocess.run([sys.executable, "-I", "-c", code, str(root / "validation" / "read_world_leak_0144.py")],
                       cwd=str(root.parent), capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr[-400:]
