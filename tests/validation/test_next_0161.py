"""A held box's next line from S3 (``validation/pod/kit_0144_next.py``, ``launch_0161_next.py``; order 0161, Nick
2026-12-31 "hold on to it", Cowork 05:21). On a folder remote:

- a good line is taken once, only from the session's own ``code/`` archive whose sha256 and commit match, and the
  kit runs again from the new code with the same plan, work and remote and the line's argv; the plan and the clock
  in the state are as they were;
- each bad line (a sha, an unstaged commit, an argv outside the fixed list, a key, a nonce, an archive of another
  commit or with a path out) is refused in words in the state, nothing runs, and the box waits on to its ceiling;
- a changed ``gpu_pip`` is installed line by line only when every line is pinned;
- the wait is only for a held session, not the smoke, after its ``--until`` or an end; the launcher refuses first.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import pathlib
import sys
import tarfile
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))

import kit_0144 as KIT_M  # noqa: E402
import kit_0144_next as NX  # noqa: E402
import launch_0161_next as LN  # noqa: E402
from pod_remote import FolderRemote  # noqa: E402

PLAN = "validation/pod/kit_0144_plan_g6e.json"
C1, C2 = "aaaaaaaaaaaa", "bbbbbbbbbbbb"
PIP = list(json.loads((POD / "launch_0161" / "blocks.json").read_text(encoding="utf-8"))["gpu_pip"])


def archive(path, commit, pip=None, extra=None):
    files = {NX.KIT: b"# the kit\n", PLAN: b"{}\n", NX.BLOCKS: json.dumps({"gpu_pip": PIP if pip is None else pip}).encode()}
    files.update(extra or {})
    with tarfile.open(path, "w:gz", format=tarfile.PAX_FORMAT, pax_headers={"comment": commit + "0" * 28}) as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            if isinstance(data, tuple):                  # ("link", target): a symlink member
                info.type, info.linkname = tarfile.SYMTYPE, data[1]
                t.addfile(info)
                continue
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return path


def stage(remote_dir, commit, sha=None, **kw):
    code = remote_dir / "code"
    code.mkdir(parents=True, exist_ok=True)
    p = archive(str(code / f"code-{commit}.tar.gz"), commit, **kw)
    real = hashlib.sha256(open(p, "rb").read()).hexdigest()
    (code / f"code-{commit}.tar.gz.sha256").write_text(f"{sha or real}  code-{commit}.tar.gz\n", encoding="utf-8")


def write_line(remote_dir, line):
    (remote_dir / "next").mkdir(parents=True, exist_ok=True)
    (remote_dir / "next" / "line.json").write_text(line if isinstance(line, str) else json.dumps(line), encoding="utf-8")


def good(**kw):
    return dict({"nonce": "1767000000-ab12cd34", "commit": C1, "argv": ["--until", "rate"], "by": "t", "at": "x"}, **kw)


class Clock:
    def __init__(self, minutes=200):
        self.minutes, self.ticks = minutes, 0

    def os_stop_minutes(self):
        return self.minutes

    def tick(self):
        self.ticks += 1


def setup(tmp_path):
    remote_dir = tmp_path / "remote"
    remote_dir.mkdir(parents=True)
    work = tmp_path / "box" / "kit"
    (work / "logs").mkdir(parents=True)
    state = {"done": ["self", "build"], "plan": {"hold": True, "session_ceiling_usd": 20}, "clock": {"used_h": 0.5}}
    ctx = types.SimpleNamespace(plan=state["plan"], state=state, remote=FolderRemote(str(remote_dir)), work=str(work),
                                logs=str(work / "logs"), clock=Clock())
    a = types.SimpleNamespace(plan=PLAN, work=str(work), remote=f"folder:{remote_dir}", until="rate", smoke=False)
    return remote_dir, ctx, a


def run(ctx, a, polls=3, pip=None):
    """The wait, with a sleep that runs the clock down after ``polls`` reads and an exec that only records."""
    execs, n = [], [0]

    def sleep(_s):
        n[0] += 1
        if n[0] >= polls:
            ctx.clock.minutes = NX.END_MIN

    how = NX.wait(ctx, a, exec_fn=lambda root, cmd: execs.append((root, cmd)), sleep=sleep, poll_s=0, pip=pip)
    return how, execs


def test_a_good_line_is_taken_once_from_the_sessions_own_archive_and_the_kit_runs_again_from_it(tmp_path):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1)
    write_line(remote_dir, good())
    plan, clock = copy.deepcopy(ctx.state["plan"]), copy.deepcopy(ctx.state["clock"])
    how, execs = run(ctx, a)
    assert how == "taken" and len(execs) == 1
    root, cmd = execs[0]
    assert pathlib.Path(root).name == f"CubbyLLM-{C1}-0" and pathlib.Path(root).parent == pathlib.Path(a.work).parent
    assert (pathlib.Path(root) / NX.KIT).is_file() and (pathlib.Path(root) / PLAN).is_file()
    assert cmd == [sys.executable, "-u", NX.KIT, "--plan", PLAN, "--work", a.work, "--remote", a.remote, "--until", "rate"]
    last = json.loads((remote_dir / "pod_state.json").read_text(encoding="utf-8"))["next"]["last"]
    assert last["taken"] is True and last["commit"] == C1 and last["argv"] == ["--until", "rate"]
    assert ctx.state["plan"] == plan and ctx.state["clock"] == clock     # a line can't move the ceiling


@pytest.mark.parametrize("line, staged, said", [
    (good(), dict(sha="0" * 64), "sha256"),
    (good(commit=C2), {}, "not staged"),
    (good(argv=["--until", "done"]), {}, "argv"),
    (good(argv=["--until", "rate", "--smoke"]), {}, "argv"),
    (good(argv="--until rate"), {}, "argv"),
    (dict(good(), cmd="rm -rf /"), {}, "keys the box does not take"),
    (good(nonce="a b/c"), {}, "nonce"),
    (good(commit="../../etc/x"), {}, "12 hex"),
    ("not json {", {}, "not a JSON object"),
    (good(), dict(extra={"../out.txt": b"x"}), "unpacked safely"),
    (good(), dict(extra={"evil": ("link", "/etc/passwd")}), "unpacked safely"),
    (good(), dict(extra={"evil": ("link", "../../outside")}), "unpacked safely"),
])
def test_each_bad_line_is_refused_in_words_nothing_runs_and_the_box_waits_to_its_ceiling(tmp_path, line, staged, said):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1, **staged)
    write_line(remote_dir, line)
    how, execs = run(ctx, a)
    assert how == "ceiling" and execs == []
    nx = json.loads((remote_dir / "pod_state.json").read_text(encoding="utf-8"))["next"]
    assert said in nx["last"]["refused"] and len(nx["seen"]) == 1      # read once, refused once
    assert not (tmp_path / "box" / "out.txt").exists() and not (tmp_path / "out.txt").exists()


def test_a_line_to_a_phase_the_kit_would_skip_is_refused_and_one_it_runs_again_is_taken(tmp_path):
    remote_dir, ctx, a = setup(tmp_path)
    ctx.state["done"] = ["self", "build", "fetch", "kernels", "rate"]
    stage(remote_dir, C1)
    write_line(remote_dir, good(argv=["--until", "rate"]))
    how, execs = run(ctx, a)
    assert how == "ceiling" and execs == [] and "is done in this session" in ctx.state["next"]["last"]["refused"]
    remote_dir, ctx, a = setup(tmp_path / "again")
    ctx.state["done"] = ["self", "build", "fetch", "kernels", "rate"]
    stage(remote_dir, C1)
    write_line(remote_dir, good(argv=["--until", "build"]))      # self, build rerun on every start: it waits there
    assert run(ctx, a)[0] == "taken"


def test_an_archive_of_another_commit_is_refused(tmp_path):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1)
    archive(str(remote_dir / "code" / f"code-{C1}.tar.gz"), C2)            # the name says C1, the header C2
    sha = hashlib.sha256(open(remote_dir / "code" / f"code-{C1}.tar.gz", "rb").read()).hexdigest()
    (remote_dir / "code" / f"code-{C1}.tar.gz.sha256").write_text(sha, encoding="utf-8")
    write_line(remote_dir, good())
    how, execs = run(ctx, a)
    assert how == "ceiling" and execs == [] and f"the archive is commit {C2}" in ctx.state["next"]["last"]["refused"]


def test_a_changed_gpu_pip_is_installed_line_by_line_only_when_every_line_is_pinned(tmp_path, monkeypatch):
    monkeypatch.setattr(NX.sys, "base_prefix", "/not/this/venv")
    new = PIP[:-1] + ["pytest==9.1.2"]
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1, pip=new)
    write_line(remote_dir, good())
    got = []
    how, execs = run(ctx, a, pip=got.append)
    assert how == "taken" and got == [x.split() for x in new]
    remote_dir, ctx, a = setup(tmp_path / "unpinned")
    stage(remote_dir, C1, pip=PIP + ["numpy"])
    write_line(remote_dir, good())
    got = []
    how, execs = run(ctx, a, pip=got.append)
    assert how == "ceiling" and got == [] and "not pinned" in ctx.state["next"]["last"]["refused"]


def test_no_line_ends_at_the_ceiling_and_a_remote_that_blinks_is_read_again(tmp_path, monkeypatch):
    remote_dir, ctx, a = setup(tmp_path)
    assert run(ctx, a) == ("ceiling", []) and "next" not in ctx.state
    remote_dir, ctx, a = setup(tmp_path / "blink")
    stage(remote_dir, C1)
    write_line(remote_dir, good())
    real, calls = ctx.remote.exists, []
    monkeypatch.setattr(ctx.remote, "exists", lambda rel: calls.append(rel) or (len(calls) == 1 and 1 / 0) or real(rel))
    how, execs = run(ctx, a, polls=5)
    assert how == "taken" and "could not be read" in (pathlib.Path(ctx.logs) / "run_pod.log").read_text(encoding="utf-8")


def test_the_wait_is_for_a_held_session_not_the_smoke_after_its_until_or_an_end():
    ctx, plain = types.SimpleNamespace(plan={"hold": True}), types.SimpleNamespace(plan={})
    a = types.SimpleNamespace(smoke=False, until="rate")
    assert NX.waits(ctx, a, 0) and NX.waits(ctx, a, 3) and not NX.waits(ctx, a, 4)
    assert not NX.waits(plain, a, 0) and not NX.waits(plain, a, 3)
    assert not NX.waits(ctx, types.SimpleNamespace(smoke=True, until="rate"), 0)
    assert not NX.waits(ctx, types.SimpleNamespace(smoke=False, until=""), 0) and NX.waits(ctx, a, 3)
    assert set(NX.ALLOWED_UNTIL) == set(KIT_M.PHASES) - {"self", "done"} and set(NX.AGAIN) <= set(KIT_M.PHASES)


def test_the_kits_main_waits_after_its_until_and_after_an_end_and_still_raises(monkeypatch):
    ctx = types.SimpleNamespace(plan={"hold": True}, state={"phase": "rate"})
    waited, ended = [], []
    monkeypatch.setattr(KIT_M, "start", lambda a: ctx)
    monkeypatch.setattr(KIT_M, "ended", lambda c, phase, why, stop=True: ended.append(phase))
    monkeypatch.setattr(NX, "wait", lambda c, a: waited.append(c))
    monkeypatch.setattr(KIT_M, "phases", lambda c, a: 0)
    assert KIT_M.main(["--plan", PLAN, "--work", "w", "--remote", "folder:r", "--until", "rate"]) == 0 and waited == [ctx]
    monkeypatch.setattr(KIT_M, "phases", lambda c, a: (_ for _ in ()).throw(RuntimeError("made")))
    with pytest.raises(RuntimeError):
        KIT_M.main(["--plan", PLAN, "--work", "w", "--remote", "folder:r", "--until", "rate"])
    assert ended == ["rate"] and waited == [ctx, ctx]
    ctx.plan = {}
    monkeypatch.setattr(KIT_M, "phases", lambda c, a: 0)
    assert KIT_M.main(["--plan", PLAN, "--work", "w", "--remote", "folder:r", "--until", "rate"]) == 0 and len(waited) == 2


BLOCK = {"prefix": "0144-g6e-s2"}
KEYS = [f"0144-g6e-s2/code/code-{C1}.tar.gz", f"0144-g6e-s2/code/code-{C1}.tar.gz.sha256"]
BOX = {"id": "i-1", "state": "running", "tags": {"prefix": "0144-g6e-s2"}}
HELD = {"plan": {"hold": True}, "waiting": {"after": "rate"}, "phase": "rate"}


@pytest.mark.parametrize("commit, until, keys, boxes, state, said", [
    ("abc", "rate", KEYS, [BOX], HELD, "12 hex"),
    (C2, "rate", KEYS, [BOX], HELD, "not staged"),
    (C1, "done", KEYS, [BOX], HELD, "not one the box takes"),
    (C1, "rate", KEYS, [], HELD, "no tagged box"),
    (C1, "rate", KEYS, [dict(BOX, state="shutting-down")], HELD, "no tagged box"),
    (C1, "rate", KEYS, [BOX], {"plan": {}, "waiting": {}}, "no hold"),
    (C1, "rate", KEYS, [BOX], {"plan": {"hold": True}, "phase": "pair"}, "only in the wait"),
    (C1, "rate", KEYS, [BOX], dict(HELD, done=["self", "build", "fetch", "kernels", "rate"]), "is done in this session"),
])
def test_the_launcher_refuses_a_line_the_box_would_not_or_could_not_take(commit, until, keys, boxes, state, said):
    bad = LN.refusals(BLOCK, commit, until, keys, boxes, state)
    assert any(said in b for b in bad), bad
    assert LN.refusals(BLOCK, C1, "rate", KEYS, [BOX], HELD) == []
    assert LN.refusals(BLOCK, C1, "pair", KEYS, [BOX], {"plan": {"hold": True}, "ended": {"phase": "rate"}}) == []


def test_the_launchers_line_is_one_the_box_takes_and_dry_writes_nothing():
    line = LN.line_for(C1, "rate", now=1767000000)
    assert NX.check(line) == (C1, ["--until", "rate"]) and line["at"] == "2025-12-29 09:20:00"
    calls = []
    aws = types.SimpleNamespace(keys=lambda b, p: KEYS, instances=lambda tag: [BOX], state=lambda b, p: HELD,
                                call=lambda *x, **k: calls.append(x))
    cfg, blocks = {"bucket": "made-bucket"}, {"tag": {"project": "cubby"}, "blocks": {"rate_g6e": BLOCK}}
    a = types.SimpleNamespace(block="rate_g6e", commit=C1, until="rate", dry=True)
    assert LN.cmd_next(a, aws, cfg, blocks, say=lambda s: None) == 0 and calls == []
    a.dry = False
    assert LN.cmd_next(a, aws, cfg, blocks, say=lambda s: None) == 0
    assert calls[0][:2] == ("s3", "cp") and calls[0][3] == "s3://made-bucket/0144-g6e-s2/next/line.json"
