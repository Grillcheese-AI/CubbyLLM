"""Order 0092's addendum read, its card-free parts: the batch's step time and the same rows read from grilly2's
streamer (a fake trunk), the chat summary's gate numbers, the held conversations' draw (seeded, three turns, a hello
first)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0092_addendum as A  # noqa: E402
import exp_0092_profile as P  # noqa: E402


class Trunk:
    eos = 0

    def generate(self, role, rows, n, temperature=0.0, seed=None, streamer=None, **k):
        if streamer is not None:
            streamer.put(rows)
            for _ in range(6):
                streamer.put([1])
        return [[3, 4, 0, 0] for _ in rows]


def test_batch_steps_and_same_rows_read_the_streamer():
    got = P.batch_steps(Trunk(), [5, 6], n_new=8, reps=2)
    assert got["batch 1"]["steps"] == [6, 6] and got["batch 4 over batch 1"] is not None
    assert set(got["four samples of the median length (s)"]) == {"one batch", "four decodes"}
    same = P.same_rows(Trunk(), [5, 6])
    assert same["greedy: each batch row = the row alone"] and same["sampled: the same seed, the same four rows"]


def test_chat_summary_gates_on_the_talk_turns():
    rows = [{"cortex": "talk", "s": s, "times": {"decode:talk": {"s": 0.5, "steps": 25, "rows": 4, "n": 1},
                                                 "first token:talk": {"s": 0.1}}} for s in (1.0, 1.2, 2.0)]
    rows.append({"cortex": "reasoning", "s": 4.0, "times": None})
    got = A.chat_summary(rows)
    assert got["talk"] == 3 and got["to the loop"] == 1 and got["talk_median_s"] == 1.2
    assert got["decode_ms_per_step"] == 20.0 and got["rows_per_decode"] == 4.0


def test_the_held_conversations_are_seeded_three_turns():
    from cubbyllm.local_paths import data_dir
    if not (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl").exists():
        pytest.skip("the held pool is not on this machine")
    a, b = A.conversations(3, 7), A.conversations(3, 7)
    assert a == b and all(len(c) == 3 for c in a)
