"""Order 0161's ruling 8: the g7e tried every 15 minutes through the night. Each of the four ends with a faked ``up``
(a box starts, the end time, PAUSE-AWS, any answer but capacity), and no ``up`` while ``sweep --dry`` isn't 0."""
from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"))

import retry_0161 as R  # noqa: E402

ZONES = ["us-east-1b", "us-east-1c", "us-east-1d"]
CLEAR = "sweep: 0 tagged box(es); 0 thing(s) to end"
NO_ROOM = (3, "up: EC2 refused, nothing is started: aws ec2 run-instances failed: aws: [ERROR]: An error occurred "
              "(InsufficientInstanceCapacity) when calling the RunInstances operation: We currently do not have "
              "sufficient g7e.2xlarge capacity in the Availability Zone you requested.")
STARTED = (0, "sweep: 0 tagged box(es); 0 thing(s)\nup: i-0123456789abcdef0 (g7e.2xlarge, us-east-1c), block rate, "
              "--until rate, commit bed4b2c1f664; ceiling $10 = 2.97 h, so its hard stop is by 2026-12-31 11:00:00 UTC")
LIMIT = (3, "up: EC2 refused, nothing is started: aws ec2 run-instances failed: An error occurred (VcpuLimitExceeded)")


class Night:
    """A clock, the launcher's answers in order, and what was asked of it."""

    def __init__(self, answers, sweeps=None, pause_after=None, end_min=600):
        self.t, self.answers, self.sweeps, self.asked, self.lines = 0.0, list(answers), sweeps, [], []
        self.pause_after, self.end_at = pause_after, end_min * 60

    def up(self, z):
        self.asked.append(z)
        return self.answers.pop(0) if self.answers else NO_ROOM

    def sweep_dry(self):
        return self.sweeps.pop(0) if self.sweeps else CLEAR

    def paused(self):
        return self.pause_after is not None and len(self.asked) >= self.pause_after

    def sleep(self, s):
        self.t += s

    def run(self):
        return R.loop(ZONES, self.sweep_dry, self.up, self.paused, lambda: self.t, self.sleep, self.end_at,
                      15 * 60, 60, self.lines.append)


def test_a_box_that_starts_ends_it_at_once_and_no_other_zone_is_tried():
    n = Night([NO_ROOM] * 4 + [STARTED])
    assert n.run()[0] == "started" and n.asked == ZONES + ZONES[:2]
    assert n.t == 15 * 60 + 60                                          # round 2 began 15 minutes after round 1
    assert len(n.lines) == 5 and "started" in n.lines[-1]


def test_the_end_time_ends_it_even_inside_a_round():
    n = Night([], end_min=35)                                           # rounds at 0, 15 and 30; the end at 35
    assert n.run()[0] == "end time" and n.asked == ZONES * 3 and n.t == 35 * 60   # it slept to the end, no further
    inside = Night([], end_min=31)                                      # the end at 31: round 3's second zone isn't tried
    assert inside.run()[0] == "end time" and inside.asked == ZONES * 2 + ZONES[:1]


def test_pause_aws_ends_it_before_the_next_try():
    n = Night([], pause_after=3)
    assert n.run()[0] == "paused" and n.asked == ZONES


def test_any_answer_but_capacity_ends_it_as_it_came_and_is_not_retried():
    n = Night([NO_ROOM, LIMIT])
    how, words = n.run()
    assert how == "answer" and "VcpuLimitExceeded" in words and n.asked == ZONES[:2]
    ours = Night([(2, "up: refused, nothing is started:\n  - a tagged box is up: i-0abc (g7e.2xlarge, running)")])
    assert ours.run()[0] == "answer" and ours.asked == ZONES[:1]


def test_no_up_while_sweep_dry_finds_anything_tagged():
    n = Night([], sweeps=["sweep: 1 tagged box(es); 0 thing(s): i-0abc running"])
    how, words = n.run()
    assert how == "tagged" and n.asked == [] and "1 tagged" in words
    later = Night([NO_ROOM], sweeps=[CLEAR, "sweep: 1 tagged box(es); 1 thing(s)"])   # checked before every try
    assert later.run()[0] == "tagged" and later.asked == ZONES[:1]


def test_only_ec2_s_capacity_refusal_is_retried():
    assert R.verdict(*NO_ROOM) == "capacity" and R.verdict(*STARTED) == "started" and R.verdict(*LIMIT) == "other"
    assert R.verdict(3, "watch: 200 minutes passed and a box is still up") == "other"   # a watch's 3 is no refusal
    assert R.verdict(0, "up (dry): would start one g7e.2xlarge") == "other"
    three = R.datetime.datetime(2026, 12, 31, 3, 0).timestamp()
    assert R._end_at("08:00", three) == R.datetime.datetime(2026, 12, 31, 8, 0).timestamp()
    with pytest.raises(SystemExit, match="has passed"):
        R._end_at("02:00", three)
