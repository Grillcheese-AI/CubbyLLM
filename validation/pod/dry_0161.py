"""dry_0161 -- order 0161: the launcher's start cases put to EC2 itself with ``run-instances --dry-run``, as the
launcher, so EC2 answers whether it would authorise each request and starts nothing (Cowork, 2026-12-31 00:02: what
the simulator can't show, by Code M's note 3).

    python validation/pod/dry_0161.py --profile <the launcher's sign-in> [--region us-east-1] [--aws <the aws command>]
        [--sim validation/logs/launch_0161_policy_sim_paired_2026-12-30.json]
        [--out validation/logs/launch_0161_dry_run_<date>.json]

- The sign-in must be the launcher's own (``user/cubby-launcher``): any other, root included, is refused before a
  request. The profile is given here only: ``launch_0161.local.json`` gets no ``profile`` key from this.
- The requests are ``up``'s (`Aws.launch`): one instance from a template's default version, tagged on the instance,
  its volume and its interface, plus each case's change (another type, spot, no project tag, another image or group,
  no template). The template's image and groups are read from its default version (the launcher may); another
  image and another group are given with ``--other-image`` and ``--other-group`` (the launcher can't look them up),
  and without them those two cases are not asked. The report keeps each template's own tags: EC2 counts them as the
  request's (a request without the project tag gets the template's).
- EC2's answer is read from its error code alone: ``DryRunOperation`` is allowed, ``UnauthorizedOperation`` denied,
  anything else an error, named. The failure's encoded message is not kept. Each case is set beside what the
  simulator said (5b's log). The requests are written with placeholders: no account id, template, image or group id.

Exit 0 when every case is as wanted, 1 when one is not, 2 when refused.

Wired: STANDALONE (run by hand once the launcher is signed in; never as Nick's admin, never root).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import launch_0161 as L  # noqa: E402
from launch_0161_aws import Aws, AwsError  # noqa: E402
from launch_0161_setup import NAMES  # noqa: E402

__wiring__ = "STANDALONE"

NONE = {"order": "0161", "block": "dry-run"}
OURS, ANOTHER = dict(NONE, project="cubby"), dict(NONE, project="another")
WHY = {"gpu_no_project_tag": "allowed, and tagged by the template: EC2 counts the template's project tag as the "
                             "request's (Cowork, 2026-12-31 00:14); the simulator's case, on the request alone, denies",
       "gpu_one_other_tag": "one other key alone (order=x), no project: allowed, and tagged by the template, since "
                            "EC2 merges the request's tags with the template's (Cowork, 2026-12-31 00:29, on run _d)"}
# (id, the simulator's case, template, changes, tags, wanted)
CASES = (
    ("cpu_template", "start_cpu_template", "cpu", {}, OURS, "allowed"),
    ("gpu_template", "start_gpu_template", "gpu", {}, OURS, "allowed"),
    ("cpu_template_gpu_type", "start_cpu_template_gpu_type", "cpu", {"type": "<type_gpu>"}, OURS, "denied"),
    ("gpu_template_cpu_type", None, "gpu", {"type": "<type_cpu>"}, OURS, "denied"),
    ("cpu_other_type", "start_cpu_other_type", "cpu", {"type": "m7i.large"}, OURS, "denied"),
    ("gpu_other_type", "start_gpu_other_type", "gpu", {"type": "g7e.12xlarge"}, OURS, "denied"),
    ("gpu_spot", "start_gpu_spot", "gpu", {"spot": True}, OURS, "denied"),
    ("gpu_no_project_tag", "start_gpu_no_project_tag", "gpu", {}, NONE, "allowed"),
    ("gpu_one_other_tag", None, "gpu", {}, {"order": "x"}, "allowed"),
    ("gpu_other_project_tag", "start_gpu_other_project_tag", "gpu", {}, ANOTHER, "denied"),
    ("gpu_image_given", "start_image_not_the_template_s", "gpu", {"image": True}, OURS, "denied"),
    ("gpu_group_given", "start_group_not_the_template_s", "gpu", {"group": True}, OURS, "denied"),
    ("no_template", "start_no_template", None, {"image": True, "type": "<type_gpu>"}, OURS, "denied"),
    ("gpu_g6e_template", "start_gpu_g6e_template", "gpu_g6e", {}, OURS, "allowed"),          # ruling 7's three
    ("gpu_g6e_template_gpu_type", "start_gpu_g6e_template_gpu_type", "gpu_g6e", {"type": "<type_gpu>"}, OURS, "denied"),
    ("gpu_template_gpu_g6e_type", "start_gpu_template_gpu_g6e_type", "gpu", {"type": "<type_gpu_g6e>"}, OURS, "denied"),
)
IDS = re.compile(r"\b(?:ami|sg|lt|subnet|vpc|i|vol|eni)-[0-9a-f]{8,}\b|(?<!\d)\d{12}(?!\d)")


def groups(data: dict) -> list[str]:
    nics = data.get("NetworkInterfaces") or []
    return data.get("SecurityGroupIds") or [g for n in nics for g in n.get("Groups") or []]


def request(case: tuple) -> list[str]:
    """The request with placeholders: ``<lt_cpu>``, ``<type_gpu>``, ``<image_gpu>``, ``<groups_gpu>``."""
    _, _, kind, change, tags, _ = case
    args = ["ec2", "run-instances", "--dry-run", "--count", "1"]
    if kind:
        args += ["--launch-template", f"LaunchTemplateName=<lt_{kind}>,Version=$Default"]
    if change.get("type"):
        args += ["--instance-type", change["type"]]
    if change.get("spot"):
        args += ["--instance-market-options", "MarketType=spot"]
    if change.get("image"):
        args += ["--image-id", "<image_other>" if kind else "<image_gpu>"]
    if change.get("group"):
        args += ["--security-group-ids", "<groups_other>"]
    spec = ",".join(f"{{Key={k},Value={v}}}" for k, v in sorted(tags.items()))
    return args + ["--tag-specifications"] + [f"ResourceType={r},Tags=[{spec}]"
                                              for r in ("instance", "volume", "network-interface")]


def filled(args: list[str], v: dict) -> list[str]:
    out = []
    for a in args:
        if a.startswith("<groups_"):
            out += v[a.strip("<>")]
            continue
        for k, x in v.items():
            if isinstance(x, str):
                a = a.replace(f"<{k}>", x)
        out.append(a)
    return out


def answer(aws, args: list[str]) -> tuple[str, str]:
    """EC2's answer to a dry run, from its error code: ("allowed" | "denied" | "error", the code)."""
    try:
        aws.call(*args)
    except AwsError as e:
        m = re.search(r"\(([A-Za-z][\w.]*)\)", str(e))
        code = m.group(1) if m else "no code"
        return {"DryRunOperation": "allowed", "UnauthorizedOperation": "denied"}.get(code, "error"), code
    return "error", "the dry run was not refused as a dry run"


