"""Order 0182's dashboard on the box (``validation/pod/dash_box.py``): the state read from the trainer's records, the
kit's clock and plan; written every tick, mirrored to the remote's ``dash/state.json`` no more often than its
interval and once more at the end; a failing mirror never stops the kit; a plan without ``dash`` starts nothing;
and the kit's hook mirrors the last state when a session ends."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import dash_box as B  # noqa: E402
import dash_state as S  # noqa: E402
from pod_remote import FolderRemote  # noqa: E402

KIT = ROOT / "validation" / "pod" / "kit_0144.py"
NOW = 1798700000.0


class Clock:
    def __init__(self, used_h=2.0, t0=NOW - 3 * 3600):
        self._used, self.t0 = used_h, t0

    def used_h(self):
        return self._used


class Ctx:
    def __init__(self, tmp, plan=None):
        self.work, self.runs = str(tmp / "work"), str(tmp / "work" / "runs")
        os.makedirs(os.path.join(self.runs, "tied"), exist_ok=True)
        self.remote = FolderRemote(str(tmp / "remote"))
        self.plan = plan or {"usd_per_hour": 3.36312, "session_ceiling_usd": 40.0, "order": "0144"}
        self.clock, self.until = Clock(), "pair"


def metrics(ctx, rows):
    with open(os.path.join(ctx.runs, "tied", "k0144_tied_metrics.jsonl"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")


ROWS = [{"event": "sized", "warmup": 100, "steps": 4000, "decay_start": 3200, "sized": True},
        {"step": 100, "loss": 7.5, "tok_s": 51000.0, "hours": 0.10, "lr": 1e-4},
        {"step": 200, "loss": 6.9, "tok_s": 52000.0, "hours": 0.20, "lr": 2e-4},
        {"step": 200, "val": {"_mix": 7.05, "_copy": 0.1, "books": 7.2}}]


def test_the_state_is_read_from_the_trainer_s_records_and_the_kit_s_clock(tmp_path):
    ctx = Ctx(tmp_path)
    metrics(ctx, ROWS)
    envs = B.envelopes()
    st = B.collect(ctx, NOW, {"job": "0144-s1", "block": "pair", "type": "g7e.2xlarge"},
                   {"use_pct": 97.0, "mem_used_gb": 80.0, "mem_total_gb": 96.0}, spent_before=10.0, envs=envs)
    assert st["unread"] == [] and S.check(st) == []
    assert st["job"] == {"id": "0144-s1", "order": "0144", "block": "pair", "until": "pair"}
    assert st["step"] == 200 and st["steps_total"] == 4000 and st["tokens_per_s"] == 52000.0
    assert abs(st["steps_per_s"] - 100 / 360) < 1e-3
    assert st["loss"] == [{"step": 100, "train": 7.5, "val": None}, {"step": 200, "train": 6.9, "val": 7.05}]
    assert st["spend"]["job_usd"] == round(2.0 * 3.36312, 2) and st["spend"]["program_usd"] == round(10 + 6.73, 2)
    assert sum(e["usd"] for e in st["spend"]["envelopes"]) == 1140 and st["box"]["started"] == B.iso(NOW - 3 * 3600)
    assert st["generations"] == [] and st["probe"] == {"every": 500, "share_pct": 0.0, "widened": False}


def test_before_the_trainer_has_said_its_steps_the_time_left_is_the_ceiling_s(tmp_path):
    ctx = Ctx(tmp_path)
    metrics(ctx, ROWS[1:3])
    st = B.collect(ctx, NOW, {}, B.card(run=lambda *a, **k: (_ for _ in ()).throw(OSError("no card"))), 0.0, [])
    d = S.derived(st)
    assert st["steps_total"] == 0 and d["to_done_h"] is None and d["binds"] == "the ceiling"
    assert st["card"] == {"use_pct": 0.0, "mem_used_gb": 0.0, "mem_total_gb": 0.0}
    assert st["job"]["id"] == ctx.remote.name()                     # no tags: the session's remote names it


def test_the_writer_mirrors_no_more_often_than_its_interval_and_once_more_at_the_end(tmp_path):
    ctx = Ctx(tmp_path)
    metrics(ctx, ROWS)
    b = B.Board(ctx, every_s=60, mirror_s=300, port=None)
    mirrored = tmp_path / "remote" / "dash" / "state.json"
    b.tick()
    first = mirrored.stat().st_mtime_ns
    assert json.loads(mirrored.read_text(encoding="utf-8"))["step"] == 200
    metrics(ctx, ROWS + [{"step": 300, "loss": 6.5, "tok_s": 52000.0, "hours": 0.3}])
    time.sleep(0.05)
    b.tick()                                                        # written, not mirrored: 300 s have not passed
    assert json.load(open(b.local, encoding="utf-8"))["step"] == 300 and mirrored.stat().st_mtime_ns == first
    b.stop()                                                        # the end: mirrored whatever the interval
    assert json.loads(mirrored.read_text(encoding="utf-8"))["step"] == 300


def test_the_program_s_spend_before_this_job_is_the_ledger_s_on_the_remote(tmp_path):
    ctx = Ctx(tmp_path)
    (tmp_path / "remote" / "dash").mkdir(parents=True)
    (tmp_path / "remote" / "dash" / "ledger.json").write_text(json.dumps({"spent_before_usd": 41.5}), encoding="utf-8")
    b = B.Board(ctx, port=None)
    assert b.spent_before == 41.5 and b.write(NOW)["spend"]["program_usd"] == round(41.5 + 6.73, 2)


def test_a_failing_mirror_is_said_once_and_never_stops_the_kit(tmp_path, capsys):
    ctx = Ctx(tmp_path)

    def put(*a):
        raise OSError("the network is down")
    ctx.remote.put = put
    b = B.Board(ctx, mirror_s=0, port=None)
    b.tick()
    b.tick()
    assert os.path.exists(b.local) and capsys.readouterr().out.count("the mirror failed") == 1


def test_a_plan_without_dash_starts_nothing(tmp_path):
    assert B.start(Ctx(tmp_path)) is None and not (tmp_path / "work" / "dash").exists()
    B.stop(None)


def test_the_kit_s_hook_mirrors_the_last_state_when_the_session_ends(tmp_path):
    plan = json.load(open(ROOT / "validation" / "pod" / "kit_0144_plan.json", encoding="utf-8"))
    plan["dash"] = {"port": None, "every_s": 3600, "mirror_s": 3600}
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    (tmp_path / "remote").mkdir()                                   # the ceiling already spent: done() at once
    (tmp_path / "remote" / "pod_state.json").write_text(json.dumps({"done": [], "clock": {"used_h": 1.0}}),
                                                        encoding="utf-8")
    cmd = [sys.executable, "-u", str(KIT), "--smoke", "--plan", str(tmp_path / "plan.json"), "--work",
           str(tmp_path / "work"), "--remote", f"folder:{tmp_path / 'remote'}", "--ceiling", "1", "--kernel-tests"]
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=900)
    assert p.returncode == 4, (p.stdout + p.stderr)[-2000:]
    mirrored = tmp_path / "remote" / "dash" / "state.json"
    assert mirrored.exists(), (p.stdout + p.stderr)[-3000:]          # (once, 2026-12-31, not seen again: say why)
    st = json.loads(mirrored.read_text(encoding="utf-8"))
    assert S.check(st) == [] and st["spend"]["ceiling_usd"] == 1.0 and st["sample"] is False


def test_the_page_at_home_reads_the_mirror_from_s3_at_most_once_a_minute(tmp_path):
    import dash_sample
    import dash_view as V
    local = tmp_path / "launch.local.json"
    local.write_text(json.dumps({"bucket": "made-bucket"}), encoding="utf-8")
    assert V.s3_url("0144-s1", str(local)) == "s3://made-bucket/0144-s1/dash/state.json"
    assert V.s3_url("s3://other/0161-x/") == "s3://other/0161-x/dash/state.json"
    calls, t = [], [100.0]

    def run(cmd, **k):
        calls.append(cmd)
        with open(cmd[4], "w", encoding="utf-8") as f:
            json.dump(dict(dash_sample.sample_state(), step=len(calls), latest={"step": len(calls)}), f)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    get = V.from_s3("s3://made-bucket/0144-s1/dash/state.json", "cubby-launcher", "aws", 60, run, lambda: t[0])
    assert get()["step"] == 1 and get()["step"] == 1                # within the minute: no second fetch
    t[0] += 61
    assert get()["step"] == 2 and calls[0][:4] == ["aws", "s3", "cp", "s3://made-bucket/0144-s1/dash/state.json"]
    assert calls[0][5:7] == ["--profile", "cubby-launcher"]


def test_a_mirror_that_can_t_be_read_is_an_error_the_page_keeps_its_frame_on(tmp_path):
    import dash_view as V
    get = V.from_s3("s3://b/p/dash/state.json", "x", run=lambda cmd, **k: subprocess.CompletedProcess(
        cmd, 1, "", "An error occurred (AccessDenied)"))
    try:
        get()
        raise AssertionError("no error")
    except OSError as e:
        assert "AccessDenied" in str(e)
    try:
        V.main(["--s3", "0144-s1"])
        raise AssertionError("no refusal")
    except SystemExit as e:
        assert e.code == 2                                          # --s3 needs --profile


def test_a_box_sending_no_step_line_gets_it_from_the_newest_slots_records_on_s3(tmp_path):
    import dash_sample
    import dash_view as V
    rec = [{"step": 250, "loss": 6.17, "lr": 5e-4, "gnorm": 1.27, "tok_s": 18488.0, "tokens": 32768000, "hours": 0.49,
            "phase": "warm"}, {"step": 250, "val": {"_mix": 5.8955, "_copy": 12.47, "books": 6.61}}]
    calls = []

    def run(cmd, **k):
        calls.append(cmd)
        if cmd[2] == "ls":
            out = ("2026-12-31 07:01:00   10 0144-s1/runs/rate/k0144_rate_metrics.jsonl\n"
                   "2026-12-31 07:25:54 5542 0144-s1/runs/tied/k0144_tied_metrics.jsonl\n"
                   "2026-12-31 07:25:50   99 0144-s1/runs/tied/k0144_tied_slota.pt\n")
            return subprocess.CompletedProcess(cmd, 0, out, "")
        with open(cmd[4], "w", encoding="utf-8") as f:
            if cmd[3].endswith("state.json"):
                json.dump({k: v for k, v in dash_sample.sample_state().items() if k not in ("latest", "val_latest", "run")}, f)
            else:
                f.write("\n".join(json.dumps(r) for r in rec) + "\n")
        return subprocess.CompletedProcess(cmd, 0, "", "")
    st = V.from_s3("s3://made-bucket/0144-s1/dash/state.json", "cubby-launcher", "aws", 60, run, lambda: 0.0)()
    assert st["latest"]["phase"] == "warm" and st["latest"]["lr"] == 5e-4 and st["latest"]["step"] == 250
    assert st["val_latest"]["mix"] == 5.8955 and st["run"] == "tied" and st["latest_from"] == "2026-12-31 07:25:54"
    assert calls[2][3] == "s3://made-bucket/0144-s1/runs/tied/k0144_tied_metrics.jsonl"     # the newest records
