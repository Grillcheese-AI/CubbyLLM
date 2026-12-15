"""Order 0134, step 1c: the frozen set is the 13 links that act after step 1b's read, all of root 19, each with the
record that made it act (as of ``c762d5d``); nothing in it may change before 1c's one read."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import fresh  # noqa: E402
from cubbyllm.cascades.record import GATE_FIRINGS, GATE_SKILL  # noqa: E402
from exp_cascades_0134_1c import FROZEN, LOG_1B, frozen  # noqa: E402


def test_the_frozen_set_is_1b_s_acting_links_with_their_records():
    links = frozen(FROZEN)
    assert sorted(l.id for l in links) == sorted(json.loads(LOG_1B.read_text(encoding="utf-8"))["acting"])
    assert len(links) == 13 and {fresh.b_root(l) for l in links} == {"cameo:19"}
    for l in links:
        r = l.record
        assert l.acts and r["acts_alone"] and r["n"] >= GATE_FIRINGS
        assert r["skill"] >= GATE_SKILL and r["skill_burst"] >= GATE_SKILL
