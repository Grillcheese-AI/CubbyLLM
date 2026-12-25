"""Order 0155's ruling 1: the sampler reads an end stated as none ("novalue") as no end, so a current value that
carries one is current (Washington, D.C. as the US capital), and an end time or an unknown end still ends it."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

from loop_wrongs_0150 import b_fits, b_kind  # noqa: E402


class Store:
    def __init__(self, end):
        q = [] if end is None else [[582, end]]
        self.ss = [{"pid": 36, "rank": 2, "best": True, "hot_qualifiers": q, "value": {"entity": "Q61"}}]

    def truthy(self, qid, pid):
        return self.ss if pid == 36 else []


def test_an_end_stated_as_none_is_no_end():
    k = b_kind(Store("novalue"), "Q30", 36)
    assert k["now"] and not k["ended_any"] and b_fits("b_current", k) and not b_fits("b_ended_statements", k)


def test_an_end_time_or_an_unknown_end_still_ends_it():
    for end in ({"typed": ["2006-10-06T00:00:00Z", "xsd:dateTime"]}, "somevalue"):
        k = b_kind(Store(end), "Q30", 36)
        assert not k["now"] and k["all_ended"] and b_fits("b_ended_statements", k), end
    assert b_fits("b_current", b_kind(Store(None), "Q30", 36))
