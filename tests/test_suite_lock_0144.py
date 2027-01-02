"""Order 0144 (Cowork, 2026-12-24 14:55): a full suite run takes the card's lock; a narrower run doesn't
(``tools/suite_lock.py``). Each test has a lock file of its own (``tests/conftest.py``)."""
from __future__ import annotations

import json
import os
import pathlib
import time

import suite_lock

from cubbyllm import card_lock

ROOT = pathlib.Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def test_the_full_suite_wants_the_lock_and_a_narrower_run_does_not(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.wants(["tests"], TESTS, ROOT)
    assert suite_lock.wants([], TESTS, ROOT)
    assert suite_lock.wants(["-q", str(TESTS)], TESTS, ROOT)
    assert suite_lock.wants(["."], TESTS, TESTS)
    assert not suite_lock.wants(["tests/reasoning"], TESTS, ROOT)
    assert not suite_lock.wants(["tests/test_guards.py::test_x"], TESTS, ROOT)
    monkeypatch.setenv("CB_SUITE_LOCK", "0")
    assert not suite_lock.wants(["tests"], TESTS, ROOT)


def test_held_by_another_job_the_full_suite_does_not_start(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    p = card_lock.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"holder": "a read of Code C's", "pid": os.getpid(), "since": time.time()}), encoding="utf-8")
    why = suite_lock.start(["tests"], TESTS, ROOT)
    assert why and "a read of Code C's" in why
    assert suite_lock.start(["tests/reasoning"], TESTS, ROOT) is None      # a narrower run is not stopped


def test_free_it_takes_the_lock_and_finish_releases_it(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.start(["tests"], TESTS, ROOT) is None
    assert card_lock.held_by()["holder"] == suite_lock.HOLDER
    suite_lock.finish()
    assert card_lock.held_by() is None


def test_finish_releases_the_lock_start_took_wherever_the_path_points_then(monkeypatch, tmp_path):
    """Code C's two full suites on 2026-12-31 (10:23 and 11:53) left the lock behind: ``finish`` resolved the lock's
    path again at the session's end, and released nothing. The path taken is the path released."""
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    taken = card_lock.path()
    assert suite_lock.start(["tests"], TESTS, ROOT) is None
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path / "elsewhere" / "card.lock"))
    suite_lock.finish()
    assert card_lock.held_by(taken) is None and taken.with_name(taken.name + ".released").is_file()


def test_a_lock_finish_cannot_release_is_said(monkeypatch, capsys):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.start(["tests"], TESTS, ROOT) is None
    p = card_lock.path()
    p.write_text(json.dumps({"holder": "a read of Code B's", "pid": os.getpid(), "since": time.time()}), encoding="utf-8")
    suite_lock.finish()
    assert "not released" in capsys.readouterr().err and card_lock.held_by(p)["holder"] == "a read of Code B's"


def test_a_tests_own_undo_keeps_the_card_lock_of_its_own(monkeypatch):
    """The leak traced on 2027-01-02: a test's `monkeypatch.undo()` undid the conftest's CUBBY_CARD_LOCK too, and its
    module's `_env` fixture then put back an environment saved with that test's lock path, which stayed for the rest
    of the session, so `finish` released the wrong file. The conftest's path is its own, whatever a test undoes."""
    mine = os.environ["CUBBY_CARD_LOCK"]
    monkeypatch.undo()
    assert os.environ.get("CUBBY_CARD_LOCK") == mine


def test_a_test_that_starts_and_finishes_leaves_the_sessions_taken_lock_alone(monkeypatch, tmp_path):
    """These tests call `start` and `finish` on the module the conftest uses: the session's taken file stays."""
    session = tmp_path / "session" / "card.lock"
    monkeypatch.setattr(suite_lock, "_TAKEN", [session])       # as the session's own start left it
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.start(["tests"], TESTS, ROOT) is None
    suite_lock.finish()
    assert suite_lock._TAKEN == [session]


def test_a_test_that_starts_and_never_finishes_does_not_cost_the_session_its_release(monkeypatch, tmp_path):
    """A failing assert between a test's `start` and `finish` left its entry on the stack, and the session's `finish`
    then released that test's file, silently (found by review, 2027-01-02). The session releases the file it took."""
    monkeypatch.setattr(suite_lock, "_TAKEN", [])
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    session = tmp_path / "session" / "card.lock"
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(session))
    assert suite_lock.start(["tests"], TESTS, ROOT) is None and suite_lock.last_taken() == session
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path / "a_test" / "card.lock"))
    assert suite_lock.start(["tests"], TESTS, ROOT) is None          # a test's own start, with no finish after it
    suite_lock.finish(session)
    assert card_lock.held_by(session) is None and session.with_name("card.lock.released").is_file()


def test_the_tools_folder_is_never_on_the_path_so_queue_stays_the_standard_librarys():
    """``tools/queue.py`` (now ``order_queue.py``) shadowed the standard library's ``queue`` in every spawned worker (a
    process pool inherits the path): the 8 fact-store tests broke on it at 18e296b6. The conftest loads the lock's module
    from its file."""
    import queue
    import sys
    tools = pathlib.Path(__file__).resolve().parent.parent / "tools"
    assert all(pathlib.Path(p).resolve() != tools for p in sys.path if p)
    assert pathlib.Path(queue.__file__).resolve().parent != tools


def test_no_module_in_tools_is_named_like_the_standard_librarys():
    """The second guard: even on the path, nothing in ``tools/`` could shadow the standard library (order 0144)."""
    import sys
    tools = pathlib.Path(__file__).resolve().parent.parent / "tools"
    clash = sorted(p.stem for p in tools.glob("*.py") if p.stem in sys.stdlib_module_names)
    assert clash == [], f"tools/ holds modules named like the standard library's: {clash}"
