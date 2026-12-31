"""Order 0161's ruling 7 (Nick, 2026-12-31 02:18): the g6e.2xlarge, plan B, prepared offline. Its block and plan, its
pair in the launcher's policy, the build check told what an L40S is (the RTX PRO 6000's lines unchanged), and a shape
that doesn't fit in the card's memory written down as a result, with the largest micro that did."""
from __future__ import annotations

import ast
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))

import kit_0144_checks as K  # noqa: E402
import kit_0144_train as KT  # noqa: E402
import launch_0161 as L  # noqa: E402
import launch_0161_setup as SETUP  # noqa: E402
import pod_phases as P  # noqa: E402

BLOCKS = L.load_blocks()
RTX = {"driver": "570.86.15", "name": "NVIDIA RTX PRO 6000 Blackwell Server Edition", "torch": "2.7.0+cu128",
       "cuda": "12.8", "capability": [12, 0], "arch_list": ["sm_75", "sm_80", "sm_86", "sm_90", "sm_100", "sm_120"],
       "gib": 94.97, "matmul": True}
L40S = dict(RTX, name="NVIDIA L40S", capability=[8, 9], gib=44.4)          # the cu128 wheels name no sm_89


def test_plan_b_has_its_own_template_block_prefix_and_plan_and_the_g7e_s_are_as_they_were():
    tpl, block = BLOCKS["templates"]["gpu_g6e"], BLOCKS["blocks"]["rate_g6e"]
    assert tpl["type"] == "g6e.2xlarge" and tpl["name"] != BLOCKS["templates"]["gpu"]["name"]
    assert block["template"] == "gpu_g6e" and block["until"] == BLOCKS["blocks"]["rate"]["until"]
    prefixes = [b["prefix"] for b in BLOCKS["blocks"].values()]
    assert block["prefix"].startswith("0144-") and prefixes.count(block["prefix"]) == 1
    assert BLOCKS["templates"]["gpu"]["type"] == "g7e.2xlarge" and BLOCKS["blocks"]["rate"]["template"] == "gpu"
    g6e, g7e = L.load_plan(block), L.load_plan(BLOCKS["blocks"]["rate"])
    assert (g6e["usd_per_hour"], g6e["session_ceiling_usd"], g6e["until_wait_min"], g6e["card"]) == (2.24208, 20, 2, "l40s")
    assert {k for k in set(g6e) | set(g7e) if g6e.get(k) != g7e.get(k)} == {
        "_about", "_card", "_session_ceiling_usd", "_usd_per_hour", "card", "peak", "usd_per_hour", "hold", "_hold",
        "session_ceiling_usd"}
    assert g6e["peak"]["tflops"] == 362 and g6e["peak"]["checked"] is False and "peak" not in g7e   # from memory
    assert "card" not in g7e and g6e["dash"] == g7e["dash"] and g6e["base"]["CB_GEN_SET"] == g7e["base"]["CB_GEN_SET"]
    assert L.ceiling_hours(g6e) == pytest.approx(20 / 2.24208)
    assert g6e["hold"] is True and "hold" not in g7e and block["prefix"] == "0144-g6e-s2"   # Nick, 2026-12-31: a new session


def _policy() -> dict:
    v = dict(SETUP.NAMES, account="9" * 12, region="us-east-1", bucket="made-bucket", lt_cpu="lt-0a", lt_gpu="lt-0b",
             lt_gpu_g6e="lt-0c", **{f"type_{k}": t["type"] for k, t in BLOCKS["templates"].items()})
    return json.loads(SETUP.filled("policy_launcher.json", v))


def test_each_gpu_template_is_paired_with_its_own_type_alone():
    by = {s["Sid"]: s for s in _policy()["Statement"]}
    own = {s["Condition"]["ArnEquals"]["ec2:LaunchTemplate"].rsplit("/", 1)[1]: s["Condition"]["StringEquals"]["ec2:InstanceType"]
           for s in by.values() if s["Sid"].startswith("From") and s["Sid"].endswith("ItsOwnTypeOnDemandTagged")}
    assert own == {"lt-0a": "t3.large", "lt-0b": "g7e.2xlarge", "lt-0c": "g6e.2xlarge"}
    start = by["StartFromTheThreeTemplatesWhatTheTemplateNames"]
    assert [a.rsplit("/", 1)[1] for a in start["Condition"]["ArnEquals"]["ec2:LaunchTemplate"]] == ["lt-0a", "lt-0b", "lt-0c"]
    disk = by["ItsDiskItsInterfaceAndTheDefaultSubnets"]["Condition"]["ArnEquals"]["ec2:LaunchTemplate"]
    assert [a.rsplit("/", 1)[1] for a in disk] == ["lt-0a", "lt-0b", "lt-0c"]


