"""Pytest bootstrap: make the repo root importable so `import cubbyllm` works
without an editable install.

Order 0031 moves the stand-in's tests here a slice at a time, and some of them
import helpers from other test files (`from test_ask import FakeEmitter`). Each
plain test folder (no `__init__.py`), and `standin/tests` while it exists, is put
on the path, so a helper resolves wherever its file lives now. `tests/reasoning`
is a package, and is put on the path too: the ask loop's tests (slice 4) share
their helpers by file name."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
for d in [ROOT / "standin" / "tests", *sorted(p for p in (ROOT / "tests").iterdir() if p.is_dir())]:
    if d.is_dir() and not (d / "__init__.py").exists() and d.name != "__pycache__" and str(d) not in sys.path:
        sys.path.append(str(d))
if str(ROOT / "tests" / "reasoning") not in sys.path:
    sys.path.append(str(ROOT / "tests" / "reasoning"))


import pytest  # noqa: E402

import importlib.util  # noqa: E402

# tools/ is never put on sys.path: a module there named like one of the standard library's (it held a `queue.py`
# until order 0144 renamed it) would shadow it in every spawned worker, since process pools inherit the path. The
# lock's module is loaded from its file and registered by name instead.
_spec = importlib.util.spec_from_file_location("suite_lock", ROOT / "tools" / "suite_lock.py")
suite_lock = sys.modules["suite_lock"] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(suite_lock)


def pytest_sessionstart(session):
    """Order 0144: a full suite run takes the card's lock before any test runs (``tools/suite_lock.py``)."""
    session.config._suite_lock = False
    why = suite_lock.start(session.config.args, ROOT / "tests", pathlib.Path(session.config.invocation_params.dir))
    if why:
        pytest.exit(why, returncode=3)
    if suite_lock.wants(session.config.args, ROOT / "tests", pathlib.Path(session.config.invocation_params.dir)):
        session.config._suite_lock = suite_lock.last_taken()          # the file this session took: its own to release


def pytest_sessionfinish(session, exitstatus):
    if getattr(session.config, "_suite_lock", False):
        suite_lock.finish(session.config._suite_lock)


@pytest.fixture(autouse=True)
def _card_lock_of_its_own(tmp_path_factory):
    """Order 0132: no test reads or takes the live card's lock (``cubbyllm.card_lock``), so the suites pass whichever
    session holds the card. A test that sets ``CUBBY_CARD_LOCK`` itself keeps its own. The path is set by a
    ``MonkeyPatch`` of the fixture's own (2027-01-02): a test's ``monkeypatch.undo()`` can't take it away, and a
    module that restores a saved environment can't carry it past the test (the suite's lock was left behind so)."""
    mp = pytest.MonkeyPatch()
    mp.setenv("CUBBY_CARD_LOCK", str(tmp_path_factory.mktemp("card") / "card.lock"))
    yield
    mp.undo()
