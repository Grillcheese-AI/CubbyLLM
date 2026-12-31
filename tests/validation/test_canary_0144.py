"""The canary scan before the trunk's upload (``validation/pod/canary_scan_0144.py``; Cowork 2026-12-31 07:45): the
core every context's encoding shares is what is searched, and a shard holding it is counted, across a chunk's edge
too, while one without it counts zero."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"))

import canary_scan_0144 as C  # noqa: E402


def encode(s: str) -> list[int]:
    """A byte tokenizer whose first token merges with what comes before (as a BPE's leading space does)."""
    i = s.index(C.CANARY)
    return [ord(ch) for ch in s[:i]] + [1000 + (ord(s[i - 1]) if i else 0)] + [ord(ch) for ch in s[i + 1:]]


def test_the_core_is_shared_by_every_context_and_skips_the_first_token():
    seq = C.core(encode)
    assert seq[:len(C.CANARY) - 1] == [ord(ch) for ch in C.CANARY[1:]] and len(seq) >= len(C.CANARY) - 1


def test_a_shard_holding_the_core_is_counted_across_a_chunks_edge_and_one_without_counts_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "CHUNK", 64)
    seq = [7, 3, 9, 4, 4, 1]
    a = np.arange(200, 400, dtype=np.uint32)
    a[10:16], a[60:66] = seq, seq                   # the second across the edge of the first chunk (64)
    (tmp_path / "x.u32").write_bytes(a.tobytes())
    assert C.hits(str(tmp_path / "x.u32"), seq) == (200, 2)
    (tmp_path / "y.u32").write_bytes(np.arange(200, 400, dtype=np.uint32).tobytes())
    assert C.hits(str(tmp_path / "y.u32"), seq) == (200, 0)