def test_the_simulator_and_the_dry_run_ask_its_own_type_and_both_crossings():
    import dry_0161 as D
    cases = {c["id"]: c["want"] for c in json.load(open(POD / "launch_0161" / "sim_cases.json"))["cases"]}
    assert {k: cases[k] for k in ("start_gpu_g6e_template", "start_gpu_g6e_template_gpu_type",
                                  "start_gpu_template_gpu_g6e_type")} == {
        "start_gpu_g6e_template": "allowed", "start_gpu_g6e_template_gpu_type": "denied",
        "start_gpu_template_gpu_g6e_type": "denied"}
    dry = {c[0]: (c[2], c[3], c[5]) for c in D.CASES}
    assert dry["gpu_g6e_template"] == ("gpu_g6e", {}, "allowed")
    assert dry["gpu_g6e_template_gpu_type"] == ("gpu_g6e", {"type": "<type_gpu>"}, "denied")
    assert dry["gpu_template_gpu_g6e_type"] == ("gpu", {"type": "<type_gpu_g6e>"}, "denied")


class CopyAws:
    """The account's templates by name; records every call that changes something."""

    def __init__(self, have):
        self.have, self.changes = have, []

    def call(self, *args, parse=True):
        if args[:2] == ("ec2", "describe-launch-templates"):
            if args[3] not in self.have:
                raise SETUP.AwsError("An error occurred (InvalidLaunchTemplateName.NotFoundException): does not exist")
            return {"LaunchTemplates": [{"LaunchTemplateId": "lt-0x"}]}
        self.changes.append(args[:2])
        if args[:2] == ("ec2", "create-launch-template"):
            self.have[args[3]] = json.loads(args[5])
        return {}

    def template(self, name):                                       # as Aws.template: the data and its _version
        return dict(self.have[name], _version=1) if name in self.have else {}


def test_the_copy_is_the_g7e_template_in_every_line_but_its_type_and_touches_nothing_else():
    src = {"ImageId": "ami-0fedcba9876543210", "InstanceType": "g7e.2xlarge", "UserData": "eA==",
           "InstanceInitiatedShutdownBehavior": "terminate", "SecurityGroupIds": ["sg-0fedcba9876543210"],
           "TagSpecifications": [{"ResourceType": r, "Tags": [{"Key": "project", "Value": "cubby"}]}
                                 for r in ("instance", "volume", "network-interface")]}
    aws, said = CopyAws({"cubby-0161-gpu": dict(src)}), []
    SETUP.like(aws, BLOCKS, "gpu_g6e", "gpu", said.append)
    assert aws.changes == [("ec2", "create-launch-template")]         # nothing but the data EC2 takes is sent
    assert aws.have["cubby-0161-gpu-g6e"] == dict(src, InstanceType="g6e.2xlarge")
    assert aws.have["cubby-0161-gpu"] == src
    SETUP.like(aws, BLOCKS, "gpu_g6e", "gpu", said.append)             # run again: nothing to change
    assert aws.changes == [("ec2", "create-launch-template")] and "nothing changed" in said[-2]


def test_an_l40s_passes_its_own_lines_and_the_rtx_pro_6000_s_lines_do_not_loosen():
    assert K.build_failures(L40S, "l40s") == [] and K.build_failures(RTX) == [] == K.build_failures(RTX, "rtx_pro_6000")
    held = K.build_failures(L40S)                   # an L40S on the g7e's lines: its capability and memory fail
    assert len(held) == 2 and all("RTX PRO 6000" in f for f in held)  # (the cu128 wheel names sm_120 on any card)
    assert "12.0" in held[0] and "90" in held[1]
    assert any("sm_120" in f for f in K.build_failures(dict(L40S, arch_list=["sm_80", "sm_86"])))
    small = K.build_failures(dict(L40S, gib=30.0), "l40s")
    assert len(small) == 1 and "44" in small[0] and "L40S" in small[0]
    assert len(K.build_failures(dict(L40S, arch_list=["sm_90", "sm_100", "sm_120"]), "l40s")) == 1
    assert len(K.build_failures(RTX, "l40s")) == 1 and "8.9" in K.build_failures(RTX, "l40s")[0]
    assert len(K.build_failures(L40S, "a100")) == 1 and "no lines" in K.build_failures(L40S, "a100")[0]
    assert len(K.build_failures({}, "l40s")) == 6