def template_tags(data: dict) -> dict:
    return {s.get("ResourceType"): {t["Key"]: t["Value"] for t in s.get("Tags") or []}
            for s in data.get("TagSpecifications") or []}


def values(aws, blocks: dict, other_image: str = "", other_group: str = "") -> dict:
    v = {"image_other": other_image, "groups_other": [other_group] if other_group else [], "_tags": {}}
    for kind, tpl in blocks["templates"].items():
        data = aws.template(tpl["name"])
        if not data:
            raise SystemExit(f"refused: no template {tpl['name']}")
        v.update({f"lt_{kind}": tpl["name"], f"type_{kind}": tpl["type"], f"image_{kind}": data.get("ImageId", ""),
                  f"groups_{kind}": groups(data)})
        v["_tags"][kind] = template_tags(data)
    return v


def run(aws, blocks: dict, sim: dict, other_image: str = "", other_group: str = "") -> tuple[list[dict], dict]:
    v, out = values(aws, blocks, other_image, other_group), []
    for case in CASES:
        need = {"image": "image_other", "group": "groups_other"}
        if any(case[3].get(k) and case[2] and not v[n] for k, n in need.items()):
            out.append({"id": case[0], "want": case[5], "ec2": "not asked", "code": "", "as_wanted": False,
                        "simulator_case": case[1], "simulator": sim.get(case[1]), "request": " ".join(request(case))})
            continue
        got, code = answer(aws, filled(request(case), v))
        out.append({"id": case[0], "want": case[5], "ec2": got, "code": code, "as_wanted": got == case[5],
                    "simulator_case": case[1], "simulator": sim.get(case[1]) if case[1] else None,
                    "request": " ".join(request(case)), **({"why": WHY[case[0]]} if case[0] in WHY else {})})
    return out, v["_tags"]


def main(argv=None, aws=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--profile", required=True, help="the launcher's own sign-in")
    ap.add_argument("--region", default="us-east-1")
    ap.add_argument("--aws", default="aws", help="the aws command, where it is not on the PATH")
    ap.add_argument("--other-image", default="", help="an image that is not the templates' (never written)")
    ap.add_argument("--other-group", default="", help="a security group that is not the templates' (never written)")
    ap.add_argument("--sim", default=os.path.join(L.REPO, "validation", "logs",
                                                  "launch_0161_policy_sim_paired_2026-12-30.json"))
    ap.add_argument("--out", default=os.path.join(L.REPO, "validation", "logs",
                                                  f"launch_0161_dry_run_{datetime.date.today()}.json"))
    a = ap.parse_args(argv)
    if aws is None:
        aws = Aws(a.profile, a.region, run=lambda cmd, **k: subprocess.run([a.aws, *cmd[1:]], **k))
    arn = str(aws.call("sts", "get-caller-identity").get("Arn", ""))
    if not arn.endswith(f":user/{NAMES['launcher']}"):
        print(f"refused: the profile is not the launcher's sign-in (user/{NAMES['launcher']}); nothing was asked")
        return 2
    sim = {}
    if os.path.exists(a.sim):
        sim = {r["id"]: r["got"] for r in json.load(open(a.sim, encoding="utf-8"))["results"]}
    results, tags = run(aws, L.load_blocks(), sim, a.other_image, a.other_group)
    report = {"order": "0161", "test": "run-instances --dry-run as the launcher", "cases": len(results),
              "as_wanted": sum(r["as_wanted"] for r in results),
              "agrees_with_the_simulator": sum(r["ec2"] == r["simulator"] for r in results if r["simulator"]),
              "simulated": sum(1 for r in results if r["simulator"]),
              "not_as_wanted": [r["id"] for r in results if not r["as_wanted"]], "results": results,
              "templates_own_tags": tags}
    text = json.dumps(report, indent=1)
    if IDS.search(text):
        print("refused to write: an id or a 12-digit number is in the results")
        return 2
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")
    print(json.dumps({k: report[k] for k in ("cases", "as_wanted", "agrees_with_the_simulator", "simulated",
                                             "not_as_wanted")}))
    return 0 if report["as_wanted"] == report["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
