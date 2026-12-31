"""Order 0161's test 5b, offline (``validation/pod/sim_0161.py``; AWS stubbed, no call made): the cases cover Code
M's four groups of note 3 and the budget's deny, every placeholder is filled from what the run reads, the reading
of the simulator's answer, the results masked, and a root sign-in refused."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import sim_0161 as S  # noqa: E402

SPEC = S.load_cases()
ACCOUNT = "9" * 12
V = dict(S.SETUP.NAMES, account=ACCOUNT, region="us-east-1", bucket="made-bucket-for-tests", type_cpu="t3.large",
         type_gpu="g7e.2xlarge", lt_cpu="lt-0aaaaaaaaaaaaaaaa", lt_gpu="lt-0bbbbbbbbbbbbbbbb",
         type_gpu_g6e="g6e.2xlarge", lt_gpu_g6e="lt-0cccccccccccccccc")
IDS = {"cubby-0161-cpu": V["lt_cpu"], "cubby-0161-gpu": V["lt_gpu"], "cubby-0161-gpu-g6e": V["lt_gpu_g6e"]}


class FakeAws:
    """sts, the templates' ids and the simulator; ``answers`` gives each simulated case its decision, in order."""

    def __init__(self, answers, arn=f"arn:aws:iam::{ACCOUNT}:user/nick"):
        self.answers, self.arn, self.calls, self.bodies = list(answers), arn, [], []

    def call(self, *args, parse=True):
        self.calls.append(args[:2])
        if args[:2] == ("sts", "get-caller-identity"):
            return {"Account": ACCOUNT, "Arn": self.arn}
        if args[:2] == ("ec2", "describe-launch-templates"):
            return {"LaunchTemplates": [{"LaunchTemplateId": IDS[args[3]]}]}
        assert args[0] == "iam" and args[2] == "--cli-input-json", args
        body = json.load(open(args[3][len("file://"):], encoding="utf-8"))
        self.bodies.append((args[1], body))
        d = self.answers.pop(0)
        return {"EvaluationResults": [{"EvalActionName": body["ActionNames"][0], "EvalResourceName": "*",
                                       "EvalDecision": d, "ResourceSpecificResults": [
                                           {"EvalResourceName": r, "EvalResourceDecision": d} for r in body["ResourceArns"]]}]}


def _decisions():
    return ["allowed" if c["want"] == "allowed" else "implicitDeny" for c in SPEC["cases"]]


def _main(tmp_path, aws):
    out = tmp_path / "sim.json"
    code = S.main(["--profile", "nick", "--bucket", V["bucket"], "--out", str(out)], aws=aws)
    return code, out


def test_the_cases_cover_note_3_s_four_groups_and_the_budget():
    by = {}
    for c in SPEC["cases"]:
        by[c["group"]] = by.get(c["group"], 0) + 1
        assert c["want"] in ("allowed", "denied") and c["why"]
    assert by == {"start": 15, "end": 11, "read": 12, "other": 19, "budget": 4, "next": 8}   # next: Cowork 05:21
    assert len({c["id"] for c in SPEC["cases"]}) == len(SPEC["cases"]) == 69


def test_every_placeholder_is_filled_from_what_the_run_reads():
    for c in SPEC["cases"]:
        body = S.request(SPEC, c, V)
        assert "<" not in json.dumps(body) and all(r == "*" or r.startswith("arn:aws:") for r in body["ResourceArns"])
    assert "<" not in S.SETUP.filled("policy_launcher.json", V)


def test_the_cases_hold_no_account_id_no_bucket_and_no_key():
    text = pathlib.Path(S.CASES).read_text(encoding="utf-8")
    assert not re.search(r"(?<!\d)\d{12}(?!\d)", text) and not re.search(r"AKIA|ASIA|aws_secret", text)
    assert set(re.findall(r"arn:aws:s3:::([^/\"]+)", text)) == {"<bucket>", "another-bucket"}


def test_a_case_s_base_is_under_it_and_its_own_keys_over_it():
    cases = {c["id"]: c for c in SPEC["cases"]}
    spot = {e["ContextKeyName"]: e["ContextKeyValues"][0] for e in S.request(SPEC, cases["start_gpu_spot"], V)["ContextEntries"]}
    assert spot["ec2:InstanceMarketType"] == "spot" and spot["ec2:InstanceType"] == "g7e.2xlarge"
    assert spot["ec2:LaunchTemplate"].endswith(V["lt_gpu"]) and spot["aws:RequestTag/project"] == "cubby"
    none = S.request(SPEC, cases["start_no_template"], V)
    assert not any(e["ContextKeyName"].startswith("ec2:") and "Template" in e["ContextKeyName"] for e in none["ContextEntries"])
    assert not any("launch-template" in r for r in none["ResourceArns"])