def test_the_trainer_reads_an_l40s_peak_as_its_own_not_an_l4_s():
    tree = ast.parse((ROOT / "validation" / "train_base.py").read_text(encoding="utf-8"))
    peak = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") == "PEAK_TFLOPS")
    first = lambda name: next((v for k, v in peak.items() if k in name), None)   # noqa: E731 -- peak_flops' loop
    assert (first("NVIDIA L40S"), first("NVIDIA L4"), first("NVIDIA RTX PRO 6000 Blackwell Server Edition")) == (362, 121, 503)


class Ctx:
    def __init__(self, tmp, plan=None, until="rate", card="NVIDIA L40S"):
        self.smoke, self.card, self.until, self.logs, self.runs, self.work = False, None, until, str(tmp), str(tmp), str(tmp)
        self.state, self.plan, self.put = {"build": {"info": {"name": card}}}, plan or {}, []
        self.remote = self

    def get(self, *a):
        return None


ROW = "  micro {m:3d}: {ms:7.1f} ms/micro  {t:9,.0f} tok/s  MFU {mfu:5.1f}%  peak {gb:5.1f} GB  | 1000M params\n"


def _bench(monkeypatch, tmp, lines, code=0):
    def run(ctx, cmd, env, log, check=True):
        (tmp / log).write_text("".join(lines), encoding="utf-8")
        return code
    monkeypatch.setattr(P, "run", run)
    return P.bench_arm(Ctx(tmp), "rate_approved", {})


def test_a_made_out_of_memory_is_kept_with_the_largest_micro_that_ran(monkeypatch, tmp_path):
    rows = [ROW.format(m=4, ms=100, t=80000, mfu=30, gb=20.0), ROW.format(m=8, ms=190, t=86000, mfu=32, gb=38.0)]
    b = _bench(monkeypatch, tmp_path, rows + ["  micro  16: out of memory\n", "  micro  32: out of memory\n"])
    assert (b["micro"], b["oom"], b["largest_fit"]) == (8, [16, 32], 8)
    died = rows[:1] + ["Traceback (most recent call last):\n", "torch.OutOfMemoryError: CUDA out of memory. Tried\n"]
    assert _bench(monkeypatch, tmp_path, died, code=1)["oom"] == [8]   # an OOM the bench didn't catch, on the next micro
    with pytest.raises(P.NoFit) as e:
        _bench(monkeypatch, tmp_path, [f"  micro {m:3d}: out of memory\n" for m in (4, 8, 16, 32)])
    assert e.value.oom == [4, 8, 16, 32]
    with pytest.raises(SystemExit) as e:                                # a crash that is not memory stays a failure
        _bench(monkeypatch, tmp_path, rows[:1] + ["RuntimeError: something else\n"], code=1)
    assert not isinstance(e.value, P.NoFit) and "exit 1" in str(e.value)
    g7e = _bench(monkeypatch, tmp_path, rows)                           # no OOM: the record is as it was
    assert set(g7e) == {"micro", "tok_s", "mfu", "peak_gb", "rows"}


SHAPES = {"approved": {"CB_D": "1536"}, "fallback": {"CB_D": "1280"}, "approved_flex": {"CB_NO_FLEX": "0"}}


def _rate(monkeypatch, tmp, fits, until="rate", peak=None):
    benches = {"approved": 8, "fallback": 16, "approved_flex": 8}
    def bench(ctx, arm, env):
        name = arm[len("rate_"):]
        if name not in fits:
            raise P.NoFit(arm, [4, 8, 16, 32])
        m = benches[name]
        return {"micro": m, "tok_s": 1000.0 * m, "mfu": 0.3, "peak_gb": 40.0, "rows": [{"micro": m}]}
    resumed = []
    monkeypatch.setattr(KT.P, "bench_arm", bench)
    monkeypatch.setattr(KT, "env_for", lambda ctx, name, shape: {})
    monkeypatch.setattr(KT, "write_state", lambda *a: None)
    monkeypatch.setattr(KT, "resume_check", lambda ctx, n, s, m: resumed.append((n, m)) or {"passed": False})
    ctx = Ctx(tmp, plan={"rate": {"shapes": SHAPES}, **({"peak": peak} if peak else {})}, until=until)
    ctx.put = lambda *a: None
    return ctx, resumed


