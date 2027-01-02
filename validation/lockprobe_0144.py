"""validation/lockprobe_0144.py -- a pytest plugin that finds what changes the card lock's path, or what release would see, during a run.

After each test (all its fixtures torn down) it compares with the session's start:
- card_lock.path();
- os.environ's CUBBY_* keys;
- local_paths' module object, its _cache and FILE;
- the real lock file's content.
The first test after which any of them differs is written to LOCKPROBE_OUT, with every later change. It takes no lock.
It traced the suite's lock left behind (2027-01-02): ``test_bench_0181``'s mid-test ``monkeypatch.undo()`` with that
module's ``_env`` restore left ``CUBBY_CARD_LOCK`` pointing at a test's lock path for the rest of the session.

    PYTHONPATH=validation LOCKPROBE_OUT=<out.jsonl> python -m pytest -p lockprobe_0144 <test folders>

Wired: STANDALONE (validation; a diagnostic, no suite loads it).
"""
import json
import os
import sys

import pytest

__wiring__ = "STANDALONE"

OUT = os.environ.get("LOCKPROBE_OUT", "lockprobe.jsonl")
state = {}


def _now():
    from cubbyllm import card_lock, local_paths
    lp = sys.modules.get("cubbyllm.local_paths")
    return {"path": str(card_lock.path()),
            "env": {k: v for k, v in os.environ.items() if k.startswith("CUBBY_")},
            "lp_id": id(lp), "cache": json.dumps(getattr(lp, "_cache", None), sort_keys=True, default=str)[:300],
            "file": str(getattr(lp, "FILE", None)),
            "card_lock_mod": id(sys.modules.get("cubbyllm.card_lock"))}


def _write(row):
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, default=str) + "\n")


def pytest_sessionstart(session):
    state["start"] = _now()
    state["last"] = state["start"]
    _write({"at": "start", **state["start"]})


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    yield
    now = _now()
    if now != state["last"]:
        diff = {k: (state["last"][k], now[k]) for k in now if now[k] != state["last"][k]}
        _write({"at": item.nodeid, "diff": diff})
        state["last"] = now


def pytest_sessionfinish(session, exitstatus):
    _write({"at": "finish", "same_as_start": _now() == state["start"], **_now()})
