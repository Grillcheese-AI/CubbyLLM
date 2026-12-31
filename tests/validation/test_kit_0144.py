"""Order 0144's run kit (``validation/pod/kit_0144*.py``) on the CPU: the build check refuses each wrong build in
words and ends the session before anything is fetched; the clock keeps the hours used across a restarted box, stops
the session at the ceiling and schedules the hard stop; the budget's alarms are at 50, 80 and 100%; the S3 remote
puts, gets, lists past a page and reads a missing key as missing (a fake client, no network); the pair's two arms
share every setting that fixes the batches; and the whole session runs end to end on a tiny shape (the smoke), the
resume check passing and both arms' finals and stable-phase ends on the remote."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))
KIT = POD / "kit_0144.py"

import kit_0144_checks as K  # noqa: E402
import kit_0144_train as KT  # noqa: E402
from pod_remote import S3Remote, open_remote  # noqa: E402

GOOD = {"driver": "570.86.15", "name": "NVIDIA RTX PRO 6000 Blackwell Server Edition", "torch": "2.7.0+cu128",
        "cuda": "12.8", "capability": [12, 0], "arch_list": ["sm_90", "sm_100", "sm_120"], "gib": 94.97, "matmul": True}


def test_a_right_build_passes_and_each_wrong_one_fails_in_words():
    assert K.build_failures(GOOD) == []
    cases = {"driver": ("560.35.03", "R570"), "cuda": ("12.6", "12.8"), "capability": ([9, 0], "12.0"),
             "arch_list": (["sm_80", "sm_90"], "sm_120"), "gib": (79.6, "90"),
             "matmul": ("RuntimeError: no kernel image is available for execution on the device", "matmul")}
    for key, (bad, word) in cases.items():
        fails = K.build_failures(dict(GOOD, **{key: bad}))
        assert len(fails) == 1 and word in fails[0], (key, fails)
    assert len(K.build_failures({})) == 6                       # nothing read: every check fails, none passes silently


def test_the_clock_keeps_the_hours_used_across_a_restart_and_leaves_the_reserve():
    import time
    state = {}
    c = K.Clock(state, ceiling_usd=10.0, usd_per_hour=2.0, reserve_h=0.5, booted=("box-1", time.time()))
    assert c.hours == pytest.approx(5.0) and c.left_h() == pytest.approx(4.5, abs=1e-3)
    state["clock"]["used_h"] = 4.6                              # the box trained 4.6 h, wrote it, then was lost
    again = K.Clock(state, 10.0, 2.0, 0.5, booted=("box-2", time.time()))
    assert again.left_h() < 0                                   # no phase starts: only the last upload is left
    assert again.os_stop_minutes() in (23, 24)                  # the hard stop is the ceiling's end, reserve included
    assert K.schedule_os_stop(24, dry=True) == ["sudo", "shutdown", "-h", "+24"]


def test_a_box_counts_from_its_boot_and_a_restart_on_it_counts_nothing_twice():
    import time
    state = {"clock": {"used_h": 2.0}}                          # two hours on the boxes before this one
    c = K.Clock(state, 10.0, 1.0, 0.0, booted=("box-2", time.time() - 1800))
    assert c.used_h() == pytest.approx(2.5, abs=1e-3)           # its half hour since boot is billed too
    c.tick()
    again = K.Clock(state, 10.0, 1.0, 0.0, booted=("box-2", time.time() - 1800))   # the kit restarted on the same box
    assert again.used_h() == pytest.approx(2.5, abs=1e-3)
    third = K.Clock(state, 10.0, 1.0, 0.0, booted=("box-3", time.time() - 600))    # a new box after it
    assert third.used_h() == pytest.approx(2.5 + 1 / 6, abs=1e-3)


def test_the_budget_has_three_alarms_and_names_no_account_or_address(tmp_path):
    paths = K.budget_files(800, str(tmp_path))
    budget = json.loads(pathlib.Path(paths["budget"]).read_text(encoding="utf-8"))
    alarms = json.loads(pathlib.Path(paths["alarms"]).read_text(encoding="utf-8"))
    assert budget["BudgetLimit"] == {"Amount": "800.00", "Unit": "USD"} and budget["BudgetType"] == "COST"
    assert "CostTypes" not in budget and "CostFilters" not in budget              # the deprecated fields
    assert [a["Notification"]["Threshold"] for a in alarms] == [50.0, 80.0, 100.0]
    assert {a["Notification"]["ThresholdType"] for a in alarms} == {"PERCENTAGE"}
    assert "<account id>" in paths["command"] and all(a["Subscribers"][0]["Address"] == "<your address>" for a in alarms)


def test_the_code_archive_is_one_commit_without_the_logs_and_its_sha256_checks(tmp_path):
    """The box gets the code from S3, not GitHub: one commit's tree, the logs left out, the commit in the header."""
    import hashlib
    import tarfile
    repo = tmp_path / "repo"
    (repo / "validation" / "logs").mkdir(parents=True)
    (repo / "validation" / "logs" / "big.json").write_text("{}")
    (repo / "validation" / "run.py").write_text("print(1)\n")
    (repo / "tracked_later.py").write_text("x = 1\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(git + ["-C", str(repo), "add", "validation"], check=True)
    subprocess.run(git + ["-C", str(repo), "commit", "-q", "-m", "one"], check=True)
    subprocess.run(git + ["-C", str(repo), "add", "tracked_later.py"], check=True)   # in the index, not the commit
    c = K.code_files("HEAD", str(tmp_path / "out"), repo=str(repo))
    with tarfile.open(c["archive"]) as t:
        names = [m.name for m in t.getmembers() if m.isfile()]
        assert t.pax_headers.get("comment") == c["commit"]                         # git get-tar-commit-id's field
    assert names == ["validation/run.py"]
    digest = hashlib.sha256(pathlib.Path(c["archive"]).read_bytes()).hexdigest()
    line = pathlib.Path(c["archive"] + ".sha256").read_text(encoding="utf-8")
    assert digest == c["sha256"] and line == f"{digest}  {pathlib.Path(c['archive']).name}\n"
    assert "s3://<bucket>/<prefix>/code/" in c["upload"]


def test_the_lifecycle_expires_the_inputs_never_the_weights_and_aborts_partial_uploads(tmp_path):
    lc = K.lifecycle_files("/0144-s1/", str(tmp_path), days=14)
    rules = json.loads(pathlib.Path(lc["lifecycle"]).read_text(encoding="utf-8"))["Rules"]
    expire = [r for r in rules if "Expiration" in r]
    assert [(r["Filter"]["Prefix"], r["Expiration"]["Days"]) for r in expire] == [("0144-s1/inputs/", 14)]
    abort = [r for r in rules if "AbortIncompleteMultipartUpload" in r]
    assert [(r["Filter"]["Prefix"], r["AbortIncompleteMultipartUpload"]["DaysAfterInitiation"]) for r in abort] == \
        [("0144-s1/", 1)]
    assert {r["Status"] for r in rules} == {"Enabled"} and len({r["ID"] for r in rules}) == 2
    assert "get-bucket-lifecycle-configuration" in lc["check"] and "<bucket>" in lc["command"]
    with pytest.raises(ValueError):
        K.lifecycle_files("", str(tmp_path))


class FakeS3:
    """A bucket in a dict, paged two keys at a time, a missing key raising as botocore's 404 does."""

    def __init__(self):
        self.objects, self.calls = {}, []

    def upload_file(self, local, bucket, key):
        self.objects[(bucket, key)] = pathlib.Path(local).read_bytes()

    def download_file(self, bucket, key, local):
        if (bucket, key) not in self.objects:
            raise Exception("An error occurred (404) when calling the HeadObject operation: Not Found")
        pathlib.Path(local).write_bytes(self.objects[(bucket, key)])

    def list_objects_v2(self, Bucket, Prefix="", MaxKeys=2, ContinuationToken=None):
        keys = sorted(k for b, k in self.objects if b == Bucket and k.startswith(Prefix))
        start = int(ContinuationToken or 0)
        page = keys[start:start + min(MaxKeys, 2)]
        out = {"Contents": [{"Key": k} for k in page], "KeyCount": len(page)}
        if start + len(page) < len(keys):
            out.update(IsTruncated=True, NextContinuationToken=str(start + len(page)))
        return out


def test_the_s3_remote_puts_gets_lists_past_a_page_and_reads_a_missing_key_as_missing(tmp_path):
    s3 = FakeS3()
    r = S3Remote("s3://cubby-runs/0144", client=s3)
    assert r.name() == "s3://cubby-runs/0144" and r.kind == "s3"
    for i in range(5):
        f = tmp_path / f"f{i}.bin"
        f.write_bytes(bytes([i]) * 10)
        r.put(str(f), f"runs/tied/f{i}.bin")
    assert ("cubby-runs", "0144/runs/tied/f3.bin") in s3.objects
    assert r.listing() == [f"runs/tied/f{i}.bin" for i in range(5)]            # three pages of two
    assert r.exists("runs/tied/f4.bin") and not r.exists("runs/tied/f4") and not r.exists("runs/tied/f9.bin")
    out = r.get("runs/tied/f2.bin", str(tmp_path / "back" / "f2.bin"))
    assert pathlib.Path(out).read_bytes() == bytes([2]) * 10
    with pytest.raises(FileNotFoundError):
        r.get("runs/tied/nope.bin", str(tmp_path / "nope.bin"))
    with pytest.raises(SystemExit):
        S3Remote("s3:///no-bucket", client=s3)


def test_open_remote_reads_an_s3_location_and_the_kit_never_carries_keys():
    import pod_remote
    assert open_remote("folder:x").kind == "folder"
    src = (POD / "pod_remote.py").read_text(encoding="utf-8") + (POD / "kit_0144.py").read_text(encoding="utf-8")
    assert "aws_access_key_id" not in src and "AWS_SECRET" not in src            # the instance's role, never a key
    assert pod_remote.S3Remote.__init__.__defaults__ == (None,)


class _Ctx:
    def __init__(self, tmp, plan):
        self.plan, self.state, self.manifest, self.inputs = plan, {"kernels": {"CB_FUSED_CE": "off (tests failed, exit 1)"}}, \
            {"named": {"corpus": "corpus"}}, str(tmp / "inputs")
        self.tmp = tmp

    def path(self, key):
        return os.path.join(self.inputs, self.manifest["named"][key])

    def run_dir(self, arm):
        return str(self.tmp / "runs" / arm)


def test_the_pairs_arms_share_every_setting_that_fixes_the_batches(tmp_path):
    plan = json.loads((POD / "kit_0144_plan.json").read_text(encoding="utf-8"))
    ctx = _Ctx(tmp_path, plan)
    settings = {"CB_STEPS": "1000", "CB_MICRO": "16", **plan["fixed"]}
    envs = {a: KT.env_for(ctx, a, shape, settings) for a, shape in plan["pair"]["arms"].items()}
    assert set(envs) == {"tied", "separate"}
    for k in KT.SAME:
        assert len({e[k] for e in envs.values()}) == 1, k
    assert envs["tied"]["CB_TIE_EMBED"] == "1" and envs["separate"].get("CB_TIE_EMBED", "0") == "0"
    differ = {k for k in set(envs["tied"]) | set(envs["separate"]) if envs["tied"].get(k) != envs["separate"].get(k)}
    assert differ == {"CB_TIE_EMBED", "CB_DRIVE_DIR", "CB_LOCAL_DIR", "CB_NAME"}   # the tie, and where each one writes
    assert all(e["CB_CARD_LOCK"] == "0" and e["CB_FUSED_CE"] == "0" for e in envs.values())   # a failed kernel stays off


def kit(tmp_path, *extra, env=None):
    cmd = [sys.executable, "-u", str(KIT), "--smoke", "--work", str(tmp_path / "work"), "--remote",
           f"folder:{tmp_path / 'remote'}", "--kernel-tests", *extra]
    return subprocess.run(cmd, cwd=str(ROOT), env=env or dict(os.environ), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800)


def state_of(tmp_path):
    return json.loads((tmp_path / "remote" / "pod_state.json").read_text(encoding="utf-8"))


def test_a_wrong_build_ends_the_session_before_anything_is_fetched(tmp_path):
    p = kit(tmp_path, "--ceiling", "1", "--card", json.dumps(dict(GOOD, driver="550.54.15", cuda="12.4")))
    assert p.returncode != 0 and "the build check failed" in p.stdout + p.stderr
    st = state_of(tmp_path)
    assert len(st["build"]["failures"]) == 2 and st["done"] == ["self"] and st["os_stop"]["minutes"] > 0   # stop first


def test_a_spent_ceiling_starts_no_phase_and_sends_the_outputs_up(tmp_path):
    (tmp_path / "remote").mkdir()                               # a box restarted after the earlier ones used the hour
    (tmp_path / "remote" / "pod_state.json").write_text(json.dumps({"done": [], "clock": {"used_h": 1.0}}), encoding="utf-8")
    p = kit(tmp_path, "--ceiling", "1")
    assert p.returncode == 4, p.stdout[-2000:]
    st = state_of(tmp_path)
    assert st["done"] == [] and st.get("finished") and "rate" not in st and st["os_stop"]["minutes"] == 1
    assert (tmp_path / "remote" / "logs").is_dir()


@pytest.mark.skipif(os.environ.get("CB_POD_TESTS") == "0", reason="CB_POD_TESTS=0")
def test_the_whole_session_runs_on_a_tiny_shape(tmp_path):
    p = kit(tmp_path, "--ceiling", "1")
    assert p.returncode == 0, (p.stdout + p.stderr)[-3000:]
    st, remote = state_of(tmp_path), tmp_path / "remote"
    assert st["done"] == ["self", "build", "fetch", "kernels", "rate", "flex", "pair", "trunk_step", "trunk", "qfhrr", "facts", "done"]
    assert "no flex shape" in st["flex"]["skipped"]             # the tiny plan benches no flex shape
    assert "no flex shape" in st["trunk_step"]["skipped"]
    assert "did not run whole" in st["trunk"]["skipped"]        # no gradient check held: no trunk starts
    assert st["os_stop"]["cmd"].startswith("sudo shutdown -h +") and st["os_stop"]["minutes"] in (59, 60)
    r = st["rate"]
    assert {"approved", "fallback"} <= set(r) and r["resume"]["passed"], r["resume"]
    assert r["resume"]["resumed_at"] >= 2 and r["resume"]["finite"] and r["resume"]["falling"]
    pr = st["pair"]
    assert pr["done"] == ["tied", "separate"] and pr["settings"]["CB_STEPS"] == "8"
    for arm in ("tied", "separate"):
        assert (remote / "runs" / arm / f"k0144_{arm}_final.pt").exists()
        assert (remote / "runs" / arm / f"k0144_{arm}_stable_end.pt").exists() and arm in st["stable_end_uploaded"]
    phases = {}
    for arm in ("tied", "separate"):                            # the same schedule at every step
        rows = [json.loads(x) for x in (tmp_path / "work" / "runs" / arm / f"k0144_{arm}_metrics.jsonl").read_text(
            encoding="utf-8").splitlines() if x.strip()]
        phases[arm] = [(x["step"], x.get("lr")) for x in rows if "loss" in x]
    assert phases["tied"] == phases["separate"] and len(phases["tied"]) == 8
    q = st["qfhrr"]                                             # order 0146's block, at the smoke's shape
    assert q["done"] == ["q_ctl_s0", "q_c03_s0", "q_fc_s0", "q_read_tied", "q_u_s0"] and not q["dropped"]
    assert q["settings"]["CB_STEPS"] == "6" and q["lambda_u"]["value"] == 0.3
    for name in q["done"]:
        for out in ("read_dev.json", "read_held.json", "bpc.json"):
            assert (remote / "runs" / name / out).exists(), (name, out)
    dev = json.loads((remote / "runs" / "q_c03_s0" / "read_dev.json").read_text(encoding="utf-8"))
    tied = json.loads((remote / "runs" / "q_read_tied" / "read_dev.json").read_text(encoding="utf-8"))
    assert dev["arm"] == "C" and tied["arm"] == "control" and dev["mentions_sha"] == tied["mentions_sha"]
    ctl = json.loads((remote / "runs" / "q_ctl_s0" / "read_dev.json").read_text(encoding="utf-8"))
    assert dev["seen"]["from"] == "own" and tied["seen"]["from"] == "k0144_q_fc_s0_final.pt"   # Cowork, 07:13
    assert ctl["seen"]["from"] == "k0144_q_c03_s0_final.pt" and ctl["seen"]["sha"] == dev["seen"]["sha"]
    assert q["trained"] == q["done"] and set(q["seen_sha"]) == set(q["done"]) and not q.get("seen_differs")
    assert len(set(q["seen_sha"].values())) == 1 and not q.get("seen_fallback")      # one seed, one shape: one seen
    f = st["facts"]                                             # arm B's block, on the smoke's go (Cowork, 07:35)
    assert f["done"] == ["q_b_s0", "q_bd_s0"] and not f["dropped"] and "skipped" not in f
    assert f["settings"] == q["settings"] and f["lambda_u"] == q["lambda_u"]
    for name, arm in zip(f["done"], ("B", "BD")):
        slots = json.loads((remote / "runs" / name / "slots.json").read_text(encoding="utf-8"))
        assert slots["arm"] == arm and set(slots["held"]) == {"subject", "relation", "object"}, slots
        assert (remote / "runs" / name / "bpc.json").exists()