def test_a_case_is_allowed_only_when_every_resource_is():
    def ans(*ds):
        return {"EvaluationResults": [{"EvalDecision": "allowed", "ResourceSpecificResults":
                                       [{"EvalResourceName": str(i), "EvalResourceDecision": d} for i, d in enumerate(ds)]}]}
    assert S.decision(ans("allowed", "allowed"))[0] == "allowed"
    assert S.decision(ans("allowed", "implicitDeny"))[0] == "denied"
    assert S.decision(ans("explicitDeny"))[0] == "denied" and S.decision({})[0] == "denied"


def test_every_case_as_wanted_exits_0_and_the_results_are_masked(tmp_path):
    aws = FakeAws(_decisions())
    code, out = _main(tmp_path, aws)
    text = out.read_text(encoding="utf-8")
    got = json.loads(text)
    assert code == 0 and got["cases"] == got["as_wanted"] == 69 and got["not_as_wanted"] == []
    for secret in (ACCOUNT, V["bucket"], V["lt_cpu"], V["lt_gpu"], V["lt_gpu_g6e"]):
        assert secret not in text
    assert "<account>" in text and "<bucket>" in text


def test_the_budget_s_cases_simulate_the_policy_files_with_and_without_the_deny(tmp_path):
    aws = FakeAws(_decisions())
    _main(tmp_path, aws)
    custom = [b for kind, b in aws.bodies if kind == "simulate-custom-policy"]
    assert len(custom) == 8 and all("<" not in p for b in custom for p in b["PolicyInputList"])
    assert sum("TheBudgetIsSpentNoBoxStarts" in "".join(b["PolicyInputList"]) for b in custom) == 3
    assert sum("NoLineNoCode" in "".join(b["PolicyInputList"]) for b in custom) == 4     # the box role's, Cowork 05:21
    principal = [b for kind, b in aws.bodies if kind == "simulate-principal-policy"]
    assert len(principal) == 61 and {b["PolicySourceArn"] for b in principal} == {f"arn:aws:iam::{ACCOUNT}:user/cubby-launcher"}


def test_a_case_not_as_wanted_exits_1_and_is_named(tmp_path):
    aws = FakeAws(["allowed"] * len(SPEC["cases"]))
    code, out = _main(tmp_path, aws)
    got = json.loads(out.read_text(encoding="utf-8"))
    assert code == 1 and set(got["not_as_wanted"]) == {c["id"] for c in SPEC["cases"] if c["want"] == "denied"}


def test_a_root_sign_in_is_refused_and_nothing_is_written(tmp_path):
    aws = FakeAws([], arn=f"arn:aws:iam::{ACCOUNT}:root")
    code, out = _main(tmp_path, aws)
    assert code == 2 and not out.exists() and aws.calls == [("sts", "get-caller-identity")]


def test_the_bucket_is_read_from_the_local_file_when_not_given(tmp_path, monkeypatch):
    local = tmp_path / "launch_0161.local.json"
    monkeypatch.setattr(S.L, "LOCAL", str(local))
    out = tmp_path / "sim.json"
    assert S.main(["--profile", "nick", "--out", str(out)], aws=FakeAws([])) == 2 and not out.exists()
    local.write_text(json.dumps({"admin_profile": "nick", "region": "us-east-1", "bucket": V["bucket"]}), encoding="utf-8")
    assert S.main(["--profile", "nick", "--out", str(out)], aws=FakeAws(_decisions())) == 0
    assert V["bucket"] not in out.read_text(encoding="utf-8")


def test_file_only_puts_the_cases_named_to_the_policy_file_alone(tmp_path):
    ids = ["start_cpu_template", "start_gpu_template", "start_cpu_template_gpu_type"]
    want = {c["id"]: c["want"] for c in SPEC["cases"]}
    aws = FakeAws(["allowed" if want[i] == "allowed" else "implicitDeny" for i in ids])
    out = tmp_path / "sim.json"
    code = S.main(["--profile", "nick", "--bucket", V["bucket"], "--out", str(out), "--file-only", "--only",
                   ",".join(ids)], aws=aws)
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and rep["on"] == "policy_launcher.json alone" and [r["id"] for r in rep["results"]] == ids
    assert [k for k, _ in aws.bodies] == ["simulate-custom-policy"] * 3
    assert all(len(b["PolicyInputList"]) == 1 and "PolicySourceArn" not in b for _, b in aws.bodies)


def test_an_unknown_case_is_refused_before_any_call(tmp_path):
    aws = FakeAws([])
    code = S.main(["--profile", "nick", "--bucket", V["bucket"], "--out", str(tmp_path / "x.json"), "--only",
                   "no_such_case"], aws=aws)
    assert code == 2 and aws.calls == [] and not (tmp_path / "x.json").exists()
