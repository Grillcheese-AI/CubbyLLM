"""Order 0151: the benches boot the preset cubby-stack serves, read through the stack's own code, never a copy."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
import served_preset as P  # noqa: E402

STACK_PY = '''
import os
from pathlib import Path
PRESETS = {PRESETS}
def default_home():
    return Path(os.environ["CUBBY_STACK_HOME"])
class Stack:
    def __init__(self, home):
        self.cfg = {{"brain": {{"presets": PRESETS, "models": "/m"}}}}
    def models(self):
        return "/m"
    def preset_argv(self, name, port):
        args = [a.replace("{{models}}", "/m") for a in self.cfg["brain"]["presets"][name]["args"]]
        return ["py", "-m", "cubby_serve", *args, "--host", "127.0.0.1", "--port", str(port)]
'''


def _stack(tmp_path, monkeypatch, args, env):
    d = tmp_path / "cubby-stack" / "cubbystack"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("")
    (d / "stack.py").write_text(STACK_PY.format(PRESETS=repr({"cubby": {"label": "x", "args": args, "env": env}})))
    monkeypatch.setenv("CUBBY_STACK", str(d.parent))
    monkeypatch.setenv("CUBBY_STACK_HOME", str(tmp_path))
    monkeypatch.delenv(P.PIN, raising=False)
    for m in [m for m in sys.modules if m == "cubbystack" or m.startswith("cubbystack.")]:
        monkeypatch.delitem(sys.modules, m)
    monkeypatch.syspath_prepend(str(d.parent))


def test_the_preset_is_the_stacks_through_its_own_command_line(tmp_path, monkeypatch):
    _stack(tmp_path, monkeypatch, ["--cubby450m", "{models}/seat", "--ask"], {"CB_A": "1"})
    args, env, rec = P.preset()
    assert args == ["--cubby450m", "/m/seat", "--ask"] and env == {"CB_A": "1"}
    assert rec["args"] == ["--cubby450m", "{models}/seat", "--ask"]          # the log keeps {models}: no local path
    assert rec["sha"] == P.sha(rec["args"], rec["env"])


def test_a_boot_on_a_preset_that_differs_from_the_pinned_one_stops_and_says_so(tmp_path, monkeypatch):
    _stack(tmp_path, monkeypatch, ["--cubby450m", "{models}/seat_new"], {"CB_A": "1"})
    old = P.sha(["--cubby450m", "{models}/seat_old"], {"CB_A": "1"})
    with pytest.raises(SystemExit, match="not the one this run started on"):
        P.preset(expect=old)
    monkeypatch.setenv(P.PIN, old)
    with pytest.raises(SystemExit, match="not the one this run started on"):
        P.preset()


def test_a_runs_first_boot_pins_the_rest(tmp_path, monkeypatch):
    _stack(tmp_path, monkeypatch, ["--cubby450m", "{models}/seat_new"], {})
    log = tmp_path / "turns.jsonl"
    first = {"at": "2026-12-20T10:00:00", "preset": "cubby", "label": "x", "args": ["--cubby450m", "{models}/seat_old"],
             "env": {}, "sha": P.sha(["--cubby450m", "{models}/seat_old"], {})}
    P.sidecar(log).write_text(json.dumps(first) + "\n")
    assert P.booted(log)[0]["sha"] == first["sha"] and P.booted(log)[0]["boots"] == 1
    monkeypatch.setattr(P, "check_data_root", lambda: tmp_path)
    with pytest.raises(SystemExit, match="not the one this run started on"):
        P.boot(log=log)


def test_a_bench_in_another_python_than_the_stacks_brain_stops(tmp_path, monkeypatch):
    _stack(tmp_path, monkeypatch, ["--ask"], {})
    import cubbystack.stack as S
    monkeypatch.setattr(S.Stack, "brain_python", lambda self: tmp_path / "other" / "python.exe", raising=False)
    with pytest.raises(SystemExit, match="another Python"):
        P.preset()


def test_the_data_root_must_hold_the_key_and_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("CUBBY_DATA", str(tmp_path))
    with pytest.raises(SystemExit, match="lacks host.key"):
        P.check_data_root()
    for n in P.NEEDS:
        (tmp_path / n).mkdir()
    assert P.check_data_root() == tmp_path


def test_no_copy_of_the_preset_stays_in_validation():
    hits = subprocess.run(["git", "grep", "-l", "-e", "PRESET_ARGS", "-e", "PRESET_ENV", "-e", "PRESET_NOW", "--",
                           "validation", ":!validation/logs", ":!validation/served_preset.py"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert hits == []