def test_a_shape_that_does_not_fit_is_a_result_and_the_resume_runs_at_the_first_that_does(monkeypatch, tmp_path):
    ctx, resumed = _rate(monkeypatch, tmp_path, fits={"fallback"}, peak={"tflops": 362, "checked": False})
    with pytest.raises(SystemExit, match="guard 3 failed at the fallback shape"):
        KT.rate(ctx)
    r = json.load(open(tmp_path / "rate.json", encoding="utf-8"))
    assert r["approved"] == {"fits": False, "oom": [4, 8, 16, 32], "largest_fit": None, "card": "NVIDIA L40S"}
    assert r["fallback"]["micro"] == 16 and resumed == [("fallback", 16)]
    assert r["card"] == "NVIDIA L40S" and all(v["card"] == "NVIDIA L40S" for k, v in r.items() if isinstance(v, dict)
                                              and k != "peak")
    assert r["peak"] == {"tflops": 362, "checked": False}             # the plan's peak and its source, beside the MFU


def test_no_shape_that_fits_ends_the_rate_block_with_rate_json_and_stops_a_longer_plan(monkeypatch, tmp_path):
    ctx, resumed = _rate(monkeypatch, tmp_path, fits=set())
    assert KT.rate(ctx) is None and resumed == []
    r = json.load(open(tmp_path / "rate.json", encoding="utf-8"))
    assert "peak" not in r                                             # a plan with no peak key (the g7e's) adds none
    assert r["resume"] == {"passed": None, "skipped": "no shape fits on the NVIDIA L40S", "card": "NVIDIA L40S"}
    ctx, _ = _rate(monkeypatch, tmp_path, fits=set(), until="")
    with pytest.raises(SystemExit, match="no shape fits"):
        KT.rate(ctx)


def test_on_the_g7e_the_resume_stays_at_the_first_shape(monkeypatch, tmp_path):
    ctx, resumed = _rate(monkeypatch, tmp_path, fits=set(SHAPES))
    with pytest.raises(SystemExit, match="guard 3 failed at the approved shape"):
        KT.rate(ctx)
    assert resumed == [("approved", 8)]


class VersionsAws:
    """IAM's policy versions, for `managed`: the calls it makes, in order."""

    def __init__(self, n):
        self.calls, self.versions = [], [{"VersionId": f"v{i}", "IsDefaultVersion": i == n} for i in range(1, n + 1)]

    def call(self, *args, parse=True):
        self.calls.append(args[:2])
        return {"Versions": self.versions} if args[1] == "list-policy-versions" else {}


@pytest.mark.parametrize("n", [2, 4])
def test_a_new_policy_version_keeps_every_old_one_under_iams_cap(n, monkeypatch):
    aws = VersionsAws(n)
    monkeypatch.setattr(SETUP, "has", lambda *a, **k: {"Policy": {}})
    monkeypatch.setattr(SETUP, "filled", lambda f, v: "{}")
    SETUP.managed(aws, {"account": "000000000000"}, "p", "policy_launcher.json", say=lambda *_: None)
    assert ("iam", "delete-policy-version") not in aws.calls and aws.calls[-1] == ("iam", "create-policy-version")


def test_at_iams_cap_only_the_oldest_non_default_version_goes(monkeypatch):
    aws, deleted = VersionsAws(5), []
    aws.versions[0]["IsDefaultVersion"], aws.versions[-1]["IsDefaultVersion"] = True, False   # v1 is the default
    real = aws.call
    aws.call = lambda *a, parse=True: deleted.append(a[a.index("--version-id") + 1]) if "delete-policy-version" in a \
        else real(*a, parse=parse)
    monkeypatch.setattr(SETUP, "has", lambda *a, **k: {"Policy": {}})
    monkeypatch.setattr(SETUP, "filled", lambda f, v: "{}")
    SETUP.managed(aws, {"account": "000000000000"}, "p", "policy_launcher.json", say=lambda *_: None)
    assert deleted == ["v2"]


def test_the_box_installs_the_tokenizers_the_suite_runs_with():
    """The first g6e box (2026-12-31) took tokenizers 1.0.1 unpinned: no ``Tokenizer.token_to_id``, so the bench died
    in ``_load_tokenizer`` before the card. The box's list pins the version that has it, the one tested here."""
    pins = [p for p in BLOCKS["gpu_pip"] if p.split("==")[0] == "tokenizers"]
    assert pins == ["tokenizers==0.23.2"]
    for line in BLOCKS["gpu_pip"]:                    # Cowork, 2026-12-31 04:34: every line pinned, none left to the day
        name, _, version = line.split()[0].partition("==")
        assert name and version and version[0].isdigit(), line
    tokenizers = pytest.importorskip("tokenizers")
    assert hasattr(tokenizers.Tokenizer, "token_to_id")
