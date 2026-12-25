"""The pod's state file (``validation/pod/pod_remote.py``): a write is whole or not there, and a reader can't fail it.

- A reader holding the remote's copy open (the pod runner test's poller, on Windows) delays the runner's write, and
  the write then lands whole: the rename is retried while Windows refuses it.
- What a kill mid-write leaves (a ``.part`` on the remote, a ``.tmp`` locally) is never read: the state is the last
  whole one.
- Two threads of one runner writing the state at once (the main thread and the watcher) each land whole.
- A dump racing a change to the state made outside the lock (the main thread past a timed-out join) still lands whole;
  the watcher's own changes go under ``STATE_LOCK``, which ``write_state`` takes again inside it.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import threading

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"))
import pod_remote as R  # noqa: E402


def test_a_reader_holding_the_remotes_state_delays_the_write_and_it_lands_whole(tmp_path):
    remote = R.FolderRemote(str(tmp_path / "remote"))
    R.write_state(remote, str(tmp_path / "work"), {"step": 1})
    held = open(tmp_path / "remote" / R.STATE, encoding="utf-8")         # the poller's read, held for 0.3 s
    threading.Timer(0.3, held.close).start()
    R.write_state(remote, str(tmp_path / "work"), {"step": 2})
    assert json.loads((tmp_path / "remote" / R.STATE).read_text(encoding="utf-8"))["step"] == 2
    assert not (tmp_path / "remote" / (R.STATE + ".part")).exists()


@pytest.mark.skipif(os.name != "nt", reason="only Windows refuses a rename over an open file")
def test_a_reader_that_never_lets_go_fails_the_write_in_words_after_the_retries(tmp_path):
    (tmp_path / "a").write_text("new", encoding="utf-8")
    (tmp_path / "b").write_text("old", encoding="utf-8")
    with open(tmp_path / "b", encoding="utf-8"):
        with pytest.raises(PermissionError):
            R._replace(str(tmp_path / "a"), str(tmp_path / "b"), tries=3)
    assert (tmp_path / "b").read_text(encoding="utf-8") == "old"         # the old file, whole


def test_what_a_kill_mid_write_leaves_is_never_read(tmp_path):
    remote, work = R.FolderRemote(str(tmp_path / "remote")), str(tmp_path / "work")
    R.write_state(remote, work, {"phase": "control", "done": ["preflight"]})
    (tmp_path / "remote" / (R.STATE + ".part")).write_text('{"phase": "gro', encoding="utf-8")   # a killed put
    (tmp_path / "work" / (R.STATE + ".tmp")).write_text('{"pha', encoding="utf-8")              # a killed dump
    fresh = str(tmp_path / "new_pod")                                       # a new pod reads the remote's
    assert R.read_state(remote, fresh)["done"] == ["preflight"]
    assert R.read_state(remote, work)["phase"] == "control"


def test_two_threads_writing_the_state_at_once_each_land_whole(tmp_path):
    """The runner's main thread and its watcher both write the state; they overlap when the watcher's last upload
    outlasts ``w.join(timeout=600)``. Unserialised, they share one ``.tmp``: one renames the other's half file."""
    remote, work = R.FolderRemote(str(tmp_path / "remote")), str(tmp_path / "work")
    errors = []

    def writer(name):
        for i in range(150):
            try:
                R.write_state(remote, work, {"by": name, "i": i, "pad": "x" * 20000})
            except Exception as e:                   # noqa: BLE001 -- collected
                errors.append(repr(e))

    ts = [threading.Thread(target=writer, args=(n,)) for n in ("main", "watcher")]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert errors == []
    for f in (tmp_path / "remote" / R.STATE, tmp_path / "work" / R.STATE):
        assert json.loads(f.read_text(encoding="utf-8"))["i"] == 149


def test_a_dump_that_meets_a_change_in_size_is_retried_and_the_write_lands_whole(tmp_path, monkeypatch):
    remote, work, real, calls = R.FolderRemote(str(tmp_path / "remote")), str(tmp_path / "work"), json.dumps, []

    def dumps(obj, **kw):                            # what a dict changing size under the dump raises, twice
        calls.append(1)
        if len(calls) <= 2:
            raise RuntimeError("dictionary changed size during iteration")
        return real(obj, **kw)

    monkeypatch.setattr(R.json, "dumps", dumps)
    R.write_state(remote, work, {"done": ["build"]})
    monkeypatch.undo()
    assert len(calls) == 3 and json.loads((tmp_path / "remote" / R.STATE).read_text(encoding="utf-8"))["done"] == ["build"]


def _churn(state, stop):
    i = 0
    while not stop.is_set():                         # a dict that changes size (unretried, ~1 dump in 100 raises)
        state["k"][i] = i
        state["k"].pop(i - 2000, None)
        i += 1


def test_a_dump_racing_a_change_made_outside_the_lock_still_lands_whole(tmp_path):
    remote, work = R.FolderRemote(str(tmp_path / "remote")), str(tmp_path / "work")
    state, stop, errors = {"done": [], "k": {}}, threading.Event(), []
    t = threading.Thread(target=_churn, args=(state, stop))
    switch = sys.getswitchinterval()
    sys.setswitchinterval(1e-5)                      # the threads trade places often, as under the suite's load
    t.start()
    try:
        for _ in range(100):
            try:
                R.write_state(remote, work, state)
            except Exception as e:                   # noqa: BLE001 -- collected
                errors.append(repr(e))
    finally:
        stop.set()
        t.join()
        sys.setswitchinterval(switch)
    assert errors == []
    assert "k" in json.loads((tmp_path / "remote" / R.STATE).read_text(encoding="utf-8"))


def test_the_watchers_change_and_its_write_nest_under_the_one_lock(tmp_path):
    remote, work, state = R.FolderRemote(str(tmp_path / "remote")), str(tmp_path / "work"), {"done": []}
    done = threading.Event()

    def watcher():
        with R.STATE_LOCK:                           # re-entrant: the change and the write in one hold
            state["last_step_uploaded"] = {"a": {"step": 3}}
            R.write_state(remote, work, state)
        done.set()

    threading.Thread(target=watcher).start()
    assert done.wait(10)
    assert json.loads((tmp_path / "remote" / R.STATE).read_text(encoding="utf-8"))["last_step_uploaded"]["a"]["step"] == 3
