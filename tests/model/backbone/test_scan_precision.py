"""Order 0107: the torch fallback's log-domain scan (float32) against the exact recurrence in float64. The order's line
is a relative error of 1e-3 at 4,096 tokens; measured below it (validation/logs/scan_precision_0107_2026-12-05.json),
so the fallback is unchanged and this pins that it stays below."""
import os
import sys

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "validation"))

from exp_scan_precision_0107 import LINE, errors, random_gates  # noqa: E402


def test_the_fallback_is_within_the_line_at_4096_tokens():
    torch.manual_seed(0)
    for kind in ("random_init", "random_uniform"):
        x, a = random_gates(kind, 32, 0)
        r = errors(x[:, :4096], a[:, :4096], lengths=(1024, 4096))
        assert r[4096]["rel"] < LINE / 2 and r[1024]["rel"] <= r[4096]["rel"], (kind, r)
