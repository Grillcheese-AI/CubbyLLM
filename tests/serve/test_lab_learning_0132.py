"""The Lab's learning view (order 0133 step 3, for 0130 and 0132): the card's lock in the State tab and in
/lab/api/learning, the naps and the inner dialogue when mounted, the stress axes when on; owner only, as every
/lab/api route; read-only."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cubby_serve import lab_learning as L  # noqa: E402
from cubbyllm import card_lock  # noqa: E402
from tests.serve.test_lab_0133 import OWNER, call, server  # noqa: E402,F401  (the Lab's server fixture)


def test_the_view_off_and_with_naps_and_the_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path / "card.lock"))
    for f in ("CB_NAPS", "CB_HPA", "CB_STRESS_BUDGET"):
        monkeypatch.delenv(f, raising=False)
    brain = types.SimpleNamespace(chat=types.SimpleNamespace(chem=None))
    assert L.learning(brain) == {"card": None, "naps": {"on": False, "mounted": False}, "dialogue": [],
                                 "stress": {"hpa": False, "budget": False}}
    with card_lock.hold("exp_test"):
        assert L.card()["holder"] == "exp_test"
    from cubbyllm.affect.stress_axis import StressAxes
    from cubbyllm.reasoning.naps import Napper
    nap = Napper(work=lambda: [], idle=0.0, lock=tmp_path / "card.lock")
    nap.poll()
    chem = types.SimpleNamespace(axis=StressAxes(now=0.0))
    pr = types.SimpleNamespace(log=[{"item": "r0", "question": "Who?", "tries": [], "certified": None}])
    monkeypatch.setenv("CB_HPA", "1")
    got = L.learning(types.SimpleNamespace(napper=nap, practice=pr, chat=types.SimpleNamespace(chem=chem)))
    assert got["naps"]["mounted"] and got["naps"]["log"][-1]["ended"] == "done" and got["naps"]["night_at"] is None
    assert got["dialogue"] == pr.log and got["stress"]["levels"]["cortisol"] == 1.0 and got["stress"]["arms"]["load"] == 0


def test_the_route_is_the_owners_and_the_state_tab_shows_the_lock(server, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setenv("CB_LAB", "1")
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path / "card.lock"))
    assert call(server + "/lab/api/learning")[0] == 403
    code, body = call(server + "/lab/api/learning", OWNER)
    assert code == 200 and json.loads(body)["card"] is None
    with card_lock.hold("exp_0132_naps_line"):
        assert json.loads(call(server + "/lab/api/state", OWNER)[1])["card"]["holder"] == "exp_0132_naps_line"
    assert json.loads(call(server + "/lab/api/state", OWNER)[1])["card"] is None
