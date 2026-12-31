"""Order 0161's dry run as the launcher (``validation/pod/dry_0161.py``), offline: AWS stubbed, no call made. The cases
are the start cases a request can express, each beside its simulator case; every request is a dry run of ``up``'s
request; EC2's answer is read from its code alone; a sign-in that is not the launcher's is refused before a request;
nothing written holds an id."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import dry_0161 as D  # noqa: E402
from launch_0161_aws import AwsError  # noqa: E402

ACCOUNT = "9" * 12
TAGS = [{"ResourceType": r, "Tags": [{"Key": "project", "Value": "cubby"}]} for r in ("instance", "volume")]
DATA = {"cubby-0161-cpu": {"ImageId": "ami-0123456789abcdef0", "SecurityGroupIds": ["sg-0123456789abcdef0"],
                           "TagSpecifications": TAGS},
        "cubby-0161-gpu": {"ImageId": "ami-0fedcba9876543210", "SecurityGroupIds": ["sg-0fedcba9876543210"],
                           "TagSpecifications": TAGS},
        "cubby-0161-gpu-g6e": {"ImageId": "ami-0fedcba9876543210", "SecurityGroupIds": ["sg-0fedcba9876543210"],
                               "TagSpecifications": TAGS}}
OTHER = ["--other-image", "ami-0aaaaaaaaaaaaaaa1", "--other-group", "sg-0aaaaaaaaaaaaaaa1"]
WANT = {c[0]: c[5] for c in D.CASES}


class FakeAws:
    def __init__(self, arn=f"arn:aws:iam::{ACCOUNT}:user/cubby-launcher", codes=None, asked=None):
        self.arn, self.codes, self.runs = arn, codes or {}, []
        self.asked = asked or [c[0] for c in D.CASES]

    def call(self, *args, parse=True):
        if args[:2] == ("sts", "get-caller-identity"):
            return {"Account": ACCOUNT, "Arn": self.arn}
        assert args[:3] == ("ec2", "run-instances", "--dry-run"), args
        self.runs.append(args)
        case = self.asked[len(self.runs) - 1]
        code = self.codes.get(case, "DryRunOperation" if WANT[case] == "allowed" else "UnauthorizedOperation")
        raise AwsError(f"aws ec2 run-instances failed: An error occurred ({code}) when calling the RunInstances "
                       f"operation: Encoded authorization failure message: (not kept)")

    def template(self, name):
        return DATA[name]


def _main(tmp_path, aws, sim=None, other=OTHER):
    out, s = tmp_path / "dry.json", tmp_path / "sim.json"
    s.write_text(json.dumps({"results": [{"id": k, "got": v} for k, v in (sim or {}).items()]}), encoding="utf-8")
    return D.main(["--profile", "launcher", "--sim", str(s), "--out", str(out), *other], aws=aws), out


def test_the_cases_are_the_start_cases_a_request_can_express():
    ids = {c[0] for c in D.CASES}
    assert {"cpu_template", "gpu_template", "cpu_template_gpu_type", "gpu_template_cpu_type", "cpu_other_type",
            "gpu_other_type", "gpu_no_project_tag", "no_template"} <= ids
    cases = {c["id"] for c in json.load(open(ROOT / "validation/pod/launch_0161/sim_cases.json"))["cases"]}
    assert all(c[1] in cases for c in D.CASES if c[1])
    assert [c[0] for c in D.CASES if c[5] == "allowed"] == ["cpu_template", "gpu_template", "gpu_no_project_tag",
                                                                 "gpu_one_other_tag", "gpu_g6e_template"]
    one = next(c for c in D.CASES if c[0] == "gpu_one_other_tag")
    assert one[4] == {"order": "x"} and one[5] == "allowed"          # Cowork, 00:29: tagged by the template


def test_every_request_is_a_dry_run_of_up_s_request_with_its_one_change():
    req = {c[0]: D.request(c) for c in D.CASES}
    assert all(r[:3] == ["ec2", "run-instances", "--dry-run"] for r in req.values())
    assert "--instance-type" not in req["cpu_template"] and "--instance-type" not in req["gpu_template"]
    assert req["cpu_template_gpu_type"][req["cpu_template_gpu_type"].index("--instance-type") + 1] == "<type_gpu>"
    assert req["gpu_template_cpu_type"][req["gpu_template_cpu_type"].index("--instance-type") + 1] == "<type_cpu>"
    assert "--launch-template" not in req["no_template"] and "--image-id" in req["no_template"]
    assert all(r[-3:] == [f"ResourceType={x},Tags=[{{Key=block,Value=dry-run}},{{Key=order,Value=0161}},"
                          f"{{Key=project,Value=cubby}}]" for x in ("instance", "volume", "network-interface")]
               for k, r in req.items() if k not in ("gpu_no_project_tag", "gpu_other_project_tag", "gpu_one_other_tag"))
    assert req["gpu_one_other_tag"][-3] == "ResourceType=instance,Tags=[{Key=order,Value=x}]"
    assert not any("project" in x for x in req["gpu_no_project_tag"])


def test_ec2_s_code_alone_is_read_and_nothing_written_holds_an_id(tmp_path):
    aws = FakeAws(codes={"gpu_spot": "InvalidParameterCombination"})
    code, out = _main(tmp_path, aws, sim={"start_cpu_template": "allowed", "start_gpu_spot": "denied"})
    rep = json.loads(out.read_text(encoding="utf-8"))
    by = {r["id"]: r for r in rep["results"]}
    assert code == 1 and rep["not_as_wanted"] == ["gpu_spot"] and by["gpu_spot"]["ec2"] == "error"
    assert by["gpu_spot"]["code"] == "InvalidParameterCombination" and by["cpu_template"]["ec2"] == "allowed"
    assert rep["simulated"] == 2 and rep["agrees_with_the_simulator"] == 1
    text = out.read_text(encoding="utf-8")
    assert not D.IDS.search(text) and "ami-" not in text and "sg-0" not in text and ACCOUNT not in text
    assert rep["templates_own_tags"]["gpu"] == {"instance": {"project": "cubby"}, "volume": {"project": "cubby"}}
    sent = {c[0]: r for c, r in zip(D.CASES, aws.runs)}
    assert "ami-0aaaaaaaaaaaaaaa1" in sent["gpu_image_given"] and "sg-0aaaaaaaaaaaaaaa1" in sent["gpu_group_given"]
    assert "ami-0fedcba9876543210" in sent["no_template"]           # no template: the GPU template's image
    assert "LaunchTemplateName=cubby-0161-cpu,Version=$Default" in sent["cpu_template"]


def test_every_case_as_wanted_exits_0(tmp_path):
    code, out = _main(tmp_path, FakeAws())
    assert code == 0 and json.loads(out.read_text(encoding="utf-8"))["as_wanted"] == len(D.CASES)


def test_a_sign_in_that_is_not_the_launcher_s_is_refused_before_a_request(tmp_path):
    for arn in (f"arn:aws:iam::{ACCOUNT}:root", f"arn:aws:iam::{ACCOUNT}:user/nick-admin"):
        aws = FakeAws(arn=arn)
        code, out = _main(tmp_path, aws)
        assert code == 2 and aws.runs == [] and not out.exists()


def test_without_another_image_and_group_those_two_cases_are_not_asked(tmp_path):
    asked = [c[0] for c in D.CASES if c[0] not in ("gpu_image_given", "gpu_group_given")]
    aws = FakeAws(asked=asked)
    code, out = _main(tmp_path, aws, other=[])
    by = {r["id"]: r for r in json.loads(out.read_text(encoding="utf-8"))["results"]}
    assert code == 1 and by["gpu_image_given"]["ec2"] == by["gpu_group_given"]["ec2"] == "not asked"
    assert len(aws.runs) == len(D.CASES) - 2


def test_an_aws_failure_keeps_its_code_and_drops_ec2_s_encoded_message():
    import launch_0161_aws as A
    blob = "x" * 3000
    w = A.words(f"An error occurred (UnauthorizedOperation) when calling the RunInstances operation: You are not "
                f"authorized to perform this operation. Encoded authorization failure message: {blob}\n")
    assert "(UnauthorizedOperation)" in w and blob[:50] not in w and w.endswith("message: (not kept)")
