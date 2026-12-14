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


@pytest.fixture(autouse=True)
def _card_lock_of_its_own(tmp_path_factory, monkeypatch):
    """Order 0132: no test reads or takes the live card's lock (``cubbyllm.card_lock``), so the suites pass whichever
    session holds the card. A test that sets ``CUBBY_CARD_LOCK`` itself keeps its own."""
    monkeypatch.setenv("CUBBY_CARD_LOCK", str(tmp_path_factory.mktemp("card") / "card.lock"))
